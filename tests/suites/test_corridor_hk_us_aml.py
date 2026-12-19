"""Tests for HK + US Banking AML & Sanctions Corridor (`hk_corridor_aml_sanctions_eval`, Issue #198)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from server.mcp_server import RATE_LIMITER, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "corridor_hk_us_aml.json"


def test_corridor_hk_us_aml_worked_vectors() -> None:
    suite = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    vectors = suite["vectors"]
    assert len(vectors) == 6
    for vec in vectors:
        res = execute_tool(vec["tool"], vec["input"])
        for k, expected_val in vec["expect"].items():
            assert res[k] == expected_val, f"{vec['id']}: field {k!r} got {res[k]!r}, expected {expected_val!r}"


def test_corridor_ubo_retention_ofac_50pct_and_travel_rule_sweeps() -> None:
    # 1. 2499 / 2500 / 2501 bps strict-vs-inclusive UBO asymmetry
    for bps, exp_hk, exp_us in ((2499, 0, 0), (2500, 0, 1), (2501, 1, 1)):
        res = execute_tool(
            "hk_corridor_aml_sanctions_eval",
            {
                "hk": {"assessment_date": "2026-09-15", "equity_holders_bps": [bps, 2000]},
                "us": {"assessment_date": "2026-09-15", "non_us_ubo_bps": [bps, 2000]},
            },
        )
        assert res["hk_equity_ubo_count"] == exp_hk
        assert res["us_fincen_equity_ubo_count"] == exp_us
        assert res["delta_equity_ubo_count"] == exp_us - exp_hk

    # 2. OFAC 50% Rule 4999 vs 5000 vs 5001 bps aggregation
    for sdn2, exp_blocked in ((2499, False), (2500, True), (2501, True)):
        res = execute_tool(
            "hk_corridor_aml_sanctions_eval",
            {
                "hk": {"assessment_date": "2026-09-15", "equity_holders_bps": [2500, sdn2]},
                "us": {
                    "assessment_date": "2026-09-15",
                    "non_us_ubo_bps": [2500, sdn2],
                    "ofac_non_un_sdn_holdings_bps": [2500, sdn2],
                },
            },
        )
        assert res["us_ofac_blocked_by_50pct_rule"] is exp_blocked
        assert res["usd_correspondent_prohibited"] is exp_blocked
        assert res["hk_domestic_un_freeze_triggered"] is False

    # 3. US BSA US$3,000 (299999 vs 300000 USD cents) vs HK$8,000 Travel Rule
    for usd_c, exp_us_tr in ((299_999, False), (300_000, True)):
        res = execute_tool(
            "hk_corridor_aml_sanctions_eval",
            {
                "hk": {
                    "assessment_date": "2026-09-15",
                    "transaction_kind": "wire_transfer",
                    "transaction_amount_cents": 799_999,
                    "is_occasional_transaction": True,
                },
                "us": {"assessment_date": "2026-09-15", "usd_amount_cents": usd_c},
            },
        )
        assert res["hk_travel_rule_triggered"] is False
        assert res["us_travel_rule_triggered"] is exp_us_tr
        assert res["reconciled_travel_rule_required"] is exp_us_tr


def test_corridor_compare_and_audit_draft_sop_gap_detection() -> None:
    cmp_res = execute_tool(
        "hk_rules_compare",
        {
            "scenarios": [
                {
                    "label": "pre_2025_03_12_ofac_5y",
                    "rule_id": "hk_corridor_aml_sanctions_eval",
                    "arguments": {
                        "hk": {"assessment_date": "2025-03-11"},
                        "us": {"assessment_date": "2025-03-11"},
                    },
                },
                {
                    "label": "post_2025_03_12_ofac_10y",
                    "rule_id": "hk_corridor_aml_sanctions_eval",
                    "arguments": {
                        "hk": {"assessment_date": "2025-03-12"},
                        "us": {"assessment_date": "2025-03-12"},
                    },
                },
            ]
        },
    )
    assert cmp_res["scenarios_compared"] == 2
    assert cmp_res["scenarios"][0]["receipt"]["reconciled_retention_years"] == 5
    assert cmp_res["scenarios"][1]["receipt"]["reconciled_retention_years"] == 10

    audit_res = execute_tool(
        "hk_rules_audit_draft",
        {
            "claims": [
                {
                    "claim_id": "stale_5yr_sop_on_usd_account",
                    "rule_id": "hk_corridor_aml_sanctions_eval",
                    "arguments": {
                        "hk": {"assessment_date": "2026-12-19"},
                        "us": {"assessment_date": "2026-12-19", "has_usd_clearing_or_us_nexus": True},
                    },
                    "asserted_field": "reconciled_retention_years",
                    "claimed_value": 5,
                },
                {
                    "claim_id": "verified_10yr_ofac_floor",
                    "rule_id": "hk_corridor_aml_sanctions_eval",
                    "arguments": {
                        "hk": {"assessment_date": "2026-12-19"},
                        "us": {"assessment_date": "2026-12-19", "has_usd_clearing_or_us_nexus": True},
                    },
                    "asserted_field": "reconciled_retention_years",
                    "claimed_value": 10,
                },
            ]
        },
    )
    assert audit_res["all_passed"] is False
    assert audit_res["failed_count"] == 1
    assert audit_res["findings"][0]["actual_value"] == 10


def test_corridor_http_422_validation() -> None:
    RATE_LIMITER.configure(limit_rpm=300)
    try:
        client = TestClient(app)
        valid = {
            "hk": {"assessment_date": "2026-12-19"},
            "us": {"assessment_date": "2026-12-19"},
        }
        assert client.post("/v1/eval/hk_corridor_aml_sanctions_eval", json=valid).status_code == 200

        bad_payloads: list[dict[str, Any]] = [
            {},
            {"hk": {"assessment_date": "2026-12-19"}},
            {"hk": {"assessment_date": "2026-12-19"}, "us": {"assessment_date": "2026-12-19"}, "extra": 1},
            {"hk": {"assessment_date": "2026-12-19"}, "us": {"assessment_date": "2026-12-19", "bad": 1}},
            {
                "hk": {"assessment_date": "2026-11-18"},
                "us": {
                    "assessment_date": "2026-11-18",
                    "us_regulatory_overlay": "fincen_cdd_20261119_nprm_preview",
                },
            },
            {
                "hk": {"assessment_date": "2026-12-19"},
                "us": {"assessment_date": "2026-12-19", "non_us_ubo_bps": [6000], "us_person_ubo_bps": [5000]},
            },
            {
                "hk": {"assessment_date": "2026-12-19"},
                "us": {
                    "assessment_date": "2026-12-19",
                    "ofac_non_un_sdn_holdings_bps": [6000],
                    "un_gazetted_holdings_bps": [5000],
                },
            },
            {
                "hk": {"assessment_date": "2026-12-19"},
                "us": {"assessment_date": "2026-12-19", "usd_amount_cents": 100.5},
            },
        ]
        for bad in bad_payloads:
            resp = client.post("/v1/eval/hk_corridor_aml_sanctions_eval", json=bad)
            assert resp.status_code == 422, f"Expected 422 for {bad!r}, got {resp.status_code}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
