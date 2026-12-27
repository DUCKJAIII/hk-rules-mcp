from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.api import RATE_LIMITER, app
from hk_rules_mcp.registry import HANDLERS
from hk_rules_mcp.rules.cap434_merchant_shipping_limitation_llmc import LEAN_THEOREMS, PACK, RULE_ID, STATUTORY_CUTOFFS, TOOLS

ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap434_merchant_shipping_limitation_llmc_eval"
BASE = {
    "incident_date": "2026-01-15",
    "gross_tonnage": 2000,
    "claim_type": "personal_injury_death",
    "claim_amount_milli_sdr": 0,
    "person_type": "shipowner",
    "salvor_deemed_tonnage_applies": False,
    "passenger_capacity": 0,
    "personal_act_or_omission": False,
    "intent_to_cause_loss": False,
    "reckless_with_knowledge_loss_probable": False,
}


def test_metadata() -> None:
    assert PACK == "statutes"
    assert RULE_ID == "cap434.merchant_shipping_limitation_llmc"
    assert STATUTORY_CUTOFFS == {"cap434_amended_llmc_limits": "2017-12-04"}
    assert TOOLS[0]["name"] == TOOL
    assert len(LEAN_THEOREMS) == 13


def test_vectors() -> None:
    doc = json.loads((ROOT / "vectors/suites/cap434_merchant_shipping_limitation_llmc.json").read_text())
    assert len(doc["vectors"]) >= 12
    for vector in doc["vectors"]:
        assert vector["source_type"] == "clean_room_synthetic"
        result = HANDLERS[TOOL](vector["input"])
        for key, expected in vector["expect"].items():
            assert result[key] == expected, vector["id"]


def test_pin_matches_facts() -> None:
    facts = ROOT / "facts/cap434_merchant_shipping_limitation_llmc.json"
    pin = json.loads((ROOT / "facts/pins/cap434_merchant_shipping_limitation_llmc.json").read_text())
    assert pin["authority_class"] == "hk_primary_legislation"
    assert pin["content_kind"] == "clean_room_parameters"
    assert pin["bytes"] == len(facts.read_bytes())
    assert pin["sha256"] == hashlib.sha256(facts.read_bytes()).hexdigest()


def test_cutoff_and_conduct() -> None:
    prior = HANDLERS[TOOL]({**BASE, "incident_date": "2017-12-03"})
    amended = HANDLERS[TOOL]({**BASE, "incident_date": "2017-12-04"})
    assert prior["cap_sdr"] == 2000000
    assert amended["cap_sdr"] == 3020000
    barred = HANDLERS[TOOL]({**BASE, "personal_act_or_omission": True, "reckless_with_knowledge_loss_probable": True})
    assert barred["limitation_available"] is False


@pytest.mark.parametrize("patch", [
    {"incident_date": "2026-1-15"},
    {"incident_date": " 2026-01-15"},
    {"claim_type": " other_claims"},
    {"person_type": "shipowner "},
    {"gross_tonnage": -1},
    {"gross_tonnage": True},
    {"claim_amount_milli_sdr": 1.5},
])
def test_handler_rejects_invalid(patch) -> None:
    with pytest.raises(ValueError):
        HANDLERS[TOOL]({**BASE, **patch})


@pytest.mark.parametrize("patch", [
    {"incident_date": "2026-1-15"},
    {"claim_type": " other_claims"},
    {"gross_tonnage": -1},
    {"gross_tonnage": True},
    {"claim_amount_milli_sdr": 1.5},
    {"unknown": 1},
])
def test_http_422(patch) -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        with TestClient(app) as client:
            response = client.post(f"/v1/eval/{TOOL}", json={**BASE, **patch})
        assert response.status_code == 422
    finally:
        RATE_LIMITER.configure(limit_rpm=120)
