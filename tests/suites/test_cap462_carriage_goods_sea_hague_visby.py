import json
import pathlib

import pytest

from hk_rules_mcp.rules.cap462_carriage_goods_sea_hague_visby import evaluate

VECTORS = pathlib.Path("vectors/suites/cap462_carriage_goods_sea_hague_visby.json")


def test_vectors():
    data = json.loads(VECTORS.read_text())
    for case in data["cases"]:
        result = evaluate(case["input"])
        for key, value in case["expected"].items():
            assert result[key] == value, (case["name"], key, result)


def test_validation():
    with pytest.raises(ValueError):
        evaluate({"delivery_or_due_date": "2025-01-01", "suit_date": "2025-02-01", "packages": -1})
    with pytest.raises(ValueError):
        evaluate({"delivery_or_due_date": "2025-01-01", "suit_date": "2025-02-01", "packages": True})
    with pytest.raises(ValueError):
        evaluate({"delivery_or_due_date": "not-a-date", "suit_date": "2025-02-01"})


def test_notice_prima_facie():
    result = evaluate({"delivery_or_due_date": "2025-01-01", "suit_date": "2025-02-01"})
    assert result["notice_timely"] is False
    assert result["prima_facie_delivery"] is True
    assert result["verification_tier"] == "tier3_lean4_proved"
