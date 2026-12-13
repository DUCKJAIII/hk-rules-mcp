"""Tier 2 boundary sweeps, treasury-share routing, and HTTP 422 tests for HKEX MB Ch. 14 (?packs=securities)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, TELEMETRY, app, execute_tool


def test_hkex_ch14_securities_pack_discovery_and_exact_cross_multiplication_cliffs() -> None:
    RATE_LIMITER.configure(limit_rpm=400)
    TELEMETRY.reset()
    client = TestClient(app)
    try:
        # 1. Verify ?packs=securities exposes hk_hkex_ch14_notifiable_eval
        sec_resp = client.post("/mcp?packs=securities", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert sec_resp.status_code == 200
        sec_names = {t["name"] for t in sec_resp.json()["result"]["tools"]}
        assert "hk_hkex_ch14_notifiable_eval" in sec_names
        assert "hk_stamp_duty_eval" not in sec_names

        manifest_sec = execute_tool("hk_rules_manifest", {"pack": "securities"})
        assert "hk_hkex_ch14_notifiable_eval" in manifest_sec["tools"]

        # 2. Exact +-1 cent boundary sweeps on Acquisition (denominator = 100,000,000 cents = HK$1M)
        den = 100_000_000
        acq_cliffs = [
            (4_999_999, "de_minimis_exempt", False),
            (5_000_000, "discloseable_transaction", False),
            (5_000_001, "discloseable_transaction", False),
            (24_999_999, "discloseable_transaction", False),
            (25_000_000, "major_transaction", True),
            (75_000_000, "major_transaction", True),  # 75% acquisition stays Major (NOT VSA!)
            (99_999_999, "major_transaction", True),
            (100_000_000, "very_substantial_acquisition", True),
        ]
        for num, expected_cls, expected_sh_vote in acq_cliffs:
            r = execute_tool(
                "hk_hkex_ch14_notifiable_eval",
                {
                    "transaction_type": "acquisition",
                    "transaction_date": "2026-10-15",
                    "subject_assets_cents": num,
                    "issuer_total_assets_cents": den,
                    "consideration_cents": 1_000,
                    "issuer_market_cap_5d_avg_cents": den,
                },
            )
            assert r["classification"] == expected_cls, f"num={num}: got {r['classification']}"
            assert r["shareholders_approval_required"] is expected_sh_vote

        # 3. Exact +-1 cent boundary sweeps on Disposal (75% triggers VSD!)
        disp_cliffs = [
            (4_999_999, "de_minimis_exempt"),
            (5_000_000, "discloseable_transaction"),
            (24_999_999, "discloseable_transaction"),
            (25_000_000, "major_transaction"),
            (74_999_999, "major_transaction"),
            (75_000_000, "very_substantial_disposal"),
            (100_000_000, "very_substantial_disposal"),
        ]
        for num, expected_cls in disp_cliffs:
            r = execute_tool(
                "hk_hkex_ch14_notifiable_eval",
                {
                    "transaction_type": "disposal",
                    "transaction_date": "2026-10-15",
                    "subject_assets_cents": num,
                    "issuer_total_assets_cents": den,
                    "consideration_cents": 1_000,
                    "issuer_market_cap_5d_avg_cents": den,
                },
            )
            assert r["classification"] == expected_cls

        # 4. Loss / negative profit & ordinary-course revenue exemption
        loss_res = execute_tool(
            "hk_hkex_ch14_notifiable_eval",
            {
                "transaction_type": "acquisition",
                "transaction_date": "2026-10-15",
                "subject_assets_cents": 6_000_000,
                "issuer_total_assets_cents": den,
                "consideration_cents": 6_000_000,
                "issuer_market_cap_5d_avg_cents": den,
                "subject_profits_cents": -500_000,
                "issuer_profits_cents": 20_000_000,
            },
        )
        assert loss_res["ratios"]["profits_ratio"]["applicable"] is False
        assert loss_res["exchange_consultation_or_alt_test_note"] is True
        assert loss_res["classification"] == "discloseable_transaction"

        ord_res = execute_tool(
            "hk_hkex_ch14_notifiable_eval",
            {
                "transaction_type": "acquisition",
                "transaction_date": "2026-10-15",
                "subject_assets_cents": 50_000_000,
                "issuer_total_assets_cents": den,
                "consideration_cents": 50_000_000,
                "issuer_market_cap_5d_avg_cents": den,
                "is_ordinary_course_revenue_nature": True,
            },
        )
        assert ord_res["classification"] == "exempt_ordinary_course_revenue"
        assert ord_res["is_notifiable"] is False

        # 5. HTTP 422 bad-input rejection (pre-2024-06-11 treasury shares, disposal with shares, zero denominator, single profit side)
        base = {
            "transaction_type": "acquisition",
            "transaction_date": "2026-10-15",
            "subject_assets_cents": 1_000_000,
            "issuer_total_assets_cents": 100_000_000,
            "consideration_cents": 1_000_000,
            "issuer_market_cap_5d_avg_cents": 100_000_000,
        }
        bad_payloads = [
            {**base, "issuer_total_assets_cents": 0},
            {**base, "issuer_market_cap_5d_avg_cents": 0},
            {
                **base,
                "transaction_date": "2024-06-10",
                "treasury_shares_transferred": 1000,
                "issuer_issued_shares_excl_treasury": 1_000_000,
            },
            {
                **base,
                "transaction_type": "disposal",
                "consideration_shares_issued": 1000,
                "issuer_issued_shares_excl_treasury": 1_000_000,
            },
            {**base, "consideration_shares_issued": 1000, "issuer_issued_shares_excl_treasury": 0},
            {**base, "subject_profits_cents": 500_000},
            {**base, "subject_assets_cents": 100.5},
        ]
        for bad in bad_payloads:
            resp = client.post("/v1/eval/hk_hkex_ch14_notifiable_eval", json=bad)
            assert resp.status_code == 422, f"Expected 422 for {bad}, got {resp.status_code}"
    finally:
        TELEMETRY.reset()
        RATE_LIMITER.configure(limit_rpm=None)
