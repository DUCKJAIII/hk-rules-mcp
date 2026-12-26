"""Unit, boundary-sweep, HTTP 422, and pin-integrity tests for Cap. 41, Cap. 41R & Cap. 41U RBC (#369)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool  # noqa: E402
from hk_rules_mcp.rules.cap41_rbc_intermediary_gates import (  # noqa: E402
    LEAN_THEOREMS,
    MAX_AMOUNT_CENTS,
    MAX_CPD_TENTHS,
    MAX_DAYS,
    MAX_MONTHS,
)

TOOL = "hk_cap41_rbc_intermediary_eval"


def _base(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "assessment_date": "2024-07-01",
        "insurer_category": "general",
        "paid_up_capital_cents": 1_000_000_000,
        "capital_base_cents": 5_000_000_000,
        "pca_cents": 5_000_000_000,
        "tier2_capital_cents": 2_500_000_000,
        "licence_duration_months": 36,
        "renewal_days_before_expiry": 45,
        "cpd_non_elearning_hours_tenths": 150,
        "cpd_elearning_hours_tenths": 0,
        "cpd_ethics_hours_tenths": 30,
        "misconduct_alleged": False,
        "profit_or_loss_avoided_cents": 0,
    }
    payload.update(overrides)
    return payload


def test_cap41_vectors_and_pin_integrity() -> None:
    vec_doc = json.loads(
        (REPO_ROOT / "vectors" / "suites" / "cap41_rbc_intermediary_gates.json").read_text(encoding="utf-8")
    )
    vectors = vec_doc["vectors"]
    assert len(vectors) >= 11
    seen_ids: set[str] = set()
    for vec in vectors:
        assert vec["id"] not in seen_ids
        seen_ids.add(vec["id"])
        assert vec["source_type"] == "clean_room_synthetic"
        res = execute_tool(vec["tool"], vec["input"])
        for key, expected in vec["expect"].items():
            assert res[key] == expected, (vec["id"], key, res[key], expected)
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert res["lean_theorems"] == list(LEAN_THEOREMS)
        assert set(res["lean_theorem_kinds"].values()) == {"general_property"}

    pin = json.loads((REPO_ROOT / "facts" / "pins" / "cap41_rbc_intermediary_gates.json").read_text(encoding="utf-8"))
    assert pin["authority_class"] == "hksar_statute"
    assert pin["content_kind"] == "clean_room_parameters"
    assert pin["upstream_url"].startswith("https://")
    fact = json.loads((REPO_ROOT / "facts" / "cap41_rbc_intermediary_gates.json").read_text(encoding="utf-8"))
    assert "covered_until" not in fact
    assert "coverage_kind" not in fact
    assert "secondary_urls" in fact
    assert any("cap41U" in u for u in fact["secondary_urls"])
    assert any("ia.org.hk" in u for u in fact["secondary_urls"])


@pytest.mark.parametrize(
    ("category", "date", "expected_in_force", "expected_applicable", "expected_regime"),
    [
        ("general", "2024-06-30", False, False, "cap41_pre_rbc_statutory"),
        ("general", "2024-07-01", True, True, "cap41r_rbc_2024"),
        ("general", "2024-07-02", True, True, "cap41r_rbc_2024"),
        ("captive", "2024-06-30", False, False, "cap41_pre_rbc_statutory"),
        ("captive", "2024-07-01", True, False, "cap41u_captive"),
        ("marine", "2024-06-30", False, False, "cap41_pre_rbc_statutory"),
        ("marine", "2024-07-01", True, False, "cap41u_marine"),
    ],
)
def test_cap41_rbc_and_cap41u_commencement_boundary_sweep(
    category: str, date: str, expected_in_force: bool, expected_applicable: bool, expected_regime: str
) -> None:
    res = execute_tool(TOOL, _base(insurer_category=category, assessment_date=date))
    assert res["rbc_in_force"] is expected_in_force
    assert res["rbc_applicable"] is expected_applicable
    assert res["capital_regime"] == expected_regime


@pytest.mark.parametrize(
    ("category", "floor_cents"),
    [
        ("general", 1_000_000_000),
        ("long_term", 1_000_000_000),
        ("composite", 2_000_000_000),
        ("statutory", 2_000_000_000),
        ("captive", 200_000_000),
        ("marine", 200_000_000),
    ],
)
def test_cap41_paid_up_capital_floor_sweep(category: str, floor_cents: int) -> None:
    below = execute_tool(TOOL, _base(insurer_category=category, paid_up_capital_cents=floor_cents - 1))
    assert below["required_paid_up_capital_cents"] == floor_cents
    assert below["paid_up_capital_compliant"] is False
    assert below["paid_up_capital_shortfall_cents"] == 1
    assert below["insurer_capital_compliant"] is False

    exact = execute_tool(TOOL, _base(insurer_category=category, paid_up_capital_cents=floor_cents))
    assert exact["paid_up_capital_compliant"] is True
    assert exact["paid_up_capital_shortfall_cents"] == 0
    assert exact["insurer_capital_compliant"] is True

    above = execute_tool(TOOL, _base(insurer_category=category, paid_up_capital_cents=floor_cents + 1))
    assert above["paid_up_capital_compliant"] is True
    assert above["insurer_capital_compliant"] is True


def test_cap41r_pca_mca_floor_and_tier2_sweeps() -> None:
    pca = 5_000_000_001
    mca = 2_500_000_001
    for base, level, mca_ok, pca_ok in [
        (mca - 1, "below_mca_critical", False, False),
        (mca, "below_pca_supervisory", True, False),
        (pca - 1, "below_pca_supervisory", True, False),
        (pca, "above_all_controls", True, True),
    ]:
        res = execute_tool(TOOL, _base(capital_base_cents=base, pca_cents=pca))
        assert res["mca_cents"] == mca
        assert res["mca_compliant"] is mca_ok
        assert res["pca_compliant"] is pca_ok
        assert res["rbc_intervention_level"] == level

    for base, expected_ok, expected_level in [
        (1_999_999_999, False, "below_r5_floor"),
        (2_000_000_000, True, "above_all_controls"),
        (2_000_000_001, True, "above_all_controls"),
    ]:
        res = execute_tool(TOOL, _base(capital_base_cents=base, pca_cents=1_000_000_000, tier2_capital_cents=0))
        assert res["rbc_floor_compliant"] is expected_ok
        assert res["rbc_intervention_level"] == expected_level

    t2_cap = pca // 2
    assert (
        execute_tool(TOOL, _base(pca_cents=pca, capital_base_cents=pca, tier2_capital_cents=t2_cap))[
            "rbc_tier2_compliant"
        ]
        is True
    )
    assert (
        execute_tool(TOOL, _base(pca_cents=pca, capital_base_cents=pca, tier2_capital_cents=t2_cap + 1))[
            "rbc_tier2_compliant"
        ]
        is False
    )


def test_cap41_intermediary_gl24_cutoff_and_penalty_sweeps() -> None:
    assert execute_tool(TOOL, _base(licence_duration_months=36))["licence_validity_compliant"] is True
    assert execute_tool(TOOL, _base(licence_duration_months=37))["licence_validity_compliant"] is False
    assert execute_tool(TOOL, _base(renewal_days_before_expiry=44))["renewal_continuation_s64zx"] is False
    assert execute_tool(TOOL, _base(renewal_days_before_expiry=45))["renewal_continuation_s64zx"] is True

    # Pre-2025-08-01: 5.0h (50 tenths) e-learning cap applies
    pre_ok = execute_tool(
        TOOL,
        _base(assessment_date="2025-07-31", cpd_non_elearning_hours_tenths=100, cpd_elearning_hours_tenths=50),
    )
    assert pre_ok["cpd_elearning_cap_applies"] is True
    assert pre_ok["cpd_elearning_within_cap"] is True
    assert pre_ok["cpd_total_compliant"] is True

    pre_fail = execute_tool(
        TOOL,
        _base(assessment_date="2025-07-31", cpd_non_elearning_hours_tenths=99, cpd_elearning_hours_tenths=80),
    )
    assert pre_fail["cpd_elearning_cap_applies"] is True
    assert pre_fail["creditable_elearning_tenths"] == 50
    assert pre_fail["creditable_total_cpd_tenths"] == 149
    assert pre_fail["cpd_total_compliant"] is False

    # Post-2025-08-01: GL24 permanently removes the 5.0h e-learning cap
    post_all_el = execute_tool(
        TOOL,
        _base(
            assessment_date="2025-08-01",
            cpd_non_elearning_hours_tenths=0,
            cpd_elearning_hours_tenths=150,
            cpd_ethics_hours_tenths=30,
        ),
    )
    assert post_all_el["cpd_elearning_cap_applies"] is False
    assert post_all_el["cpd_elearning_within_cap"] is True
    assert post_all_el["creditable_elearning_tenths"] == 150
    assert post_all_el["creditable_total_cpd_tenths"] == 150
    assert post_all_el["cpd_total_compliant"] is True
    assert post_all_el["cpd_compliant"] is True

    assert execute_tool(TOOL, _base(cpd_ethics_hours_tenths=29))["cpd_ethics_compliant"] is False
    assert execute_tool(TOOL, _base(cpd_ethics_hours_tenths=30))["cpd_ethics_compliant"] is True

    # s. 80-81 penalty crossover
    p1 = execute_tool(TOOL, _base(misconduct_alleged=True, profit_or_loss_avoided_cents=333_333_333))
    assert p1["three_times_exceeds_flat_cap"] is False
    assert p1["misconduct_penalty_ceiling_cents"] == 1_000_000_000

    p2 = execute_tool(TOOL, _base(misconduct_alleged=True, profit_or_loss_avoided_cents=333_333_334))
    assert p2["three_times_exceeds_flat_cap"] is True
    assert p2["misconduct_penalty_ceiling_cents"] == 1_000_000_002


def test_cap41_http_422_validation() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        bad_payloads: list[dict[str, Any]] = [
            {},
            _base(assessment_date="2024-7-1"),
            _base(assessment_date=" 2024-07-01"),
            _base(assessment_date="2024-02-30"),
            _base(assessment_date="1899-12-31"),
            _base(assessment_date="2101-01-01"),
            _base(insurer_category="unknown"),
            _base(paid_up_capital_cents=-1),
            _base(paid_up_capital_cents=True),
            _base(paid_up_capital_cents=100.5),
            _base(paid_up_capital_cents=MAX_AMOUNT_CENTS + 1),
            _base(licence_duration_months=MAX_MONTHS + 1),
            _base(renewal_days_before_expiry=MAX_DAYS + 1),
            _base(cpd_elearning_hours_tenths=MAX_CPD_TENTHS + 1),
            _base(cpd_non_elearning_hours_tenths=10, cpd_elearning_hours_tenths=10, cpd_ethics_hours_tenths=21),
            _base(misconduct_alleged="yes"),
            _base(unexpected_field=1),
            _base(pca_cents=None),
        ]
        for payload in bad_payloads:
            resp = client.post(f"/v1/eval/{TOOL}", json=payload)
            assert resp.status_code == 422, (payload, resp.status_code, resp.text)
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
