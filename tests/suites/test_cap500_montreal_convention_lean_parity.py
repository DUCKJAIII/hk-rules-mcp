"""Python and Lean parity for Cap. 500 Montreal Convention gates."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from hk_rules_mcp.rules.cap500_montreal_convention import (
    eval_cap500_montreal_convention,
)

ROOT = Path(__file__).resolve().parents[2]
LEAN_BIN = ROOT / ".lake" / "build" / "bin" / "hk-rules"

CASES = [
    {
        "carriage_regime": "montreal_international",
        "claim_type": "baggage",
        "incident_date": "2024-12-28",
        "damages_sdr": 2000,
        "complaint_kind": "baggage_damage",
        "receipt_date": "2025-01-01",
        "complaint_date": "2025-01-08",
        "trigger_date": "2025-01-01",
        "action_date": "2027-01-01",
    },
    {
        "carriage_regime": "montreal_non_international",
        "claim_type": "cargo",
        "incident_date": "2024-12-27",
        "damages_sdr": 5000,
        "cargo_weight_kg": 100,
        "complaint_kind": "cargo_delay",
        "receipt_date": "2024-12-30",
        "complaint_date": "2025-01-25",
        "trigger_date": "2024-02-29",
        "action_date": "2026-03-01",
    },
    {
        "carriage_regime": "montreal_international",
        "claim_type": "death_injury",
        "incident_date": "2025-06-01",
        "damages_sdr": 200000,
        "trigger_date": "2025-06-02",
        "action_date": "2027-06-02",
    },
    {
        "carriage_regime": "amended_warsaw",
        "claim_type": "passenger_delay",
        "incident_date": "2025-06-01",
        "damages_sdr": 7000,
    },
]


def lean_args(case):
    def text(key, default="-"):
        value = case.get(key, default)
        return str(value).lower() if isinstance(value, bool) else str(value)

    return [
        "cap500-montreal",
        text("carriage_regime"),
        text("claim_type"),
        text("incident_date"),
        text("damages_sdr", 0),
        text("cargo_weight_kg", 0),
        text("complaint_kind", "none"),
        text("receipt_date"),
        text("complaint_date"),
        text("carrier_fraud", False),
        text("trigger_date"),
        text("action_date"),
        text("contribution_proceedings", False),
    ]


@pytest.mark.skipif(
    not LEAN_BIN.exists() and os.environ.get("HK_RULES_REQUIRE_LEAN") != "1",
    reason="Lean binary not built",
)
@pytest.mark.parametrize("case", CASES)
def test_python_lean_parity(case):
    assert LEAN_BIN.exists(), "build Lean binary first: lake build"
    proc = subprocess.run(
        [str(LEAN_BIN), *lean_args(case)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lean = json.loads(proc.stdout)
    python = eval_cap500_montreal_convention(case)
    assert lean["montreal_route"] == python["montreal_route"]
    if python["montreal_route"]:
        assert lean["limit_generation"] == python["limit_generation"]
        assert lean["limit_sdr"] == python["limit_sdr"]
        assert lean["recoverable_sdr"] == python["recoverable_sdr"]
        assert lean["within_limit"] == python["within_limit"]
    assert lean["complaint_window_days"] == (python["complaint_window_days"] or 0)
    assert lean["complaint_deadline"] == (python["complaint_deadline"] or "")
    assert lean["complaint_timely"] == bool(python["complaint_timely"])
    assert lean["complaint_bar_applies"] == bool(python["complaint_bar_applies"])
    assert lean["suit_bar_date"] == (python["suit_bar_date"] or "")
    assert lean["suit_timely"] == bool(python["suit_timely"])
    assert lean["right_extinguished"] == bool(python["right_extinguished"])
