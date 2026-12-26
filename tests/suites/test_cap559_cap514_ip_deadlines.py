"""Unit, boundary-sweep, and HTTP 422 tests for Cap. 559 Trade Marks & Cap. 514 Patents."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool

ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap559_cap514_ip_eval"
FACT_PATH = ROOT / "facts" / "cap559_cap514_ip_deadlines.json"
PIN_PATH = ROOT / "facts" / "pins" / "cap559_cap514_ip_deadlines.json"
VECTORS_PATH = ROOT / "vectors" / "suites" / "cap559_cap514_ip_deadlines.json"
RULE_PATH = ROOT / "hk_rules_mcp" / "rules" / "cap559_cap514_ip_deadlines.py"


def test_fact_pin_and_clean_room_invariants() -> None:
    raw = FACT_PATH.read_bytes()
    pin = json.loads(PIN_PATH.read_text(encoding="utf-8"))
    assert pin["sha256"] == hashlib.sha256(raw).hexdigest()
    assert pin["bytes"] == len(raw)
    assert pin["upstream_url"].startswith("https://")
    facts = json.loads(raw.decode("utf-8"))
    assert "covered_until" not in facts
    assert "coverage_kind" not in facts

    # Zero floats and no subprocess in rule plugin
    tree = ast.parse(RULE_PATH.read_text(encoding="utf-8"), filename=str(RULE_PATH))
    for node in ast.walk(tree):
        assert not (isinstance(node, ast.Constant) and isinstance(node.value, float))
        assert not (isinstance(node, ast.Name) and node.id == "float")
        if isinstance(node, ast.Import):
            assert all(alias.name != "subprocess" for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            assert node.module != "subprocess"


def test_all_suite_vectors() -> None:
    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    assert len(vectors) >= 8
    for v in vectors:
        assert v["source_type"] == "clean_room_synthetic"
        res = execute_tool(v["tool"], v["input"])
        assert res["ok"] is True
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert res["lean_theorems"]
        for key, expected in v["expect"].items():
            assert res[key] == expected, f"{v['id']}: {key} expected {expected!r}, got {res[key]!r}"


def test_trademark_renewal_boundary_sweep() -> None:
    # Filing 2016-03-15 -> open 2025-09-15, expiry 2026-03-15, grace 2026-09-15, restore 2027-03-15
    cases = [
        ("2025-09-14", "too_early", 0, 0, 0),
        ("2025-09-15", "on_time", 267_000, 0, 267_000),
        ("2026-03-15", "on_time", 267_000, 0, 267_000),
        ("2026-03-16", "late_grace", 267_000, 50_000, 317_000),
        ("2026-09-15", "late_grace", 267_000, 50_000, 317_000),
        ("2026-09-16", "restoration_window", 400_000, 0, 400_000),
        ("2027-03-15", "restoration_window", 400_000, 0, 400_000),
        ("2027-03-16", "removed_irrecoverable", 0, 0, 0),
    ]
    for action_date, exp_status, exp_base, exp_sur, exp_tot in cases:
        res = execute_tool(
            TOOL,
            {
                "mode": "trademark_renewal",
                "filing_date": "2016-03-15",
                "action_date": action_date,
            },
        )
        assert res["status"] == exp_status, action_date
        assert res["base_fee_cents"] == exp_base
        assert res["surcharge_cents"] == exp_sur
        assert res["total_fee_cents"] == exp_tot

    # Multi-class monotonicity and cycle 2 (20 years)
    prev = 0
    for cc in (1, 2, 5, 45):
        res = execute_tool(
            TOOL,
            {
                "mode": "trademark_renewal",
                "filing_date": "2006-03-15",
                "action_date": "2026-03-15",
                "class_count": cc,
                "renewal_cycle": 2,
            },
        )
        assert res["expiry_date"] == "2026-03-15"
        assert res["total_fee_cents"] == 267_000 + (cc - 1) * 134_000
        assert res["total_fee_cents"] > prev
        prev = res["total_fee_cents"]


def test_trademark_deadlines_boundary_sweep() -> None:
    # Opposition 3m (2026-04-10) and +2m extension (2026-06-10)
    assert execute_tool(
        TOOL,
        {"mode": "trademark_deadlines", "deadline_kind": "opposition", "anchor_date": "2026-01-10", "action_date": "2026-04-10"},
    )["status"] == "timely"
    assert execute_tool(
        TOOL,
        {"mode": "trademark_deadlines", "deadline_kind": "opposition", "anchor_date": "2026-01-10", "action_date": "2026-04-11"},
    )["status"] == "out_of_time"
    assert execute_tool(
        TOOL,
        {
            "mode": "trademark_deadlines",
            "deadline_kind": "opposition",
            "anchor_date": "2026-01-10",
            "action_date": "2026-06-10",
            "extension_granted": True,
        },
    )["status"] == "timely"
    assert execute_tool(
        TOOL,
        {
            "mode": "trademark_deadlines",
            "deadline_kind": "opposition",
            "anchor_date": "2026-01-10",
            "action_date": "2026-06-11",
            "extension_granted": True,
        },
    )["status"] == "out_of_time"

    # Non-use revocation 3y boundary
    assert execute_tool(
        TOOL,
        {"mode": "trademark_deadlines", "deadline_kind": "non_use_revocation", "anchor_date": "2023-05-01", "action_date": "2026-05-01"},
    )["status"] == "protected_non_use_window"
    assert execute_tool(
        TOOL,
        {"mode": "trademark_deadlines", "deadline_kind": "non_use_revocation", "anchor_date": "2023-05-01", "action_date": "2026-05-02"},
    )["status"] == "revocation_eligible"

    # Paris priority 6m month-end clamping
    assert execute_tool(
        TOOL,
        {"mode": "trademark_deadlines", "deadline_kind": "paris_priority", "anchor_date": "2026-01-31", "action_date": "2026-07-31"},
    )["status"] == "priority_valid"
    assert execute_tool(
        TOOL,
        {"mode": "trademark_deadlines", "deadline_kind": "paris_priority", "anchor_date": "2026-01-31", "action_date": "2026-08-01"},
    )["status"] == "priority_lost"


def test_patent_renewal_bands_and_boundaries() -> None:
    # Standard patent fee bands across years 4..20
    expected_fees = {
        4: 45_000,
        10: 45_000,
        11: 62_000,
        15: 62_000,
        16: 85_000,
        20: 85_000,
    }
    for yr, fee in expected_fees.items():
        due_year = 2010 + (yr - 1)
        res = execute_tool(
            TOOL,
            {
                "mode": "patent_renewal",
                "patent_kind": "standard",
                "filing_date": "2010-06-01",
                "action_date": f"{due_year}-06-01",
                "renewal_year": yr,
            },
        )
        assert res["status"] == "on_time"
        assert res["base_fee_cents"] == fee
        assert res["total_fee_cents"] == fee

    # Standard year 4 window sweep (filing 2023-06-01 -> open 2026-03-01, due 2026-06-01, grace 2026-12-01, restore 2027-12-01)
    for act, exp_status, exp_tot in [
        ("2026-02-28", "too_early", 0),
        ("2026-03-01", "on_time", 45_000),
        ("2026-06-01", "on_time", 45_000),
        ("2026-06-02", "late_grace", 72_000),
        ("2026-12-01", "late_grace", 72_000),
        ("2026-12-02", "restoration_window", 112_500),
        ("2027-12-01", "restoration_window", 112_500),
        ("2027-12-02", "lapsed_irrecoverable", 0),
    ]:
        res = execute_tool(
            TOOL,
            {
                "mode": "patent_renewal",
                "patent_kind": "standard",
                "filing_date": "2023-06-01",
                "action_date": act,
                "renewal_year": 4,
            },
        )
        assert res["status"] == exp_status, act
        assert res["total_fee_cents"] == exp_tot, act

    # Short-term patent window sweep (filing 2022-05-10 -> due 2026-05-10, grace 2026-11-10, restore 2027-11-10)
    for act, exp_status, exp_tot in [
        ("2026-02-09", "too_early", 0),
        ("2026-02-10", "on_time", 108_000),
        ("2026-05-10", "on_time", 108_000),
        ("2026-05-11", "late_grace", 135_000),
        ("2026-11-10", "late_grace", 135_000),
        ("2026-11-11", "restoration_window", 175_500),
        ("2027-11-10", "restoration_window", 175_500),
        ("2027-11-11", "lapsed_irrecoverable", 0),
    ]:
        res = execute_tool(
            TOOL,
            {
                "mode": "patent_renewal",
                "patent_kind": "short_term",
                "filing_date": "2022-05-10",
                "action_date": act,
            },
        )
        assert res["status"] == exp_status, act
        assert res["total_fee_cents"] == exp_tot, act


def test_patent_deadlines_boundaries() -> None:
    # Request to record (6m)
    assert execute_tool(
        TOOL,
        {"mode": "patent_deadlines", "deadline_kind": "request_to_record", "anchor_date": "2026-01-15", "action_date": "2026-07-15"},
    )["status"] == "timely"
    assert execute_tool(
        TOOL,
        {"mode": "patent_deadlines", "deadline_kind": "request_to_record", "anchor_date": "2026-01-15", "action_date": "2026-07-16"},
    )["status"] == "out_of_time"

    # Stage 2 grant uses later of anchor & secondary_anchor (either order)
    res_a = execute_tool(
        TOOL,
        {
            "mode": "patent_deadlines",
            "deadline_kind": "request_for_registration_grant",
            "anchor_date": "2026-01-10",
            "secondary_anchor_date": "2026-03-10",
            "action_date": "2026-09-10",
        },
    )
    res_b = execute_tool(
        TOOL,
        {
            "mode": "patent_deadlines",
            "deadline_kind": "request_for_registration_grant",
            "anchor_date": "2026-03-10",
            "secondary_anchor_date": "2026-01-10",
            "action_date": "2026-02-01",
        },
    )
    assert res_a["effective_anchor_date"] == "2026-03-10"
    assert res_a["status"] == "timely"
    assert res_b["effective_anchor_date"] == "2026-03-10"
    assert res_b["status"] == "timely"

    # Paris priority 12m leap-day clamping
    assert execute_tool(
        TOOL,
        {"mode": "patent_deadlines", "deadline_kind": "paris_priority", "anchor_date": "2024-02-29", "action_date": "2025-02-28"},
    )["status"] == "priority_valid"
    assert execute_tool(
        TOOL,
        {"mode": "patent_deadlines", "deadline_kind": "paris_priority", "anchor_date": "2024-02-29", "action_date": "2025-03-01"},
    )["status"] == "priority_lost"


def test_http_422_bad_inputs() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        bad_payloads = [
            {"mode": "invalid"},
            {"mode": "trademark_renewal", "filing_date": "2026-05-01", "action_date": "2026-04-30"},
            {"mode": "trademark_renewal", "filing_date": "2026-01-01", "action_date": "2026-02-01", "class_count": 46},
            {"mode": "trademark_renewal", "filing_date": "2026-01-01", "action_date": "2026-02-01", "renewal_cycle": 0},
            {"mode": "trademark_renewal", "filing_date": "2026-01-01", "action_date": "2026-02-01", "patent_kind": "standard"},
            {"mode": "trademark_deadlines", "deadline_kind": "paris_priority", "anchor_date": "2026-01-01", "action_date": "2026-02-01", "extension_granted": True},
            {"mode": "patent_renewal", "patent_kind": "standard", "filing_date": "2020-01-01", "action_date": "2025-01-01"},
            {"mode": "patent_renewal", "patent_kind": "standard", "filing_date": "2020-01-01", "action_date": "2025-01-01", "renewal_year": 3},
            {"mode": "patent_renewal", "patent_kind": "short_term", "filing_date": "2020-01-01", "action_date": "2025-01-01", "renewal_year": 6},
            {"mode": "patent_deadlines", "deadline_kind": "paris_priority", "anchor_date": "2026-01-01", "secondary_anchor_date": "2026-02-01", "action_date": "2026-03-01"},
            {"mode": "patent_deadlines", "deadline_kind": "request_to_record", "anchor_date": "2026-02-01", "action_date": "2026-01-31"},
        ]
        for payload in bad_payloads:
            resp = client.post(f"/v1/eval/{TOOL}", json=payload)
            assert resp.status_code == 422, f"Expected 422 for {payload}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
