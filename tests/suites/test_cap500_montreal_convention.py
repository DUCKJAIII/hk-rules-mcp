"""Cap. 500 Montreal Convention SDR limits, complaint windows, suit bar."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hk_rules_mcp.rules.cap500_montreal_convention import (
    CAP500_LEAN_THEOREMS,
    HANDLERS,
    TOOL,
    eval_cap500_montreal_convention,
)

ROOT = Path(__file__).resolve().parents[2]


def run(**overrides):
    args = {
        "carriage_regime": "montreal_international",
        "claim_type": "baggage",
        "incident_date": "2025-01-15",
        "damages_sdr": 2000,
    }
    args.update(overrides)
    return eval_cap500_montreal_convention(args)


def test_tool_registered():
    assert TOOL in HANDLERS
    assert TOOL == "hk_cap500_montreal_convention_eval"


def test_revised_baggage_limit_caps_recoverable():
    result = run()
    assert result["limit_generation"] == "revised"
    assert result["limit_sdr"] == 1519
    assert result["recoverable_sdr"] == 1519
    assert result["within_limit"] is False
    assert result["verification_tier"] == "tier3_lean_proved"
    assert result["lean_theorems"] == list(CAP500_LEAN_THEOREMS)


def test_revision_boundary_day_before_uses_pre_revision_limits():
    result = run(incident_date="2024-12-27")
    assert result["limit_generation"] == "pre_revision"
    assert result["limit_sdr"] == 1288
    assert run(incident_date="2024-12-28")["limit_sdr"] == 1519


@pytest.mark.parametrize(
    ("claim", "damages", "limit"),
    [
        ("death_injury", 200000, 151880),
        ("passenger_delay", 7000, 6303),
        ("baggage", 2000, 1519),
    ],
)
def test_revised_limits_by_claim(claim, damages, limit):
    result = run(claim_type=claim, damages_sdr=damages)
    assert result["limit_sdr"] == limit


def test_death_injury_threshold_is_not_a_cap():
    result = run(claim_type="death_injury", damages_sdr=200000)
    assert result["recoverable_sdr"] == 200000
    assert result["strict_liability_tier"] == (
        "above_threshold_negligence_defence_available"
    )
    assert "article21_threshold_not_a_cap" in result["flags"]
    within = run(claim_type="death_injury", damages_sdr=151880)
    assert within["strict_liability_tier"] == "within_strict_liability_threshold"
    assert within["within_limit"] is True


def test_cargo_limit_scales_per_kilogram():
    result = run(claim_type="cargo", damages_sdr=5000, cargo_weight_kg=100)
    assert result["cargo_per_kg_sdr"] == 26
    assert result["limit_sdr"] == 2600
    assert result["recoverable_sdr"] == 2600
    old = run(
        claim_type="cargo",
        damages_sdr=5000,
        cargo_weight_kg=100,
        incident_date="2024-01-01",
    )
    assert old["limit_sdr"] == 2200


def test_non_international_schedule3_same_limits():
    result = run(carriage_regime="montreal_non_international")
    assert result["route_schedule"] == "Schedule 3"
    assert result["limit_sdr"] == 1519


@pytest.mark.parametrize("regime", ["amended_warsaw", "warsaw_schedule4"])
def test_warsaw_routes_flagged_not_converted(regime):
    result = run(carriage_regime=regime)
    assert result["montreal_route"] is False
    assert result["limit_sdr"] is None
    assert result["recoverable_sdr"] is None
    assert "warsaw_franc_limits_not_converted" in result["flags"]


@pytest.mark.parametrize(
    ("kind", "window", "deadline"),
    [
        ("baggage_damage", 7, "2025-01-08"),
        ("cargo_damage", 14, "2025-01-15"),
        ("baggage_delay", 21, "2025-01-22"),
        ("cargo_delay", 21, "2025-01-22"),
    ],
)
def test_complaint_windows(kind, window, deadline):
    result = run(
        complaint_kind=kind,
        receipt_date="2025-01-01",
        complaint_date=deadline,
    )
    assert result["complaint_window_days"] == window
    assert result["complaint_deadline"] == deadline
    assert result["complaint_timely"] is True
    assert result["complaint_bar_applies"] is False


def test_late_complaint_bars_action_unless_fraud():
    late = run(
        complaint_kind="baggage_damage",
        receipt_date="2025-01-01",
        complaint_date="2025-01-09",
    )
    assert late["complaint_timely"] is False
    assert late["complaint_bar_applies"] is True
    fraud = run(
        complaint_kind="baggage_damage",
        receipt_date="2025-01-01",
        complaint_date="2025-01-09",
        carrier_fraud=True,
    )
    assert fraud["complaint_bar_applies"] is False
    assert "article31_4_fraud_saving_applied" in fraud["flags"]


def test_missing_complaint_bars_action():
    result = run(complaint_kind="cargo_damage", receipt_date="2025-01-01")
    assert result["complaint_timely"] is False
    assert result["complaint_bar_applies"] is True


def test_two_year_suit_bar_boundary():
    on_day = run(trigger_date="2025-03-01", action_date="2027-03-01")
    assert on_day["suit_bar_date"] == "2027-03-01"
    assert on_day["suit_timely"] is True
    assert on_day["right_extinguished"] is False
    late = run(trigger_date="2025-03-01", action_date="2027-03-02")
    assert late["suit_timely"] is False
    assert late["right_extinguished"] is True


def test_suit_bar_leap_day_trigger():
    result = run(trigger_date="2024-02-29", action_date="2026-02-28")
    assert result["suit_bar_date"] == "2026-02-28"
    assert result["suit_timely"] is True


def test_contribution_proceedings_outside_article35():
    result = run(
        trigger_date="2025-03-01",
        action_date="2028-01-01",
        contribution_proceedings=True,
    )
    assert result["right_extinguished"] is False
    assert "section2d2_contribution_outside_article35" in result["flags"]


def test_invalid_inputs_rejected():
    with pytest.raises(ValueError):
        run(carriage_regime="warsaw")
    with pytest.raises(ValueError):
        run(complaint_kind="baggage_damage")
    with pytest.raises(ValueError):
        run(action_date="2027-01-01")
    with pytest.raises(ValueError):
        run(damages_sdr=-1)


def test_fact_file_limits_match_lean_constants():
    facts = json.loads(
        (ROOT / "facts" / "cap500_montreal_convention.json").read_text()
    )
    assert facts["sdr_limits"]["revised"] == {
        "death_injury_threshold_sdr": 151880,
        "passenger_delay_sdr": 6303,
        "baggage_sdr": 1519,
        "cargo_per_kg_sdr": 26,
    }
    assert facts["complaint_windows_days"]["baggage_damage"] == 7
    assert facts["suit_bar_years"] == 2
