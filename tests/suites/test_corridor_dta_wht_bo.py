"""Boundary sweeps, SAT PN 9 BO cliffs, HK-SG no-CDTA traps, FSIE/s.13(8) gates, and HTTP 422 validation for DTA corridor."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool


def test_dta_corridor_accounting_pack_discovery_and_tier3_hk_delegation() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        resp = client.post("/mcp?packs=accounting", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert resp.status_code == 200
        names = {t["name"] for t in resp.json()["result"]["tools"]}
        assert "hk_corridor_dta_wht_eval" in names

        res = execute_tool(
            "hk_corridor_dta_wht_eval",
            {
                "payment_date": "2026-07-01",
                "source_jurisdiction": "HK",
                "income_type": "royalty",
                "gross_payment_cents": 1_000_000_000,
                "hk_non_resident_two_tier_elected": True,
            },
        )
        assert res["verification_tier"] == "tier2_boundary_swept"
        assert "lean_theorems" not in res
        assert res["hk_sg_comprehensive_dta_in_force"] is False
        hk_dom = res["per_jurisdiction"]["HK_DOMESTIC_PROFITS_TAX"]
        assert hk_dom["verification_tier"] == "tier3_lean4_proved"
        assert "HKRules.Rules.IRD.Tax2026.corp_profits_two_tier_le_flat" in hk_dom["lean_theorems"]
        # 30% of HK$10M = HK$3M deemed profits -> two-tier: 8.25% on HK$2M (HK$165k) + 16.5% on HK$1M (HK$165k) = HK$330k
        assert hk_dom["assessable_profits_cents"] == 300_000_000
        assert hk_dom["tax_payable_cents"] == 33_000_000
        assert res["per_jurisdiction"]["SG"]["comprehensive_dta_in_force"] is False
        assert res["per_jurisdiction"]["SG"]["effective_source_wht_cents"] == 33_000_000
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


@pytest.mark.parametrize(
    ("equity_bps", "months_prior", "app_type", "expected_wht_bps"),
    [
        (2499, 24, "unlisted_company", 1000),
        (2500, 11, "unlisted_company", 1000),
        (2500, 12, "individual", 1000),
        (2500, 12, "unlisted_company", 500),
    ],
)
def test_cn_dividend_25pct_12m_and_corporate_holder_cliffs(
    equity_bps: int, months_prior: int, app_type: str, expected_wht_bps: int
) -> None:
    res = execute_tool(
        "hk_corridor_dta_wht_eval",
        {
            "payment_date": "2026-06-01",
            "source_jurisdiction": "CN",
            "income_type": "dividend",
            "gross_payment_cents": 100_000_000,
            "hk_route": {
                "applicant_type": app_type,
                "direct_equity_holding_bps": equity_bps,
                "continuous_holding_months_prior": months_prior,
            },
        },
    )
    assert res["per_jurisdiction"]["HK"]["effective_source_wht_floor_bps"] == expected_wht_bps


@pytest.mark.parametrize(
    ("income_type", "wholly_listed", "same_jur_bo", "conduit_50", "expected_bo", "expected_wht_bps"),
    [
        ("dividend", True, False, True, True, 500),
        ("royalty", True, False, False, False, 1000),
        ("dividend", False, True, True, True, 500),
        ("royalty", False, True, False, False, 1000),
    ],
)
def test_sat_pn9_safe_harbour_and_lookthrough_apply_strictly_to_dividends(
    income_type: str,
    wholly_listed: bool,
    same_jur_bo: bool,
    conduit_50: bool,
    expected_bo: bool,
    expected_wht_bps: int,
) -> None:
    res = execute_tool(
        "hk_corridor_dta_wht_eval",
        {
            "payment_date": "2026-08-01",
            "source_jurisdiction": "CN",
            "income_type": income_type,
            "gross_payment_cents": 100_000_000,
            "hk_route": {
                "has_substantive_operating_activities": False,
                "obligated_to_distribute_50pct_within_12m": conduit_50,
                "wholly_owned_by_same_jurisdiction_listed_or_gov": wholly_listed,
                "same_jurisdiction_100pct_bo_parent": same_jur_bo,
            },
        },
    )
    hk_leg = res["per_jurisdiction"]["HK"]
    assert hk_leg["beneficial_owner_qualified"] is expected_bo
    assert hk_leg["effective_source_wht_floor_bps"] == expected_wht_bps


@pytest.mark.parametrize(
    ("pay_date", "expected_hk_aircraft_bps"),
    [
        ("2015-12-28", 700),
        ("2015-12-29", 500),
    ],
)
def test_cn_hk_fourth_protocol_aircraft_ship_5pct_commencement_cliff(
    pay_date: str, expected_hk_aircraft_bps: int
) -> None:
    res = execute_tool(
        "hk_corridor_dta_wht_eval",
        {
            "payment_date": pay_date,
            "source_jurisdiction": "CN",
            "income_type": "royalty",
            "royalty_category": "aircraft_or_ship_leasing",
            "gross_payment_cents": 100_000_000,
        },
    )
    assert res["per_jurisdiction"]["HK"]["effective_source_wht_floor_bps"] == expected_hk_aircraft_bps
    assert res["per_jurisdiction"]["SG"]["effective_source_wht_floor_bps"] == 600


@pytest.mark.parametrize(
    ("pay_date", "headline_bps", "equity_bps", "expected_hk_exempt", "expected_sg_exempt"),
    [
        ("2022-12-31", 1000, 100, True, False),
        ("2023-01-01", 1499, 10000, False, False),
        ("2023-01-01", 1500, 500, True, True),
        ("2023-01-01", 1500, 499, False, True),
    ],
)
def test_hk_fsie_part4aa_and_sg_s13_8_headline_and_participation_cliffs(
    pay_date: str,
    headline_bps: int,
    equity_bps: int,
    expected_hk_exempt: bool,
    expected_sg_exempt: bool,
) -> None:
    res = execute_tool(
        "hk_corridor_dta_wht_eval",
        {
            "payment_date": pay_date,
            "source_jurisdiction": "CN",
            "income_type": "dividend",
            "gross_payment_cents": 100_000_000,
            "source_headline_cit_rate_bps": headline_bps,
            "hk_route": {
                "is_mne_entity": True,
                "meets_fsie_economic_substance": False,
                "direct_equity_holding_bps": equity_bps,
                "continuous_holding_months_prior": 12,
            },
            "sg_route": {
                "remitted_or_received_in_destination": True,
            },
        },
    )
    assert res["per_jurisdiction"]["HK"]["destination_inbound_exempt"] is expected_hk_exempt
    assert res["per_jurisdiction"]["SG"]["destination_inbound_exempt"] is expected_sg_exempt


def test_dta_corridor_reconciles_through_tier3_claim_audit() -> None:
    args = {
        "payment_date": "2026-11-01",
        "source_jurisdiction": "HK",
        "income_type": "royalty",
        "gross_payment_cents": 1_000_000_000,
        "hk_payer_associated_with_recipient": True,
        "hk_ip_previously_owned_in_hk": True,
        "sg_route": {"remitted_or_received_in_destination": False},
    }
    audit = execute_tool(
        "hk_rules_audit_draft",
        {
            "claims": [
                {
                    "claim_id": "hk_to_sg_s21a_100pct_no_cdta_1650bps",
                    "rule_id": "hk_corridor_dta_wht_eval",
                    "arguments": args,
                    "asserted_field": "per_jurisdiction.SG.effective_source_wht_cents",
                    "claimed_value": 1_650_000,
                    "value_scale": 100,
                },
                {
                    "claim_id": "hk_to_cn_s21a_capped_at_700bps_by_cdta",
                    "rule_id": "hk_corridor_dta_wht_eval",
                    "arguments": args,
                    "asserted_field": "per_jurisdiction.CN.effective_source_wht_cents",
                    "claimed_value": 700_000,
                    "value_scale": 100,
                },
            ]
        },
    )
    assert audit["ok"] is True
    assert audit["all_passed"] is True
    assert audit["total_abs_drift_cents"] == 0
    assert "HKRules.Kernel.ClaimAudit.whole_hkd_scale100_exact_iff" in audit["lean_theorems"]


def test_dta_corridor_http_422_bad_inputs() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        for bad in (
            {
                "payment_date": "2007-12-31",
                "source_jurisdiction": "CN",
                "income_type": "dividend",
                "gross_payment_cents": 100_000,
            },
            {
                "payment_date": "2026-06-01",
                "source_jurisdiction": "CN",
                "income_type": "dividend",
                "gross_payment_cents": -1,
            },
            {
                "payment_date": "2026-06-01",
                "source_jurisdiction": "CN",
                "income_type": "dividend",
                "gross_payment_cents": 100_000,
                "unknown_flag": True,
            },
            {
                "payment_date": "2026-06-01",
                "source_jurisdiction": "CN",
                "income_type": "dividend",
                "gross_payment_cents": 100_000,
                "hk_route": {"unknown_nested": 1},
            },
        ):
            r = client.post("/v1/eval/hk_corridor_dta_wht_eval", json=bad)
            assert r.status_code == 422
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_corridor_dta_wht_roadmap_cap581_and_horizon_and_null_guards() -> None:
    import json as _json
    from pathlib import Path as _Path
    rm = _json.loads((_Path(__file__).resolve().parents[2] / "roadmap.json").read_text(encoding="utf-8"))
    dps = next(ch for ch in rm["modules"] if ch["id"] == 'cap581_dps')
    assert dps["title_zh"].startswith("第 581 章")

    future = execute_tool(
        "hk_corridor_dta_wht_eval",
        {
            "payment_date": "2028-06-01",
            "source_jurisdiction": "CN",
            "income_type": "dividend",
            "gross_payment_cents": 100_000_000,
        },
    )
    assert future["verification_tier"] == "tier1_official_vectors"
    assert "2027-03-31" in future["stale_weight_warning"]

    with pytest.raises(ValueError, match="cannot be null"):
        execute_tool(
            "hk_corridor_dta_wht_eval",
            {
                "payment_date": "2026-06-01",
                "source_jurisdiction": "CN",
                "income_type": "dividend",
                "gross_payment_cents": 100_000_000,
                "hk_route": None,
            },
        )
