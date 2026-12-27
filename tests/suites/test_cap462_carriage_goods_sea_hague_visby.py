import json
import pathlib

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app
from hk_rules_mcp.rules.cap462_carriage_goods_sea_hague_visby import evaluate

VECTORS = pathlib.Path("vectors/suites/cap462_carriage_goods_sea_hague_visby.json")
BASE = {"delivery_or_due_date": "2025-01-01", "suit_date": "2025-02-01"}


def test_vectors():
    data = json.loads(VECTORS.read_text())
    for case in data["vectors"]:
        result = evaluate(case["input"])
        for key, value in case["expect"].items():
            assert result[key] == value, (case["id"], key, result)


def test_validation():
    for bad in ({**BASE, "packages": -1}, {**BASE, "packages": True}, {**BASE, "packages": 1.5}, {**BASE, "apparent_damage": 1}, {**BASE, "unknown_key": 1}, {**BASE, "agreed_extension_days": 30}, {"delivery_or_due_date": "not-a-date", "suit_date": "2025-02-01"}):
        with pytest.raises(ValueError):
            evaluate(bad)


def test_notice_omitted_is_null():
    result = evaluate(BASE)
    assert result["notice_timely"] is None
    assert result["prima_facie_delivery"] is None
    assert result["verification_tier"] == "tier3_lean4_proved"
    assert result["warnings"] == []


def test_pre_commencement_steps_down():
    result = evaluate({"delivery_or_due_date": "1994-01-01", "suit_date": "1994-06-01"})
    assert result["verification_tier"] == "tier1_official_vectors"
    assert result["warnings"]


def test_declared_basis():
    result = evaluate({**BASE, "packages": 1, "claim_amount_sdr_cents": 900000, "nature_value_declared": True, "declared_value_sdr_cents": 800000})
    assert result["cap_basis"] == "declared_value"
    assert result["payable_sdr_cents"] == 800000


TOOL = "hk_cap462_carriage_goods_sea_hague_visby_eval"


def test_endpoint_422():
    payloads = [{}, {"delivery_or_due_date": "2025-01-01"}, {"delivery_or_due_date": "2025-13-01", "suit_date": "2025-02-01"}, {**BASE, "packages": -1}, {**BASE, "packages": True}, {**BASE, "unknown_key": 1}]
    for payload in payloads:
        RATE_LIMITER.configure(limit_rpm=None)
        try:
            with TestClient(app) as client:
                resp = client.post(f"/v1/eval/{TOOL}", json=payload)
                assert resp.status_code == 422, resp.text
        finally:
            RATE_LIMITER.configure(limit_rpm=None)


def test_boundaries_and_monotonicity():
    assert evaluate({**BASE, "suit_date": "2026-01-01"})["suit_timely"] is True
    assert evaluate({**BASE, "suit_date": "2026-01-02"})["suit_timely"] is False
    caps = [evaluate({**BASE, "packages": n, "claim_amount_sdr_cents": 10**9})["liability_cap_sdr_cents"] for n in range(5)]
    assert caps == sorted(caps)
    for bad in ({**BASE, "suit_date": "2024-12-31"}, {**BASE, "delivery_or_due_date": " 2025-01-01"}):
        with pytest.raises(ValueError):
            evaluate(bad)
