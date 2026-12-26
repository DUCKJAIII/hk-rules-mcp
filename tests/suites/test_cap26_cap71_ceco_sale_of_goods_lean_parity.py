"""Python-vs-Lean 4.36.0 differential parity for Cap. 26 & Cap. 71 (#413)."""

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
from hk_rules_mcp.rules.cap26_cap71_ceco_sale_of_goods import (
    LEAN_THEOREMS,
    LIABILITY_CATEGORIES,
    MAX_AMOUNT_CENTS,
    MAX_DAYS,
    MAX_SCH2_FACTORS,
    PARTY_ROLES,
    SCHEDULE1_CATEGORIES,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap26_cap71_ceco_sale_of_goods_eval"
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
        [str(binary), "cap26-cap71-ceco", *args], check=False, text=True, capture_output=True, timeout=10
    )
    return proc.returncode, json.loads(proc.stdout)


def _b(v: bool) -> str:
    return "true" if v else "false"


def _to_cli_args(args: dict[str, Any]) -> list[str]:
    raw_cap = args.get("proposed_liability_cap_cents")
    cap_str = "none" if raw_cap is None else str(raw_cap)
    return [
        args["contract_date"],
        args["liability_category"],
        args["party_role"],
        _b(args.get("is_written_standard_terms", False)),
        _b(args.get("is_goods_supply_contract", True)),
        _b(args.get("is_non_contractual_notice", False)),
        _b(args.get("parties_different_states", False)),
        _b(args.get("has_cross_border_carriage_or_offer_delivery", False)),
        _b(args.get("proper_law_is_hk_only_by_choice", False)),
        _b(args.get("foreign_law_clause_selected", False)),
        _b(args.get("foreign_law_evasion_or_hk_consumer", False)),
        args.get("schedule1_category", "none"),
        _b(args.get("reasonableness_test_satisfied", False)),
        _b(args.get("post_dispute_written_consent", False)),
        str(args.get("sch2_factors_met_count", 0)),
        _b(args.get("seller_in_course_of_business", True)),
        _b(args.get("defect_drawn_to_attention_or_examined", False)),
        _b(args.get("buyer_intimated_acceptance", False)),
        _b(args.get("buyer_inconsistent_act", False)),
        str(args.get("days_retained_after_delivery", 0)),
        str(args.get("reasonable_inspection_days", 14)),
        _b(args.get("had_reasonable_opportunity_to_examine", True)),
        str(args.get("claim_amount_cents", 0)),
        cap_str,
    ]


def _assert_parity(binary: Path, args: dict[str, Any]) -> None:
    code, lean = _run_lean(binary, _to_cli_args(args))
    assert code == 0, (args, lean)
    py = execute_tool(TOOL, args)
    assert lean == {k: v for k, v in py.items() if k not in PYTHON_ONLY_KEYS}, args


def test_cap26_cap71_vectors_parity(lean_bin: Path) -> None:
    vec_doc = json.loads(
        (REPO_ROOT / "vectors" / "suites" / "cap26_cap71_ceco_sale_of_goods.json").read_text(encoding="utf-8")
    )
    cases = [v["input"] for v in vec_doc["vectors"]]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap26_cap71_boundary_and_fuzz_parity(lean_bin: Path) -> None:
    cases: list[dict[str, Any]] = [
        {
            "contract_date": "1900-01-01",
            "liability_category": "death_personal_injury_negligence",
            "party_role": "consumer",
            "sch2_factors_met_count": 0,
            "days_retained_after_delivery": 0,
            "reasonable_inspection_days": 1,
            "claim_amount_cents": 0,
            "proposed_liability_cap_cents": 0,
        },
        {
            "contract_date": "2100-12-31",
            "liability_category": "sogo_s16_quality_fitness",
            "party_role": "b2b_non_consumer",
            "is_written_standard_terms": True,
            "schedule1_category": "marine_salvage_towage_charterparty",
            "reasonableness_test_satisfied": True,
            "sch2_factors_met_count": MAX_SCH2_FACTORS,
            "days_retained_after_delivery": MAX_DAYS,
            "reasonable_inspection_days": MAX_DAYS,
            "claim_amount_cents": MAX_AMOUNT_CENTS,
            "proposed_liability_cap_cents": MAX_AMOUNT_CENTS,
        },
    ]

    rng = random.Random(26_71_2026)
    dates = ["1990-11-30", "1990-12-01", "1994-10-21", "2026-06-01", "2026-12-26"]
    cents = [0, 1, 99, 1_000_000, 10_000_000, 50_000_000]
    opt_caps: list[int | None] = [None, 0, 1, 99, 1_000_000, 10_000_000, 50_000_000]
    days = [0, 1, 13, 14, 15, 365]
    inspection_days = [1, 2, 13, 14, 15, 365]
    for _ in range(48):
        cases.append(
            {
                "contract_date": rng.choice(dates),
                "liability_category": rng.choice(LIABILITY_CATEGORIES),
                "party_role": rng.choice(PARTY_ROLES),
                "is_written_standard_terms": rng.choice([False, True]),
                "is_goods_supply_contract": rng.choice([False, True]),
                "is_non_contractual_notice": rng.choice([False, True]),
                "parties_different_states": rng.choice([False, True]),
                "has_cross_border_carriage_or_offer_delivery": rng.choice([False, True]),
                "proper_law_is_hk_only_by_choice": rng.choice([False, True]),
                "foreign_law_clause_selected": rng.choice([False, True]),
                "foreign_law_evasion_or_hk_consumer": rng.choice([False, True]),
                "schedule1_category": rng.choice(SCHEDULE1_CATEGORIES),
                "reasonableness_test_satisfied": rng.choice([False, True]),
                "post_dispute_written_consent": rng.choice([False, True]),
                "sch2_factors_met_count": rng.randint(0, MAX_SCH2_FACTORS),
                "seller_in_course_of_business": rng.choice([False, True]),
                "defect_drawn_to_attention_or_examined": rng.choice([False, True]),
                "buyer_intimated_acceptance": rng.choice([False, True]),
                "buyer_inconsistent_act": rng.choice([False, True]),
                "days_retained_after_delivery": rng.choice(days),
                "reasonable_inspection_days": rng.choice(inspection_days),
                "had_reasonable_opportunity_to_examine": rng.choice([False, True]),
                "claim_amount_cents": rng.choice(cents),
                "proposed_liability_cap_cents": rng.choice(opt_caps),
            }
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap26_cap71_lean_bad_cli_rejected(lean_bin: Path) -> None:
    code, err = _run_lean(
        lean_bin,
        _to_cli_args(
            {
                "contract_date": "2026-6-1",
                "liability_category": "sogo_s14_title",
                "party_role": "consumer",
            }
        ),
    )
    assert code == 1
    assert err["ok"] is False

    code2, err2 = _run_lean(
        lean_bin,
        _to_cli_args(
            {
                "contract_date": "2026-06-01",
                "liability_category": "sogo_s14_title",
                "party_role": "consumer",
                "sch2_factors_met_count": MAX_SCH2_FACTORS + 1,
            }
        ),
    )
    assert code2 == 1
    assert err2["ok"] is False

    code3, err3 = _run_lean(
        lean_bin,
        _to_cli_args(
            {
                "contract_date": "2026-06-01",
                "liability_category": "sogo_s14_title",
                "party_role": "consumer",
                "reasonable_inspection_days": 0,
            }
        ),
    )
    assert code3 == 1
    assert err3["ok"] is False
    assert LEAN_THEOREMS
