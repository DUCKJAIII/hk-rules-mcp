"""Unit, boundary-sweep, HTTP 422, schema, and pin tests for Cap. 112 aircraft & ship leasing concessions."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool
from hk_rules_mcp.rules import cap112_aircraft_ship_leasing_concessions as plugin

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL_NAME = "hk_cap112_leasing_concessions_eval"
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap112_aircraft_ship_leasing_concessions.json"
FACT_FILE = REPO_ROOT / "facts" / "cap112_aircraft_ship_leasing_concessions.json"
PLUGIN_FILE = REPO_ROOT / "hk_rules_mcp" / "rules" / "cap112_aircraft_ship_leasing_concessions.py"


def _load_vectors() -> list[dict[str, Any]]:
    return json.loads(VECTOR_FILE.read_text(encoding="utf-8"))["vectors"]


@pytest.mark.parametrize("vec", _load_vectors(), ids=lambda v: v["id"])
def test_vectors_pass(vec: dict[str, Any]) -> None:
    res = execute_tool(vec["tool"], vec["input"])
    assert res["ok"] is True
    for k, expected in vec["expect"].items():
        assert res[k] == expected, f"{vec['id']}.{k}: got {res.get(k)!r}, expected {expected!r}"


def test_schema_descriptions_and_zero_floats() -> None:
    schema = plugin.TOOLS[0]["inputSchema"]
    assert schema["additionalProperties"] is False
    for prop, spec in schema["properties"].items():
        desc = spec.get("description", "")
        assert isinstance(desc, str) and desc.strip(), f"Property {prop!r} missing description"

    tree = ast.parse(PLUGIN_FILE.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            raise AssertionError(f"Float literal {node.value!r} forbidden in plugin")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "float":
            raise AssertionError("float() cast forbidden in plugin")


def test_fact_file_zero_dead_keys() -> None:
    facts = json.loads(FACT_FILE.read_text(encoding="utf-8"))
    src = PLUGIN_FILE.read_text(encoding="utf-8")
    meta_keys = {"dataset_id", "ordinance", "source_provider", "upstream_url", "retrieved_date"}
    for k, v in facts.items():
        if isinstance(v, str):
            assert len(v) <= 300, f"String fact {k!r} exceeds 300 chars"
        if k not in meta_keys:
            assert f'"{k}"' in src or f"'{k}'" in src, f"Unused fact key {k!r}"


def test_aircraft_lessor_boundaries_and_monotonicity() -> None:
    # Pre-2024 vs 2024 YA boundary (2022 -> 2023)
    for ya, expected_reform in ((2022, False), (2023, True)):
        r = execute_tool(
            TOOL_NAME,
            {
                "mode": "aircraft_lessor",
                "governing_date": "2024-03-01",
                "year_of_assessment_start": ya,
                "lease_type": "operating_dry_lease",
                "net_lease_payments_cents": 100000000,
                "acquisition_cost_cents": 0,
                "hk_fte_count": 1,
                "hk_opex_cents": 200000000,
            },
        )
        assert r["reform_2024_active"] is expected_reform

    # OPEX threshold - 1 / threshold / threshold + 1 (HK$2,000,000 = 200,000,000 cents)
    opex_results = []
    for opex in (199999999, 200000000, 200000001):
        r = execute_tool(
            TOOL_NAME,
            {
                "mode": "aircraft_lessor",
                "governing_date": "2024-03-01",
                "year_of_assessment_start": 2023,
                "lease_type": "operating_dry_lease",
                "net_lease_payments_cents": 100000000,
                "acquisition_cost_cents": 0,
                "hk_fte_count": 1,
                "hk_opex_cents": opex,
            },
        )
        opex_results.append(r["concession_eligible"])
    assert opex_results == [False, True, True]

    # FTE threshold 0 / 1 / 2
    fte_results = []
    for fte in (0, 1, 2):
        r = execute_tool(
            TOOL_NAME,
            {
                "mode": "aircraft_lessor",
                "governing_date": "2024-03-01",
                "year_of_assessment_start": 2023,
                "lease_type": "operating_dry_lease",
                "net_lease_payments_cents": 100000000,
                "acquisition_cost_cents": 0,
                "hk_fte_count": fte,
                "hk_opex_cents": 200000000,
            },
        )
        fte_results.append(r["concession_eligible"])
    assert fte_results == [False, True, True]

    # Pre-2024 lease term 11 / 12 / 13 months
    term_results = []
    for months in (11, 12, 13):
        r = execute_tool(
            TOOL_NAME,
            {
                "mode": "aircraft_lessor",
                "governing_date": "2022-06-01",
                "year_of_assessment_start": 2022,
                "lease_type": "operating_dry_lease",
                "net_lease_payments_cents": 100000000,
                "acquisition_cost_cents": 0,
                "hk_fte_count": 0,
                "hk_opex_cents": 0,
                "lease_term_months": months,
            },
        )
        term_results.append(r["lease_type_eligible"])
    assert term_results == [False, True, True]

    # Pre-2017 out of force
    r_pre = execute_tool(
        TOOL_NAME,
        {
            "mode": "aircraft_lessor",
            "governing_date": "2016-12-01",
            "year_of_assessment_start": 2016,
            "lease_type": "operating_dry_lease",
            "net_lease_payments_cents": 100000000,
            "acquisition_cost_cents": 0,
            "hk_fte_count": 5,
            "hk_opex_cents": 500000000,
        },
    )
    assert r_pre["regime_in_force"] is False
    assert r_pre["applied_rate_bps"] == 1650


def test_ship_lessor_and_manager_boundaries() -> None:
    # Ship lessor 2020 zero-rate OPEX sweep: 779,999,999 / 780,000,000 / 780,000,001
    res_opex = []
    for opex in (779999999, 780000000, 780000001):
        r = execute_tool(
            TOOL_NAME,
            {
                "mode": "ship_lessor",
                "governing_date": "2020-07-01",
                "year_of_assessment_start": 2020,
                "lease_type": "operating_lease",
                "net_lease_payments_cents": 100000000,
                "acquisition_cost_cents": 0,
                "hk_fte_count": 2,
                "hk_opex_cents": opex,
            },
        )
        res_opex.append(r["concession_eligible"])
    assert res_opex == [False, True, True]

    # Ship lessor 2020 FTE sweep: 1 / 2 / 3
    res_fte = []
    for fte in (1, 2, 3):
        r = execute_tool(
            TOOL_NAME,
            {
                "mode": "ship_lessor",
                "governing_date": "2020-07-01",
                "year_of_assessment_start": 2020,
                "lease_type": "operating_lease",
                "net_lease_payments_cents": 100000000,
                "acquisition_cost_cents": 0,
                "hk_fte_count": fte,
                "hk_opex_cents": 780000000,
            },
        )
        res_fte.append(r["concession_eligible"])
    assert res_fte == [False, True, True]

    # Ship lessor 15% election ignored in YA 2024/25, applied in YA 2025/26
    r_24 = execute_tool(
        TOOL_NAME,
        {
            "mode": "ship_lessor",
            "governing_date": "2025-03-31",
            "year_of_assessment_start": 2024,
            "lease_type": "operating_lease",
            "net_lease_payments_cents": 100000000,
            "acquisition_cost_cents": 0,
            "hk_fte_count": 2,
            "hk_opex_cents": 780000000,
            "elect_15pct_rate": True,
        },
    )
    assert r_24["elect_15pct_applied"] is False
    assert r_24["applied_rate_bps"] == 0

    r_25 = execute_tool(
        TOOL_NAME,
        {
            "mode": "ship_lessor",
            "governing_date": "2026-12-04",
            "year_of_assessment_start": 2025,
            "lease_type": "operating_lease",
            "net_lease_payments_cents": 100000000,
            "acquisition_cost_cents": 0,
            "hk_fte_count": 1,
            "hk_opex_cents": 390000000,
            "elect_15pct_rate": True,
        },
    )
    assert r_25["elect_15pct_applied"] is True
    assert r_25["applied_rate_bps"] == 1500

    # Manager safe harbour 75% cliff: 74999999 / 75000000 / 75000001
    sh = []
    for qp in (74999999, 75000000, 75000001):
        r = execute_tool(
            TOOL_NAME,
            {
                "mode": "manager_safe_harbour",
                "governing_date": "2026-03-31",
                "asset_class": "aircraft",
                "years_in_hk_business": 1,
                "qualifying_profits_y0_cents": qp,
                "total_profits_y0_cents": 100000000,
                "qualifying_assets_y0_cents": 80000000,
                "total_assets_y0_cents": 100000000,
            },
        )
        sh.append(r["safe_harbour_passed"])
    assert sh == [False, True, True]

    # Zero denominator never passes safe harbour
    r_zero = execute_tool(
        TOOL_NAME,
        {
            "mode": "manager_safe_harbour",
            "governing_date": "2026-03-31",
            "asset_class": "ship",
            "years_in_hk_business": 3,
            "qualifying_profits_y0_cents": 0,
            "total_profits_y0_cents": 0,
            "qualifying_assets_y0_cents": 100,
            "total_assets_y0_cents": 100,
        },
    )
    assert r_zero["safe_harbour_passed"] is False


def test_scoped_lean_theorems_per_mode() -> None:
    r_air = execute_tool(
        TOOL_NAME,
        {
            "mode": "aircraft_lessor",
            "governing_date": "2024-03-01",
            "year_of_assessment_start": 2023,
            "lease_type": "operating_dry_lease",
            "net_lease_payments_cents": 100000000,
            "acquisition_cost_cents": 0,
            "hk_fte_count": 1,
            "hk_opex_cents": 200000000,
        },
    )
    r_sh = execute_tool(
        TOOL_NAME,
        {
            "mode": "manager_safe_harbour",
            "governing_date": "2026-03-31",
            "asset_class": "aircraft",
            "years_in_hk_business": 1,
            "qualifying_profits_y0_cents": 75,
            "total_profits_y0_cents": 100,
            "qualifying_assets_y0_cents": 75,
            "total_assets_y0_cents": 100,
        },
    )
    assert all("aircraft" in t for t in r_air["lean_theorems"])
    assert all("safe_harbour" in t for t in r_sh["lean_theorems"])
    assert set(r_air["lean_theorems"]).isdisjoint(set(r_sh["lean_theorems"]))


@pytest.mark.parametrize(
    "bad_payload",
    [
        # Explicit null on mode/date/cross-mode key
        {"mode": None, "governing_date": "2024-03-01"},
        {
            "mode": "aircraft_lessor",
            "governing_date": "2024-03-01",
            "year_of_assessment_start": 2023,
            "lease_type": "operating_dry_lease",
            "net_lease_payments_cents": 100,
            "acquisition_cost_cents": 0,
            "hk_fte_count": 1,
            "hk_opex_cents": 200000000,
            "elect_15pct_rate": None,
        },
        # Cross-mode parameter rejected
        {
            "mode": "aircraft_lessor",
            "governing_date": "2024-03-01",
            "year_of_assessment_start": 2023,
            "lease_type": "operating_dry_lease",
            "net_lease_payments_cents": 100,
            "acquisition_cost_cents": 0,
            "hk_fte_count": 1,
            "hk_opex_cents": 200000000,
            "elect_15pct_rate": True,
        },
        # Leading/trailing whitespace in governing_date
        {
            "mode": "manager_safe_harbour",
            "governing_date": " 2024-03-01",
            "asset_class": "aircraft",
            "years_in_hk_business": 1,
            "qualifying_profits_y0_cents": 75,
            "total_profits_y0_cents": 100,
            "qualifying_assets_y0_cents": 75,
            "total_assets_y0_cents": 100,
        },
        # Non-canonical calendar date
        {
            "mode": "manager_safe_harbour",
            "governing_date": "2024-02-30",
            "asset_class": "aircraft",
            "years_in_hk_business": 1,
            "qualifying_profits_y0_cents": 75,
            "total_profits_y0_cents": 100,
            "qualifying_assets_y0_cents": 75,
            "total_assets_y0_cents": 100,
        },
        # Float / string integer rejected
        {
            "mode": "manager_safe_harbour",
            "governing_date": "2024-03-01",
            "asset_class": "aircraft",
            "years_in_hk_business": 1,
            "qualifying_profits_y0_cents": 75.5,
            "total_profits_y0_cents": 100,
            "qualifying_assets_y0_cents": 75,
            "total_assets_y0_cents": 100,
        },
        # Negative cents rejected
        {
            "mode": "ship_lessor",
            "governing_date": "2024-03-01",
            "year_of_assessment_start": 2024,
            "lease_type": "operating_lease",
            "net_lease_payments_cents": -1,
            "acquisition_cost_cents": 0,
            "hk_fte_count": 2,
            "hk_opex_cents": 780000000,
        },
        # Invalid lease_type for ship lessor
        {
            "mode": "ship_lessor",
            "governing_date": "2024-03-01",
            "year_of_assessment_start": 2024,
            "lease_type": "wet_lease",
            "net_lease_payments_cents": 100,
            "acquisition_cost_cents": 0,
            "hk_fte_count": 2,
            "hk_opex_cents": 780000000,
        },
        # Unknown key rejected
        {
            "mode": "manager_safe_harbour",
            "governing_date": "2024-03-01",
            "asset_class": "ship",
            "years_in_hk_business": 1,
            "qualifying_profits_y0_cents": 75,
            "total_profits_y0_cents": 100,
            "qualifying_assets_y0_cents": 75,
            "total_assets_y0_cents": 100,
            "unexpected_key": 1,
        },
    ],
)
def test_http_422_flat_json_bad_inputs(bad_payload: dict[str, Any]) -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        client = TestClient(app)
        resp = client.post(f"/v1/eval/{TOOL_NAME}", json=bad_payload)
        assert resp.status_code == 422, f"Expected 422 for {bad_payload!r}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_http_200_flat_json_happy_path() -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        client = TestClient(app)
        resp = client.post(
            f"/v1/eval/{TOOL_NAME}",
            json={
                "mode": "leasing_manager",
                "governing_date": "2026-12-04",
                "year_of_assessment_start": 2025,
                "asset_class": "ship",
                "management_profits_cents": 100000000,
                "hk_fte_count": 1,
                "hk_opex_cents": 50000000,
                "is_associated_lessor": False,
                "elect_15pct_rate": True,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["ok"] is True
        assert body["applied_rate_bps"] == 1500
        assert body["tax_payable_cents"] == 15000000
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
