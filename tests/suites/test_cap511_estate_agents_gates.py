"""Tests for Cap. 511 Estate Agents Ordinance & Cap. 511A/B/C gates."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool
from hk_rules_mcp.rules.cap511_estate_agents_gates import CAP511_LEAN_THEOREMS, TOOL

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap511_estate_agents_gates.json"
RULE_PATH = REPO_ROOT / "hk_rules_mcp" / "rules" / "cap511_estate_agents_gates.py"


def test_cap511_ast_zero_floats_and_no_subprocess() -> None:
    tree = ast.parse(RULE_PATH.read_text(encoding="utf-8"), filename=str(RULE_PATH))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            raise AssertionError(f"Float literal {node.value!r} at line {node.lineno}")
        if isinstance(node, ast.Name) and node.id == "float":
            raise AssertionError(f"float() cast at line {node.lineno}")
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name != "subprocess"
        if isinstance(node, ast.ImportFrom):
            assert node.module != "subprocess"


def test_cap511_worked_vectors() -> None:
    doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 8
    ids = [v["id"] for v in vectors]
    assert len(ids) == len(set(ids))
    for v in vectors:
        assert v["source_type"] == "clean_room_synthetic"
        res = execute_tool(TOOL, v["input"])
        assert res["ok"] is True
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert res["lean_theorems"] == list(CAP511_LEAN_THEOREMS)
        assert "schedule_covered_until" not in res
        for key, expected in v["expect"].items():
            assert res[key] == expected, (v["id"], key, res[key], expected)


@pytest.mark.parametrize("months,expected", [(35, False), (36, True), (37, True)])
def test_cap511_retention_boundary(months: int, expected: bool) -> None:
    res = execute_tool(
        TOOL,
        {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "retained_months": months},
    )
    assert res["retention_compliant"] is expected


@pytest.mark.parametrize("fine,expected", [(29_999_999, True), (30_000_000, True), (30_000_001, False)])
def test_cap511_s30_fine_and_s49_cap_boundaries(fine: int, expected: bool) -> None:
    res = execute_tool(
        TOOL,
        {
            "activity_scope": "local_hk",
            "licence_type": "estate_agent_individual_e",
            "proposed_disciplinary_fine_cents": fine,
            "commission_claim_cents": fine,
            "both_parties_consent_eaa_dispute": True,
        },
    )
    assert res["fine_within_s30_cap"] is expected
    assert res["commission_within_s49_cap"] is expected
    assert res["eaa_dispute_determination_eligible_s49"] is expected


@pytest.mark.parametrize("months,expected", [(23, True), (24, True), (25, False)])
def test_cap511_s30_suspension_boundary(months: int, expected: bool) -> None:
    res = execute_tool(
        TOOL,
        {
            "activity_scope": "local_hk",
            "licence_type": "estate_agent_individual_e",
            "proposed_suspension_months": months,
        },
    )
    assert res["suspension_within_s30_cap"] is expected


@pytest.mark.parametrize("filed,days,expected", [("2026-06-21", 20, True), ("2026-06-22", 21, True), ("2026-06-23", 22, False)])
def test_cap511_s31_appeal_window_boundary(filed: str, days: int, expected: bool) -> None:
    res = execute_tool(
        TOOL,
        {
            "activity_scope": "local_hk",
            "licence_type": "estate_agent_individual_e",
            "notice_date": "2026-06-01",
            "appeal_filed_date": filed,
        },
    )
    assert res["appeal_deadline_date"] == "2026-06-22"
    assert res["appeal_days_elapsed"] == days
    assert res["appeal_timely"] is expected


@pytest.mark.parametrize("wd,expected", [(6, True), (7, True), (8, False)])
def test_cap511c_vendor_landlord_signing_boundary(wd: int, expected: bool) -> None:
    for role in ("vendor", "landlord"):
        res = execute_tool(
            TOOL,
            {
                "activity_scope": "local_hk",
                "licence_type": "estate_agent_individual_e",
                "property_type": "hk_residential",
                "role": role,
                "days_to_vendor_landlord_signing": wd,
            },
        )
        assert res["vendor_landlord_timing_ok"] is expected
        assert res["agency_form_compliant"] is expected


def test_cap511_s49_excludes_unlicensed_exempt_and_salesperson() -> None:
    for payload in (
        {
            "activity_scope": "non_local_only",
            "licence_type": "none",
            "non_local_disclaimer_stated": True,
            "property_type": "outside_hk",
            "commission_claim_cents": 10_000_000,
            "both_parties_consent_eaa_dispute": True,
        },
        {
            "activity_scope": "local_hk",
            "licence_type": "salesperson_s",
            "is_independent_principal": False,
            "has_licensed_supervisor": True,
            "property_type": "hk_residential",
            "commission_claim_cents": 10_000_000,
            "both_parties_consent_eaa_dispute": True,
        },
    ):
        res = execute_tool(TOOL, payload)
        assert res["can_sue_for_commission_s45"] is True
        assert res["commission_within_s49_cap"] is True
        assert res["eaa_dispute_determination_eligible_s49"] is False


def test_cap511_unsupervised_s_licence_triggers_s55_exposure() -> None:
    res = execute_tool(
        TOOL,
        {
            "activity_scope": "local_hk",
            "licence_type": "salesperson_s",
            "is_independent_principal": False,
            "has_licensed_supervisor": False,
            "property_type": "hk_residential",
        },
    )
    assert res["licence_sufficient"] is False
    assert res["unlicensed_criminal_exposure_s55"] is True
    assert res["max_criminal_fine_s55_cents"] == 50_000_000
    assert res["max_criminal_imprisonment_s55_months"] == 24
    assert res["all_gates_compliant"] is False


def test_cap511_http_422_bad_inputs() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        bad_payloads = [
            {"activity_scope": "local_hk"},
            {"activity_scope": "overseas", "licence_type": "none"},
            {"activity_scope": "local_hk", "licence_type": "broker"},
            {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "places_of_business_count": 1, "valid_spob_count": 2},
            {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "retained_months": -1},
            {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "proposed_disciplinary_fine_cents": 10.5},
            {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "appeal_filed_date": "2026-06-10"},
            {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "notice_date": "2026-06-10", "appeal_filed_date": "2026-06-09"},
            {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "notice_date": "1996-12-31"},
            {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "notice_date": " 2026-06-01"},
            {"activity_scope": "non_local_only", "licence_type": "none", "property_type": "hk_residential"},
            {"activity_scope": "non_local_only", "licence_type": "none", "property_type": "hk_non_residential"},
            {"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e", "extra_field": 1},
        ]
        for payload in bad_payloads:
            resp = client.post(f"/v1/eval/{TOOL}", json=payload)
            assert resp.status_code == 422, (payload, resp.status_code, resp.text)
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
