import json
import os
import pathlib
import subprocess

import pytest

from hk_rules_mcp.rules.cap462_carriage_goods_sea_hague_visby import evaluate

BIN = pathlib.Path(".lake/build/bin/hk-rules")
if not BIN.exists() and BIN.with_suffix(".exe").exists():
    BIN = BIN.with_suffix(".exe")
PYTHON_ONLY = {"ok", "rule_id", "delivery_or_due_date", "suit_date", "agreed_extension_days", "claim_amount_sdr_cents", "warnings", "indemnity_window_note", "verification_tier", "fact_file", "fact_provenance", "lean_theorems", "citations", "source_url", "notes"}


def cli_args(a):
    def b(k, d=False):
        return "1" if a.get(k, d) else "0"

    def n(k):
        return str(a.get(k, 0))

    return [a["delivery_or_due_date"], a["suit_date"], a.get("notice_date") or "-", b("apparent_damage", True), n("agreed_extension_days"), b("extension_agreed"), n("packages"), n("container_enumerated_packages"), b("container_used"), n("gross_weight_grams"), n("claim_amount_sdr_cents"), n("declared_value_sdr_cents"), b("nature_value_declared"), b("intentional_or_reckless"), n("sdr_hkd_rate_cents_per_sdr"), a.get("indemnity_settlement_date") or "-", a.get("indemnity_suit_date") or "-"]


@pytest.mark.skipif(not BIN.exists() and os.environ.get("HK_RULES_REQUIRE_LEAN") != "1", reason="lean binary not built")
def test_lean_parity():
    assert BIN.exists(), "lean binary required but not built"
    data = json.loads(pathlib.Path("vectors/suites/cap462_carriage_goods_sea_hague_visby.json").read_text())
    for case in data["vectors"]:
        out = subprocess.run([str(BIN), "cap462-carriage-goods-sea-hague-visby", *cli_args(case["input"])], capture_output=True, text=True, check=True, timeout=10)
        lean = json.loads(out.stdout)
        py = {k: v for k, v in evaluate(case["input"]).items() if k not in PYTHON_ONLY}
        assert lean == py, case["id"]
