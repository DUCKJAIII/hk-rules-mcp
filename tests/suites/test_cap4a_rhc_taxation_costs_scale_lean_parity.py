"""Differential parity tests between Python plugin and Lean 4.36.0 `hk-rules cap4a-taxation-costs` binary."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.mcp_server import RATE_LIMITER, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap4a_rhc_taxation_costs_scale.json"
TOOL_NAME = "hk_cap4a_taxation_costs_eval"


def _find_lean_binary() -> Path | None:
    for name in ("hk-rules", "hk-rules.exe"):
        candidate = REPO_ROOT / ".lake" / "build" / "bin" / name
        if candidate.is_file():
            return candidate
    return None


def _b(v: bool | None) -> str:
    if v is None:
        return ""
    return "true" if v else "false"


def _s(v: Any) -> str:
    if v is None:
        return ""
    return str(v)


def _to_cli_args(payload: dict[str, Any]) -> list[str]:
    return [
        "cap4a-taxation-costs",
        _s(payload.get("mode")),
        _s(payload.get("governing_date")),
        _s(payload.get("deadline_action")),
        _s(payload.get("event_date")),
        _s(payload.get("filing_date")),
        _b(payload.get("court_leave_granted")),
        _s(payload.get("offeror")),
        _s(payload.get("offer_date")),
        _s(payload.get("acceptance_date")),
        _b(payload.get("other_party_agreed_costs")),
        _s(payload.get("offered_amount_cents")),
        _s(payload.get("taxed_allowed_cents")),
        _s(payload.get("judgment_rate_bps")),
        _s(payload.get("days_post_deadline")),
        _s(payload.get("review_stage")),
        _s(payload.get("trigger_date")),
        _b(payload.get("certificate_signed")),
        _b(payload.get("written_reasons_requested")),
        _s(payload.get("scale_check")),
        _s(payload.get("bill_amount_cents")),
        _s(payload.get("commenced_in_court")),
        _s(payload.get("judgment_amount_cents")),
        _b(payload.get("sufficient_reason_for_hc")),
        _s(payload.get("hc_equivalent_costs_cents")),
        _b(payload.get("pecuniary_loss_proved")),
        _s(payload.get("actual_loss_cents")),
        _s(payload.get("solicitor_equivalent_cents")),
        _s(payload.get("hours_tenths")),
        _s(payload.get("disbursements_cents")),
        _b(payload.get("legally_represented")),
        _s(payload.get("court_fees_cents")),
    ]


def _run_lean(binary: Path, payload: dict[str, Any]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(binary), *_to_cli_args(payload)],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def _require_binary() -> Path:
    binary = _find_lean_binary()
    if binary is None:
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            pytest.fail("HK_RULES_REQUIRE_LEAN=1 but hk-rules binary was not found under .lake/build/bin/")
        pytest.skip("hk-rules Lean binary not built")
    return binary


def test_lean_parity_all_vectors() -> None:
    binary = _require_binary()
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
        for vec in doc["vectors"]:
            py_res = dict(execute_tool(TOOL_NAME, vec["input"]))
            py_res.pop("fact_provenance", None)
            py_res.pop("lean_theorem_kinds", None)
            proc = _run_lean(binary, vec["input"])
            assert proc.returncode == 0, f"{vec['id']} lean failed: {proc.stdout} {proc.stderr}"
            lean_res = json.loads(proc.stdout)
            assert lean_res == py_res, f"{vec['id']} mismatch:\nLEAN={lean_res}\nPY={py_res}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_lean_parity_boundary_cliffs() -> None:
    binary = _require_binary()
    cases: list[dict[str, Any]] = [
        # Deadline info-only + outer bar without leave
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "set_down_service",
        },
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "noct_outer_bar_2y",
            "event_date": "2024-02-29",
            "filing_date": "2026-03-01",
            "court_leave_granted": False,
        },
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "oral_hearing_notice",
            "event_date": "2026-05-01",
            "filing_date": "2026-05-08",
        },
        # O. 62A untriggered receiving offer & agreed late acceptance
        {
            "mode": "costs_offer_o62a",
            "governing_date": "2026-06-01",
            "offeror": "receiving_party_offer",
            "offer_date": "2026-05-01",
            "acceptance_date": "2026-05-20",
            "other_party_agreed_costs": True,
            "offered_amount_cents": 1000000,
            "taxed_allowed_cents": 999999,
            "judgment_rate_bps": 800,
            "days_post_deadline": 120,
        },
        # r. 34 info-only & r. 35 timely with reasons
        {
            "mode": "review_clocks",
            "governing_date": "2026-06-01",
            "review_stage": "r34_written_reasons",
            "trigger_date": "2026-05-10",
        },
        {
            "mode": "review_clocks",
            "governing_date": "2026-06-01",
            "review_stage": "r35_judge_review",
            "trigger_date": "2026-05-10",
            "filing_date": "2026-05-24",
            "written_reasons_requested": True,
        },
        # CJC HK$200k + 1 cent
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "chief_judicial_clerk_200k",
            "bill_amount_cents": 20000001,
        },
        # District Court action & HC with sufficient reason
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "hc_vs_dc_costs_penalty",
            "commenced_in_court": "district_court",
            "judgment_amount_cents": 10000000,
            "hc_equivalent_costs_cents": 30000001,
        },
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "hc_vs_dc_costs_penalty",
            "commenced_in_court": "high_court",
            "judgment_amount_cents": 10000000,
            "sufficient_reason_for_hc": True,
            "hc_equivalent_costs_cents": 30000001,
        },
        # LIP with loss & LIP Sch. 2 exclusion
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "litigant_in_person_r28a",
            "pecuniary_loss_proved": True,
            "actual_loss_cents": 2500000,
            "solicitor_equivalent_cents": 3000001,
            "disbursements_cents": 12345,
        },
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "default_judgment_sch2_fixed",
            "legally_represented": False,
            "court_fees_cents": 104500,
        },
    ]
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        for idx, payload in enumerate(cases):
            py_res = dict(execute_tool(TOOL_NAME, payload))
            py_res.pop("fact_provenance", None)
            py_res.pop("lean_theorem_kinds", None)
            proc = _run_lean(binary, payload)
            assert proc.returncode == 0, f"case {idx} lean failed: {proc.stdout} {proc.stderr}"
            lean_res = json.loads(proc.stdout)
            assert lean_res == py_res, f"case {idx} mismatch:\nLEAN={lean_res}\nPY={py_res}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_lean_cli_rejects_bad_inputs() -> None:
    binary = _require_binary()
    bad_payloads: list[dict[str, Any]] = [
        {"mode": "taxation_deadlines", "governing_date": "2009-04-01", "deadline_action": "noct_service"},
        {"mode": "taxation_deadlines", "governing_date": " 2026-06-01", "deadline_action": "noct_service"},
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "noct_service",
            "bill_amount_cents": 1000,
        },
        {
            "mode": "review_clocks",
            "governing_date": "2026-06-01",
            "review_stage": "r33_master_review",
            "trigger_date": "2026-05-10",
            "written_reasons_requested": True,
        },
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "chief_judicial_clerk_200k",
            "bill_amount_cents": -5,
        },
    ]
    for idx, payload in enumerate(bad_payloads):
        proc = _run_lean(binary, payload)
        assert proc.returncode != 0, f"bad case {idx} unexpectedly succeeded: {proc.stdout}"
