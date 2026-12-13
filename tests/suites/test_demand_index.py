"""Tests for Zero-PII Hong Kong Agentic Statutory Demand Index (CC BY 4.0) & Roadmap Auto-Ranking."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, TELEMETRY, app, execute_tool


def test_demand_index_ranks_securities_and_accounting_wedges_and_rejects_bad_inputs() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    TELEMETRY.reset()
    client = TestClient(app)
    try:
        for _ in range(4):
            client.post("/v1/eval/hk_hkex_ch14_eval", json={})
        for _ in range(2):
            client.post("/v1/eval/hk_sme_frs_eval", json={})
        client.post(
            "/v1/eval/hk_stamp_duty_eval",
            json={
                "instrument_type": "residential",
                "consideration_cents": 10_500_000_000,
                "execution_date": "2026-06-15",
            },
        )

        res = execute_tool("hk_rules_demand_index", {"pillar": "all", "top_n": 5})
        assert res["license"] == "CC BY 4.0"
        assert res["pii_policy"] == "zero_payload_values_recorded"
        assert res["anthropic_economic_index_reference"]["hong_kong_hkg_published"] is False
        assert res["live_window"]["total_calls"] == 7
        assert res["live_window"]["stale_weight_warnings_fired"] == 1
        assert res["roadmap_demand_ranking"][0]["chapter_id"] == "hkex_ch14_notifiable"
        assert res["roadmap_demand_ranking"][0]["observed_unfulfilled_calls"] == 4
        assert res["roadmap_demand_ranking"][1]["chapter_id"] == "cap622_sch3_reporting_exemption"
        assert res["roadmap_demand_ranking"][1]["observed_unfulfilled_calls"] == 2

        assert client.post("/v1/eval/hk_rules_demand_index", json={"pillar": "bogus"}).status_code == 422
        assert client.post("/v1/eval/hk_rules_demand_index", json={"top_n": 0}).status_code == 422
        assert client.post("/v1/eval/hk_rules_demand_index", json={"top_n": 26}).status_code == 422
    finally:
        TELEMETRY.reset()
        RATE_LIMITER.configure(limit_rpm=None)
