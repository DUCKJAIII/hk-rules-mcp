"""Tier 2 conservation sweeps and HTTP 422 validation tests for Cap. 112 Part 6 depreciation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool


def test_cap112_year1_effective_rates_and_leased_s16g_fallback() -> None:
    # 10% -> 64%, 20% -> 68%, 30% -> 72%, plus conservation: total_allowance + closing_wdv == cost
    for treatment, expected_total in (
        ("pool_10pct", 6_400_000),
        ("pool_20pct", 6_800_000),
        ("pool_30pct", 7_200_000),
    ):
        res = execute_tool(
            "hk_depreciation_eval",
            {"asset_treatment": treatment, "qualifying_additions_cents": 10_000_000},
        )
        assert res["total_deductible_allowance_cents"] == expected_total
        assert res["total_deductible_allowance_cents"] + res["closing_wdv_cents"] == 10_000_000

    # Leased-out computer hardware excluded from s.16G falls back to 30% pool (72% Year 1)
    leased = execute_tool(
        "hk_depreciation_eval",
        {
            "asset_treatment": "s16g_prescribed_fixed_asset",
            "is_leased_out": True,
            "fallback_pool_rate_pct": 30,
            "qualifying_additions_cents": 10_000_000,
        },
    )
    assert leased["immediate_writeoff_cents"] == 0
    assert leased["total_deductible_allowance_cents"] == 7_200_000
    assert leased["closing_wdv_cents"] == 2_800_000
    assert "stale_weight_warning" in leased


def test_cap112_depreciation_rest_422_validation() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    for bad_body in (
        {"asset_treatment": "pool_30pct", "qualifying_additions_cents": -1},
        {"asset_treatment": "pool_30pct", "qualifying_additions_cents": 100.5},
        {"asset_treatment": "pool_25pct", "qualifying_additions_cents": 1000},
        {"asset_treatment": "s16g_prescribed_fixed_asset", "is_leased_out": True, "fallback_pool_rate_pct": 15, "qualifying_additions_cents": 1000},
    ):
        resp = client.post("/v1/eval/hk_depreciation_eval", json=bad_body)
        assert resp.status_code == 422
