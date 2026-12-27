from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from hk_rules_mcp.registry import HANDLERS

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / ".lake/build/bin/hk-rules"
COMMAND = "cap434_merchant_shipping_limitation_llmc"
TOOL = "hk_cap434_merchant_shipping_limitation_llmc_eval"
KEYS = ("ok", "incident_date", "amended_limits_apply", "effective_tonnage", "conduct_barring_limitation", "limitation_available", "cap_sdr", "cap_milli_sdr", "claim_within_cap", "excess_milli_sdr")


def lean_args(data):
    return [str(data["incident_date"]), str(data["gross_tonnage"]), str(data["claim_type"]), str(data["claim_amount_milli_sdr"]), str(data["person_type"]), str(data.get("salvor_deemed_tonnage_applies", False)).lower(), str(data.get("passenger_capacity", 0)), str(data.get("personal_act_or_omission", False)).lower(), str(data.get("intent_to_cause_loss", False)).lower(), str(data.get("reckless_with_knowledge_loss_probable", False)).lower()]


def run_lean(args):
    proc = subprocess.run([str(BIN), COMMAND, *args], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(not BIN.exists(), reason="Lean binary not built")
def test_cap434_lean_parity_vectors() -> None:
    doc = json.loads((ROOT / "vectors/suites/cap434_merchant_shipping_limitation_llmc.json").read_text())
    for vector in doc["vectors"]:
        assert vector["tool"] == TOOL
        expected = HANDLERS[TOOL](vector["input"])
        actual = run_lean(lean_args(vector["input"]))
        for key in KEYS:
            assert actual[key] == expected[key], (vector["id"], key)
        for key, value in vector["expect"].items():
            if key in actual:
                assert actual[key] == value, (vector["id"], key)


@pytest.mark.skipif(not BIN.exists(), reason="Lean binary not built")
@pytest.mark.parametrize("args", [
    ["2026-02-30", "2000", "other_claims", "0", "shipowner", "false", "0", "false", "false", "false"],
    [" 2026-01-15", "2000", "other_claims", "0", "shipowner", "false", "0", "false", "false", "false"],
    ["2026-01-15", "-1", "other_claims", "0", "shipowner", "false", "0", "false", "false", "false"],
    ["2026-01-15", "2000", " other_claims", "0", "shipowner", "false", "0", "false", "false", "false"],
    ["2026-01-15", "2000", "other_claims", "0", "shipowner", "False", "0", "false", "false", "false"],
])
def test_cap434_lean_rejects_invalid(args) -> None:
    assert run_lean(args)["ok"] is False
