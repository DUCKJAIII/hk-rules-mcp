"""Unit, boundary-sweep, monotonicity, vector, zero-dead-keys, and HTTP 422 tests for Cap. 161."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap161_medical_registration_cpd_ethics.json"
TOOL_NAME = "hk_cap161_medical_registration_eval"


def _eval(payload: dict[str, Any]) -> dict[str, Any]:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        return dict(execute_tool(TOOL_NAME, payload))
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_all_vectors_pass() -> None:
    doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 12
    seen_ids: set[str] = set()
    seen_fact_files: set[str] = set()
    for vec in vectors:
        assert vec["id"] not in seen_ids
        seen_ids.add(vec["id"])
        assert vec["tool"] == TOOL_NAME
        assert vec["source_type"] == "clean_room_synthetic"
        out = _eval(vec["input"])
        assert out["ok"] is True
        for key, expected_val in vec["expect"].items():
            assert out[key] == expected_val, f"{vec['id']} field {key}: got {out[key]!r}, expected {expected_val!r}"
        assert isinstance(out["fact_provenance"], list) and out["fact_provenance"]
        for prov in out["fact_provenance"]:
            assert prov["sha256"]
            seen_fact_files.add(prov["file"])
        if vec["input"]["mode"] == "cme_cycle_compliance":
            assert len(out["fact_provenance"]) == 2
        else:
            assert len(out["fact_provenance"]) == 1
    assert seen_fact_files == {
        "facts/cap161_medical_registration_cpd_ethics.json",
        "facts/cap161_mchk_cme_programme.json",
    }


def test_special_registration_date_and_month_boundaries() -> None:
    # 2018-04-06 Limited Registration validity jump: 1y -> 3y
    for eval_date, expected_lr_years in (("2018-04-05", 1), ("2018-04-06", 3), ("2018-04-07", 3)):
        out = _eval(
            {
                "mode": "special_registration_pathway",
                "evaluation_date": eval_date,
                "applicant_pathway": "limited_registration_only",
                "employing_institution": "hospital_authority",
            }
        )
        assert out["limited_reg_max_validity_years"] == expected_lr_years
        assert out["special_registration_in_force"] is False

    # 2021-10-29 Ord. No. 37 of 2021 Special Registration commencement boundary
    for eval_date, expected_in_force in (("2021-10-28", False), ("2021-10-29", True), ("2021-10-30", True)):
        out = _eval(
            {
                "mode": "special_registration_pathway",
                "evaluation_date": eval_date,
                "applicant_pathway": "rmq_direct",
                "employing_institution": "hospital_authority",
                "is_hk_permanent_resident": True,
                "holds_recognized_medical_qualification": True,
                "registered_in_qualifying_place": True,
            }
        )
        assert out["special_registration_in_force"] is expected_in_force
        assert out["special_registration_eligible"] is expected_in_force
        assert out["special_reg_max_validity_years"] == (3 if expected_in_force else None)

    # 2026-12-18 Ord. No. 18 of 2026 non-HKPR disparity repeal boundary
    for eval_date, expected_elig in (("2026-12-17", False), ("2026-12-18", True), ("2026-12-19", True)):
        out = _eval(
            {
                "mode": "special_registration_pathway",
                "evaluation_date": eval_date,
                "applicant_pathway": "rmq_direct",
                "employing_institution": "hku",
                "is_hk_permanent_resident": False,
                "holds_recognized_medical_qualification": True,
                "registered_in_qualifying_place": True,
                "holds_hkam_specialist_or_comparable": False,
                "hkam_cme_compliant": False,
            }
        )
        assert out["special_registration_eligible"] is expected_elig
        assert out["hkpr_restriction_active"] is (not expected_elig)

    # 59 / 60 / 61 months Limited Registration bridge threshold
    for months, expected_elig in ((59, False), (60, True), (61, True)):
        out = _eval(
            {
                "mode": "special_registration_pathway",
                "evaluation_date": "2025-01-01",
                "applicant_pathway": "limited_reg_bridge",
                "employing_institution": "department_of_health",
                "is_hk_permanent_resident": False,
                "holds_recognized_medical_qualification": False,
                "holds_hkam_specialist_or_comparable": True,
                "hkam_cme_compliant": True,
                "limited_reg_full_time_months": months,
            }
        )
        assert out["special_registration_eligible"] is expected_elig
        assert out["limited_reg_bridge_shortfall_months"] == max(0, 60 - months)

    # 59 / 60 / 61 post-specialist Special Registration months for s. 8(1)(ba) Full Registration
    for post_m, expected_full in ((59, False), (60, True), (61, True)):
        out = _eval(
            {
                "mode": "special_registration_pathway",
                "evaluation_date": "2026-12-18",
                "applicant_pathway": "rmq_direct",
                "employing_institution": "cuhk",
                "is_hk_permanent_resident": False,
                "holds_recognized_medical_qualification": True,
                "registered_in_qualifying_place": True,
                "holds_hkam_specialist_or_comparable": True,
                "hkam_cme_compliant": True,
                "special_reg_post_specialist_months": post_m,
                "special_reg_pre_specialist_months": 48,
                "satisfactory_and_competent_certified": True,
            }
        )
        assert out["full_registration_eligible"] is expected_full
        assert out["exempt_from_licensing_exam_for_full_reg"] is expected_full
        assert out["full_reg_post_specialist_shortfall_months"] == max(0, 60 - post_m)


def test_cme_thresholds_caps_and_2028_rollout() -> None:
    # MCHK self-study annual cap sweep: 19 / 20 / 21 in Year 1
    for ss1, expected_counted, expected_excess in ((19, 19, 0), (20, 20, 0), (21, 20, 1)):
        out = _eval(
            {
                "mode": "cme_cycle_compliance",
                "evaluation_date": "2026-06-01",
                "cme_track": "non_specialist_mchk",
                "year1_active_points": 10,
                "year1_self_study_points": ss1,
                "year2_active_points": 30,
                "year3_active_points": 30,
            }
        )
        assert out["self_study_points_counted"] == expected_counted
        assert out["self_study_points_excess"] == expected_excess
        assert out["year1_countable_points"] == 10 + expected_counted

    # MCHK 89 / 90 / 91 cycle threshold & 2027-12-31 vs 2028-01-01 Mandatory CME PC-renewal boundary
    for y3_act, expected_met in ((29, False), (30, True), (31, True)):
        out_2027 = _eval(
            {
                "mode": "cme_cycle_compliance",
                "evaluation_date": "2027-12-31",
                "cme_track": "non_specialist_mchk",
                "year1_active_points": 30,
                "year2_active_points": 30,
                "year3_active_points": y3_act,
            }
        )
        assert out_2027["cycle_90_point_met"] is expected_met
        assert out_2027["pc_renewal_cme_gate_satisfied"] is True

        out_2028 = _eval(
            {
                "mode": "cme_cycle_compliance",
                "evaluation_date": "2028-01-01",
                "cme_track": "non_specialist_mchk",
                "year1_active_points": 30,
                "year2_active_points": 30,
                "year3_active_points": y3_act,
            }
        )
        assert out_2028["cycle_90_point_met"] is expected_met
        assert out_2028["pc_renewal_cme_gate_satisfied"] is expected_met

        out_2028_first = _eval(
            {
                "mode": "cme_cycle_compliance",
                "evaluation_date": "2028-01-01",
                "cme_track": "non_specialist_mchk",
                "is_first_time_pc_applicant": True,
                "year1_active_points": 30,
                "year2_active_points": 30,
                "year3_active_points": y3_act,
            }
        )
        assert out_2028_first["pc_renewal_cme_gate_satisfied"] is True
        assert out_2028_first["cme_legal_status"] == "exempt_first_time_pc_applicant"

    # HKAM passive cap sweep: 74 / 75 / 76 passive points with 15 active points
    for pas, expected_counted, expected_met in ((74, 74, False), (75, 75, True), (76, 75, True)):
        out = _eval(
            {
                "mode": "cme_cycle_compliance",
                "evaluation_date": "2026-06-01",
                "cme_track": "specialist_hkam",
                "year1_active_points": 15,
                "year1_passive_points": pas,
            }
        )
        assert out["passive_points_counted"] == expected_counted
        assert out["passive_points_excess"] == max(0, pas - 75)
        assert out["cycle_90_point_met"] is expected_met
        assert out["specialist_register_cme_satisfied"] is expected_met

    # Zero carry-forward invariance across both tracks
    for track in ("non_specialist_mchk", "specialist_hkam"):
        a = _eval(
            {
                "mode": "cme_cycle_compliance",
                "evaluation_date": "2028-05-01",
                "cme_track": track,
                "year1_active_points": 89,
                "prior_cycle_excess_points": 0,
            }
        )
        b = _eval(
            {
                "mode": "cme_cycle_compliance",
                "evaluation_date": "2028-05-01",
                "cme_track": track,
                "year1_active_points": 89,
                "prior_cycle_excess_points": 500,
            }
        )
        assert a["cycle_countable_points"] == b["cycle_countable_points"] == 89
        assert b["prior_cycle_excess_forfeited"] == 500


def test_disciplinary_s21_s26_boundaries() -> None:
    # Suspended order ceiling: 0 / 1 / 35 / 36 / 37 months
    for months, expected_ok in ((0, False), (1, True), (35, True), (36, True), (37, False)):
        out = _eval(
            {
                "mode": "disciplinary_and_appeal",
                "order_date": "2026-06-01",
                "proposed_order_kind": "suspended_order",
                "suspension_period_months": months,
            }
        )
        assert out["order_within_s21_powers"] is expected_ok

    # Any positive fine breaks s. 21 zero fine ceiling even on an otherwise valid reprimand
    for fine, expected_ok in ((0, True), (1, False), (10_000_000, False)):
        out = _eval(
            {
                "mode": "disciplinary_and_appeal",
                "order_date": "2026-12-18",
                "proposed_order_kind": "reprimand",
                "proposed_fine_cents": fine,
            }
        )
        assert out["statutory_s21_fine_ceiling_cents"] == 0
        assert out["order_within_s21_powers"] is expected_ok

    # 1-month s. 26 appeal window boundary: non-leap Jan 31 -> Feb 28 (Feb 27 / Feb 28 / Mar 01)
    for filing, expected_timely in (("2026-02-27", True), ("2026-02-28", True), ("2026-03-01", False)):
        out = _eval(
            {
                "mode": "disciplinary_and_appeal",
                "order_date": "2026-01-31",
                "proposed_order_kind": "warning_letter",
                "appellant_role": "registered_medical_practitioner",
                "appeal_filing_date": filing,
            }
        )
        assert out["appeal_deadline_date"] == "2026-02-28"
        assert out["appeal_within_1m_window"] is expected_timely
        assert out["appeal_competent_and_timely"] is expected_timely

    # Ord. No. 18 of 2026 body + standing + immediate suspension cutoff: 2026-12-17 vs 2026-12-18
    for odate, expected_ord18, expected_body in (
        ("2018-04-05", False, "medical_council_full"),
        ("2018-04-06", False, "inquiry_panel"),
        ("2026-12-17", False, "inquiry_panel"),
        ("2026-12-18", True, "medical_tribunal_panel"),
    ):
        out = _eval(
            {
                "mode": "disciplinary_and_appeal",
                "order_date": odate,
                "proposed_order_kind": "immediate_suspension_order",
                "appellant_role": "secretary_for_health",
            }
        )
        assert out["disciplinary_body"] == expected_body
        assert out["ord18_2026_in_force"] is expected_ord18
        assert out["order_within_s21_powers"] is expected_ord18
        assert out["appellant_has_s26_standing"] is expected_ord18


def test_criminal_offence_s28_boundaries_and_exemptions() -> None:
    # s. 28(1) indictment unavailable; summary Level 6 (10_000_000 cents) & 36m
    ind_title = _eval(
        {
            "mode": "criminal_offence_s28",
            "offence_kind": "unlawful_use_of_title_s28_1",
            "conviction_mode": "indictment",
        }
    )
    assert ind_title["conviction_mode_valid"] is False
    assert ind_title["sentence_within_statutory_ceilings"] is False

    for fine, expected_ok in ((9_999_999, True), (10_000_000, True), (10_000_001, False)):
        out = _eval(
            {
                "mode": "criminal_offence_s28",
                "offence_kind": "unlicensed_practice_s28_2_a",
                "conviction_mode": "summary",
                "proposed_fine_cents": fine,
                "proposed_imprisonment_months": 36,
            }
        )
        assert out["fine_within_ceiling"] is expected_ok
        assert out["fine_excess_cents"] == max(0, fine - 10_000_000)

    # s. 28(2)(a) indictment 59 / 60 / 61 months; s. 28(2)(b) indictment 83 / 84 / 85 months
    for kind, cap_m in (
        ("unlicensed_practice_s28_2_a", 60),
        ("unlicensed_practice_personal_injury_s28_2_b", 84),
    ):
        for impr, expected_ok in ((cap_m - 1, True), (cap_m, True), (cap_m + 1, False)):
            out = _eval(
                {
                    "mode": "criminal_offence_s28",
                    "offence_kind": kind,
                    "conviction_mode": "indictment",
                    "proposed_imprisonment_months": impr,
                }
            )
            assert out["max_statutory_fine_cents"] is None
            assert out["fine_cap_applicable"] is False
            assert out["max_imprisonment_months"] == cap_m
            assert out["imprisonment_within_ceiling"] is expected_ok
            assert out["imprisonment_excess_months"] == max(0, impr - cap_m)

    # s. 28(3) exemption zeroes out s. 28(2)(a) and s. 28(2)(b)
    for kind in ("unlicensed_practice_s28_2_a", "unlicensed_practice_personal_injury_s28_2_b"):
        ex = _eval(
            {
                "mode": "criminal_offence_s28",
                "offence_kind": kind,
                "conviction_mode": "summary",
                "exempt_under_s28_3": True,
                "proposed_fine_cents": 0,
                "proposed_imprisonment_months": 0,
            }
        )
        assert ex["exemption_applies"] is True
        assert ex["offence_committed"] is False
        assert ex["max_statutory_fine_cents"] == 0
        assert ex["max_imprisonment_months"] == 0


def test_http_422_bad_inputs() -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    client = TestClient(app)
    bad_payloads: list[dict[str, Any]] = [
        {},
        {"mode": "bogus_mode"},
        {"mode": "special_registration_pathway", "evaluation_date": " 2026-12-18", "applicant_pathway": "rmq_direct", "employing_institution": "hospital_authority"},
        {"mode": "special_registration_pathway", "evaluation_date": "2026-02-29", "applicant_pathway": "rmq_direct", "employing_institution": "hospital_authority"},
        {"mode": "special_registration_pathway", "evaluation_date": "2026-12-18", "applicant_pathway": "rmq_direct", "employing_institution": "hospital_authority", "limited_reg_full_time_months": -1},
        {"mode": "special_registration_pathway", "evaluation_date": "2026-12-18", "applicant_pathway": "rmq_direct", "employing_institution": "hospital_authority", "limited_reg_full_time_months": True},
        {"mode": "special_registration_pathway", "evaluation_date": "2026-12-18", "applicant_pathway": "rmq_direct", "employing_institution": "hospital_authority", "extra_key": 1},
        {"mode": "cme_cycle_compliance", "evaluation_date": "2028-01-01", "cme_track": "unknown_track"},
        {"mode": "cme_cycle_compliance", "evaluation_date": "2028-01-01", "cme_track": "non_specialist_mchk", "year1_active_points": 1001},
        {"mode": "disciplinary_and_appeal", "order_date": "2026-12-18", "proposed_order_kind": "reprimand", "appeal_filing_date": "2026-12-17"},
        {"mode": "disciplinary_and_appeal", "order_date": "2026-12-18", "proposed_order_kind": "reprimand", "proposed_fine_cents": -5},
        {"mode": "criminal_offence_s28", "offence_kind": "unlawful_use_of_title_s28_1", "conviction_mode": "invalid_mode"},
        {"mode": "criminal_offence_s28", "offence_kind": "unlawful_use_of_title_s28_1", "conviction_mode": "summary", "proposed_imprisonment_months": 1201},
    ]
    try:
        for payload in bad_payloads:
            resp = client.post(f"/v1/eval/{TOOL_NAME}", json=payload)
            assert resp.status_code == 422, f"Expected 422 for {payload!r}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
