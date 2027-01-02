"""Unit, boundary-sweep, holiday-rollover, conservation, and HTTP 422 tests for Cap. 112 s. 64/66/70A/71/82A."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool
from hk_rules_mcp.rules.cap112_objection_appeal_s64_s66 import MAX_WEATHER_DATES, TOOL

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap112_objection_appeal_s64_s66.json"


def _run(payload: dict[str, Any]) -> dict[str, Any]:
    return execute_tool(TOOL, payload)


def _base_s64(**overrides: Any) -> dict[str, Any]:
    d: dict[str, Any] = {
        "mode": "s64_objection",
        "notice_date": "2026-03-04",
        "filing_date": "2026-04-08",
        "is_estimated_s59_3": False,
        "return_enclosed": False,
        "grounds_stated_precisely": True,
        "reasonable_cause": False,
    }
    d.update(overrides)
    return d


def _base_s66(**overrides: Any) -> dict[str, Any]:
    d: dict[str, Any] = {
        "mode": "s66_bor_appeal",
        "determination_date": "2026-11-25",
        "appeal_date": "2026-12-28",
        "has_determination_copy": True,
        "has_reasons_and_facts": True,
        "has_grounds_statement": True,
        "served_on_commissioner": True,
        "reasonable_cause": False,
    }
    d.update(overrides)
    return d


def _base_s70a(**overrides: Any) -> dict[str, Any]:
    d: dict[str, Any] = {
        "mode": "s70a_error_claim",
        "year_of_assessment": "2019/20",
        "notice_served_date": "2020-09-01",
        "claim_date": "2026-03-31",
        "error_kind": "return_error_or_omission",
        "matches_prevailing_practice": False,
    }
    d.update(overrides)
    return d


def _base_s71(**overrides: Any) -> dict[str, Any]:
    d: dict[str, Any] = {
        "mode": "s71_surcharge",
        "due_date": "2026-01-15",
        "as_of_date": "2026-07-16",
        "tax_due_cents": 10000000,
        "held_over_cents": 0,
        "paid_on_time_cents": 0,
        "paid_after_due_within_6m_cents": 0,
    }
    d.update(overrides)
    return d


def _base_s82a(**overrides: Any) -> dict[str, Any]:
    d: dict[str, Any] = {
        "mode": "s82a_penalty_appeal",
        "breach_kind": "incorrect_return_or_omission",
        "breach_date": "2025-05-01",
        "undercharged_tax_cents": 1000000,
        "reasonable_excuse": False,
        "prosecuted_same_facts": False,
        "notice_of_intention_date": "2026-03-02",
        "representation_due_date": "2026-03-23",
        "additional_tax_notice_date": "2026-05-06",
        "appeal_date": "2026-06-06",
        "has_intention_and_reps_copy": True,
        "has_grounds_statement": True,
        "served_on_commissioner": True,
    }
    d.update(overrides)
    return d


def test_all_vectors_pass_with_provenance_and_unique_ids() -> None:
    doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 12
    seen: set[str] = set()
    for vec in vectors:
        assert vec["id"] not in seen
        seen.add(vec["id"])
        assert vec["source_type"] == "clean_room_synthetic"
        res = _run(vec["input"])
        for k, expected in vec["expect"].items():
            assert res[k] == expected, f"{vec['id']} key {k}: {res[k]!r} != {expected!r}"
        assert res["fact_provenance"][0]["file"] == "facts/cap112_objection_appeal_s64_s66.json"


def test_s64_deadline_and_grounds_sweeps() -> None:
    for filing, exp_in_time, exp_out in (
        ("2026-04-07", True, "valid_in_time"),
        ("2026-04-08", True, "valid_in_time"),
        ("2026-04-09", False, "out_of_time_final_s70"),
    ):
        res = _run(_base_s64(filing_date=filing))
        assert res["in_time"] is exp_in_time
        assert res["outcome"] == exp_out
    assert _run(_base_s64(filing_date="2026-04-09", reasonable_cause=True))["outcome"] == "late_extension_discretionary"
    assert _run(_base_s64(grounds_stated_precisely=False))["outcome"] == "invalid_missing_precise_grounds"
    assert _run(_base_s64(is_estimated_s59_3=True, return_enclosed=True))["outcome"] == "valid_in_time"
    # Out-of-coverage holiday year steps down to tier1
    r_uncov = _run(_base_s64(notice_date="2024-06-01", filing_date="2024-06-15"))
    assert r_uncov["holiday_coverage_complete"] is False
    assert r_uncov["verification_tier"] == "tier1_official_vectors"
    assert r_uncov["lean_theorems"] == []


def test_s66_bor_reform_2016_04_01_boundary_sweep() -> None:
    for det_dt, exp_post, exp_cap, exp_regime, exp_ca in (
        ("2016-03-31", False, 500000, "case_stated_pre_2016", None),
        ("2016-04-01", True, 2500000, "leave_to_appeal_cfi_1m_ca_14d", 14),
        ("2016-04-02", True, 2500000, "leave_to_appeal_cfi_1m_ca_14d", 14),
    ):
        res = _run(_base_s66(determination_date=det_dt, appeal_date=det_dt))
        assert res["post_2016_bor_reform"] is exp_post
        assert res["bor_costs_cap_cents"] == exp_cap
        assert res["s69_appeal_regime"] == exp_regime
        assert res["s69_ca_refusal_window_days"] == exp_ca
    assert _run(_base_s66(has_determination_copy=False))["outcome"] == "invalid_missing_enclosures_s66_1"
    assert _run(_base_s66(appeal_date="2026-12-29", reasonable_cause=True))["outcome"] == "late_extension_discretionary_s66_1a"
    assert _run(_base_s66(appeal_date="2026-12-29", reasonable_cause=False))["outcome"] == "out_of_time_barred"


def test_s70a_both_limbs_and_error_kind_sweeps() -> None:
    for claim_dt, exp_in_time, exp_out in (
        ("2026-03-30", True, "eligible_s70a_correction"),
        ("2026-03-31", True, "eligible_s70a_correction"),
        ("2026-04-01", False, "out_of_time_s70a_barred"),
    ):
        res = _run(_base_s70a(claim_date=claim_dt))
        assert res["in_time"] is exp_in_time
        assert res["outcome"] == exp_out
    assert _run(_base_s70a(error_kind="legal_interpretation_only"))["outcome"] == "ineligible_not_error_or_omission"
    assert _run(_base_s70a(notice_served_date="2025-11-15", claim_date="2026-05-16"))["outcome"] == "out_of_time_s70a_barred"


def test_s71_boundary_and_conservation_sweeps() -> None:
    # Due date threshold: due_date (up_to_date) vs due_date + 1 (5% default)
    assert _run(_base_s71(as_of_date="2026-01-15"))["status"] == "up_to_date"
    assert _run(_base_s71(as_of_date="2026-01-16"))["status"] == "in_default_5pct"
    # 6-month threshold: 2026-07-15 (5% only) vs 2026-07-16 (5% + 10%)
    r_at_6m = _run(_base_s71(as_of_date="2026-07-15"))
    assert r_at_6m["over_6_months"] is False
    assert r_at_6m["further_surcharge_max_cents"] == 0
    r_after_6m = _run(_base_s71(as_of_date="2026-07-16"))
    assert r_after_6m["over_6_months"] is True
    assert r_after_6m["first_surcharge_max_cents"] == 500000
    assert r_after_6m["further_surcharge_max_cents"] == 1050000
    # Overpayment + holdover conservation check
    for held, p0, p6 in ((0, 0, 0), (2000000, 1000000, 5000000), (0, 12000000, 0), (0, 0, 20000000)):
        r = _run(_base_s71(held_over_cents=held, paid_on_time_cents=p0, paid_after_due_within_6m_cents=p6))
        assert r["balance_max_cents"] + r["total_paid_cents"] == (
            r["net_payable_cents"] + r["total_surcharge_max_cents"] + r["overpaid_cents"]
        )


def test_s82a_cutoff_sweeps_and_21d_trap() -> None:
    for kind, cutoff, mult in (
        ("foreign_tax_or_tp_adjustment", "2018-07-13", 1),
        ("fsie_or_patent_box_s15j", "2023-01-01", 3),
        ("top_up_tax_return_s82a_1l", "2025-06-06", 3),
    ):
        before = "2018-07-12" if kind == "foreign_tax_or_tp_adjustment" else (
            "2022-12-31" if kind == "fsie_or_patent_box_s15j" else "2025-06-05"
        )
        r_pre = _run(_base_s82a(breach_kind=kind, breach_date=before))
        assert r_pre["breach_in_force"] is False
        assert r_pre["max_multiple"] == 0
        r_on = _run(_base_s82a(breach_kind=kind, breach_date=cutoff))
        assert r_on["breach_in_force"] is True
        assert r_on["max_multiple"] == mult
    assert _run(_base_s82a(representation_due_date="2026-03-22"))["outcome"] == "procedural_defect_s82a_4_under_21d"
    assert _run(_base_s82a(reasonable_excuse=True))["max_multiple"] == 0
    assert _run(_base_s82a(has_intention_and_reps_copy=False))["outcome"] == "appeal_invalid_missing_enclosures_s82b_1"
    assert _run(_base_s82a(served_on_commissioner=False))["outcome"] == "appeal_invalid_not_served_s82b_2"
    assert _run(_base_s82a(appeal_date="2026-06-08"))["outcome"] == "appeal_out_of_time_s82b_1a_extension_needed"


def test_input_validation_and_http_422() -> None:
    bad_payloads = [
        {"mode": "unknown"},
        _base_s64(appeal_date="2026-04-08"),  # cross-mode field
        _base_s64(severe_weather_dates=None),  # explicit null
        _base_s64(notice_date=" 2026-03-04 "),  # whitespace
        _base_s64(filing_date="2026-03-03"),  # before notice_date
        _base_s64(severe_weather_dates=["2026-06-06"] * (MAX_WEATHER_DATES + 1)),  # exceeds maxItems
        _base_s70a(year_of_assessment="2020/22"),  # inconsistent YoA
        _base_s71(due_date="2012-02-08"),  # pre-cutoff
        _base_s71(held_over_cents=10000001),  # > tax_due_cents
        _base_s71(as_of_date="2026-01-15", paid_after_due_within_6m_cents=1),
        _base_s82a(breach_date="2010-03-11"),
        _base_s82a(additional_tax_notice_date="2026-03-01"),
    ]
    for bad in bad_payloads:
        with pytest.raises(ValueError):
            _run(bad)

    RATE_LIMITER.configure(limit_rpm=None)
    try:
        client = TestClient(app)
        for bad in bad_payloads:
            resp = client.post(f"/v1/eval/{TOOL}", json=bad)
            assert resp.status_code == 422, f"Expected 422 for {bad!r}, got {resp.status_code}: {resp.text}"
        ok_resp = client.post(f"/v1/eval/{TOOL}", json=_base_s64())
        assert ok_resp.status_code == 200
        assert ok_resp.json()["outcome"] == "valid_in_time"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
