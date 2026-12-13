"""Boundary, HTTP 422, and Python-vs-Lean 4.36.0 differential parity tests for IRD shared-cap & joint election (#5)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from server import engine
from server.mcp_server import RATE_LIMITER, app
from server.rules.cap112_salaries_joint_qdap import eval_salaries_joint_qdap

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _resolve_lean_bin() -> Path | None:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override and Path(override).is_file():
        return Path(override)
    cand = REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules"
    if cand.is_file():
        return cand
    if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
        raise FileNotFoundError(f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {cand}")
    return None


def test_ird_shared_cap_qdap_tvc_and_rest_422() -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    for bad in (
        {"spouse1_gross_income_cents": -1, "spouse2_gross_income_cents": 0},
        {"spouse1_gross_income_cents": 100.5, "spouse2_gross_income_cents": 0},
        {"spouse1_gross_income_cents": 100_000, "spouse2_gross_income_cents": 0, "spouse1_qdap_cents": True},
    ):
        resp = client.post("/v1/eval/hk_salaries_joint_qdap_eval", json=bad)
        assert resp.status_code == 422


def test_ird_shared_cap_and_married_election_python_vs_lean_differential_parity() -> None:
    binary = _resolve_lean_bin()
    if binary is None:
        pytest.skip("Lean binary not built (--fast mode)")

    # 1. Single-taxpayer engine.eval_tax("salaries", ..., qdap=q, tvc=t) vs Lean tax-joint (with zero spouse 2)
    for qdap in (0, 3_000_000, 5_999_999, 6_000_000, 7_000_000):
        for tvc in (0, 3_000_000, 6_000_001):
            py_single = engine.eval_tax("salaries", 50_000_000, mpf=2_000_000, allow=13_200_000, qdap=qdap, tvc=tvc)
            proc = subprocess.run(
                [
                    str(binary),
                    "tax-joint",
                    f"50000000:2000000:{qdap}:{tvc}:0:0",
                    "0:0:0:0:0:0",
                ],
                check=True,
                text=True,
                capture_output=True,
                timeout=10,
            )
            ln_single = json.loads(proc.stdout)
            assert py_single["capped_qdap_tvc_cents"] == ln_single["spouse1_capped_qdap_tvc_cents"]
            assert py_single["tax_payable_cents"] == ln_single["spouse1_separate_tax_cents"]

    # 2. Married couple separate vs. joint election parity across single-earner, dual-earner, and standard-rate >HK$5M caps
    spouse_profiles = [
        (0, 0, 0, 0, 0, 0),
        (8_000_000, 400_000, 0, 0, 0, 0),
        (45_000_000, 1_800_000, 4_000_000, 3_500_000, 1_000_000, 13_000_000),
        (90_000_000, 3_000_000, 6_000_000, 2_000_000, 0, 0),
        (600_000_000, 1_800_000, 6_000_000, 0, 0, 0),
    ]
    parity_keys = (
        "ok",
        "rule_id",
        "verification_tier",
        "spouse1_capped_qdap_tvc_cents",
        "spouse2_capped_qdap_tvc_cents",
        "spouse1_separate_tax_cents",
        "spouse2_separate_tax_cents",
        "separate_total_tax_cents",
        "joint_net_income_cents",
        "joint_progressive_tax_cents",
        "joint_standard_tax_cents",
        "joint_total_tax_cents",
        "optimal_tax_cents",
        "joint_assessment_recommended",
        "election_savings_cents",
        "lean_theorems",
    )
    for s1 in spouse_profiles:
        for s2 in spouse_profiles:
            py_res = eval_salaries_joint_qdap(
                spouse1_gross_income_cents=s1[0],
                spouse1_mpf_paid_cents=s1[1],
                spouse1_qdap_cents=s1[2],
                spouse1_tvc_cents=s1[3],
                spouse1_other_deductions_cents=s1[4],
                spouse1_extra_allowances_cents=s1[5],
                spouse2_gross_income_cents=s2[0],
                spouse2_mpf_paid_cents=s2[1],
                spouse2_qdap_cents=s2[2],
                spouse2_tvc_cents=s2[3],
                spouse2_other_deductions_cents=s2[4],
                spouse2_extra_allowances_cents=s2[5],
            )
            proc = subprocess.run(
                [
                    str(binary),
                    "tax-joint",
                    ":".join(str(x) for x in s1),
                    ":".join(str(x) for x in s2),
                ],
                check=True,
                text=True,
                capture_output=True,
                timeout=10,
            )
            ln_res = json.loads(proc.stdout)
            for k in parity_keys:
                assert py_res[k] == ln_res[k], f"Mismatch on {k} for ({s1}, {s2})"
            assert py_res["optimal_tax_cents"] <= py_res["separate_total_tax_cents"]
            assert py_res["optimal_tax_cents"] <= py_res["joint_total_tax_cents"]
