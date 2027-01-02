"""Unit, boundary-sweep, monotonicity, cross-field, and HTTP 422 tests for Cap. 4A O. 62 / O. 62A costs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap4a_rhc_taxation_costs_scale.json"
TOOL_NAME = "hk_cap4a_taxation_costs_eval"


def _run(payload: dict[str, Any]) -> dict[str, Any]:
    return execute_tool(TOOL_NAME, payload)


def test_all_vectors_pass_and_carry_provenance() -> None:
    doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 12
    seen_ids: set[str] = set()
    for vec in vectors:
        assert vec["id"] not in seen_ids
        seen_ids.add(vec["id"])
        assert vec["source_type"] == "clean_room_synthetic"
        res = _run(vec["input"])
        for k, v in vec["expect"].items():
            assert res[k] == v, f"{vec['id']} mismatch on {k}: got {res[k]!r}, expected {v!r}"
        prov_files = [p["file"] for p in res["fact_provenance"]]
        assert prov_files[0] == "facts/cap4a_rhc_taxation_costs_scale.json"
        if vec["input"].get("deadline_action") == "summary_assessment_payment" or (
            vec["input"].get("scale_check") == "chief_judicial_clerk_200k"
        ):
            assert prov_files == [
                "facts/cap4a_rhc_taxation_costs_scale.json",
                "facts/cap4a_pd14_3_costs_practice.json",
            ]
        else:
            assert prov_files == ["facts/cap4a_rhc_taxation_costs_scale.json"]
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert len(res["lean_theorems"]) == 12


def test_taxation_deadlines_boundary_sweeps() -> None:
    cases = [
        ("noct_service", "2026-05-01", "2026-05-07", "2026-05-08", "2026-05-09"),
        ("noct_commencement_3m", "2026-05-01", "2026-07-31", "2026-08-01", "2026-08-02"),
        ("noct_outer_bar_2y", "2024-05-01", "2026-04-30", "2026-05-01", "2026-05-02"),
        ("set_down_service", "2026-05-01", "2026-05-07", "2026-05-08", "2026-05-09"),
        ("provisional_order_nisi", "2026-05-01", "2026-05-14", "2026-05-15", "2026-05-16"),
        ("oral_hearing_notice", "2026-05-01", "2026-05-07", "2026-05-08", "2026-05-09"),
        ("withdrawal_fee_refund", "2026-05-01", "2026-05-07", "2026-05-08", "2026-05-09"),
        ("summary_assessment_payment", "2026-05-01", "2026-05-14", "2026-05-15", "2026-05-16"),
    ]
    for action, ev_dt, minus1, exact, plus1 in cases:
        for fil_dt, exp_in, exp_over in (
            (minus1, True, 0),
            (exact, True, 0),
            (plus1, False, 1),
        ):
            res = _run(
                {
                    "mode": "taxation_deadlines",
                    "governing_date": "2026-06-01",
                    "deadline_action": action,
                    "event_date": ev_dt,
                    "filing_date": fil_dt,
                }
            )
            assert res["deadline_date"] == exact
            assert res["within_time"] is exp_in
            assert res["days_overdue"] == exp_over
            assert res["application_may_proceed"] is exp_in


def test_o62a_acceptance_and_trigger_sweeps_and_monotonicity() -> None:
    for acc_dt, exp_in, exp_leave_req in (
        ("2026-05-14", True, False),
        ("2026-05-15", True, False),
        ("2026-05-16", False, True),
    ):
        res = _run(
            {
                "mode": "costs_offer_o62a",
                "governing_date": "2026-06-01",
                "offeror": "paying_party_payment",
                "offer_date": "2026-05-01",
                "acceptance_date": acc_dt,
            }
        )
        assert res["acceptance_window_days"] == 14
        assert res["accepted_within_window"] is exp_in
        assert res["leave_required_for_acceptance"] is exp_leave_req
        assert res["acceptance_effective"] is exp_in

    # Late acceptance becomes effective with leave OR agreement
    for leave, agreed, exp_eff in ((True, False, True), (False, True, True), (False, False, False)):
        res = _run(
            {
                "mode": "costs_offer_o62a",
                "governing_date": "2026-06-01",
                "offeror": "receiving_party_offer",
                "offer_date": "2026-05-01",
                "acceptance_date": "2026-05-16",
                "court_leave_granted": leave,
                "other_party_agreed_costs": agreed,
            }
        )
        assert res["acceptance_effective"] is exp_eff

    # Paying party payment trigger: allowed <= offered
    for allowed, exp_trig in ((999999, True), (1000000, True), (1000001, False)):
        res = _run(
            {
                "mode": "costs_offer_o62a",
                "governing_date": "2026-06-01",
                "offeror": "paying_party_payment",
                "offer_date": "2026-05-01",
                "offered_amount_cents": 1000000,
                "taxed_allowed_cents": allowed,
                "judgment_rate_bps": 800,
                "days_post_deadline": 30,
            }
        )
        assert res["offer_consequences_triggered"] is exp_trig
        assert res["enhanced_interest_cents"] == 0

    # Receiving party offer trigger: allowed >= offered + monotonicity
    prev_int = -1
    for allowed, exp_trig in ((999999, False), (1000000, True), (2000000, True), (5000000, True)):
        res = _run(
            {
                "mode": "costs_offer_o62a",
                "governing_date": "2026-06-01",
                "offeror": "receiving_party_offer",
                "offer_date": "2026-05-01",
                "offered_amount_cents": 1000000,
                "taxed_allowed_cents": allowed,
                "judgment_rate_bps": 800,
                "days_post_deadline": 90,
            }
        )
        assert res["offer_consequences_triggered"] is exp_trig
        cur_int = res["enhanced_interest_cents"]
        assert cur_int >= prev_int
        prev_int = cur_int
        if not exp_trig:
            assert cur_int == 0
            assert res["max_enhanced_rate_bps"] == 0
        else:
            assert res["max_enhanced_rate_bps"] == 1800


def test_review_clocks_boundary_and_prerequisites() -> None:
    # r. 33(2): 14d + certificate not signed
    for fil_dt, cert, exp_proc in (
        ("2026-05-23", False, True),
        ("2026-05-24", False, True),
        ("2026-05-24", True, False),
        ("2026-05-25", False, False),
    ):
        res = _run(
            {
                "mode": "review_clocks",
                "governing_date": "2026-06-01",
                "review_stage": "r33_master_review",
                "trigger_date": "2026-05-10",
                "filing_date": fil_dt,
                "certificate_signed": cert,
            }
        )
        assert res["deadline_date"] == "2026-05-24"
        assert res["application_may_proceed"] is exp_proc

    # r. 34(4): 14d no extra prereq
    for fil_dt, exp_in in (("2026-05-24", True), ("2026-05-25", False)):
        res = _run(
            {
                "mode": "review_clocks",
                "governing_date": "2026-06-01",
                "review_stage": "r34_written_reasons",
                "trigger_date": "2026-05-10",
                "filing_date": fil_dt,
            }
        )
        assert res["within_time"] is exp_in
        assert res["prerequisite_satisfied"] is True
        assert res["application_may_proceed"] is exp_in

    # r. 35(1)-(2): 14d + written reasons requested
    for fil_dt, req, exp_proc in (
        ("2026-05-24", True, True),
        ("2026-05-24", False, False),
        ("2026-05-25", True, False),
    ):
        res = _run(
            {
                "mode": "review_clocks",
                "governing_date": "2026-06-01",
                "review_stage": "r35_judge_review",
                "trigger_date": "2026-05-10",
                "filing_date": fil_dt,
                "written_reasons_requested": req,
            }
        )
        assert res["application_may_proceed"] is exp_proc


def test_court_scale_thresholds_sweeps() -> None:
    # CJC HK$200k cliff (20,000,000 cents)
    for bill, exp_elig in ((19999999, True), (20000000, True), (20000001, False)):
        res = _run(
            {
                "mode": "court_scale_and_thresholds",
                "governing_date": "2026-06-01",
                "scale_check": "chief_judicial_clerk_200k",
                "bill_amount_cents": bill,
            }
        )
        assert res["cjc_provisional_taxation_eligible"] is exp_elig
        assert res["requires_taxing_master"] is (not exp_elig)

    # HC vs DC pre- and post-2018-12-03 threshold cliffs
    for gov_dt, limit_c in (("2018-12-02", 100000000), ("2018-12-03", 300000000)):
        for judg, exp_pen in ((limit_c - 1, True), (limit_c, True), (limit_c + 1, False)):
            res = _run(
                {
                    "mode": "court_scale_and_thresholds",
                    "governing_date": gov_dt,
                    "scale_check": "hc_vs_dc_costs_penalty",
                    "commenced_in_court": "high_court",
                    "judgment_amount_cents": judg,
                    "sufficient_reason_for_hc": False,
                    "hc_equivalent_costs_cents": 30000001,
                }
            )
            assert res["dc_jurisdiction_limit_cents"] == limit_c
            assert res["dc_scale_penalty_triggered"] is exp_pen
            if exp_pen:
                assert res["max_allowed_costs_cents"] == (2 * 30000001) // 3
            else:
                assert res["max_allowed_costs_cents"] == 30000001

    # Sufficient reason suppresses penalty; DC action has 2/3 cap without penalty
    suff = _run(
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "hc_vs_dc_costs_penalty",
            "commenced_in_court": "high_court",
            "judgment_amount_cents": 50000000,
            "sufficient_reason_for_hc": True,
            "hc_equivalent_costs_cents": 30000000,
        }
    )
    assert suff["dc_scale_penalty_triggered"] is False
    assert suff["applicable_scale"] == "high_court_full"
    assert suff["max_allowed_costs_cents"] == 30000000

    dc = _run(
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "hc_vs_dc_costs_penalty",
            "commenced_in_court": "district_court",
            "judgment_amount_cents": 50000000,
            "hc_equivalent_costs_cents": 30000000,
        }
    )
    assert dc["dc_scale_penalty_triggered"] is False
    assert dc["applicable_scale"] == "district_court_two_thirds"
    assert dc["max_allowed_costs_cents"] == 20000000

    # LIP r. 28A with pecuniary loss: capped at floor(2/3 * solicitor_equiv)
    lip_loss = _run(
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "litigant_in_person_r28a",
            "pecuniary_loss_proved": True,
            "actual_loss_cents": 2500000,
            "solicitor_equivalent_cents": 3000000,
            "disbursements_cents": 50000,
        }
    )
    assert lip_loss["time_cap_cents"] == 2000000
    assert lip_loss["time_allowed_cents"] == 2000000
    assert lip_loss["total_allowed_cents"] == 2050000
    assert lip_loss["sch2_fixed_costs_applicable"] is False

    # Sch. 2 Pt. II excluded for LIP
    lip_sch2 = _run(
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "default_judgment_sch2_fixed",
            "legally_represented": False,
            "court_fees_cents": 104500,
        }
    )
    assert lip_sch2["sch2_fixed_costs_applicable"] is False
    assert lip_sch2["fixed_profit_costs_cents"] == 0
    assert lip_sch2["total_fixed_costs_cents"] == 104500


@pytest.mark.parametrize(
    "bad_payload",
    [
        # Pre-CJR governing date
        {"mode": "taxation_deadlines", "governing_date": "2009-04-01", "deadline_action": "noct_service"},
        # Whitespace ISO date
        {"mode": "taxation_deadlines", "governing_date": " 2026-06-01", "deadline_action": "noct_service"},
        # Invalid enum
        {"mode": "taxation_deadlines", "governing_date": "2026-06-01", "deadline_action": "bogus"},
        # Cross-mode field
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "noct_service",
            "bill_amount_cents": 1000,
        },
        # filing_date without event_date
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "noct_service",
            "filing_date": "2026-06-10",
        },
        # court_leave_granted on non-outer-bar action
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "noct_service",
            "event_date": "2026-05-01",
            "filing_date": "2026-05-10",
            "court_leave_granted": True,
        },
        # filing_date precedes event_date
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "noct_service",
            "event_date": "2026-05-10",
            "filing_date": "2026-05-09",
        },
        # O. 62A offered without allowed
        {
            "mode": "costs_offer_o62a",
            "governing_date": "2026-06-01",
            "offeror": "paying_party_payment",
            "offer_date": "2026-05-01",
            "offered_amount_cents": 100000,
        },
        # O. 62A judgment_rate_bps without amounts
        {
            "mode": "costs_offer_o62a",
            "governing_date": "2026-06-01",
            "offeror": "paying_party_payment",
            "offer_date": "2026-05-01",
            "judgment_rate_bps": 800,
            "days_post_deadline": 10,
        },
        # r. 34 with certificate_signed
        {
            "mode": "review_clocks",
            "governing_date": "2026-06-01",
            "review_stage": "r34_written_reasons",
            "trigger_date": "2026-05-10",
            "certificate_signed": False,
        },
        # DC action with sufficient_reason_for_hc
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "hc_vs_dc_costs_penalty",
            "commenced_in_court": "district_court",
            "judgment_amount_cents": 50000000,
            "sufficient_reason_for_hc": True,
        },
        # Negative bill_amount_cents
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "chief_judicial_clerk_200k",
            "bill_amount_cents": -1,
        },
        # Float bill_amount_cents
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "chief_judicial_clerk_200k",
            "bill_amount_cents": 100.5,
        },
        # LIP with loss=true + hours_tenths
        {
            "mode": "court_scale_and_thresholds",
            "governing_date": "2026-06-01",
            "scale_check": "litigant_in_person_r28a",
            "pecuniary_loss_proved": True,
            "actual_loss_cents": 1000,
            "solicitor_equivalent_cents": 2000,
            "hours_tenths": 10,
        },
        # Unknown key
        {
            "mode": "taxation_deadlines",
            "governing_date": "2026-06-01",
            "deadline_action": "noct_service",
            "unknown_key": 123,
        },
    ],
)
def test_http_422_bad_inputs(bad_payload: dict[str, Any]) -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        client = TestClient(app)
        resp = client.post(f"/v1/eval/{TOOL_NAME}", json=bad_payload)
        assert resp.status_code == 422, f"Expected 422 for {bad_payload}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
