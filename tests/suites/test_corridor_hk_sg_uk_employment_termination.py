"""Unit tests, boundary sweeps, and HTTP 422 validation for HK-SG-UK employment termination corridor."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool
from hk_rules_mcp.rules.corridor_hk_sg_uk_employment_termination import FACT_FILE, TOOL

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "corridor_hk_sg_uk_employment_termination.json"


def _get_nested(obj: dict[str, Any], path: str) -> Any:
    cur: Any = obj
    for part in path.split("."):
        cur = cur[part]
    return cur


def _base_payload(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "commencement_date": "2025-05-01",
        "termination_date": "2026-06-30",
        "employee_dob": "1990-01-01",
        "terminating_party": "employer",
        "dismissal_reason": "redundancy",
        "hk_termination_monthly_wage_cents": 2250000,
        "uk_weekly_pay_pence": 90000,
    }
    data.update(overrides)
    return data


def test_suite_vectors_match_evaluator() -> None:
    doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 12
    for vec in vectors:
        assert vec["source_type"] == "clean_room_synthetic"
        res = execute_tool(TOOL, vec["input"])
        for key, val in vec["expect"].items():
            assert res[key] == val, f"{vec['id']}: mismatch on {key}: got {res[key]!r}, want {val!r}"
        for path, val in vec.get("expect_nested", {}).items():
            got = _get_nested(res, path)
            assert got == val, f"{vec['id']}: mismatch on {path}: got {got!r}, want {val!r}"
        assert res["fact_provenance"][0]["file"] == FACT_FILE


def test_zero_dead_keys_in_fact_file() -> None:
    facts = json.loads((REPO_ROOT / FACT_FILE).read_text(encoding="utf-8"))
    src = (REPO_ROOT / "hk_rules_mcp" / "rules" / "corridor_hk_sg_uk_employment_termination.py").read_text(
        encoding="utf-8"
    )
    meta_keys = {
        "dataset_id",
        "source_provider",
        "upstream_url",
        "secondary_urls",
        "retrieved_date",
        "coverage_kind",
        "covered_from",
        "covered_until",
    }
    for key in facts:
        if key in meta_keys:
            continue
        assert f'"{key}"' in src, f"Dead facts/ key not referenced by Python evaluator: {key}"


def test_sg_notice_ladder_boundaries_and_monotonicity() -> None:
    cases = [
        ("2026-06-29", 180, 1),
        ("2026-06-30", 181, 1),
        ("2026-07-01", 182, 7),
    ]
    for term_dt, days, want in cases:
        res = execute_tool(TOOL, _base_payload(commencement_date="2026-01-01", termination_date=term_dt))
        assert res["continuous_service_days"] == days
        assert res["sg"]["required_notice_days"] == want

    ladder = []
    for comm_dt in ("2026-01-01", "2025-07-01", "2024-06-30", "2021-06-30", "2016-06-30"):
        res = execute_tool(
            TOOL,
            _base_payload(
                commencement_date=comm_dt,
                termination_date="2026-06-30",
                hk_pre_transition_monthly_wage_cents=2250000,
            ),
        )
        ladder.append(res["sg"]["required_notice_days"])
    assert ladder == sorted(ladder)
    assert ladder[-1] == 28


def test_uk_week_pay_cap_cutoff_sweeps() -> None:
    sweeps = [
        ("2023-04-05", 64300, "tier1_official_vectors", False),
        ("2023-04-06", 64300, "tier3_lean4_proved", True),
        ("2024-04-05", 64300, "tier3_lean4_proved", True),
        ("2024-04-06", 70000, "tier3_lean4_proved", True),
        ("2025-04-05", 70000, "tier3_lean4_proved", True),
        ("2025-04-06", 71900, "tier3_lean4_proved", True),
        ("2026-04-05", 71900, "tier3_lean4_proved", True),
        ("2026-04-06", 75100, "tier3_lean4_proved", True),
        ("2027-04-05", 75100, "tier3_lean4_proved", True),
        ("2027-04-06", 75100, "tier1_official_vectors", False),
    ]
    for term_dt, want_cap, want_tier, want_cov in sweeps:
        res = execute_tool(
            TOOL,
            _base_payload(
                commencement_date="2020-01-01",
                termination_date=term_dt,
                hk_pre_transition_monthly_wage_cents=2250000,
            ),
        )
        assert res["uk"]["week_pay_cap_pence"] == want_cap, term_dt
        assert res["verification_tier"] == want_tier, term_dt
        assert res["schedule_coverage_complete"] is want_cov, term_dt
        if want_tier != "tier3_lean4_proved":
            assert res["lean_theorems"] == []


def test_uk_notice_cap_and_floor_sweep() -> None:
    for years in range(1, 16):
        comm_year = 2026 - years
        res = execute_tool(
            TOOL,
            _base_payload(
                commencement_date=f"{comm_year}-06-01",
                termination_date="2026-05-31",
                employee_dob="1970-01-01",
                hk_pre_transition_monthly_wage_cents=2250000,
                uk_contractual_notice_weeks=0,
            ),
        )
        want = 1 if years < 2 else min(years, 12)
        assert res["uk"]["statutory_notice_weeks"] == want
        assert res["uk"]["effective_notice_weeks"] == want


def test_hk_no_scheme_contributions_steps_down_tier() -> None:
    res = execute_tool(
        TOOL,
        _base_payload(
            commencement_date="2022-01-01",
            termination_date="2026-06-30",
            hk_scheme_contributions_payable=False,
        ),
    )
    assert res["verification_tier"] == "tier1_official_vectors"
    assert res["lean_theorems"] == []


def test_http_422_validation_errors() -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    client = TestClient(app)
    try:
        bad_payloads = [
            _base_payload(commencement_date=" 2025-05-01"),
            _base_payload(termination_date="2026-6-30"),
            _base_payload(employee_dob="2026-01-01"),
            _base_payload(notice_date="2027-01-01"),
            _base_payload(notice_date="2007-07-12", commencement_date="2007-01-01"),
            _base_payload(sg_contractual_notice_days=30),
            _base_payload(sg_has_contractual_notice=True),
            _base_payload(agreed_notice_length=30),
            _base_payload(uk_weekly_pay_pence=-1),
            _base_payload(unknown_field=123),
        ]
        for payload in bad_payloads:
            resp = client.post(f"/v1/eval/{TOOL}", json={"arguments": payload})
            assert resp.status_code == 422, f"Expected 422 for {payload!r}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
