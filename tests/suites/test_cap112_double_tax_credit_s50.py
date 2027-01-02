"""Unit, boundary-sweep, schema, and REST HTTP 422 tests for Cap. 112 s. 50 double taxation relief credits."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool
from hk_rules_mcp.rules import cap112_double_tax_credit_s50 as mod

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = mod.TOOL_NAME
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap112_double_tax_credit_s50.json"
FACT_FILE = REPO_ROOT / "facts" / "cap112_double_tax_credit_s50.json"
PIN_FILE = REPO_ROOT / "facts" / "pins" / "cap112_double_tax_credit_s50.json"


def _eval(payload: dict[str, Any]) -> dict[str, Any]:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        return execute_tool(TOOL, payload)
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_all_vectors_pass_and_have_unique_ids() -> None:
    doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 12
    ids = [v["id"] for v in vectors]
    assert len(ids) == len(set(ids))
    for vec in vectors:
        assert vec["source_type"] == "clean_room_synthetic"
        assert "expect" in vec and "expected" not in vec
        res = _eval(vec["input"])
        assert res["ok"] is True
        assert res["verification_tier"] == "tier3_lean4_proved"
        for k, v in vec["expect"].items():
            assert res[k] == v, f"{vec['id']} key {k}: expected {v!r}, got {res.get(k)!r}"


def test_fact_file_and_pin_clean_room_invariants() -> None:
    raw = FACT_FILE.read_bytes()
    assert b"\r\n" not in raw
    facts = json.loads(raw.decode("utf-8"))
    pin = json.loads(PIN_FILE.read_text(encoding="utf-8"))
    assert pin["file"] == "facts/cap112_double_tax_credit_s50.json"
    assert pin["bytes"] == len(raw)
    assert pin["authority_class"] == "hksar_statute"
    assert pin["content_kind"] == "clean_room_parameters"
    assert len(raw) <= 16384

    def _check_strings(obj: Any) -> None:
        if isinstance(obj, str):
            assert len(obj) <= 300
        elif isinstance(obj, list):
            for item in obj:
                _check_strings(item)
        elif isinstance(obj, dict):
            for val in obj.values():
                _check_strings(val)

    _check_strings(facts)


def test_schema_properties_have_descriptions_and_no_dead_keys() -> None:
    schema = mod.TOOLS[0]["inputSchema"]
    assert schema["additionalProperties"] is False
    for prop_name, prop_def in schema["properties"].items():
        desc = prop_def.get("description")
        assert isinstance(desc, str) and len(desc.strip()) >= 10, f"Missing description on {prop_name}"

    facts = json.loads(FACT_FILE.read_text(encoding="utf-8"))
    src = Path(mod.__file__).read_text(encoding="utf-8")
    for section in ("cutoffs", "limits"):
        for key in facts[section]:
            assert f'"{key}"' in src, f"Dead facts key {section}.{key} not referenced in plugin"
    for key in ("fsie_2023_income_classes", "fsie_2024_added_income_classes"):
        assert f'"{key}"' in src, f"Dead facts key {key} not referenced in plugin"


def test_boundary_sweep_underlying_dividend_10pct() -> None:
    base = {
        "mode": "credit_cap_and_deduction",
        "ya_start_year": 2024,
        "arrangement_type": "non_cdta_fsie_s50aaa",
        "income_class": "dividend",
        "income_date": "2024-05-01",
        "is_hk_resident": True,
        "foreign_tax_paid_cents": 100000,
        "underlying_foreign_tax_cents": 500000,
        "hk_tax_attributable_cents": 1000000,
    }
    r_999 = _eval({**base, "dividend_equity_holding_bps": 999})
    r_1000 = _eval({**base, "dividend_equity_holding_bps": 1000})
    r_1001 = _eval({**base, "dividend_equity_holding_bps": 1001})

    assert r_999["underlying_tax_eligible"] is False
    assert r_999["eligible_underlying_cents"] == 0
    assert r_999["disallowed_underlying_tax_cents"] == 500000
    assert r_999["allowed_tax_credit_cents"] == 100000

    assert r_1000["underlying_tax_eligible"] is True
    assert r_1000["eligible_underlying_cents"] == 500000
    assert r_1000["disallowed_underlying_tax_cents"] == 0
    assert r_1000["allowed_tax_credit_cents"] == 600000

    assert r_1001["underlying_tax_eligible"] is True
    assert r_1001["allowed_tax_credit_cents"] == 600000


def test_boundary_sweep_fsie_and_s50aaad_cutoffs() -> None:
    # 2022-12-31 vs 2023-01-01 (FSIE s. 50AAA commencement)
    r_pre23 = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2022,
            "arrangement_type": "non_cdta_fsie_s50aaa",
            "income_class": "interest",
            "income_date": "2022-12-31",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
        }
    )
    r_on23 = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2022,
            "arrangement_type": "non_cdta_fsie_s50aaa",
            "income_class": "interest",
            "income_date": "2023-01-01",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
        }
    )
    assert r_pre23["credit_eligible"] is False
    assert r_pre23["credit_denied_reason"] == "fsie_pre_2023_commencement"
    assert r_on23["credit_eligible"] is True
    assert r_on23["credit_channel"] == "unilateral_s50aaa_sch54"

    # 2023-12-31 vs 2024-01-01 (expanded disposal gains)
    r_pre24 = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2023,
            "arrangement_type": "non_cdta_fsie_s50aaa",
            "income_class": "ip_disposal_gain",
            "income_date": "2023-12-31",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
        }
    )
    r_on24 = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2023,
            "arrangement_type": "non_cdta_fsie_s50aaa",
            "income_class": "ip_disposal_gain",
            "income_date": "2024-01-01",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
        }
    )
    assert r_pre24["credit_eligible"] is False
    assert r_on24["credit_eligible"] is True
    assert r_on24["regime"] == "non_cdta_fsie_s50aaa_2024_expanded"

    # 2024-12-31 vs 2025-01-01 (s. 50AAAD foreign UTPR / non-qualified DMTT)
    r_pre25 = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2024,
            "arrangement_type": "cdta_s50",
            "income_class": "business_profits",
            "income_date": "2024-12-31",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
            "foreign_top_up_tax_kind": "foreign_utpr",
        }
    )
    r_on25 = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2024,
            "arrangement_type": "cdta_s50",
            "income_class": "business_profits",
            "income_date": "2025-01-01",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
            "foreign_top_up_tax_kind": "foreign_utpr",
        }
    )
    assert r_pre25["s50aaad_in_force"] is False
    assert r_pre25["credit_eligible"] is True
    assert r_on25["s50aaad_in_force"] is True
    assert r_on25["credit_denied_reason"] == "s50aaad_foreign_utpr_denied"
    assert r_on25["allowed_tax_credit_cents"] == 0

    # s. 50AAAD investee dividend QDMTT requires dividend + 10%
    r_qdmtt_ok = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2025,
            "arrangement_type": "cdta_s50",
            "income_class": "dividend",
            "income_date": "2025-07-01",
            "foreign_tax_paid_cents": 100000,
            "dividend_equity_holding_bps": 1000,
            "hk_tax_attributable_cents": 200000,
            "foreign_top_up_tax_kind": "foreign_qdmtt_investee_dividend",
        }
    )
    r_qdmtt_low = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2025,
            "arrangement_type": "cdta_s50",
            "income_class": "dividend",
            "income_date": "2025-07-01",
            "foreign_tax_paid_cents": 100000,
            "dividend_equity_holding_bps": 999,
            "hk_tax_attributable_cents": 200000,
            "foreign_top_up_tax_kind": "foreign_qdmtt_investee_dividend",
        }
    )
    assert r_qdmtt_ok["credit_eligible"] is True
    assert r_qdmtt_low["credit_denied_reason"] == "s50aaad_qdmtt_outside_pe_or_dividend"


def test_boundary_sweep_claim_and_adjustment_deadlines() -> None:
    # s. 50(9) 6y deadline +/- 1 day
    for cdate, timely, rem, over in (
        ("2025-03-30", True, 1, 0),
        ("2025-03-31", True, 0, 0),
        ("2025-04-01", False, 0, 1),
    ):
        res = _eval(
            {
                "mode": "claim_window_s50_9",
                "ya_start_year": 2018,
                "claim_date": cdate,
            }
        )
        assert res["claim_timely"] is timely
        assert res["days_remaining_to_claim"] == rem
        assert res["days_overdue_to_claim"] == over

    # s. 50(9) leap-year 6m post-notice clamping (2023-08-31 + 6m = 2024-02-29)
    r_leap = _eval(
        {
            "mode": "claim_window_s50_9",
            "ya_start_year": 2018,
            "hk_assessment_notice_date": "2024-08-31",
            "claim_date": "2025-02-28",
        }
    )
    assert r_leap["secondary_6m_deadline"] == "2025-02-28"
    assert r_leap["effective_deadline"] == "2025-03-31"
    assert r_leap["deadline_rule_used"] == "primary_6y_post_ya"

    # s. 50AA(5) 3m +/- 1 day and pre-gazette transition note (2018-07-12 vs 2018-07-13)
    for adate, timely, risk in (
        ("2025-04-14", True, False),
        ("2025-04-15", True, False),
        ("2025-04-16", False, True),
    ):
        res = _eval(
            {
                "mode": "foreign_tax_adjustment_s50_10_s50aa_5",
                "ya_start_year": 2022,
                "adjustment_direction": "credit_excessive_foreign_tax_reduced",
                "adjustment_date": "2025-01-15",
                "action_date": adate,
                "excess_relief_cents": 300000,
            }
        )
        assert res["s50aa_5_notice_timely"] is timely
        assert res["s80_2g_offence_risk"] is risk

    r_pre_gz = _eval(
        {
            "mode": "foreign_tax_adjustment_s50_10_s50aa_5",
            "ya_start_year": 2018,
            "adjustment_direction": "credit_excessive_foreign_tax_reduced",
            "adjustment_date": "2018-07-12",
            "action_date": "2018-10-12",
        }
    )
    r_on_gz = _eval(
        {
            "mode": "foreign_tax_adjustment_s50_10_s50aa_5",
            "ya_start_year": 2018,
            "adjustment_direction": "credit_excessive_foreign_tax_reduced",
            "adjustment_date": "2018-07-13",
            "action_date": "2018-10-13",
        }
    )
    assert r_pre_gz["s50aa_5_pre_gazette_transition_note"] is True
    assert r_on_gz["s50aa_5_pre_gazette_transition_note"] is False

    # Pre-2018 excessive relief does not trigger s. 50AA(5)
    r_2017 = _eval(
        {
            "mode": "foreign_tax_adjustment_s50_10_s50aa_5",
            "ya_start_year": 2017,
            "adjustment_direction": "credit_excessive_foreign_tax_reduced",
            "adjustment_date": "2019-01-15",
            "action_date": "2021-01-15",
            "excess_relief_cents": 100000,
        }
    )
    assert r_2017["s50_10_within_window"] is True
    assert r_2017["s50aa_5_notice_required"] is False
    assert r_2017["s80_2g_offence_risk"] is False


def test_conservation_and_scoped_theorems() -> None:
    r1 = _eval(
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2024,
            "arrangement_type": "cdta_s50",
            "income_class": "dividend",
            "income_date": "2024-08-01",
            "is_hk_resident": True,
            "foreign_tax_paid_cents": 900000,
            "underlying_foreign_tax_cents": 700000,
            "dividend_equity_holding_bps": 500,
            "minimized_foreign_tax_cents": 600000,
            "hk_tax_attributable_cents": 500000,
        }
    )
    assert r1["allowed_tax_credit_cents"] + r1["net_hk_tax_payable_cents"] == r1["hk_tax_attributable_cents"]
    assert (
        r1["allowed_tax_credit_cents"]
        + r1["uncredited_excess_foreign_tax_cents"]
        + r1["disallowed_non_minimized_cents"]
        + r1["disallowed_underlying_tax_cents"]
        == r1["foreign_tax_paid_cents"] + r1["underlying_foreign_tax_cents"]
    )
    assert set(r1["lean_theorems"]) == set(mod.MODE1_THEOREMS)

    r2 = _eval({"mode": "claim_window_s50_9", "ya_start_year": 2024, "claim_date": "2026-01-01"})
    assert set(r2["lean_theorems"]) == set(mod.MODE2_THEOREMS)

    r3 = _eval(
        {
            "mode": "foreign_tax_adjustment_s50_10_s50aa_5",
            "ya_start_year": 2024,
            "adjustment_direction": "credit_excessive_foreign_tax_reduced",
            "adjustment_date": "2025-01-01",
            "action_date": "2025-02-01",
        }
    )
    assert set(r3["lean_theorems"]) == set(mod.MODE3_THEOREMS)


def test_rest_http_422_flat_body_validation_and_null_rejection() -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    client = TestClient(app)
    url = f"/v1/eval/{TOOL}"
    try:
        # Good flat call returns 200
        ok_resp = client.post(
            url,
            json={
                "mode": "claim_window_s50_9",
                "ya_start_year": 2024,
                "claim_date": "2026-01-01",
            },
        )
        assert ok_resp.status_code == 200
        assert ok_resp.json()["ok"] is True

        # Bad flat payloads must return HTTP 422
        bad_payloads: list[dict[str, Any]] = [
            # Missing required fields
            {"mode": "claim_window_s50_9"},
            # Float rejected
            {"mode": "claim_window_s50_9", "ya_start_year": 2024.0, "claim_date": "2026-01-01"},
            # Boolean masquerading as int
            {"mode": "claim_window_s50_9", "ya_start_year": True, "claim_date": "2026-01-01"},
            # Leading/trailing whitespace in ISO date
            {"mode": "claim_window_s50_9", "ya_start_year": 2024, "claim_date": " 2026-01-01"},
            {"mode": "claim_window_s50_9", "ya_start_year": 2024, "claim_date": "2026-01-01 "},
            # Non-canonical ISO date
            {"mode": "claim_window_s50_9", "ya_start_year": 2024, "claim_date": "2026-1-1"},
            # Invalid calendar date
            {"mode": "claim_window_s50_9", "ya_start_year": 2024, "claim_date": "2025-02-29"},
            # Non-CDTA general not allowed in claim_window_s50_9
            {
                "mode": "claim_window_s50_9",
                "ya_start_year": 2024,
                "arrangement_type": "non_cdta_general",
                "claim_date": "2026-01-01",
            },
            # Cross-mode key rejected
            {
                "mode": "claim_window_s50_9",
                "ya_start_year": 2024,
                "claim_date": "2026-01-01",
                "foreign_tax_paid_cents": 100,
            },
            # Negative amount rejected
            {
                "mode": "credit_cap_and_deduction",
                "ya_start_year": 2024,
                "arrangement_type": "cdta_s50",
                "income_class": "interest",
                "income_date": "2024-06-01",
                "foreign_tax_paid_cents": -1,
                "hk_tax_attributable_cents": 100,
            },
            # Holding bps > 10000 rejected
            {
                "mode": "credit_cap_and_deduction",
                "ya_start_year": 2024,
                "arrangement_type": "cdta_s50",
                "income_class": "dividend",
                "income_date": "2024-06-01",
                "foreign_tax_paid_cents": 100,
                "dividend_equity_holding_bps": 10001,
                "hk_tax_attributable_cents": 100,
            },
            # Year out of range
            {"mode": "claim_window_s50_9", "ya_start_year": 1899, "claim_date": "2026-01-01"},
            {"mode": "claim_window_s50_9", "ya_start_year": 2101, "claim_date": "2026-01-01"},
        ]

        # Explicit null rejected on every single key in ALL_KEYS
        for key in mod.ALL_KEYS:
            p = {
                "mode": "claim_window_s50_9",
                "ya_start_year": 2024,
                "claim_date": "2026-01-01",
            }
            p[key] = None
            bad_payloads.append(p)

        for payload in bad_payloads:
            resp = client.post(url, json=payload)
            assert resp.status_code == 422, f"Expected 422 for {payload!r}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
