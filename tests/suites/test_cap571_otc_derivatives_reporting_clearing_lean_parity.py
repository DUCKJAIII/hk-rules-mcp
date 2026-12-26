"""Differential parity tests between Python hk_cap571_otc_derivatives_eval and Lean CLI."""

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
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap571_otc_derivatives_reporting_clearing.json"
TOOL_NAME = "hk_cap571_otc_derivatives_eval"

PARITY_FIELDS: tuple[str, ...] = (
    "ok",
    "rule_id",
    "verification_tier",
    "regime_applied",
    "mode",
    "governing_date",
    "reporting_rewrite_regime",
    "reporting_threshold_usd_cents",
    "reporting_threshold_exceeded",
    "exempt_person_eligible",
    "exemption_permanently_lost",
    "grace_period_months",
    "grace_period_deadline",
    "reporting_deadline_business_days",
    "reporting_deadline_ok",
    "reporting_business_days_overdue",
    "rewrite_fields_required",
    "rewrite_fields_ok",
    "clearing_threshold_usd_cents",
    "clearing_exit_threshold_usd_cents",
    "calc_period_start_date",
    "calc_period_end_date",
    "prescribed_day",
    "clearing_threshold_reached",
    "exit_eligible",
    "exited_clearing",
    "prescribed_person_subject_to_clearing",
    "exemption_applied",
    "clearing_required",
    "clearing_deadline_business_days",
    "clearing_deadline_ok",
    "clearing_business_days_overdue",
    "record_retention_years",
    "record_retention_earliest_destruction_date",
    "tr_fee_regime_active",
    "fee_per_txn_month_hk_cents",
    "gross_fee_hk_cents",
    "annual_cap_applies",
    "annual_cap_hk_cents",
    "payable_fee_hk_cents",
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
        "cap571-otc-derivatives",
        str(inp["mode"]),
        str(inp["governing_date"]),
        str(inp.get("aggregate_outstanding_notional_usd_cents", 0)),
        _bool_str(inp, "ever_exceeded_threshold"),
        _bool_str(inp, "ever_previously_reported"),
        _bool_str(inp, "conducted_in_hk_non_exempt"),
        _opt_str(inp, "starting_date"),
        _opt_str(inp, "event_date"),
        _opt_str(inp, "report_date"),
        str(inp.get("business_days_elapsed", 0)),
        _bool_str(inp, "has_uti"),
        _bool_str(inp, "has_upi"),
        _bool_str(inp, "has_cde"),
        _bool_str(inp, "is_iso20022_xml"),
        _opt_str(inp, "maturity_or_termination_date"),
        str(inp.get("calc_period_window", "sep_nov")),
        str(inp.get("calc_period_year", 2026)),
        str(inp.get("calc_period_avg_position_usd_cents", 0)),
        _bool_str(inp, "clearing_already_triggered"),
        str(inp.get("consecutive_months_below_exit_threshold", 0)),
        _bool_str(inp, "position_stayed_below_exit_since_period"),
        _bool_str(inp, "exit_notice_submitted"),
        str(inp.get("clearing_exemption", "none")),
        _bool_str(inp, "exemption_notice_filed"),
        str(inp.get("clearing_business_days_elapsed", 0)),
        str(inp.get("month_end_outstanding_transactions", 0)),
        str(inp.get("months_billed", 1)),
    ]


def test_python_lean_vector_parity(lean_bin: Path) -> None:
    doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    for vec in doc["vectors"]:
        py_res = execute_tool(TOOL_NAME, vec["input"])
        proc = subprocess.run(
            [str(lean_bin), *_to_cli_args(vec["input"])],
            capture_output=True,
            text=True,
            check=True,
        )
        lean_res = json.loads(proc.stdout)
        for field in PARITY_FIELDS:
            assert py_res[field] == lean_res[field], (
                f"{vec['id']} parity mismatch on {field}: py={py_res[field]!r}, lean={lean_res[field]!r}"
            )


@pytest.mark.parametrize(
    ("mutator", "label"),
    [
        (lambda a: a.__setitem__(2, " 2026-01-01"), "leading-space ISO date"),
        (lambda a: a.__setitem__(2, "2026-01-01 "), "trailing-space ISO date"),
        (lambda a: a.__setitem__(26, "0100"), "leading zero txns"),
        (lambda a: a.__setitem__(27, "01"), "leading zero months"),
        (lambda a: a.__setitem__(1, "bad_mode"), "invalid mode"),
    ],
)
def test_lean_cli_strict_input_rejection(lean_bin: Path, mutator: Any, label: str) -> None:
    args = _to_cli_args(
        {
            "mode": "hktr_reporting_fee",
            "governing_date": "2026-01-01",
            "month_end_outstanding_transactions": 100,
            "months_billed": 1,
        }
    )
    mutator(args)
    proc = subprocess.run(
        [str(lean_bin), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1, f"Expected exit 1 for {label}, got {proc.returncode}: {proc.stdout}"
    body = json.loads(proc.stdout)
    assert body["ok"] is False
