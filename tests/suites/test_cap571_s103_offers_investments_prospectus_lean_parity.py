"""Differential parity tests between Python hk_cap571_s103_offers_prospectus_eval and Lean CLI."""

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
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap571_s103_offers_investments_prospectus.json"

PARITY_FIELDS: tuple[str, ...] = (
    "ok",
    "rule_id",
    "verification_tier",
    "lean_theorems",
    "evaluation_mode",
    "assessment_date",
    "offer_date",
    "product_type",
    "exemption_basis",
    "conviction_track",
    "sch17_regime_active",
    "s103_triggered",
    "s103_exempt_or_authorized",
    "s103_2_ga_bridge_applies",
    "prospectus_exempt",
    "matched_sch17_harbours",
    "aggregated_non_pi_offerees_12m",
    "aggregated_consideration_12m_cents",
    "eighteenth_sch_warning_satisfied",
    "offence_committed",
    "outcome_code",
    "continuing_offence_days",
    "indictment_base_fine_cents",
    "indictment_daily_fine_cents",
    "indictment_max_fine_cents",
    "indictment_max_imprisonment_months",
    "summary_base_fine_cents",
    "summary_daily_fine_cents",
    "summary_max_fine_cents",
    "summary_max_imprisonment_months",
    "selected_max_fine_cents",
    "selected_max_imprisonment_months",
    "statutory_refs",
    "scope_note",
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
        raise FileNotFoundError(
            f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {cand}"
        )
    return None


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    binary = _resolve_lean_bin()
    if binary is None:
        pytest.skip("Lean binary not built (--fast mode)")
    RATE_LIMITER.configure(limit_rpm=None)
    return binary


def _bool_str(val: Any) -> str:
    return "true" if val else "false"


def _cli_args_for(inp: dict[str, Any]) -> list[str]:
    mode = str(inp["evaluation_mode"])
    if mode == "s103_authorization_check":
        return [
            "cap571-s103-prospectus",
            mode,
            str(inp["assessment_date"]),
            str(inp["product_type"]),
            str(inp["exemption_basis"]),
            _bool_str(inp["intended_public_in_hk"]),
            str(int(inp["continuing_offence_days"])),
        ]
    if mode == "sch17_safe_harbour_check":
        return [
            "cap571-s103-prospectus",
            mode,
            str(inp["assessment_date"]),
            str(inp["offer_date"]),
            str(inp["product_type"]),
            str(int(inp["prior_12m_same_class_offerees"])),
            str(int(inp["current_non_pi_offerees"])),
            _bool_str(inp["all_offerees_are_pi"]),
            str(int(inp["min_denomination_cents"])),
            str(int(inp["prior_12m_same_class_consideration_cents"])),
            str(int(inp["current_offer_consideration_cents"])),
            _bool_str(inp["has_eighteenth_sch_part3_warning"]),
            str(int(inp["continuing_offence_days"])),
        ]
    return [
        "cap571-s103-prospectus",
        mode,
        str(inp["assessment_date"]),
        str(inp["conviction_track"]),
        str(int(inp["continuing_offence_days"])),
    ]


def test_cap571_s103_vectors_match_lean_exactly(lean_bin: Path) -> None:
    suite = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    for vec in suite["vectors"]:
        inp = vec["input"]
        py_res = execute_tool("hk_cap571_s103_offers_prospectus_eval", inp)
        proc = subprocess.run(
            [str(lean_bin), *_cli_args_for(inp)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 0, f"{vec['id']}: rc={proc.returncode} stdout={proc.stdout} stderr={proc.stderr}"
        lean_res = json.loads(proc.stdout)
        for field in PARITY_FIELDS:
            assert py_res[field] == lean_res[field], (
                f"{vec['id']} field {field!r}: py={py_res[field]!r} != lean={lean_res[field]!r}"
            )


def test_cap571_s103_lean_cli_rejects_invalid_inputs(lean_bin: Path) -> None:
    bad_cli_cases = [
        # Leading zero rejected
        ["cap571-s103-prospectus", "penalty_ceiling_calc", "2026-06-01", "summary", "01"],
        # Whitespace-padded date rejected
        ["cap571-s103-prospectus", "penalty_ceiling_calc", " 2026-06-01", "summary", "0"],
        ["cap571-s103-prospectus", "penalty_ceiling_calc", "2026-06-01\u00a0", "summary", "0"],
        # Pre-commencement date rejected
        ["cap571-s103-prospectus", "penalty_ceiling_calc", "2003-03-31", "indictment", "0"],
        # Chronological violation rejected
        [
            "cap571-s103-prospectus",
            "sch17_safe_harbour_check",
            "2026-05-01",
            "2026-05-02",
            "shares_or_debentures",
            "0",
            "5",
            "false",
            "0",
            "0",
            "100",
            "true",
            "0",
        ],
        # Contradictory PI flag vs non-PI offeree count
        [
            "cap571-s103-prospectus",
            "sch17_safe_harbour_check",
            "2026-06-01",
            "2026-06-01",
            "shares_or_debentures",
            "0",
            "1",
            "true",
            "0",
            "0",
            "100",
            "false",
            "0",
        ],
        # Wrong arity
        ["cap571-s103-prospectus", "penalty_ceiling_calc", "2026-06-01"],
    ]
    for args in bad_cli_cases:
        proc = subprocess.run(
            [str(lean_bin), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 1, f"Expected rc=1 for {args!r}, got {proc.returncode}: {proc.stdout}"
        parsed = json.loads(proc.stdout)
        assert parsed["ok"] is False
