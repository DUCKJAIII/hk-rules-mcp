"""Tier 2 boundary sweeps, ?packs=funds discovery, and HTTP 422 tests for Cap. 637 LPF & Cap. 571 Pt. IVA OFC."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, TELEMETRY, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap637_lpf_ofc_gates.json"


def _valid_lpf_base(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "vehicle_type": "lpf",
        "assessment_date": "2026-06-01",
        "general_partner_count": 1,
        "limited_partner_count": 1,
        "has_hk_registered_office": True,
        "has_investment_manager": True,
        "has_aml_responsible_person": True,
        "has_hk_auditor": True,
        "record_retention_years": 6,
    }
    base.update(overrides)
    return base


def _valid_ofc_base(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "vehicle_type": "ofc",
        "assessment_date": "2026-06-01",
        "individual_director_count": 2,
        "independent_director_count": 1,
        "has_corporate_director": False,
        "has_sfc_type9_manager": True,
        "has_qualified_custodian": True,
        "custodian_independent_from_manager": True,
    }
    base.update(overrides)
    return base


def test_cap637_funds_pack_discovery_and_vectors() -> None:
    RATE_LIMITER.configure(limit_rpm=400)
    TELEMETRY.reset()
    client = TestClient(app)
    try:
        funds_resp = client.post(
            "/mcp?packs=funds",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        )
        assert funds_resp.status_code == 200
        funds_names = {t["name"] for t in funds_resp.json()["result"]["tools"]}
        assert "hk_cap637_lpf_ofc_eval" in funds_names
        assert "hk_stamp_duty_eval" not in funds_names

        manifest_funds = execute_tool("hk_rules_manifest", {"pack": "funds"})
        assert "hk_cap637_lpf_ofc_eval" in manifest_funds["tools"]

        suite = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
        assert len(suite["vectors"]) >= 8
        for vec in suite["vectors"]:
            res = execute_tool(vec["tool"], vec["input"])
            assert res["ok"] is True, vec["id"]
            assert res["fact_provenance"][0]["file"] == "facts/cap637_lpf_ofc_gates.json"
            for key, expected in vec["expect"].items():
                assert res[key] == expected, f"{vec['id']}: {key}={res[key]!r} != {expected!r}"
    finally:
        TELEMETRY.reset()
        RATE_LIMITER.configure(limit_rpm=None)


def test_cap637_lpf_boundary_sweeps() -> None:
    # General partner count: 0 / 1 / 2
    for gp, ok in ((0, False), (1, True), (2, True)):
        r = execute_tool("hk_cap637_lpf_ofc_eval", _valid_lpf_base(general_partner_count=gp))
        assert r["all_gates_passed"] is ok
        assert ("lpf_missing_general_partner" in r["deficiencies"]) is (not ok)

    # Limited partner count: 0 / 1 / 2
    for lp, ok in ((0, False), (1, True), (2, True)):
        r = execute_tool("hk_cap637_lpf_ofc_eval", _valid_lpf_base(limited_partner_count=lp))
        assert r["all_gates_passed"] is ok
        assert ("lpf_missing_limited_partner" in r["deficiencies"]) is (not ok)

    # Cap. 637 s.72 post-dissolution record retention years: 5 / 6 / 7
    for years, ok in ((5, False), (6, True), (7, True)):
        r = execute_tool("hk_cap637_lpf_ofc_eval", _valid_lpf_base(record_retention_years=years))
        assert r["all_gates_passed"] is ok
        assert ("lpf_record_retention_below_6y" in r["deficiencies"]) is (not ok)
        assert "Cap. 637 s.72" in r["authority_note"]
        assert "Cap. 112 s.51C" in r["authority_note"]
        assert "Cap. 615" in r["authority_note"]

    # Filing lag sweeps: threshold - 1 / threshold / threshold + 1
    for days, ok in ((14, True), (15, True), (16, False)):
        r_chg = execute_tool("hk_cap637_lpf_ofc_eval", _valid_lpf_base(change_notice_days=days))
        assert r_chg["filing_deadlines_ok"] is ok
        r_dis = execute_tool("hk_cap637_lpf_ofc_eval", _valid_lpf_base(dissolution_notice_days=days))
        assert r_dis["filing_deadlines_ok"] is ok

    for days, ok in ((41, True), (42, True), (43, False)):
        r_ann = execute_tool("hk_cap637_lpf_ofc_eval", _valid_lpf_base(annual_return_days=days))
        assert r_ann["filing_deadlines_ok"] is ok

    # Re-domiciliation date & 60-day deregistration sweeps (including missing days)
    r_missing = execute_tool(
        "hk_cap637_lpf_ofc_eval",
        _valid_lpf_base(assessment_date="2021-11-01", is_redomiciliation=True),
    )
    assert r_missing["redomiciliation_regime_active"] is True
    assert r_missing["redomiciliation_ok"] is False
    assert r_missing["all_gates_passed"] is False
    assert "redomiciliation_deregistration_days_missing" in r_missing["deficiencies"]

    for dt_str, dereg_days, active, ok in (
        ("2021-10-31", 60, False, False),
        ("2021-11-01", 59, True, True),
        ("2021-11-01", 60, True, True),
        ("2021-11-01", 61, True, False),
    ):
        r = execute_tool(
            "hk_cap637_lpf_ofc_eval",
            _valid_lpf_base(
                assessment_date=dt_str,
                is_redomiciliation=True,
                foreign_deregistration_days_after_reg=dereg_days,
            ),
        )
        assert r["redomiciliation_regime_active"] is active
        assert r["redomiciliation_ok"] is ok
        assert r["all_gates_passed"] is ok


def test_cap571_ofc_boundary_sweeps() -> None:
    # Individual directors: 1 / 2 / 3 (with independent=1)
    for dirs, ok in ((1, False), (2, True), (3, True)):
        r = execute_tool("hk_cap637_lpf_ofc_eval", _valid_ofc_base(individual_director_count=dirs))
        assert r["all_gates_passed"] is ok
        assert ("ofc_below_min_two_directors" in r["deficiencies"]) is (not ok)
        assert "SFC OFC Code" in r["authority_note"]
        assert "OFCNC1" in r["primary_form_refs"]

    # Independent directors: 0 / 1 / 2 (with individual=2)
    for indep, ok in ((0, False), (1, True), (2, True)):
        r = execute_tool("hk_cap637_lpf_ofc_eval", _valid_ofc_base(independent_director_count=indep))
        assert r["all_gates_passed"] is ok
        assert ("ofc_missing_independent_director" in r["deficiencies"]) is (not ok)

    # Corporate director prohibited (Cap. 571 s.112V)
    r_corp = execute_tool("hk_cap637_lpf_ofc_eval", _valid_ofc_base(has_corporate_director=True))
    assert r_corp["all_gates_passed"] is False
    assert "ofc_corporate_director_prohibited" in r_corp["deficiencies"]

    # Annual report months: 3 / 4 / 5
    for m, ok in ((3, True), (4, True), (5, False)):
        r = execute_tool("hk_cap637_lpf_ofc_eval", _valid_ofc_base(annual_report_months=m))
        assert r["filing_deadlines_ok"] is ok

    # Interim report months: 1 / 2 / 3
    for m, ok in ((1, True), (2, True), (3, False)):
        r = execute_tool("hk_cap637_lpf_ofc_eval", _valid_ofc_base(interim_report_months=m))
        assert r["filing_deadlines_ok"] is ok

    # Core role toggles
    for flag, code in (
        ("has_sfc_type9_manager", "ofc_missing_sfc_type9_manager"),
        ("has_qualified_custodian", "ofc_missing_qualified_custodian"),
        ("custodian_independent_from_manager", "ofc_custodian_not_independent"),
    ):
        r = execute_tool("hk_cap637_lpf_ofc_eval", _valid_ofc_base(**{flag: False}))
        assert r["all_gates_passed"] is False
        assert code in r["deficiencies"]


def test_cap637_lpf_ofc_rest_422_validation() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    TELEMETRY.reset()
    client = TestClient(app)
    try:
        bad_payloads = [
            # Pre-commencement LPF (day before 2020-08-31)
            _valid_lpf_base(assessment_date="2020-08-30"),
            # Pre-commencement OFC (day before 2018-07-30)
            _valid_ofc_base(assessment_date="2018-07-29"),
            # Invalid vehicle_type & whitespace-padded enum
            {"vehicle_type": "spv", "assessment_date": "2026-06-01"},
            _valid_lpf_base(vehicle_type=" lpf"),
            _valid_lpf_base(vehicle_type="lpf "),
            # Whitespace-padded dates (ASCII and Unicode NBSP)
            _valid_lpf_base(assessment_date=" 2026-06-01"),
            _valid_lpf_base(assessment_date="2026-06-01 "),
            _valid_lpf_base(assessment_date="\u00a02026-06-01"),
            _valid_lpf_base(assessment_date="2026-06-01\t"),
            # Independent directors > individual directors
            _valid_ofc_base(individual_director_count=2, independent_director_count=3),
            # Negative integer
            _valid_lpf_base(general_partner_count=-1),
            # Boolean instead of integer
            _valid_lpf_base(limited_partner_count=True),
            # Malformed date
            _valid_lpf_base(assessment_date="2026-13-01"),
            # Negative optional deadline lag
            _valid_lpf_base(annual_return_days=-5),
        ]
        for payload in bad_payloads:
            resp = client.post("/v1/eval/hk_cap637_lpf_ofc_eval", json=payload)
            assert resp.status_code == 422, f"Expected 422 for {payload!r}, got {resp.status_code}: {resp.text}"
    finally:
        TELEMETRY.reset()
        RATE_LIMITER.configure(limit_rpm=None)
