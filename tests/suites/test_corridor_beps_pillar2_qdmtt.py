"""Boundary sweeps, FY 2024-2026 commencement/ETR/UTPR cliffs, and 422 validation for BEPS Pillar Two corridor."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool
from server.rules import cap112_beps_hkmtt_2025


def _base_legs() -> dict[str, dict[str, int]]:
    return {
        "hk": {"net_globe_income_hkd_cents": 1_000_000_000, "adjusted_covered_taxes_hkd_cents": 100_000_000},
        "sg": {"net_globe_income_cents": 1_000_000_000, "adjusted_covered_taxes_cents": 100_000_000},
        "uk": {"net_globe_income_cents": 1_000_000_000, "adjusted_covered_taxes_cents": 100_000_000},
        "ie": {"net_globe_income_cents": 1_000_000_000, "adjusted_covered_taxes_cents": 100_000_000},
    }


def test_pillar2_corridor_accounting_pack_and_tier_forward_compatibility() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        resp = client.post("/mcp?packs=accounting", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert resp.status_code == 200
        names = {t["name"] for t in resp.json()["result"]["tools"]}
        assert {"hk_hkmtt_pillar2_eval", "hk_corridor_pillar2_qdmtt_eval"}.issubset(names)

        res = execute_tool(
            "hk_corridor_pillar2_qdmtt_eval",
            {
                "fiscal_year_start_date": "2025-01-01",
                "preceding_4yr_consolidated_revenues_eur_cents": [80_000_000_000, 80_000_000_000, 0, 0],
                **_base_legs(),
            },
        )
        assert res["verification_tier"] == "tier2_boundary_swept"
        assert "lean_theorems" not in res
        # Forward-compatible across PR #137 (tier2) and PR #139 (tier3 Lean-proved HKMTT)
        assert res["per_jurisdiction"]["HK"]["verification_tier"] == "tier3_lean4_proved"
        assert len(res["per_jurisdiction"]["HK"]["lean_theorems"]) == 5
        dom_res = execute_tool(
            "hk_corridor_pillar2_qdmtt_eval",
            {
                "fiscal_year_start_date": "2025-01-01",
                "preceding_4yr_consolidated_revenues_eur_cents": [80_000_000_000, 80_000_000_000, 0, 0],
                "is_multinational_group": False,
                **_base_legs(),
            },
        )
        assert dom_res["per_jurisdiction"]["HK"]["verification_tier"] == "tier2_boundary_swept"
        assert "lean_theorems" not in dom_res["per_jurisdiction"]["HK"]
        assert res["per_jurisdiction"]["HK"]["topup_tax_notification_due_months_after_fye"] == 6
        assert res["per_jurisdiction"]["SG"]["registration_or_notification_due_months_after_fye"] == 6
        assert res["per_jurisdiction"]["UK"]["registration_or_notification_due_months_after_fye"] == 6
        assert res["per_jurisdiction"]["IE"]["registration_or_notification_due_months_after_fye"] == 12
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


@pytest.mark.parametrize(
    ("fy_start", "expected_scope", "expected_utpr"),
    [
        ("2023-12-30", [], []),
        ("2023-12-31", ["UK", "IE"], []),
        ("2024-12-31", ["UK", "IE"], ["UK", "IE"]),
        ("2025-01-01", ["HK", "SG", "UK", "IE"], ["UK", "IE"]),
    ],
)
def test_pillar2_commencement_and_utpr_date_cliffs(
    fy_start: str, expected_scope: list[str], expected_utpr: list[str]
) -> None:
    res = execute_tool(
        "hk_corridor_pillar2_qdmtt_eval",
        {
            "fiscal_year_start_date": fy_start,
            "preceding_4yr_consolidated_revenues_eur_cents": [75_000_000_000, 75_000_000_000, 0, 0],
            **_base_legs(),
        },
    )
    assert res["in_qdmtt_scope_jurisdictions"] == expected_scope
    assert res["utpr_active_jurisdictions"] == expected_utpr


@pytest.mark.parametrize(
    ("rev_y2_eur_cents", "expected_count"),
    [
        (74_999_999_999, 0),
        (75_000_000_000, 4),
    ],
)
def test_pillar2_eur_750m_2_of_4_cent_cliff(rev_y2_eur_cents: int, expected_count: int) -> None:
    res = execute_tool(
        "hk_corridor_pillar2_qdmtt_eval",
        {
            "fiscal_year_start_date": "2025-01-01",
            "preceding_4yr_consolidated_revenues_eur_cents": [75_000_000_000, rev_y2_eur_cents, 0, 0],
            **_base_legs(),
        },
    )
    assert res["in_qdmtt_scope_count"] == expected_count


def test_pillar2_corridor_http_422_bad_inputs() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        for bad in (
            {
                "fiscal_year_start_date": "2025-01-01",
                "preceding_4yr_consolidated_revenues_eur_cents": [80_000_000_000],
                **_base_legs(),
            },
            {
                "fiscal_year_start_date": "2025-01-01",
                "preceding_4yr_consolidated_revenues_eur_cents": [80_000_000_000, 80_000_000_000, 0, 0],
                **_base_legs(),
                "sg": {
                    "net_globe_income_cents": 1_000_000_000,
                    "adjusted_covered_taxes_cents": 100_000_000,
                    "cbcr_safe_harbour_elected": True,
                },
            },
        ):
            r = client.post("/v1/eval/hk_corridor_pillar2_qdmtt_eval", json=bad)
            assert r.status_code == 422
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
