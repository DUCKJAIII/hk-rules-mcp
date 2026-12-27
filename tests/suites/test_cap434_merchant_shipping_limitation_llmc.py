from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.api import RATE_LIMITER, app
from hk_rules_mcp.registry import HANDLERS
from hk_rules_mcp.rules.cap434_merchant_shipping_limitation_llmc import (
    LEAN_THEOREMS,
    PACK,
    RULE_ID,
    STATUTORY_CUTOFFS,
    TOOLS,
)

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


def run(**patch):
    return HANDLERS[TOOL]({**BASE, **patch})


def test_metadata() -> None:
    assert PACK == "statutes"
    assert RULE_ID == "cap434.merchant_shipping_limitation_llmc"
    assert STATUTORY_CUTOFFS == {"cap434_amended_llmc_limits": "2017-12-04"}
    assert TOOLS[0]["name"] == TOOL
    assert TOOLS[0]["inputSchema"]["additionalProperties"] is False
    assert len(LEAN_THEOREMS) == 13


def test_vectors() -> None:
    doc = json.loads((ROOT / "vectors/suites/cap434_merchant_shipping_limitation_llmc.json").read_text())
    assert len(doc["vectors"]) >= 12
    for vector in doc["vectors"]:
        assert vector["tool"] == TOOL
        assert vector["source_type"] == "clean_room_synthetic"
        result = HANDLERS[TOOL](vector["input"])
        for key, expected in vector["expect"].items():
            assert result[key] == expected, vector["id"]


def test_pin_matches_facts() -> None:
    facts = ROOT / "facts/cap434_merchant_shipping_limitation_llmc.json"
    pin = json.loads((ROOT / "facts/pins/cap434_merchant_shipping_limitation_llmc.json").read_text())
    assert pin["authority_class"] == "legislation.gov.hk"
    assert pin["content_kind"] == "clean_room_parameters"
    assert pin["bytes"] == len(facts.read_bytes())
    assert pin["sha256"] == hashlib.sha256(facts.read_bytes()).hexdigest()
    assert run()["fact_provenance"][0]["file"] == "facts/cap434_merchant_shipping_limitation_llmc.json"


def test_cutoff_and_conduct() -> None:
    assert run(incident_date="2017-12-03")["cap_sdr"] == 2000000
    assert run(incident_date="2017-12-04")["cap_sdr"] == 3020000
    barred = run(personal_act_or_omission=True, reckless_with_knowledge_loss_probable=True)
    assert barred["conduct_barring_limitation"] is True
    assert barred["limitation_available"] is False


@pytest.mark.parametrize(
    ("tonnage", "personal", "other"),
    [
        (0, 3020000, 1510000),
        (1999, 3020000, 1510000),
        (2000, 3020000, 1510000),
        (2001, 3021208, 1510604),
        (29999, 36842792, 18421396),
        (30000, 36844000, 18422000),
        (30001, 36844906, 18422453),
        (69999, 73083094, 36541547),
        (70000, 73084000, 36542000),
        (70001, 73084604, 36542302),
    ],
)
def test_amended_tonnage_boundaries(tonnage, personal, other) -> None:
    assert run(gross_tonnage=tonnage)["cap_sdr"] == personal
    assert run(gross_tonnage=tonnage, claim_type="other_claims")["cap_sdr"] == other


@pytest.mark.parametrize(
    ("tonnage", "personal", "other"),
    [
        (2000, 2000000, 1000000),
        (2001, 2000800, 1000400),
        (30000, 24400000, 12200000),
        (30001, 24400600, 12200300),
        (70000, 48400000, 24200000),
        (70001, 48400400, 24200200),
    ],
)
def test_prior_tonnage_boundaries(tonnage, personal, other) -> None:
    assert run(incident_date="2017-12-03", gross_tonnage=tonnage)["cap_sdr"] == personal
    assert run(incident_date="2017-12-03", gross_tonnage=tonnage, claim_type="other_claims")["cap_sdr"] == other


def test_salvor_deemed_tonnage_only_for_salvor() -> None:
    assert run(person_type="salvor", gross_tonnage=9000, salvor_deemed_tonnage_applies=True)["effective_tonnage"] == 1500
    assert run(person_type="shipowner", gross_tonnage=9000, salvor_deemed_tonnage_applies=True)["effective_tonnage"] == 9000
    passenger = run(person_type="salvor", claim_type="passenger_claims", passenger_capacity=10, salvor_deemed_tonnage_applies=True)
    assert passenger["cap_sdr"] == 1750000


@pytest.mark.parametrize(
    "patch",
    [
        {"incident_date": "2026-1-15"},
        {"incident_date": " 2026-01-15"},
        {"incident_date": "2026-01-15 "},
        {"incident_date": "2026-02-30"},
        {"claim_type": " other_claims"},
        {"claim_type": "other_claims "},
        {"person_type": "shipowner "},
        {"gross_tonnage": -1},
        {"gross_tonnage": True},
        {"claim_amount_milli_sdr": 1.5},
        {"unknown": 1},
    ],
)
def test_handler_rejects_invalid(patch) -> None:
    with pytest.raises(ValueError):
        HANDLERS[TOOL]({**BASE, **patch})


@pytest.mark.parametrize(
    "patch",
    [
        {"incident_date": "2026-1-15"},
        {"claim_type": " other_claims"},
        {"gross_tonnage": -1},
        {"gross_tonnage": True},
        {"claim_amount_milli_sdr": 1.5},
        {"unknown": 1},
    ],
)
def test_http_422(patch) -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        with TestClient(app) as client:
            response = client.post(f"/v1/eval/{TOOL}", json={**BASE, **patch})
            assert response.status_code == 422
    finally:
        RATE_LIMITER.configure(limit_rpm=120)
