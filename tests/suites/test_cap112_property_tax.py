"""Tier 2 boundary sweeps and HTTP 422 validation tests for Cap. 112 Property Tax vs PA."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool


def test_cap112_property_tax_nav_clamping_and_5m_two_tier_pa_crossover() -> None:
    # Irrecoverable rent + rates exceeding gross rent floors NAV cleanly at 0
    zero_nav = execute_tool(
        "hk_tax_eval",
        {
            "tax_type": "property",
            "gross_rental_income_cents": 10_000_000,
            "irrecoverable_rent_cents": 8_000_000,
            "owner_paid_rates_cents": 3_000_000,
            "rental_mortgage_interest_cents": 5_000_000,
        },
    )
    assert zero_nav["net_assessable_value_cents"] == 0
    assert zero_nav["pa_deductible_mortgage_interest_cents"] == 0
    assert zero_nav["standalone_property_tax_cents"] == 0

    # Above HK$5M standard-rate notch without mortgage interest: separate assessments save 1% of NAV
    res = execute_tool(
        "hk_tax_eval",
        {
            "tax_type": "property",
            "gross_rental_income_cents": 50_000_000,  # NAV = 40_000_000 (HK$400k)
            "salaries_net_income_before_allowances_cents": 500_000_000,  # Exact HK$5M notch
        },
    )
    assert res["recommended_election"] == "separate_assessments"
    assert res["election_savings_cents"] == 400_000  # 1% of HK$400k = HK$4,000


def test_cap112_property_tax_rest_422_validation() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    for bad_body in (
        {"tax_type": "property"},
        {"tax_type": "property", "gross_rental_income_cents": -100},
        {"tax_type": "property", "gross_rental_income_cents": 360000.5},
        {"tax_type": "property", "gross_rental_income_cents": 36_000_000, "owner_paid_rates_cents": True},
    ):
        resp = client.post("/v1/eval/hk_tax_eval", json=bad_body)
        assert resp.status_code == 422
