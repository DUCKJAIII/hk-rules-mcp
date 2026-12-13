"""Tier 2 boundary sweeps and HTTP 422 validation tests for Cap. 57 holidays/leave & Cap. 608 SMW."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool


def test_cap57_holiday_ladder_annual_leave_and_cap608_smw_cutoffs() -> None:
    # Annual leave 0..10 years: 0, 7, 7, 8, 9, 10, 11, 12, 13, 14, 14
    expected_al = [0, 7, 7, 8, 9, 10, 11, 12, 13, 14, 14]
    for yrs, exp_days in enumerate(expected_al):
        res = execute_tool(
            "hk_employment_eval",
            {
                "mode": "leave_smw",
                "evaluation_date": "2026-05-01",
                "completed_years_of_service": yrs,
                "duty_hours_tenths": 1600,
                "wages_payable_for_period_cents": 1_800_000,
            },
        )
        assert res["annual_leave_days"] == exp_days
        assert res["statutory_holiday_count"] == 15
        assert res["smw_hourly_rate_cents"] == 4310
        assert res["employer_must_record_hours"] is False

    # Phased statutory holiday transitions: 2024 (14), 2026 (15), 2028 (16), 2030 (17)
    for d_iso, exp_hols in (
        ("2024-06-01", 14),
        ("2026-01-01", 15),
        ("2028-01-01", 16),
        ("2030-01-01", 17),
    ):
        r = execute_tool(
            "hk_employment_eval",
            {
                "evaluation_date": d_iso,
                "duty_hours_tenths": 1000,
                "wages_payable_for_period_cents": 500_000,
            },
        )
        assert r["statutory_holiday_count"] == exp_hols

    # On-duty meal break counts toward SMW floor; live-in domestic worker is exempt from Cap. 608
    on_duty_meal = execute_tool(
        "hk_employment_eval",
        {
            "mode": "leave_smw",
            "evaluation_date": "2026-05-15",
            "duty_hours_tenths": 1800,
            "meal_break_hours_tenths": 200,
            "meal_break_on_duty_or_contractual": True,
            "wages_payable_for_period_cents": 800_000,
        },
    )
    assert on_duty_meal["countable_hours_tenths"] == 2000
    assert on_duty_meal["smw_minimum_wage_floor_cents"] == 862_000
    assert on_duty_meal["smw_top_up_required_cents"] == 62_000

    fdh = execute_tool(
        "hk_employment_eval",
        {
            "mode": "leave_smw",
            "evaluation_date": "2026-05-15",
            "duty_hours_tenths": 2000,
            "wages_payable_for_period_cents": 500_000,
            "exemption_type": "live_in_domestic_worker",
        },
    )
    assert fdh["is_smw_compliant"] is True
    assert fdh["smw_minimum_wage_floor_cents"] == 0
    assert fdh["employer_must_record_hours"] is False


def test_cap57_leave_smw_rest_422_validation() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    for bad_body in (
        {"mode": "leave_smw", "evaluation_date": "2026-05-01", "duty_hours_tenths": -10, "wages_payable_for_period_cents": 500_000},
        {"mode": "leave_smw", "evaluation_date": "2026-05-01", "duty_hours_tenths": 100.5, "wages_payable_for_period_cents": 500_000},
        {"mode": "leave_smw", "evaluation_date": "2022-01-01", "duty_hours_tenths": 1000, "wages_payable_for_period_cents": 500_000},
        {"mode": "unknown_mode", "evaluation_date": "2026-05-01", "duty_hours_tenths": 1000, "wages_payable_for_period_cents": 500_000},
    ):
        resp = client.post("/v1/eval/hk_employment_eval", json=bad_body)
        assert resp.status_code == 422
