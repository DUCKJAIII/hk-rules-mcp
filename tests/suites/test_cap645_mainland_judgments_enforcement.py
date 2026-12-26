"""Unit, boundary-sweep, and HTTP 422 validation tests for Cap. 645 Mainland Judgments Enforcement."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import KNOWN_TOOL_NAMES, RATE_LIMITER, app, execute_tool
from hk_rules_mcp.rules.cap645_mainland_judgments_enforcement import (
    CAP645_LEAN_THEOREMS,
    EXCLUDED_MATTER_CATEGORIES,
    TOOL,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap645_mainland_judgments_enforcement.json"


def _base(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "judgment_date": "2024-06-01",
        "default_or_effective_date": "2024-06-15",
        "application_date": "2024-07-01",
        "matter_category": "general_civil_commercial",
        "relief_type": "monetary",
        "exclusive_jurisdiction_agreement": False,
        "compensatory_amount_cents": 100_000_00,
    }
    payload.update(overrides)
    return payload


def test_tool_registered_and_vectors_pass() -> None:
    assert TOOL in KNOWN_TOOL_NAMES
    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    assert len(vectors) >= 8
    for vec in vectors:
        assert vec["source_type"] == "clean_room_synthetic"
        res = execute_tool(vec["tool"], vec["input"])
        assert res["ok"] is True
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert res["lean_theorems"] == list(CAP645_LEAN_THEOREMS)
        for key, expected in vec["expect"].items():
            assert res[key] == expected, f"{vec['id']}: mismatch on {key}: {res[key]!r} != {expected!r}"


def test_effective_date_cutoff_sweep_2024_01_29() -> None:
    cutoff = date(2024, 1, 29)
    for delta in (-1, 0, 1):
        jd = (cutoff + timedelta(days=delta)).isoformat()
        res = execute_tool(
            TOOL,
            _base(
                judgment_date=jd,
                default_or_effective_date=jd,
                application_date="2024-02-15",
                relief_type="non_monetary",
                exclusive_jurisdiction_agreement=False,
            ),
        )
        if delta < 0:
            assert res["regime_applied"] == "cap597_legacy_regime"
            assert res["eligible_for_registration"] is False
            assert res["exclusive_jurisdiction_required"] is True
            assert res["ineligibility_reasons"] == [
                "legacy_cap597_missing_exclusive_jurisdiction",
                "legacy_cap597_non_monetary_relief",
            ]
        else:
            assert res["regime_applied"] == "cap645_2024_regime"
            assert res["eligible_for_registration"] is True
            assert res["exclusive_jurisdiction_required"] is False
            assert res["ineligibility_reasons"] == []


def test_all_s5_exclusions_and_ip_tort_carve_in() -> None:
    for cat in EXCLUDED_MATTER_CATEGORIES:
        res = execute_tool(TOOL, _base(matter_category=cat))
        assert res["is_excluded_matter"] is True
        assert res["eligible_for_registration"] is False
        assert res["enforceable_total_cents"] == 0
        assert res["s27_enforcement_stay_active"] is False
        assert res["can_enforce_now"] is False
        if cat == "matrimonial_family":
            assert res["alternative_ordinance"] == "Cap. 639"
        else:
            assert res["alternative_ordinance"] is None

    for cat in ("general_civil_commercial", "ip_tort_or_contract_damages"):
        res = execute_tool(TOOL, _base(matter_category=cat))
        assert res["is_excluded_matter"] is False
        assert res["eligible_for_registration"] is True
        assert res["alternative_ordinance"] is None


def test_s10_two_year_registration_window_sweeps() -> None:
    # Standard date boundary: 2024-06-15 -> deadline 2026-06-15
    for delta, expected_barred, rem, overdue in [
        (-1, False, 1, 0),
        (0, False, 0, 0),
        (1, True, 0, 1),
    ]:
        app_day = (date(2026, 6, 15) + timedelta(days=delta)).isoformat()
        res = execute_tool(TOOL, _base(application_date=app_day))
        assert res["registration_deadline"] == "2026-06-15"
        assert res["registration_time_barred"] is expected_barred
        assert res["days_remaining_to_register"] == rem
        assert res["days_overdue_to_register"] == overdue
        assert res["eligible_for_registration"] is (not expected_barred)

    # Leap-day boundary: 2024-02-29 -> deadline 2026-02-28
    for delta, expected_barred in [(-1, False), (0, False), (1, True)]:
        app_day = (date(2026, 2, 28) + timedelta(days=delta)).isoformat()
        res = execute_tool(
            TOOL,
            _base(
                judgment_date="2024-02-29",
                default_or_effective_date="2024-02-29",
                application_date=app_day,
            ),
        )
        assert res["registration_deadline"] == "2026-02-28"
        assert res["registration_time_barred"] is expected_barred


def test_s18_punitive_damages_matrix() -> None:
    # Cap. 645 + statutory IP tort punitive -> allowed
    r_ok = execute_tool(
        TOOL,
        _base(
            matter_category="ip_tort_or_contract_damages",
            compensatory_amount_cents=5000,
            punitive_amount_cents=2000,
            is_ip_tort_statutory_punitive=True,
        ),
    )
    assert r_ok["punitive_damages_allowed_s18"] is True
    assert r_ok["enforceable_punitive_cents"] == 2000
    assert r_ok["excluded_punitive_cents"] == 0
    assert r_ok["enforceable_total_cents"] == 7000

    # Cap. 645 + non-IP punitive -> excluded
    r_no_ip = execute_tool(
        TOOL,
        _base(
            compensatory_amount_cents=5000,
            punitive_amount_cents=2000,
            is_ip_tort_statutory_punitive=False,
        ),
    )
    assert r_no_ip["punitive_damages_allowed_s18"] is False
    assert r_no_ip["enforceable_punitive_cents"] == 0
    assert r_no_ip["excluded_punitive_cents"] == 2000
    assert r_no_ip["enforceable_total_cents"] == 5000

    # Legacy Cap. 597 even with flag true -> excluded
    r_legacy = execute_tool(
        TOOL,
        _base(
            judgment_date="2023-12-01",
            default_or_effective_date="2023-12-01",
            application_date="2024-01-10",
            exclusive_jurisdiction_agreement=True,
            compensatory_amount_cents=5000,
            punitive_amount_cents=2000,
            is_ip_tort_statutory_punitive=True,
        ),
    )
    assert r_legacy["regime_applied"] == "cap597_legacy_regime"
    assert r_legacy["punitive_damages_allowed_s18"] is False
    assert r_legacy["enforceable_punitive_cents"] == 0
    assert r_legacy["excluded_punitive_cents"] == 2000
    assert r_legacy["enforceable_total_cents"] == 5000


def test_s21_setting_aside_and_s27_stay_sweep() -> None:
    served = date(2024, 8, 1)
    deadline = served + timedelta(days=14)
    for delta, expected_open, expected_stay, expected_enforce in [
        (-1, True, True, False),
        (0, True, True, False),
        (1, False, False, True),
    ]:
        as_of = (deadline + timedelta(days=delta)).isoformat()
        res = execute_tool(
            TOOL,
            _base(
                notice_served_date=served.isoformat(),
                as_of_date=as_of,
                setting_aside_application_pending=False,
            ),
        )
        assert res["setting_aside_deadline"] == deadline.isoformat()
        assert res["setting_aside_window_open"] is expected_open
        assert res["s27_enforcement_stay_active"] is expected_stay
        assert res["can_enforce_now"] is expected_enforce

    # Pending application keeps stay active past deadline
    res_pend = execute_tool(
        TOOL,
        _base(
            notice_served_date=served.isoformat(),
            as_of_date=(deadline + timedelta(days=30)).isoformat(),
            setting_aside_application_pending=True,
        ),
    )
    assert res_pend["setting_aside_window_open"] is False
    assert res_pend["s27_enforcement_stay_active"] is True
    assert res_pend["s27_stay_reason"] == "setting_aside_application_pending"
    assert res_pend["can_enforce_now"] is False

    # Notice served without as_of_date keeps stay active conservatively
    res_no_asof = execute_tool(TOOL, _base(notice_served_date=served.isoformat()))
    assert res_no_asof["setting_aside_window_open"] is None
    assert res_no_asof["s27_enforcement_stay_active"] is True
    assert res_no_asof["can_enforce_now"] is False


@pytest.mark.parametrize(
    "bad_payload",
    [
        _base(judgment_date="2024-02-30"),
        _base(default_or_effective_date="2024-05-01"),  # before judgment_date
        _base(application_date="2024-06-14"),  # before default_or_effective_date
        _base(notice_served_date="2024-06-30"),  # before application_date
        _base(notice_served_date="2024-07-10", as_of_date="2024-07-09"),
        _base(matter_category="unknown_category"),
        _base(relief_type="injunction"),
        _base(compensatory_amount_cents=-1),
        _base(punitive_amount_cents=100_000_000_000_001),
        _base(setting_aside_period_days=0),
        _base(setting_aside_period_days=366),
        _base(extra_field="boom"),
        _base(notice_served_date=None),
        _base(exclusive_jurisdiction_agreement="yes"),
    ],
)
def test_http_422_bad_inputs(bad_payload: dict[str, object]) -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    try:
        client = TestClient(app)
        resp = client.post(f"/v1/eval/{TOOL}", json=bad_payload)
        assert resp.status_code == 422, f"Expected 422 for {bad_payload}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
