"""Unit tests, threshold boundary sweeps, and HTTP 422 validation for Cap. 159 solicitors gates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap159_solicitors_gates_eval"
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap159_solicitors_accounts_admission.json"


def _call(payload: dict[str, Any]) -> dict[str, Any]:
    return execute_tool(TOOL, payload)


def test_suite_vectors_match_evaluator() -> None:
    doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 18
    for vec in vectors:
        assert vec["source_type"] == "clean_room_synthetic"
        res = _call(vec["input"])
        for key, val in vec["expect"].items():
            assert res[key] == val, f"{vec['id']}: mismatch on {key}: got {res[key]!r}, want {val!r}"
        assert res["fact_provenance"][0]["file"] == "facts/cap159_solicitors_accounts_admission.json"


def test_accountants_report_deadline_and_period_boundaries() -> None:
    for deliv, ok, overdue in [("2027-04-29", True, 0), ("2027-04-30", True, 0), ("2027-05-01", False, 1)]:
        res = _call({
            "mode": "accountants_report",
            "accounting_period_start": "2025-11-01",
            "accounting_period_end": "2026-10-31",
            "delivery_date": deliv,
        })
        assert res["delivered_on_time"] is ok
        assert res["days_overdue"] == overdue
        assert res["compliant"] is ok

    short = _call({
        "mode": "accountants_report",
        "accounting_period_start": "2025-11-01",
        "accounting_period_end": "2026-10-30",
        "delivery_date": "2026-12-01",
    })
    assert short["period_meets_12_month_minimum"] is False
    assert short["period_duration_compliant"] is False
    assert short["compliant"] is False

    short_allowed = _call({
        "mode": "accountants_report",
        "accounting_period_start": "2025-11-01",
        "accounting_period_end": "2026-10-30",
        "delivery_date": "2026-12-01",
        "is_first_report_or_changed_period": True,
    })
    assert short_allowed["period_meets_12_month_minimum"] is False
    assert short_allowed["period_duration_compliant"] is True
    assert short_allowed["compliant"] is True

    deadlines = [
        _call({
            "mode": "accountants_report",
            "accounting_period_start": "2025-11-01",
            "accounting_period_end": "2026-10-31",
            "delivery_date": "2027-04-30",
            "council_shorter_deadline_months": m,
        })["report_delivery_deadline"]
        for m in range(1, 7)
    ]
    assert deadlines == sorted(deadlines)


def test_trainee_reduction_excess_leave_and_secondment_sweeps() -> None:
    expected_reds = {0: 0, 1: 0, 2: 0, 3: 1, 4: 2, 5: 3, 6: 4, 7: 5, 8: 6, 9: 6, 15: 6}
    for years, want in expected_reds.items():
        default_res = _call({
            "mode": "admission_and_practice",
            "stage": "trainee_contract",
            "prior_relevant_years": years,
            "completed_contract_months": 24,
        })
        assert default_res["eligible_reduction_months"] == want
        assert default_res["applied_reduction_months"] == 0
        assert default_res["required_contract_months"] == 24
        assert default_res["prior_experience_window_years"] == 10
        assert default_res["verification_tier"] == "tier3_lean4_proved"

        approved_res = _call({
            "mode": "admission_and_practice",
            "stage": "trainee_contract",
            "prior_relevant_years": years,
            "approved_reduction_months": want,
            "completed_contract_months": 24 - want,
        })
        assert approved_res["applied_reduction_months"] == want
        assert approved_res["required_contract_months"] == 24 - want
        assert approved_res["reduction_exceeds_guideline_formula"] is False
        assert approved_res["compliant"] is True
        assert approved_res["verification_tier"] == "tier3_lean4_proved"

    # Secondment boundary: 11, 12, 13
    for sec, ok in [(11, True), (12, True), (13, False)]:
        res = _call({
            "mode": "admission_and_practice",
            "stage": "trainee_contract",
            "completed_contract_months": 24,
            "secondment_months": sec,
        })
        assert res["secondment_within_limit"] is ok
        assert res["compliant"] is ok

    # Excess leave blocks compliance and steps down to tier1_official_vectors
    leave_res = _call({
        "mode": "admission_and_practice",
        "stage": "trainee_contract",
        "completed_contract_months": 24,
        "excess_leave_working_days": 1,
    })
    assert leave_res["excess_leave_extension_required"] is True
    assert leave_res["compliant"] is False
    assert leave_res["verification_tier"] == "tier1_official_vectors"
    assert leave_res["lean_theorems"] == []

    # Override exceeding guideline formula steps down
    override_res = _call({
        "mode": "admission_and_practice",
        "stage": "trainee_contract",
        "prior_relevant_years": 3,
        "approved_reduction_months": 3,
        "completed_contract_months": 21,
    })
    assert override_res["eligible_reduction_months"] == 1
    assert override_res["reduction_exceeds_guideline_formula"] is True
    assert override_res["verification_tier"] == "tier1_official_vectors"
    assert override_res["lean_theorems"] == []


def test_unconditional_pc_pmc_cutoff_supervision_and_principal_boundaries() -> None:
    # s. 6(6B) PMC effective cutoff: 2023-07-02 (no PMC), 2023-07-03 (PMC required), omitted (PMC required)
    for app_date, pmc_req, eligible in [
        ("2023-07-02", False, True),
        ("2023-07-03", True, False),
        (None, True, False),
    ]:
        payload: dict[str, Any] = {
            "mode": "admission_and_practice",
            "stage": "unconditional_pc",
            "post_admission_hk_employment_months": 24,
            "practice_management_course_done": False,
        }
        if app_date is not None:
            payload["application_date"] = app_date
        res = _call(payload)
        assert res["pmc_required"] is pmc_req
        assert res["unconditional_pc_eligible"] is eligible
        assert res["max_continuity_gap_days"] == 30
        assert "Consents Committee guidelines" in res["scope_note"]

    # s. 6(6): 23 / 24 / 25 months
    for m, ok in [(23, False), (24, True), (25, True)]:
        res = _call({
            "mode": "admission_and_practice",
            "stage": "unconditional_pc",
            "post_admission_hk_employment_months": m,
            "practice_management_course_done": True,
        })
        assert res["unconditional_pc_eligible"] is ok

    gap_blocked = _call({
        "mode": "admission_and_practice",
        "stage": "unconditional_pc",
        "post_admission_hk_employment_months": 36,
        "qualifying_gap_over_30_days": True,
        "substantial_experience_waiver_months": 12,
        "practice_management_course_done": True,
    })
    assert gap_blocked["employment_satisfied"] is False
    assert gap_blocked["compliant"] is False

    gap_waived = _call({
        "mode": "admission_and_practice",
        "stage": "unconditional_pc",
        "post_admission_hk_employment_months": 0,
        "qualifying_gap_over_30_days": True,
        "substantial_experience_waiver_months": 24,
        "practice_management_course_done": True,
    })
    assert gap_waived["employment_satisfied"] is True
    assert gap_waived["compliant"] is True

    # Cap. 159H r. 4A(b): 23 / 24 / 25 months since admission
    for m, ok in [(23, False), (24, True), (25, True)]:
        res = _call({
            "mode": "admission_and_practice",
            "stage": "supervise_office",
            "holds_unconditional_pc": True,
            "months_since_admission": m,
            "is_principal_or_employed_solicitor": True,
            "in_normal_attendance_open_days": True,
        })
        assert res["eligible_to_supervise_office"] is ok

    # Cap. 159 s. 20(1): 59 / 60 / 61 months + special leave override
    for m, leave, ok in [(59, False, False), (59, True, True), (60, False, True), (61, False, True)]:
        res = _call({
            "mode": "admission_and_practice",
            "stage": "trainee_principal",
            "continuous_hk_practice_months": m,
            "has_society_special_leave": leave,
        })
        assert res["eligible_as_trainee_principal"] is ok


def test_cpd_boundaries_and_monotonicity() -> None:
    for pts, ok, shortfall in [(14, False, 1), (15, True, 0), (16, True, 0)]:
        res = _call({
            "mode": "cpd",
            "practitioner_role": "solicitor",
            "cpd_points_earned": pts,
            "cpd_practice_year_start_year": 2025,
        })
        assert res["compliant"] is ok
        assert res["points_shortfall"] == shortfall
        assert res["cpd_practice_year_start"] == "2025-11-01"
        assert res["cpd_practice_year_end"] == "2026-10-31"
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert "1998-01-01" in res["scope_note"]
        assert res["lean_theorems"]

    reqs = [
        _call({
            "mode": "cpd",
            "practitioner_role": "solicitor",
            "practice_year_months_active": m,
            "cpd_points_earned": 0,
        })["required_cpd_points"]
        for m in range(1, 13)
    ]
    assert reqs == sorted(reqs)
    assert reqs[-1] == 15
    assert reqs[0] == 2


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"mode": "unknown"},
        {"mode": "accountants_report", "accounting_period_start": "2026-01-01", "accounting_period_end": "2025-12-31", "delivery_date": "2026-02-01"},
        {"mode": "accountants_report", "accounting_period_start": "2025-11-01", "accounting_period_end": "2026-10-31", "delivery_date": "2026-10-30"},
        {"mode": "accountants_report", "accounting_period_start": "2025-11-01", "accounting_period_end": "2026-10-31", "delivery_date": "2026-11-01", "ceased_practice": True},
        {"mode": "accountants_report", "accounting_period_start": "2025-11-01", "accounting_period_end": "2026-10-31", "delivery_date": "2026-11-01", "ceased_practice": True, "cessation_date": "2026-12-01"},
        {"mode": "accountants_report", "accounting_period_start": " 2025-11-01 ", "accounting_period_end": "2026-10-31", "delivery_date": "2027-04-30"},
        {"mode": "accountants_report", "accounting_period_start": "\u00a02025-11-01", "accounting_period_end": "2026-10-31", "delivery_date": "2027-04-30"},
        {"mode": "accountants_report", "accounting_period_start": "2025-11-01", "accounting_period_end": "2026-10-31\n", "delivery_date": "2027-04-30"},
        {"mode": "accountants_report", "accounting_period_start": "2025-11-01", "accounting_period_end": "2026-10-31", "delivery_date": "2026-11-01", "council_shorter_deadline_months": 7},
        {"mode": "admission_and_practice", "stage": "trainee_contract", "approved_reduction_months": 7},
        {"mode": "admission_and_practice", "stage": "trainee_contract", "holds_unconditional_pc": True},
        {"mode": "admission_and_practice", "stage": "unconditional_pc", "application_date": "\u20032023-07-03"},
        {"mode": "admission_and_practice", "stage": "unconditional_pc", "substantial_experience_waiver_months": 25},
        {"mode": "cpd", "practitioner_role": "solicitor", "practice_year_months_active": 0, "cpd_points_earned": 10},
        {"mode": "cpd", "practitioner_role": "solicitor", "cpd_points_earned": -1},
        {"mode": "cpd", "practitioner_role": "solicitor", "cpd_points_earned": 15, "stage": "trainee_contract"},
    ],
)
def test_http_422_on_invalid_inputs(bad_payload: dict[str, Any]) -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        resp = client.post(f"/v1/eval/{TOOL}", json=bad_payload)
        assert resp.status_code == 422, f"{bad_payload!r} -> {resp.status_code} {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
