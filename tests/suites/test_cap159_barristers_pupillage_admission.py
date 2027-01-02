"""Unit, boundary-sweep, monotonicity, vector, zero-dead-keys, and HTTP 422 tests for Cap. 159 & Cap. 159AC barristers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap159_barristers_pupillage_admission.json"
STATUTE_FACT_FILE = REPO_ROOT / "facts" / "cap159_barristers_pupillage_admission.json"
HKBA_FACT_FILE = REPO_ROOT / "facts" / "cap159_hkba_pupillage_guidance.json"
TOOL_NAME = "hk_cap159_barristers_pupillage_eval"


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
    for vec in vectors:
        assert vec["id"] not in seen_ids
        seen_ids.add(vec["id"])
        assert vec["tool"] == TOOL_NAME
        assert vec["source_type"] == "clean_room_synthetic"
        out = _eval(vec["input"])
        assert out["ok"] is True
        for key, expected_val in vec["expect"].items():
            assert out[key] == expected_val, f"{vec['id']} field {key}: got {out[key]!r}, expected {expected_val!r}"
        prov_files = [p["file"] for p in out["fact_provenance"]]
        assert "facts/cap159_barristers_pupillage_admission.json" in prov_files
        if vec["input"]["mode"] == "pupillage_compliance":
            assert "facts/cap159_hkba_pupillage_guidance.json" in prov_files
        else:
            assert len(prov_files) == 1


def test_admission_boundaries_s27_s4_s7_s16_and_ns_cutoff() -> None:
    # Pre-admission pupillage 5 / 6 / 7 months (s. 4(3))
    for months, expected in ((5, False), (6, True), (7, True)):
        out = _eval({
            "mode": "admission_eligibility",
            "admission_route": "pcll",
            "application_date": "2026-06-01",
            "holds_pcll": True,
            "completed_approved_pupillage_months": months,
            "hk_consecutive_residence_months": 3,
        })
        assert out["pre_admission_pupillage_met"] is expected
        assert out["eligible"] is expected

    # HK connection three branches (s. 27(2)(b)(i)-(iii)): 2/3/4m, 6/7/8y, 6/7y x 179/180/181d
    for m, exp in ((2, False), (3, True), (4, True)):
        res = _eval({
            "mode": "admission_eligibility",
            "admission_route": "pcll",
            "application_date": "2026-06-01",
            "holds_pcll": True,
            "completed_approved_pupillage_months": 6,
            "hk_consecutive_residence_months": m,
        })
        assert res["s27_2b_hk_connection_met"] is exp
    for y, exp in ((6, False), (7, True), (8, True)):
        res = _eval({
            "mode": "admission_eligibility",
            "admission_route": "pcll",
            "application_date": "2026-06-01",
            "holds_pcll": True,
            "completed_approved_pupillage_months": 6,
            "hk_ordinary_residence_years": y,
        })
        assert res["s27_2b_hk_connection_met"] is exp
    for days, exp in ((179, False), (180, True), (181, True)):
        res = _eval({
            "mode": "admission_eligibility",
            "admission_route": "pcll",
            "application_date": "2026-06-01",
            "holds_pcll": True,
            "completed_approved_pupillage_months": 6,
            "hk_180d_presence_years_in_last_10": 7,
            "hk_min_days_per_qualifying_year": days,
        })
        assert res["s27_2b_hk_connection_met"] is exp

    # Active HK solicitor blocked even on ad_hoc_overseas (s. 27(2)(a) not exempted by s. 27(4))
    blocked_adhoc = _eval({
        "mode": "admission_eligibility",
        "admission_route": "ad_hoc_overseas",
        "application_date": "2026-06-01",
        "currently_practising_as_hk_solicitor": True,
        "equivalent_overseas_advocacy_qualification": True,
        "substantial_court_advocacy_experience": True,
    })
    assert blocked_adhoc["eligible"] is False
    assert blocked_adhoc["s27_2a_not_practising_solicitor_met"] is False

    # Solicitor transfer: 35 / 36 / 37 months admitted & 11 / 12 / 13 months gap
    for adm_m, exp in ((35, False), (36, True), (37, True)):
        res = _eval({
            "mode": "admission_eligibility",
            "admission_route": "hk_solicitor_transfer",
            "application_date": "2026-06-01",
            "hk_solicitor_admitted_months": adm_m,
            "months_since_last_solicitor_practice_or_doj": 12,
            "active_solicitor_or_cap87_legal_officer": True,
            "completed_approved_pupillage_months": 6,
            "hk_consecutive_residence_months": 3,
        })
        assert res["route_qualification_met"] is exp
    for gap_m, exp in ((11, True), (12, True), (13, False)):
        res = _eval({
            "mode": "admission_eligibility",
            "admission_route": "hk_solicitor_transfer",
            "application_date": "2026-06-01",
            "hk_solicitor_admitted_months": 36,
            "months_since_last_solicitor_practice_or_doj": gap_m,
            "active_solicitor_or_cap87_legal_officer": True,
            "completed_approved_pupillage_months": 6,
            "hk_consecutive_residence_months": 3,
        })
        assert res["route_qualification_met"] is exp

    # Overseas lawyer BQE elapsed 35 / 36 / 37 months and failed papers 1 / 2 / 3
    for elap, exp in ((35, True), (36, True), (37, False)):
        res = _eval({
            "mode": "admission_eligibility",
            "admission_route": "overseas_lawyer",
            "application_date": "2026-06-01",
            "valid_overseas_admission_certificate": True,
            "overseas_practice_months": 36,
            "overseas_good_standing": True,
            "is_common_law_jurisdiction": True,
            "bqe_passed_papers": 4,
            "bqe_elapsed_months_since_first_sitting": elap,
            "completed_approved_pupillage_months": 6,
            "hk_consecutive_residence_months": 3,
        })
        assert res["eligible"] is exp

    # Ad hoc NS cutoff: 2023-05-11 / 2023-05-12 / 2023-05-13
    for dt_s, exp_in_force, exp_elig in (
        ("2023-05-11", False, True),
        ("2023-05-12", True, False),
        ("2023-05-13", True, False),
    ):
        res = _eval({
            "mode": "admission_eligibility",
            "admission_route": "ad_hoc_overseas",
            "application_date": dt_s,
            "equivalent_overseas_advocacy_qualification": True,
            "substantial_court_advocacy_experience": True,
            "case_concerns_national_security": True,
        })
        assert res["ns_s27b_regime_in_force"] is exp_in_force
        assert res["eligible"] is exp_elig


def test_pupillage_boundaries_s10_s11_s16_and_hkba_honorarium() -> None:
    # s. 11(1) 21-day lead time: 20 / 21 / 22 days
    for app_d, exp in (("2026-08-12", False), ("2026-08-11", True), ("2026-08-10", True)):
        res = _eval({
            "mode": "pupillage_compliance",
            "pupillage_track": "private_chambers",
            "application_date": app_d,
            "pupillage_start_date": "2026-09-01",
            "pupil_master_standing_months": 60,
            "chambers_months": 12,
        })
        assert res["s11_three_week_notice_met"] is exp
        assert res["statutory_pupillage_compliant"] is exp

    # Pupil master standing 59 / 60 / 61 months (s. 10(1)(a))
    for standing, exp in ((59, False), (60, True), (61, True)):
        res = _eval({
            "mode": "pupillage_compliance",
            "pupillage_track": "private_chambers",
            "application_date": "2026-08-01",
            "pupillage_start_date": "2026-09-01",
            "pupil_master_standing_months": standing,
            "chambers_months": 12,
        })
        assert res["pupil_master_standing_met"] is exp
        assert res["qualifying_chambers_months"] == (12 if exp else 0)

    # s. 16 Chief Judge reduction: 8 / 9 / 10 -> floor at 3 months
    for red, exp_req, exp_capped in ((8, 4, False), (9, 3, False), (10, 3, True)):
        res = _eval({
            "mode": "pupillage_compliance",
            "pupillage_track": "private_chambers",
            "application_date": "2026-08-01",
            "pupillage_start_date": "2026-09-01",
            "pupil_master_standing_months": 60,
            "chambers_months": 3,
            "cj_pupillage_reduction_months": red,
        })
        assert res["required_total_pupillage_months"] == exp_req
        assert res["reduction_capped_by_s16_3m_floor"] is exp_capped
        assert res["statutory_pupillage_compliant"] is (3 >= exp_req)

    # HKBA para. 11.9A honorarium cutoff 2019-08-31 / 2019-09-01 / 2019-09-02 and cents 599999 / 600000 / 600001
    for start_d, exp_applies in (("2019-08-31", False), ("2019-09-01", True), ("2019-09-02", True)):
        res = _eval({
            "mode": "pupillage_compliance",
            "pupillage_track": "private_chambers",
            "application_date": "2019-08-01",
            "pupillage_start_date": start_d,
            "pupil_master_standing_months": 60,
            "chambers_months": 12,
            "monthly_honorarium_cents": 0,
        })
        assert res["hkba_honorarium_mandate_applies"] is exp_applies
        assert res["statutory_pupillage_compliant"] is True
        assert res["hkba_honorarium_compliant"] is (not exp_applies)

    for cents, exp_shortfall, exp_ok in ((599999, 1, False), (600000, 0, True), (600001, 0, True)):
        res = _eval({
            "mode": "pupillage_compliance",
            "pupillage_track": "private_chambers",
            "application_date": "2026-08-01",
            "pupillage_start_date": "2026-09-01",
            "pupil_master_standing_months": 60,
            "chambers_months": 12,
            "monthly_honorarium_cents": cents,
        })
        assert res["hkba_honorarium_shortfall_cents"] == exp_shortfall
        assert res["hkba_honorarium_compliant"] is exp_ok


def test_practising_certificate_and_senior_counsel_boundaries() -> None:
    # Limited practice window: 5 / 6 / 11 / 12 months
    for m, exp_win, exp_ready_full in ((5, False, False), (6, True, False), (11, True, False), (12, False, True)):
        res = _eval({
            "mode": "practising_certificate",
            "certificate_type": "limited_practice",
            "application_date": "2026-05-01",
            "completed_approved_pupillage_months": m,
        })
        assert res["limited_practice_window_active"] is exp_win
        assert res["ready_for_full_practice_instead"] is exp_ready_full
        assert res["eligible"] is exp_win

    # Full practice ALE points 13 / 14 / 15 + exemption override
    for pts, exp in ((13, False), (14, True), (15, True)):
        res = _eval({
            "mode": "practising_certificate",
            "certificate_type": "full_practice",
            "application_date": "2026-09-01",
            "completed_approved_pupillage_months": 12,
            "ale_points_earned": pts,
        })
        assert res["eligible"] is exp
    res_ex = _eval({
        "mode": "practising_certificate",
        "certificate_type": "full_practice",
        "application_date": "2026-09-01",
        "completed_approved_pupillage_months": 12,
        "ale_points_earned": 0,
        "ale_exempted_by_bar_council": True,
    })
    assert res_ex["eligible"] is True

    # Employed barrister 11 / 12 / 13 months
    for m, exp in ((11, False), (12, True), (13, True)):
        res = _eval({
            "mode": "practising_certificate",
            "certificate_type": "employed_barrister",
            "application_date": "2026-06-01",
            "employed_barrister_hk_months": m,
        })
        assert res["eligible"] is exp
        assert res["pii_exempt_under_s31c_3"] is True

    # Senior Counsel 119 / 120 / 121 aggregate months
    for m, exp in ((119, False), (120, True), (121, True)):
        res = _eval({
            "mode": "senior_counsel",
            "appointment_date": "2026-05-01",
            "applicant_category": "barrister",
            "hk_bar_practice_months": m,
            "currently_practising_hk_bar_or_legal_officer_advocate": True,
        })
        assert res["ten_year_standing_met"] is exp
        assert res["eligible"] is exp
        assert res["title_restricted_to_legal_officer_tenure_s31a_3a"] is False

    # Private non-barrister always ineligible; non-barrister legal officer still blocked from Honorary SC post-2021
    priv_sol = _eval({
        "mode": "senior_counsel",
        "appointment_date": "2026-05-01",
        "applicant_category": "other_non_barrister",
        "hk_bar_practice_months": 0,
        "cap87_legal_officer_advocate_months": 240,
        "currently_practising_hk_bar_or_legal_officer_advocate": True,
    })
    assert priv_sol["eligible"] is False
    assert priv_sol["category_eligible"] is False

    hon_lo = _eval({
        "mode": "senior_counsel",
        "appointment_kind": "honorary_sc",
        "appointment_date": "2026-05-01",
        "applicant_category": "non_barrister_cap87_legal_officer",
        "honorary_qualifying_office": "legal_aid_directorate",
        "distinguished_service_satisfied": True,
    })
    assert hon_lo["eligible"] is False
    assert hon_lo["category_eligible"] is False


def test_http_422_validation_and_strict_dates() -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    client = TestClient(app)
    bad_payloads: list[dict[str, Any]] = [
        {},
        {"mode": "unknown_mode"},
        # Whitespace-padded ISO date rejected
        {
            "mode": "senior_counsel",
            "appointment_date": " 2026-05-01 ",
            "applicant_category": "barrister",
            "currently_practising_hk_bar_or_legal_officer_advocate": True,
        },
        # Pre-2003-03-28 Cap. 159AC date rejected
        {
            "mode": "admission_eligibility",
            "admission_route": "pcll",
            "application_date": "2003-03-27",
            "holds_pcll": True,
        },
        # Cross-route inapplicable field rejected
        {
            "mode": "admission_eligibility",
            "admission_route": "ad_hoc_overseas",
            "application_date": "2026-05-01",
            "equivalent_overseas_advocacy_qualification": True,
            "substantial_court_advocacy_experience": True,
            "holds_pcll": True,
        },
        # BQE passed + exempt > 5 rejected
        {
            "mode": "admission_eligibility",
            "admission_route": "overseas_lawyer",
            "application_date": "2026-05-01",
            "valid_overseas_admission_certificate": True,
            "overseas_practice_months": 36,
            "overseas_good_standing": True,
            "bqe_exempt_papers": 2,
            "bqe_passed_papers": 4,
        },
        # pupillage_start_date < application_date rejected
        {
            "mode": "pupillage_compliance",
            "pupillage_track": "private_chambers",
            "application_date": "2026-09-02",
            "pupillage_start_date": "2026-09-01",
            "pupil_master_standing_months": 60,
            "chambers_months": 12,
        },
        # lad_secondment_months > doj_months rejected
        {
            "mode": "pupillage_compliance",
            "pupillage_track": "doj_combined",
            "application_date": "2026-08-01",
            "pupillage_start_date": "2026-09-01",
            "pupil_master_standing_months": 60,
            "chambers_months": 3,
            "doj_months": 2,
            "lad_secondment_months": 3,
        },
        # PII field rejected for employed_barrister (s. 31C(3) carve-out)
        {
            "mode": "practising_certificate",
            "certificate_type": "employed_barrister",
            "application_date": "2026-05-01",
            "pii_master_policy_paid_or_exempt": False,
        },
        # Null optional field rejected
        {
            "mode": "senior_counsel",
            "appointment_date": "2026-05-01",
            "applicant_category": "barrister",
            "hk_bar_practice_months": None,
            "currently_practising_hk_bar_or_legal_officer_advocate": True,
        },
        # Float rejected
        {
            "mode": "senior_counsel",
            "appointment_date": "2026-05-01",
            "applicant_category": "barrister",
            "hk_bar_practice_months": 120.5,
            "currently_practising_hk_bar_or_legal_officer_advocate": True,
        },
    ]
    try:
        for payload in bad_payloads:
            resp = client.post(f"/v1/eval/{TOOL_NAME}", json=payload)
            assert resp.status_code == 422, f"Expected 422 for {payload!r}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_facts_zero_dead_keys_and_lf_endings() -> None:
    for fp in (STATUTE_FACT_FILE, HKBA_FACT_FILE):
        raw = fp.read_bytes()
        assert b"\r\n" not in raw, f"CRLF found in {fp.name}"

    statute = json.loads(STATUTE_FACT_FILE.read_text(encoding="utf-8"))
    hkba = json.loads(HKBA_FACT_FILE.read_text(encoding="utf-8"))
    src = (REPO_ROOT / "hk_rules_mcp" / "rules" / "cap159_barristers_pupillage_admission.py").read_text(encoding="utf-8")

    metadata_keys = {"dataset_id", "source_provider", "upstream_url", "secondary_urls", "references", "reference", "retrieved_date"}
    for section in ("cutoffs", "admission", "pupillage", "practising_certificate", "senior_counsel"):
        for k in statute[section]:
            assert f'"{k}"' in src, f"Unused statute fact key {section}.{k}"
    for k in hkba:
        if k in metadata_keys:
            continue
        assert f'"{k}"' in src, f"Unused HKBA guidance fact key {k}"
