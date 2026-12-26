"""Python-vs-Lean 4.36.0 differential parity for Cap. 41 & Cap. 41R RBC (#369)."""

from __future__ import annotations

import json
import os
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.mcp_server import execute_tool
from hk_rules_mcp.rules.cap41_rbc_intermediary_gates import (
    INSURER_CATEGORIES,
    LEAN_THEOREMS,
    MAX_AMOUNT_CENTS,
    MAX_CPD_TENTHS,
    MAX_DAYS,
    MAX_MONTHS,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap41_rbc_intermediary_eval"
PYTHON_ONLY_KEYS = {"fact_provenance", "lean_theorem_kinds"}


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override:
        binary = Path(override)
    else:
        base = REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules"
        binary = base if base.is_file() else base.with_suffix(".exe")
    if not binary.is_file():
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            raise FileNotFoundError(f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {base}")
        pytest.skip("Lean binary not built (--fast mode)")
    return binary


def _run_lean(binary: Path, args: list[str]) -> tuple[int, dict[str, Any]]:
    proc = subprocess.run(
        [str(binary), "cap41-rbc", *args], check=False, text=True, capture_output=True, timeout=10
    )
    return proc.returncode, json.loads(proc.stdout)


def _b(v: bool) -> str:
    return "true" if v else "false"


def _to_cli_args(args: dict[str, Any]) -> list[str]:
    return [
        args["assessment_date"],
        args["insurer_category"],
        str(args.get("paid_up_capital_cents", 0)),
        str(args.get("capital_base_cents", 0)),
        str(args.get("pca_cents", 0)),
        str(args.get("tier2_capital_cents", 0)),
        str(args.get("licence_duration_months", 36)),
        str(args.get("renewal_days_before_expiry", 45)),
        str(args.get("cpd_non_elearning_hours_tenths", 150)),
        str(args.get("cpd_elearning_hours_tenths", 0)),
        str(args.get("cpd_ethics_hours_tenths", 30)),
        _b(args.get("misconduct_alleged", False)),
        str(args.get("profit_or_loss_avoided_cents", 0)),
    ]


def _assert_parity(binary: Path, args: dict[str, Any]) -> None:
    code, lean = _run_lean(binary, _to_cli_args(args))
    assert code == 0, (args, lean)
    py = execute_tool(TOOL, args)
    assert lean == {k: v for k, v in py.items() if k not in PYTHON_ONLY_KEYS}, args


def test_cap41_vectors_parity(lean_bin: Path) -> None:
    vec_doc = json.loads(
        (REPO_ROOT / "vectors" / "suites" / "cap41_rbc_intermediary_gates.json").read_text(encoding="utf-8")
    )
    cases = [v["input"] for v in vec_doc["vectors"]]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap41_boundary_and_fuzz_parity(lean_bin: Path) -> None:
    cases: list[dict[str, Any]] = [
        {
            "assessment_date": "1900-01-01",
            "insurer_category": "general",
            "paid_up_capital_cents": 0,
            "capital_base_cents": 0,
            "pca_cents": 0,
            "tier2_capital_cents": 0,
        },
        {
            "assessment_date": "2024-07-01",
            "insurer_category": "composite",
            "paid_up_capital_cents": 2_000_000_000,
            "capital_base_cents": 2_500_000_001,
            "pca_cents": 5_000_000_001,
            "tier2_capital_cents": 2_500_000_001,
            "misconduct_alleged": True,
            "profit_or_loss_avoided_cents": 333_333_334,
        },
        {
            "assessment_date": "2100-12-31",
            "insurer_category": "statutory",
            "paid_up_capital_cents": MAX_AMOUNT_CENTS,
            "capital_base_cents": MAX_AMOUNT_CENTS,
            "pca_cents": MAX_AMOUNT_CENTS,
            "tier2_capital_cents": MAX_AMOUNT_CENTS,
            "licence_duration_months": MAX_MONTHS,
            "renewal_days_before_expiry": MAX_DAYS,
            "cpd_non_elearning_hours_tenths": MAX_CPD_TENTHS,
            "cpd_elearning_hours_tenths": MAX_CPD_TENTHS,
            "cpd_ethics_hours_tenths": MAX_CPD_TENTHS,
            "misconduct_alleged": True,
            "profit_or_loss_avoided_cents": MAX_AMOUNT_CENTS,
        },
    ]

    rng = random.Random(41_2024)
    for _ in range(40):
        non_el = rng.choice([0, 99, 100, 120, 150])
        el = rng.choice([0, 25, 49, 50, 51, 100, 150])
        eth = min(rng.choice([0, 29, 30, 31]), non_el + el)
        cases.append(
            {
                "assessment_date": rng.choice(
                    ["1900-01-01", "2024-06-30", "2024-07-01", "2025-07-31", "2025-08-01", "2026-08-01"]
                ),
                "insurer_category": rng.choice(INSURER_CATEGORIES),
                "paid_up_capital_cents": rng.choice([0, 199_999_999, 200_000_000, 1_000_000_000, 2_000_000_000]),
                "capital_base_cents": rng.choice([0, 1_500_000_000, 1_999_999_999, 2_000_000_000, 2_500_000_001, 5_000_000_001]),
                "pca_cents": rng.choice([0, 1, 1_000_000_000, 3_000_000_000, 5_000_000_000, 5_000_000_001]),
                "tier2_capital_cents": rng.choice([0, 500_000_000, 2_500_000_000, 2_500_000_001]),
                "licence_duration_months": rng.choice([0, 12, 35, 36, 37]),
                "renewal_days_before_expiry": rng.choice([0, 44, 45, 46, 90]),
                "cpd_non_elearning_hours_tenths": non_el,
                "cpd_elearning_hours_tenths": el,
                "cpd_ethics_hours_tenths": eth,
                "misconduct_alleged": rng.choice([False, True]),
                "profit_or_loss_avoided_cents": rng.choice([0, 100_000_000, 333_333_333, 333_333_334, 1_000_000_000]),
            }
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap41_cli_rejects_malformed_inputs(lean_bin: Path) -> None:
    base = _to_cli_args({"assessment_date": "2024-07-01", "insurer_category": "general"})
    mutations: list[tuple[int, str]] = [
        (0, "2024-7-1"),
        (0, " 2024-07-01"),
        (0, "2024-02-30"),
        (0, "1899-12-31"),
        (0, "2101-01-01"),
        (1, "reinsurer"),
        (2, "-1"),
        (2, str(MAX_AMOUNT_CENTS + 1)),
        (6, str(MAX_MONTHS + 1)),
        (7, str(MAX_DAYS + 1)),
        (9, str(MAX_CPD_TENTHS + 1)),
        (11, "yes"),
    ]
    for idx, bad_val in mutations:
        mutated = list(base)
        mutated[idx] = bad_val
        code, body = _run_lean(lean_bin, mutated)
        assert code == 1, (idx, bad_val, body)
        assert body["ok"] is False

    # Ethics CPD cannot exceed total submitted CPD hours
    bad_eth = list(base)
    bad_eth[8] = "10"
    bad_eth[9] = "10"
    bad_eth[10] = "21"
    code, body = _run_lean(lean_bin, bad_eth)
    assert code == 1, body
    assert body["ok"] is False

    proc = subprocess.run(
        [str(lean_bin), "cap41-rbc", "only-one"],
        check=False,
        text=True,
        capture_output=True,
        timeout=10,
    )
    assert proc.returncode == 1
    assert proc.stderr.strip()


def test_cap41_tier3_theorem_list_consistent() -> None:
    assert len(LEAN_THEOREMS) == 9
    kinds = json.loads(
        (REPO_ROOT / "hk_rules_mcp" / "lean_kinds" / "insurance_rbc_intermediary.json").read_text(encoding="utf-8")
    )
    assert set(kinds.keys()) == set(LEAN_THEOREMS)
    assert set(kinds.values()) == {"general_property"}
