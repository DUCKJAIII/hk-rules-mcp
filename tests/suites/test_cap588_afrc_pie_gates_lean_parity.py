"""Python-vs-Lean 4.36.0 differential parity for Cap. 588 AFRC PIE gates (#370)."""

from __future__ import annotations

import json
import os
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.mcp_server import execute_tool
from hk_rules_mcp.rules.cap588_afrc_pie_gates import LEAN_THEOREMS, SUBJECT_CATEGORIES

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap588_afrc_pie_eval"
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap588_afrc_pie_gates.json"
PYTHON_ONLY_KEYS = {"fact_provenance", "lean_theorem_kinds"}


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override:
        binary = Path(override)
    else:
        base = REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules"
        exe = base.with_suffix(".exe")
        binary = exe if exe.is_file() else base
    if not binary.is_file():
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            raise FileNotFoundError(
                f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {binary}"
            )
        pytest.skip("Lean binary not built (--fast mode)")
    return binary


def _b(v: bool) -> str:
    return "true" if v else "false"


def _cli_args(args: dict[str, Any]) -> list[str]:
    return [
        args["misconduct_date"],
        args["subject_category"],
        str(args.get("profit_gained_or_loss_avoided_cents", 0)),
        str(args.get("proposed_penalty_cents", 0)),
        args.get("notice_issued_date") or "none",
        args.get("review_filing_date") or "none",
        _b(args.get("extension_granted_good_cause", False)),
        args.get("levy_year_date") or "none",
        str(args.get("securities_consideration_cents", 0)),
        str(args.get("pie_annual_listing_fee_cents", 0)),
        str(args.get("pie_engagements_n", 0)),
        str(args.get("pie_total_remuneration_cents", 0)),
        _b(args.get("compute_auditor_levy", False)),
    ]


def _run_lean(binary: Path, cli_args: list[str]) -> tuple[int, dict[str, Any]]:
    proc = subprocess.run(
        [str(binary), "cap588-afrc", *cli_args],
        check=False,
        text=True,
        capture_output=True,
        timeout=10,
    )
    return proc.returncode, json.loads(proc.stdout)


def _assert_parity(binary: Path, args: dict[str, Any]) -> None:
    code, lean = _run_lean(binary, _cli_args(args))
    assert code == 0, (args, lean)
    py = execute_tool(TOOL, args)
    assert py["ok"] is True
    assert py["verification_tier"] == "tier3_lean4_proved"
    assert lean == {k: v for k, v in py.items() if k not in PYTHON_ONLY_KEYS}, args


def test_cap588_lean_tier3_metadata() -> None:
    res = execute_tool(TOOL, {"misconduct_date": "2026-01-01", "subject_category": "pie_auditor"})
    assert res["verification_tier"] == "tier3_lean4_proved"
    assert res["lean_theorems"] == list(LEAN_THEOREMS)
    assert len(res["lean_theorems"]) == 14


def test_cap588_lean_parity_worked_vectors(lean_bin: Path) -> None:
    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda v: _assert_parity(lean_bin, v["input"]), vectors))


def test_cap588_lean_parity_date_and_leap_boundaries(lean_bin: Path) -> None:
    cases = [
        {"misconduct_date": "1900-02-28", "subject_category": "pie_auditor", "notice_issued_date": "1900-02-20", "review_filing_date": "1900-03-13"},
        {"misconduct_date": "2000-02-29", "subject_category": "pie_auditor", "notice_issued_date": "2000-02-20", "review_filing_date": "2000-03-12"},
        {"misconduct_date": "2024-02-29", "subject_category": "cpa_or_practice_unit", "notice_issued_date": "2024-02-15", "review_filing_date": "2024-03-07"},
        {"misconduct_date": "2026-12-20", "subject_category": "registered_responsible_person", "notice_issued_date": "2026-12-20", "review_filing_date": "2027-01-10"},
        {"misconduct_date": "2099-12-20", "subject_category": "pie_auditor", "notice_issued_date": "2099-12-20", "review_filing_date": "2100-01-10"},
        {"misconduct_date": "2022-01-01", "subject_category": "pie_auditor", "levy_year_date": "2021-12-31", "pie_engagements_n": 3},
        {"misconduct_date": "2021-12-31", "subject_category": "pie_auditor", "levy_year_date": "2022-01-01", "pie_engagements_n": 3},
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap588_lean_parity_randomized(lean_bin: Path) -> None:
    rng = random.Random(588370)
    cases: list[dict[str, Any]] = []
    for _ in range(40):
        year = rng.choice((2018, 2019, 2021, 2022, 2024, 2026))
        month = rng.randint(1, 12)
        day = rng.randint(1, 28)
        m_date = f"{year:04d}-{month:02d}-{day:02d}"
        has_notice = rng.choice((True, False))
        n_date = f"{year:04d}-{month:02d}-{min(day, 20):02d}" if has_notice else None
        has_filing = has_notice and rng.choice((True, False))
        f_date = f"{year:04d}-{month:02d}-{min(day, 20) + rng.randint(0, 8):02d}" if has_filing else None
        if f_date and month == 12 and int(f_date[-2:]) > 31:
            f_date = None
        cases.append(
            {
                "misconduct_date": m_date,
                "subject_category": rng.choice(SUBJECT_CATEGORIES),
                "profit_gained_or_loss_avoided_cents": rng.randint(0, 2_000_000_000),
                "proposed_penalty_cents": rng.randint(0, 2_000_000_000),
                "notice_issued_date": n_date,
                "review_filing_date": f_date,
                "extension_granted_good_cause": rng.choice((True, False)),
                "securities_consideration_cents": rng.randint(0, 50_000_000_000),
                "pie_annual_listing_fee_cents": rng.randint(0, 500_000_000),
                "pie_engagements_n": rng.choice((0, 1, 2, 15)),
                "pie_total_remuneration_cents": rng.randint(0, 10_000_000_000),
                "compute_auditor_levy": rng.choice((True, False)),
            }
        )
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap588_lean_cli_strict_rejection(lean_bin: Path) -> None:
    bad_arg_lists = [
        ["2026-01-01"],
        ["2026-02-30", "pie_auditor", "0", "0", "none", "none", "false", "none", "0", "0", "0", "0", "false"],
        ["2026-01-01", "bogus_role", "0", "0", "none", "none", "false", "none", "0", "0", "0", "0", "false"],
        ["2026-01-01", "pie_auditor", "-1", "0", "none", "none", "false", "none", "0", "0", "0", "0", "false"],
        ["2026-01-01", "pie_auditor", "0", "0", "none", "2026-02-01", "false", "none", "0", "0", "0", "0", "false"],
        ["2026-01-01", "pie_auditor", "0", "0", "2026-02-10", "2026-02-09", "false", "none", "0", "0", "0", "0", "false"],
        ["2026-01-01", "pie_auditor", "0", "0", "none", "none", "yes", "none", "0", "0", "0", "0", "false"],
    ]
    for bad in bad_arg_lists:
        code, payload = _run_lean(lean_bin, bad)
        assert code == 1, (bad, payload)
        assert payload["ok"] is False
