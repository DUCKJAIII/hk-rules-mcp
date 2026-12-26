"""Unit tests, boundary sweeps, ?packs=statutes discovery & HTTP 422 checks for Cap. 362."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from hk_rules_mcp.mcp_server import RATE_LIMITER, TELEMETRY, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap362_tdo_penalties_enforcement.json"
FACTS_PATH = REPO_ROOT / "facts" / "cap362_tdo_penalties_enforcement.json"
PIN_PATH = REPO_ROOT / "facts" / "pins" / "cap362_tdo_penalties_enforcement.json"
RULE_PATH = REPO_ROOT / "hk_rules_mcp" / "rules" / "cap362_tdo_penalties_enforcement.py"


def test_cap362_vectors_and_pin_integrity() -> None:
    raw_bytes = FACTS_PATH.read_bytes()
    pin = json.loads(PIN_PATH.read_text(encoding="utf-8"))
    assert pin["sha256"] == hashlib.sha256(raw_bytes).hexdigest()
    assert pin["bytes"] == len(raw_bytes)
    assert pin["upstream_url"] == "https://www.elegislation.gov.hk/hk/cap362"

    facts = json.loads(raw_bytes.decode("utf-8"))
    assert "covered_until" not in facts
    assert "coverage_kind" not in facts

    doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 8
    seen_ids: set[str] = set()
    for vec in vectors:
        assert vec["id"] not in seen_ids
        seen_ids.add(vec["id"])
        assert vec["source_type"] == "clean_room_synthetic"
        res = execute_tool(vec["tool"], vec["input"])
        assert res["ok"] is True
        assert res["fact_provenance"][0]["file"] == "facts/cap362_tdo_penalties_enforcement.json"
        for k, expected in vec["expect"].items():
            assert res[k] == expected, f"{vec['id']}.{k}: got {res[k]!r}, expected {expected!r}"


def test_cap362_statutes_pack_and_zero_floats() -> None:
    tree = ast.parse(RULE_PATH.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            raise AssertionError(f"Float literal banned in {RULE_PATH}: {node.value!r}")
        if isinstance(node, ast.Import):
            assert all(alias.name != "subprocess" for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            assert node.module != "subprocess"

    RATE_LIMITER.configure(limit_rpm=200)
    TELEMETRY.reset()
    client = TestClient(app)
    try:
        stat_resp = client.post(
            "/mcp?packs=statutes",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        )
        assert stat_resp.status_code == 200
        assert "hk_cap362_tdo_eval" in {t["name"] for t in stat_resp.json()["result"]["tools"]}

        sec_resp = client.post(
            "/mcp?packs=securities",
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )
        assert sec_resp.status_code == 200
        assert "hk_cap362_tdo_eval" not in {t["name"] for t in sec_resp.json()["result"]["tools"]}

        manifest = execute_tool("hk_rules_manifest", {"pack": "statutes"})
        assert "hk_cap362_tdo_eval" in manifest["tools"]
        assert manifest["active_statutory_cutoffs"]["cap362_unfair_trade_practices_commencement"] == "2013-07-19"
        assert manifest["active_statutory_cutoffs"]["cap338_cap336_civil_forum_limits_2018"] == "2018-12-03"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_cap362_commencement_and_conduct_sweep() -> None:
    for conduct in (
        "false_td_goods",
        "false_td_services",
        "misleading_omission",
        "aggressive_practice",
        "bait_advertising",
        "bait_and_switch",
        "wrongly_accepting_payment",
    ):
        pre = execute_tool("hk_cap362_tdo_eval", {"offence_date": "2013-07-18", "conduct_type": conduct})
        on_day = execute_tool("hk_cap362_tdo_eval", {"offence_date": "2013-07-19", "conduct_type": conduct})
        assert pre["fair_trading_regime_in_force"] is False
        assert pre["s36_available"] is False
        assert pre["in_tdo_scope"] is (conduct == "false_td_goods")
        assert on_day["fair_trading_regime_in_force"] is True
        assert on_day["in_tdo_scope"] is True
        assert on_day["s36_available"] is True
        assert on_day["contracting_out_void"] is True


def test_cap362_exclusions_and_regulator_sweep() -> None:
    for exempt in ("cpa", "solicitor", "barrister", "doctor", "dentist", "estate_agent", "other_sch3_exempt"):
        # Sch. 3 does NOT exempt s. 7 (false_td_goods)
        goods_res = execute_tool(
            "hk_cap362_tdo_eval",
            {
                "offence_date": "2025-01-01",
                "conduct_type": "false_td_goods",
                "exempt_person_category": exempt,
            },
        )
        assert goods_res["in_tdo_scope"] is True
        assert goods_res["exclusion_reason"] is None
        assert goods_res["s18_max_fine_cents"] == 10_000_000

        # Sch. 3 DOES exempt s. 7A / ss. 13E-13I (when acting in professional capacity)
        svc_res = execute_tool(
            "hk_cap362_tdo_eval",
            {
                "offence_date": "2025-01-01",
                "conduct_type": "false_td_services",
                "exempt_person_category": exempt,
                "excluded_product_category": "insurance_cap41",
            },
        )
        assert svc_res["in_tdo_scope"] is False
        assert svc_res["exclusion_reason"] == f"sch3_exempt_person:{exempt}"
        assert svc_res["s18_max_fine_cents"] == 0

    # s. 2(4) immovable property is separate from Schedule 4
    s24_res = execute_tool(
        "hk_cap362_tdo_eval",
        {
            "offence_date": "2025-01-01",
            "conduct_type": "false_td_services",
            "excluded_product_category": "immovable_property_s2_4",
        },
    )
    assert s24_res["in_tdo_scope"] is False
    assert s24_res["exclusion_reason"] == "s2_4_immovable_property"

    for prod in ("banking_cap155", "sfc_cap571", "insurance_cap41", "mpf_cap485"):
        res = execute_tool(
            "hk_cap362_tdo_eval",
            {
                "offence_date": "2025-01-01",
                "conduct_type": "false_td_services",
                "excluded_product_category": prod,
            },
        )
        assert res["in_tdo_scope"] is False
        assert res["exclusion_reason"] == f"sch4_excluded_product:{prod}"

    assert execute_tool(
        "hk_cap362_tdo_eval",
        {"offence_date": "2025-01-01", "conduct_type": "misleading_omission", "is_telecom_or_broadcasting_licensee": True},
    )["regulator"] == "OFCA_CA"
    assert execute_tool(
        "hk_cap362_tdo_eval",
        {"offence_date": "2025-01-01", "conduct_type": "misleading_omission", "is_telecom_or_broadcasting_licensee": False},
    )["regulator"] == "CED"
    # Standalone s. 7 goods and out-of-scope practices revert to CED even for telecom/broadcasting licensees
    assert execute_tool(
        "hk_cap362_tdo_eval",
        {"offence_date": "2025-01-01", "conduct_type": "false_td_goods", "is_telecom_or_broadcasting_licensee": True},
    )["regulator"] == "CED"
    assert execute_tool(
        "hk_cap362_tdo_eval",
        {
            "offence_date": "2025-01-01",
            "conduct_type": "misleading_omission",
            "excluded_product_category": "banking_cap155",
            "is_telecom_or_broadcasting_licensee": True,
        },
    )["regulator"] == "CED"
    # Pre-2013-07-19 Part IIIB (s. 30L/30M/30N) was not yet in force
    pre_s30l = execute_tool(
        "hk_cap362_tdo_eval",
        {"offence_date": "2013-07-18", "conduct_type": "false_td_goods", "undertaking_accepted_s30l": True},
    )
    assert pre_s30l["in_tdo_scope"] is True
    assert pre_s30l["s30l_civil_undertaking_accepted"] is True
    assert pre_s30l["s30l_precludes_prosecution"] is False


def test_cap362_s19_and_s36_boundary_sweeps() -> None:
    # s. 19 dual-arm boundary sweep (offence + 3y vs discovery + 1y, day -1 / day / day +1)
    for pros_date, expected_barred in (
        ("2025-06-14", False),
        ("2025-06-15", False),
        ("2025-06-16", True),
    ):
        res = execute_tool(
            "hk_cap362_tdo_eval",
            {
                "offence_date": "2024-03-01",
                "conduct_type": "aggressive_practice",
                "discovery_date": "2024-06-15",
                "prosecution_date": pros_date,
            },
        )
        assert res["s19_prosecution_deadline"] == "2025-06-15"
        assert res["prosecution_time_barred"] is expected_barred

    # s. 36 forum cliffs: pre-2018-12-03 (HK$50k / HK$1M) and post-2018-12-03 (HK$75k / HK$3M)
    for loss_cents, expected_forum in (
        (0, "SCT"),
        (4_999_999, "SCT"),
        (5_000_000, "SCT"),
        (5_000_001, "DC"),
        (99_999_999, "DC"),
        (100_000_000, "DC"),
        (100_000_001, "CFI"),
    ):
        res = execute_tool(
            "hk_cap362_tdo_eval",
            {
                "offence_date": "2017-01-01",
                "conduct_type": "misleading_omission",
                "civil_claim_loss_cents": loss_cents,
                "civil_filing_date": "2018-12-02",
            },
        )
        assert res["civil_forum_hint"] == expected_forum

    for loss_cents, expected_forum in (
        (0, "SCT"),
        (7_499_999, "SCT"),
        (7_500_000, "SCT"),
        (7_500_001, "DC"),
        (299_999_999, "DC"),
        (300_000_000, "DC"),
        (300_000_001, "CFI"),
    ):
        res = execute_tool(
            "hk_cap362_tdo_eval",
            {
                "offence_date": "2017-01-01",
                "conduct_type": "misleading_omission",
                "civil_claim_loss_cents": loss_cents,
                "civil_filing_date": "2018-12-03",
            },
        )
        assert res["civil_forum_hint"] == expected_forum

    # s. 36 6-year limitation cliff (day -1 / day / day +1)
    for filing_date, expected_barred in (
        ("2026-02-27", False),
        ("2026-02-28", False),
        ("2026-03-01", True),
    ):
        res = execute_tool(
            "hk_cap362_tdo_eval",
            {
                "offence_date": "2020-02-29",
                "conduct_type": "false_td_services",
                "civil_filing_date": filing_date,
            },
        )
        assert res["s36_civil_limitation_deadline"] == "2026-02-28"
        assert res["civil_time_barred"] is expected_barred


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"conduct_type": "false_td_goods"},
        {"offence_date": "2025-01-01"},
        {"offence_date": "1981-03-31", "conduct_type": "false_td_goods"},
        {"offence_date": "2100-01-01", "conduct_type": "false_td_goods"},
        {"offence_date": " 2025-01-01", "conduct_type": "false_td_goods"},
        {"offence_date": "2025-01-01 ", "conduct_type": "false_td_goods"},
        {"offence_date": "2025-01-01\n", "conduct_type": "false_td_goods"},
        {"offence_date": "2025-1-1", "conduct_type": "false_td_goods"},
        {"offence_date": "2025-02-29", "conduct_type": "false_td_goods"},
        {"offence_date": "2025-01-01", "conduct_type": "bogus"},
        {"offence_date": "2025-01-01", "conduct_type": "false_td_goods", "exempt_person_category": "invalid"},
        {"offence_date": "2025-01-01", "conduct_type": "false_td_goods", "excluded_product_category": "invalid"},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "discovery_date": "2025-04-30"},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "prosecution_date": "2025-04-30"},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "civil_accrual_date": "2025-04-30"},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "civil_accrual_date": "2025-06-01", "civil_filing_date": "2025-05-31"},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "civil_claim_loss_cents": -1},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "civil_claim_loss_cents": 10_000_000_000_001},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "civil_claim_loss_cents": True},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "conviction_mode": "felony"},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "is_telecom_or_broadcasting_licensee": "yes"},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "discovery_date": None},
        {"offence_date": "2025-05-01", "conduct_type": "false_td_goods", "extra_field": 1},
    ],
)
def test_cap362_http_422_bad_inputs(bad_payload: dict[str, object]) -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    TELEMETRY.reset()
    client = TestClient(app)
    try:
        resp = client.post("/v1/eval/hk_cap362_tdo_eval", json=bad_payload)
        assert resp.status_code == 422, f"Expected 422 for {bad_payload!r}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
