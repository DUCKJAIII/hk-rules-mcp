"""Tier 2 month-end/leap-year boundary tests and HTTP 422 validation for Cap. 622 s.610 AGM."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool


def test_cap622_agm_leap_clamping_s610_2_3m_branch_and_exemptions() -> None:
    # May 31 + 9 months in non-leap year 2026 -> 2026-02-28; in leap year 2028 -> 2028-02-29
    non_leap = execute_tool(
        "hk_deadline_penalty_eval",
        {
            "regime": "cap622_agm",
            "company_category": "guarantee",
            "accounting_reference_end_date": "2025-05-31",
            "proposed_agm_or_circulation_date": "2026-02-28",
        },
    )
    assert non_leap["agm_statutory_due_date"] == "2026-02-28"
    assert non_leap["coupled_nar1_return_date"] == "2026-02-28"
    assert non_leap["is_on_time"] is True

    leap = execute_tool(
        "hk_deadline_penalty_eval",
        {
            "regime": "cap622_agm",
            "company_category": "private",
            "accounting_reference_end_date": "2027-05-31",
            "proposed_agm_or_circulation_date": "2028-02-29",
        },
    )
    assert leap["agm_statutory_due_date"] == "2028-02-29"

    # s.610(2) where arp_end + 3m beats first_anniv + 6m (public company with 17.5m first ARP)
    pub_first = execute_tool(
        "hk_deadline_penalty_eval",
        {
            "regime": "cap622_agm",
            "company_category": "public",
            "is_first_accounting_period": True,
            "incorporation_date": "2025-01-01",
            "accounting_reference_end_date": "2026-05-31",
            "proposed_agm_or_circulation_date": "2026-08-31",
        },
    )
    # first_anniv (2026-01-01) + 6m = 2026-07-01 vs arp_end (2026-05-31) + 3m = 2026-08-31 -> max is 2026-08-31
    assert pub_first["agm_statutory_due_date"] == "2026-08-31"
    assert pub_first["is_on_time"] is True

    # Single-member exemption (s.612(2)(a))
    single = execute_tool(
        "hk_deadline_penalty_eval",
        {
            "regime": "cap622_agm",
            "company_category": "private",
            "is_single_member": True,
            "accounting_reference_end_date": "2025-12-31",
            "proposed_agm_or_circulation_date": "2026-09-15",
        },
    )
    assert single["agm_required"] is False
    assert single["agm_exemption_reason"] == "single_member_company_s612(2)(a)"


def test_cap622_agm_rest_422_validation() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    for bad_body in (
        {"regime": "cap622_agm", "accounting_reference_end_date": "2025-12-31"},
        {
            "regime": "cap622_agm",
            "is_first_accounting_period": True,
            "accounting_reference_end_date": "2026-03-31",
            "proposed_agm_or_circulation_date": "2026-10-15",
        },
        {
            "regime": "cap622_agm",
            "company_category": "public",
            "is_dormant": True,
            "accounting_reference_end_date": "2025-12-31",
            "proposed_agm_or_circulation_date": "2026-06-30",
        },
    ):
        resp = client.post("/v1/eval/hk_deadline_penalty_eval", json=bad_body)
        assert resp.status_code == 422
