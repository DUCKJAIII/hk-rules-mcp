"""Tier 2 leap-day/2555-day trap sweeps and HTTP 422 validation tests for Cap. 115 7-year ROA."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool


def test_cap115_2555_day_leap_trap_feb29_arrival_and_gap_reset() -> None:
    # 2019-11-01 + 2,555 days = 2026-10-30 (2 days short of 2026-11-01 because of 2020 & 2024 leap days!)
    short_2555 = execute_tool(
        "hk_visa_eval",
        {
            "scheme": "pr_7yr",
            "residence_periods": [
                {"start_date": "2019-11-01", "end_date": "2026-10-30", "stay_category": "talent_or_employment"}
            ],
            "evaluation_date": "2026-10-30",
        },
    )
    assert short_2555["qualifying_calendar_days_elapsed"] == 2555
    assert short_2555["has_completed_7_years"] is False
    assert "stale_weight_warning" in short_2555

    # Feb 29 leap-day arrival (2020-02-29 -> 7-year anniversary 2027-02-28)
    feb29 = execute_tool(
        "hk_visa_eval",
        {
            "scheme": "pr_7yr",
            "residence_periods": [
                {"start_date": "2020-02-29", "end_date": "2027-02-28", "stay_category": "qmas"}
            ],
            "evaluation_date": "2027-02-28",
        },
    )
    assert feb29["seven_year_anniversary_date"] == "2027-02-28"
    assert feb29["has_completed_7_years"] is True

    # Contiguous visa renewals merge; >1-day gap resets streak
    merged = execute_tool(
        "hk_visa_eval",
        {
            "scheme": "pr_7yr",
            "residence_periods": [
                {"start_date": "2019-06-01", "end_date": "2021-05-31", "stay_category": "ttps"},
                {"start_date": "2021-06-01", "end_date": "2026-06-01", "stay_category": "ttps"},
            ],
            "evaluation_date": "2026-06-01",
        },
    )
    assert merged["qualifying_streak_start_date"] == "2019-06-01"
    assert merged["has_completed_7_years"] is True


def test_cap115_pr7yr_rest_422_validation() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    for bad_body in (
        {"scheme": "pr_7yr", "evaluation_date": "2026-12-01"},
        {"scheme": "pr_7yr", "residence_periods": [], "evaluation_date": "2026-12-01"},
        {
            "scheme": "pr_7yr",
            "residence_periods": [{"start_date": "2025-05-01", "end_date": "2025-01-01", "stay_category": "ttps"}],
            "evaluation_date": "2026-12-01",
        },
        {
            "scheme": "pr_7yr",
            "residence_periods": [{"start_date": "2025-01-01", "end_date": "2025-05-01", "stay_category": "tourist_unknown"}],
            "evaluation_date": "2026-12-01",
        },
    ):
        resp = client.post("/v1/eval/hk_visa_eval", json=bad_body)
        assert resp.status_code == 422
