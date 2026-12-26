"""Python-vs-Lean 4.36.0 differential parity for Cap. 155 Sch. 7 & Cap. 155S Exposure Limits (#368)."""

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
from hk_rules_mcp.rules.cap155s_banking_exposure_capital import (
    AI_TIERS,
    LEAN_THEOREMS,
    MAX_AMOUNT_CENTS,
    MAX_MONTHS,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap155s_banking_exposure_eval"
PYTHON_ONLY_KEYS = {"fact_provenance", "lean_theorem_kinds"}


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override:
        binary = Path(override)
    else:
        base = REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules"
        binary = base.with_suffix(".exe") if (not base.is_file() and base.with_suffix(".exe").is_file()) else base
    if not binary.is_file():
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            raise FileNotFoundError(f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {binary}")
        pytest.skip("Lean binary not built (--fast mode)")
    return binary


def _run_lean(binary: Path, args: list[str]) -> tuple[int, dict[str, Any]]:
    proc = subprocess.run(
        [str(binary), "cap155s-banking", *args], check=False, text=True, capture_output=True, timeout=10
    )
    return proc.returncode, json.loads(proc.stdout)


def _b(v: bool) -> str:
    return "true" if v else "false"


def _to_cli_args(args: dict[str, Any]) -> list[str]:
    return [
        args["assessment_date"],
        args["ai_tier"],
        str(args.get("paid_up_capital_cents", 0)),
        str(args.get("deposit_amount_cents", 0)),
        str(args.get("deposit_maturity_months", 0)),
        str(args.get("tier1_capital_cents", 0)),
        str(args.get("single_counterparty_exposure_cents", 0)),
        _b(args.get("is_local_gsib", False)),
        _b(args.get("counterparty_is_gsib", False)),
        str(args.get("equity_exposure_cents", 0)),
        str(args.get("connected_parties_total_exposure_cents", 0)),
        str(args.get("connected_natural_persons_total_exposure_cents", 0)),
        str(args.get("single_connected_natural_person_exposure_cents", 0)),
    ]


def _assert_parity(binary: Path, args: dict[str, Any]) -> None:
    code, lean = _run_lean(binary, _to_cli_args(args))
    assert code == 0, (args, lean)
    py = execute_tool(TOOL, args)
    assert lean == {k: v for k, v in py.items() if k not in PYTHON_ONLY_KEYS}, args


def test_cap155s_vectors_parity(lean_bin: Path) -> None:
    vec_doc = json.loads(
        (REPO_ROOT / "vectors" / "suites" / "cap155s_banking_exposure_capital.json").read_text(encoding="utf-8")
    )
    cases = [v["input"] for v in vec_doc["vectors"]]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap155s_boundary_and_fuzz_parity(lean_bin: Path) -> None:
    cases: list[dict[str, Any]] = [
        {
            "assessment_date": "1900-01-01",
            "ai_tier": "deposit_taking_company",
            "paid_up_capital_cents": 0,
            "deposit_amount_cents": 0,
            "deposit_maturity_months": 0,
            "tier1_capital_cents": 99,
            "is_local_gsib": True,
            "counterparty_is_gsib": True,
        },
        {
            "assessment_date": "2100-12-31",
            "ai_tier": "licensed_bank",
            "paid_up_capital_cents": MAX_AMOUNT_CENTS,
            "deposit_amount_cents": MAX_AMOUNT_CENTS,
            "deposit_maturity_months": MAX_MONTHS,
            "tier1_capital_cents": MAX_AMOUNT_CENTS,
            "single_counterparty_exposure_cents": MAX_AMOUNT_CENTS,
            "is_local_gsib": True,
            "counterparty_is_gsib": True,
            "equity_exposure_cents": MAX_AMOUNT_CENTS,
            "connected_parties_total_exposure_cents": MAX_AMOUNT_CENTS,
            "connected_natural_persons_total_exposure_cents": MAX_AMOUNT_CENTS,
            "single_connected_natural_person_exposure_cents": MAX_AMOUNT_CENTS,
        },
    ]

    rng = random.Random(155_2026)
    dates = ["2019-06-30", "2019-07-01", "2025-12-31", "2026-01-01", "2026-12-26"]
    caps = [0, 1, 2_499_999_999, 2_500_000_000, 9_999_999_999, 10_000_000_000, 29_999_999_999, 30_000_000_000]
    t1s = [0, 1, 99, 100, 10_000, 10_000_000_000, 20_000_000_000, 40_000_000_000, 100_000_000_000, 1_000_000_000_000]
    for _ in range(45):
        t1 = rng.choice(t1s)
        cases.append(
            {
                "assessment_date": rng.choice(dates),
                "ai_tier": rng.choice(AI_TIERS),
                "paid_up_capital_cents": rng.choice(caps),
                "deposit_amount_cents": rng.choice([0, 9_999_999, 10_000_000, 49_999_999, 50_000_000, 100_000_000]),
                "deposit_maturity_months": rng.choice([0, 1, 2, 3, 12]),
                "tier1_capital_cents": t1,
                "single_counterparty_exposure_cents": rng.choice(
                    [0, (t1 * 1500) // 10_000, (t1 * 1500) // 10_000 + 1, (t1 * 2500) // 10_000, (t1 * 2500) // 10_000 + 1]
                ),
                "is_local_gsib": rng.choice([False, True]),
                "counterparty_is_gsib": rng.choice([False, True]),
                "equity_exposure_cents": rng.choice([0, (t1 * 2500) // 10_000, (t1 * 2500) // 10_000 + 1]),
                "connected_parties_total_exposure_cents": rng.choice(
                    [0, (t1 * 1500) // 10_000, (t1 * 1500) // 10_000 + 1]
                ),
                "connected_natural_persons_total_exposure_cents": rng.choice(
                    [0, (t1 * 500) // 10_000, (t1 * 500) // 10_000 + 1]
                ),
                "single_connected_natural_person_exposure_cents": rng.choice(
                    [0, 500_000_000, 1_000_000_000, 1_000_000_001, 2_000_000_000, 2_000_000_001]
                ),
            }
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap155s_cli_rejects_malformed_inputs(lean_bin: Path) -> None:
    base = _to_cli_args({"assessment_date": "2026-01-01", "ai_tier": "licensed_bank"})
    mutations: list[tuple[int, str]] = [
        (0, "2026-1-1"),
        (0, " 2026-01-01"),
        (0, "1899-12-31"),
        (0, "2101-01-01"),
        (1, "shadow_bank"),
        (2, "-1"),
        (2, "1_000"),
        (2, str(MAX_AMOUNT_CENTS + 1)),
        (4, str(MAX_MONTHS + 1)),
        (7, "yes"),
        (8, "1"),
        (12, str(MAX_AMOUNT_CENTS + 1)),
    ]
    for idx, bad_val in mutations:
        mutated = list(base)
        mutated[idx] = bad_val
        code, body = _run_lean(lean_bin, mutated)
        assert code == 1, (idx, bad_val, body)
        assert body["ok"] is False

    proc = subprocess.run(
        [str(lean_bin), "cap155s-banking", "only-one"],
        check=False,
        text=True,
        capture_output=True,
        timeout=10,
    )
    assert proc.returncode == 1
    assert "Usage:" in proc.stderr
    assert len(LEAN_THEOREMS) == 8
