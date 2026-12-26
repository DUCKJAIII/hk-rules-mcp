"""Differential parity tests between Python hk_cap622_resolutions_scr_eval and Lean CLI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.mcp_server import RATE_LIMITER, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap622_resolutions_scr_gates.json"

PARITY_FIELDS: tuple[str, ...] = (
    "ok",
    "rule_id",
    "verification_tier",
    "regime_applied",
    "mode",
    "governing_date",
    "meeting_type",
    "required_notice_days",
    "is_short_notice",
    "short_notice_consent_ok",
    "notice_ok",
    "special_notice_ok",
    "total_votes_cast",
    "votes_for_bps",
    "resolution_passed",
    "written_resolution_lapse_date",
    "written_resolution_within_period",
    "post_passage_notice_deadline",
    "post_passage_notice_ok",
    "sr_filing_deadline",
    "sr_filing_ok",
    "sr_overdue_days",
    "sr_max_fine_cents",
    "scr_regime_active",
    "scr_required",
    "shares_bps",
    "voting_rights_bps",
    "is_significant_controller",
    "scr_entry_deadline",
    "scr_entry_ok",
    "scr_notice_deadline",
    "scr_notice_ok",
    "scr_response_deadline",
    "scr_response_ok",
    "scr_earliest_destruction_date",
    "scr_default_days",
    "scr_max_fine_cents",
    "all_gates_passed",
    "lean_theorems",
)


def _resolve_lean_bin() -> Path | None:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override and Path(override).is_file():
        return Path(override)
    cand_name = "hk-rules.exe" if sys.platform == "win32" else "hk-rules"
    cand = REPO_ROOT / ".lake" / "build" / "bin" / cand_name
    if cand.is_file():
        return cand
    if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
        raise FileNotFoundError(f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {cand}")
    return None


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    binary = _resolve_lean_bin()
    if binary is None:
        pytest.skip("Lean binary not built (--fast mode)")
    RATE_LIMITER.configure(limit_rpm=None)
    return binary


def _opt_str(inp: dict[str, Any], key: str) -> str:
    return str(inp[key]) if key in inp and inp[key] is not None else "-"


def _bool_str(inp: dict[str, Any], key: str, default: bool = False) -> str:
    return "true" if inp.get(key, default) else "false"


def _to_cli_args(inp: dict[str, Any]) -> list[str]:
    return [
        "cap622-res-scr",
        str(inp["mode"]),
        str(inp["governing_date"]),
        str(inp.get("meeting_type", "gm_limited")),
        str(inp.get("articles_notice_days", 0)),
        str(inp.get("notice_days_given", 0)),
        str(inp.get("total_members", 0)),
        str(inp.get("consenting_members", 0)),
        str(inp.get("total_voting_rights", 0)),
        str(inp.get("consenting_voting_rights", 0)),
        str(inp.get("votes_for", 0)),
        str(inp.get("votes_against", 0)),
        _bool_str(inp, "special_resolution_notice_specified", True),
        _bool_str(inp, "requires_special_notice", False),
        _bool_str(inp, "special_notice_with_meeting_notice", False),
        str(inp.get("special_notice_to_company_days", 0)),
        str(inp.get("special_notice_to_members_days", 0)),
        _opt_str(inp, "circulation_date"),
        str(inp.get("articles_written_period_days", 28)),
        str(inp.get("eligible_members_total", 0)),
        str(inp.get("eligible_members_agreed", 0)),
        _opt_str(inp, "passed_date"),
        _opt_str(inp, "post_passage_notice_date"),
        _bool_str(inp, "is_special_resolution_type", False),
        _opt_str(inp, "sr_filing_date"),
        _bool_str(inp, "is_listed_company", False),
        str(inp.get("shares_held", 0)),
        str(inp.get("total_shares", 0)),
        str(inp.get("voting_rights_held", 0)),
        _bool_str(inp, "has_board_majority_right", False),
        _bool_str(inp, "has_significant_influence", False),
        _opt_str(inp, "scr_trigger_date"),
        _opt_str(inp, "scr_entry_date"),
        _opt_str(inp, "scr_notice_date"),
        _opt_str(inp, "scr_response_date"),
        _opt_str(inp, "scr_ceased_date"),
        str(inp.get("scr_notice_type", "company_scr_register")),
        str(inp.get("scr_default_days", 0)),
    ]


def _assert_parity(lean_bin: Path, inp: dict[str, Any]) -> None:
    py = execute_tool("hk_cap622_resolutions_scr_eval", inp)
    proc = subprocess.run(
        [str(lean_bin), *_to_cli_args(inp)],
        check=False,
        text=True,
        capture_output=True,
        timeout=10,
    )
    assert proc.returncode == 0, f"Lean failed for {inp!r}: stdout={proc.stdout!r} stderr={proc.stderr!r}"
    ln = json.loads(proc.stdout)
    for field in PARITY_FIELDS:
        assert ln[field] == py[field], f"Mismatch on {field!r} for {inp!r}: lean={ln[field]!r} vs py={py[field]!r}"
    assert ln.get("stale_weight_warning") == py.get("stale_weight_warning")


def test_lean_parity_all_vectors(lean_bin: Path) -> None:
    doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    for vec in doc["vectors"]:
        _assert_parity(lean_bin, vec["input"])


def test_lean_parity_edge_cases(lean_bin: Path) -> None:
    cases = [
        {
            "mode": "ordinary_resolution",
            "governing_date": "2026-04-10",
            "meeting_type": "gm_unlimited",
            "notice_days_given": 7,
            "votes_for": 10001,
            "votes_against": 10000,
        },
        {
            "mode": "special_resolution",
            "governing_date": "2026-04-10",
            "meeting_type": "agm",
            "notice_days_given": 20,
            "total_members": 2,
            "consenting_members": 2,
            "total_voting_rights": 100,
            "consenting_voting_rights": 100,
            "votes_for": 75,
            "votes_against": 25,
            "special_resolution_notice_specified": False,
            "requires_special_notice": True,
            "special_notice_to_company_days": 27,
            "special_notice_to_members_days": 14,
            "passed_date": "2026-04-10",
            "sr_filing_date": "2026-04-09",
        },
        {
            "mode": "written_resolution",
            "governing_date": "2026-06-15",
            "circulation_date": "2026-06-01",
            "articles_written_period_days": 14,
            "passed_date": "2026-06-14",
            "eligible_members_total": 3,
            "eligible_members_agreed": 3,
            "post_passage_notice_date": "2026-06-30",
            "is_special_resolution_type": True,
            "sr_filing_date": "2026-07-02",
        },
        {
            "mode": "scr_gate",
            "governing_date": "2018-02-28",
            "shares_held": 300,
            "total_shares": 1000,
        },
        {
            "mode": "scr_gate",
            "governing_date": "2026-03-01",
            "is_listed_company": True,
            "shares_held": 300,
            "total_shares": 1000,
        },
        {
            "mode": "scr_gate",
            "governing_date": "2024-02-29",
            "voting_rights_held": 26,
            "total_voting_rights": 100,
            "scr_trigger_date": "2024-01-24",
            "scr_entry_date": "2024-01-31",
            "scr_notice_date": "2024-01-31",
            "scr_response_date": "2024-03-01",
            "scr_notice_type": "addressee_s653za",
        },
        {
            "mode": "scr_gate",
            "governing_date": "2026-03-01",
            "has_board_majority_right": True,
            "scr_trigger_date": "2026-02-01",
            "scr_notice_date": "2026-02-10",
            "scr_response_date": "2026-03-11",
            "scr_notice_type": "company_scr_register",
        },
        {
            "mode": "scr_gate",
            "governing_date": "2026-04-01",
            "scr_notice_type": "addressee_s653za",
            "scr_default_days": 5,
        },
        {
            "mode": "scr_gate",
            "governing_date": "2026-03-10",
            "scr_trigger_date": "2026-03-10",
            "scr_entry_date": "2026-03-09",
            "scr_notice_date": "2026-03-08",
            "scr_response_date": "2026-03-07",
        },
        {
            "mode": "written_resolution",
            "governing_date": "2026-06-10",
            "circulation_date": "2026-06-10",
            "passed_date": "2026-06-09",
            "post_passage_notice_date": "2026-06-08",
            "eligible_members_total": 2,
            "eligible_members_agreed": 2,
        },
    ]
    for case in cases:
        _assert_parity(lean_bin, case)


def test_lean_cli_rejects_noncanonical_whitespace_dates(lean_bin: Path) -> None:
    bad_inputs = [
        {"mode": "scr_gate", "governing_date": " 2026-04-01"},
        {"mode": "scr_gate", "governing_date": "2026-04-01 "},
        {"mode": "scr_gate", "governing_date": "2026-4-1"},
        {"mode": "written_resolution", "governing_date": "2026-04-01", "circulation_date": " 2026-03-20"},
    ]
    for inp in bad_inputs:
        proc = subprocess.run(
            [str(lean_bin), *_to_cli_args(inp)],
            check=False,
            text=True,
            capture_output=True,
            timeout=10,
        )
        assert proc.returncode != 0, f"Lean CLI accepted non-canonical date {inp!r}: {proc.stdout!r}"
