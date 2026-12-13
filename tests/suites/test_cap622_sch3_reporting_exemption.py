"""Tier 2 boundary sweeps, pro-rata non-12m periods, 2-year transitions, and 422 tests for Cap. 622 Sch. 3 (?packs=accounting)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, TELEMETRY, app, execute_tool


def test_cap622_sch3_accounting_pack_cliffs_prorata_and_transitions() -> None:
    RATE_LIMITER.configure(limit_rpm=400)
    TELEMETRY.reset()
    client = TestClient(app)
    try:
        # 1. Verify ?packs=accounting exposes hk_cap622_sch3_reporting_eval
        acc_resp = client.post("/mcp?packs=accounting", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert acc_resp.status_code == 200
        acc_names = {t["name"] for t in acc_resp.json()["result"]["tools"]}
        assert "hk_cap622_sch3_reporting_eval" in acc_names
        assert "hk_stamp_duty_eval" not in acc_names

        manifest_acc = execute_tool("hk_rules_manifest", {"pack": "accounting"})
        assert "hk_cap622_sch3_reporting_eval" in manifest_acc["tools"]

        # 2. +-1 cent & +-1 employee cliffs on Small Private (when assets > HK$200M, both revenue AND employees must pass!)
        for rev_cents, emp, expected_ok in (
            (10_000_000_000, 100, True),
            (10_000_000_001, 100, False),
            (10_000_000_000, 101, False),
        ):
            r = execute_tool(
                "hk_cap622_sch3_reporting_eval",
                {
                    "entity_type": "private",
                    "annual_revenue_cents": rev_cents,
                    "total_assets_cents": 30_000_000_000,
                    "average_employees": emp,
                },
            )
            assert r["eligible"] is expected_ok

        # 3. +-1 bps voting cliff on s.360 Eligible Private (HK$200M)
        for bps, objected, expected_ok in (
            (7499, False, False),
            (7500, False, True),
            (10000, True, False),
        ):
            r = execute_tool(
                "hk_cap622_sch3_reporting_eval",
                {
                    "entity_type": "private",
                    "annual_revenue_cents": 20_000_000_000,
                    "total_assets_cents": 20_000_000_000,
                    "average_employees": 250,
                    "member_approval_voting_bps": bps,
                    "any_member_voted_against_or_objected": objected,
                },
            )
            assert r["eligible"] is expected_ok

        # 4. Schedule 3 s.2(1) non-12-month pro-rata revenue (6-month FY -> pro-rated Small Private cap is HK$50M = 5,000,000,000 cents,
        # while assets remain un-prorated at HK$100M)
        for six_month_rev, expected_ok in ((5_000_000_000, True), (5_000_000_001, False)):
            r = execute_tool(
                "hk_cap622_sch3_reporting_eval",
                {
                    "entity_type": "private",
                    "annual_revenue_cents": six_month_rev,
                    "total_assets_cents": 10_000_000_000,
                    "average_employees": 150,
                    "accounting_period_months": 6,
                },
            )
            assert r["revenue_prorated_to_12m"] is True
            assert r["eligible"] is expected_ok

        # 5. Two-consecutive-year entry & exit matrix (ss. 361-366)
        transition_cases = [
            # (qualified_prior, prior_small, curr_rev_cents, expected_ok, expected_state)
            (False, False, 8_000_000_000, False, "blocked_pending_second_consecutive_qualifying_year"),
            (False, True, 8_000_000_000, True, "entered_after_two_consecutive_passes"),
            (True, True, 15_000_000_000, True, "retained_under_one_year_grace"),
            (True, False, 15_000_000_000, False, "exited_after_two_consecutive_failures"),
        ]
        for q_prior, p_small, cur_rev, exp_ok, exp_state in transition_cases:
            r = execute_tool(
                "hk_cap622_sch3_reporting_eval",
                {
                    "entity_type": "private",
                    "annual_revenue_cents": cur_rev,
                    "total_assets_cents": cur_rev,
                    "average_employees": 120,
                    "is_first_financial_year": False,
                    "qualified_in_prior_year": q_prior,
                    "prior_year_size_met_small": p_small,
                },
            )
            assert r["eligible"] is exp_ok
            assert r["two_year_transition_state"] == exp_state

        # 6. s.359(4) SFC-licensed / banking exclusion overrides even tiny size + 100% unanimous agreement
        reg_res = execute_tool(
            "hk_cap622_sch3_reporting_eval",
            {
                "entity_type": "private",
                "annual_revenue_cents": 1_000_000,
                "total_assets_cents": 1_000_000,
                "average_employees": 2,
                "unanimous_written_member_agreement": True,
                "is_ineligible_regulated_entity": True,
            },
        )
        assert reg_res["eligible"] is False
        assert "cap622_s359_4_excluded_regulated_entity" in reg_res["disqualification_reasons"]

        # 7. Strict HTTP 422 bad-input guards
        bad_payloads = [
            {"entity_type": "private", "annual_revenue_cents": 1_000_000},  # missing total_assets_cents & employees
            {"entity_type": "private", "annual_revenue_cents": 1_000_000, "total_assets_cents": 1_000_000},
            {
                "entity_type": "private",
                "annual_revenue_cents": 1_000_000,
                "total_assets_cents": 1_000_000,
                "average_employees": 5,
                "accounting_period_months": 0,
            },
            {
                "entity_type": "private",
                "annual_revenue_cents": 1_000_000,
                "total_assets_cents": 1_000_000,
                "average_employees": 5,
                "accounting_period_months": 19,
            },
            {
                "entity_type": "private",
                "annual_revenue_cents": 1_000_000,
                "total_assets_cents": 1_000_000,
                "average_employees": 5,
                "member_approval_voting_bps": 10_001,
            },
            {"entity_type": "guarantee", "annual_revenue_cents": -1},
            {"entity_type": "guarantee", "annual_revenue_cents": 123.45},
        ]
        for bad in bad_payloads:
            resp = client.post("/v1/eval/hk_cap622_sch3_reporting_eval", json=bad)
            assert resp.status_code == 422, f"Expected 422 for {bad}, got {resp.status_code}"
    finally:
        TELEMETRY.reset()
        RATE_LIMITER.configure(limit_rpm=None)
