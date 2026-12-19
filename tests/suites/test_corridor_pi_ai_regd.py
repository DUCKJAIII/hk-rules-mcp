"""Boundary sweeps, ?packs=funds discovery, tier step-down honesty, and 422 validation."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool


def test_corridors_pack_discovery_and_tier_stepdown_honesty() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        resp = client.post("/mcp?packs=funds", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert resp.status_code == 200
        names = {t["name"] for t in resp.json()["result"]["tools"]}
        assert "hk_corridor_private_placement_eval" in names
        assert "hk_stamp_duty_eval" not in names

        manifest = execute_tool("hk_rules_manifest", {"pack": "funds"})
        assert "hk_corridor_private_placement_eval" in manifest["packs"]["funds"]
        assert "hk_pi_private_placement_eval" in manifest["packs"]["funds"]
        assert "hk_corridor_private_placement_eval" in manifest["tools"]

        res = execute_tool(
            "hk_corridor_private_placement_eval",
            {
                "hk": {"assessment_date": "2026-09-01", "investor_type": "individual", "own_portfolio_cents": 800_000_000},
                "sg": {"assessment_date": "2026-09-01", "investor_type": "individual", "other_non_financial_net_assets_cents": 200_000_000, "opted_in": True},
                "us": {"investor_type": "individual", "non_residence_assets_cents": 100_000_000},
            },
        )
        assert res["verification_tier"] == "tier2_boundary_swept"
        assert "lean_theorems" not in res
        assert res["per_jurisdiction"]["HK"]["verification_tier"] == "tier3_lean4_proved"
        assert res["qualified_investor_jurisdictions"] == ["HK"]
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


@pytest.mark.parametrize(
    ("hk_cents", "sg_npa_cents", "us_nw_cents", "expected_inv"),
    [
        (799_999_999, 200_000_000, 100_000_000, []),
        (800_000_000, 200_000_000, 100_000_000, ["HK"]),
        (800_000_000, 200_000_001, 100_000_001, ["HK", "SG", "US"]),
    ],
)
def test_corridor_comparator_asymmetry_cliffs(
    hk_cents: int, sg_npa_cents: int, us_nw_cents: int, expected_inv: list[str]
) -> None:
    res = execute_tool(
        "hk_corridor_private_placement_eval",
        {
            "hk": {"assessment_date": "2026-09-01", "investor_type": "individual", "own_portfolio_cents": hk_cents},
            "sg": {"assessment_date": "2026-09-01", "investor_type": "individual", "other_non_financial_net_assets_cents": sg_npa_cents, "opted_in": True},
            "us": {"investor_type": "individual", "non_residence_assets_cents": us_nw_cents},
        },
    )
    assert res["qualified_investor_jurisdictions"] == expected_inv


def test_corridor_http_422_bad_inputs() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        for bad in (
            {"hk": "not_an_object", "sg": {}, "us": {}},
            {
                "hk": {"assessment_date": "2026-09-01", "investor_type": "individual"},
                "sg": {"assessment_date": "2026-09-01", "investor_type": "individual"},
                "us": {
                    "investor_type": "individual",
                    "primary_residence_mortgage_cents": 10_000_000,
                    "mortgage_incurred_within_60d_non_acquisition_cents": 20_000_000,
                },
            },
        ):
            r = client.post("/v1/eval/hk_corridor_private_placement_eval", json=bad)
            assert r.status_code == 422
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
