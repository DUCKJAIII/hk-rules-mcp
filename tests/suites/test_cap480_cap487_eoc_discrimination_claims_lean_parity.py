"""Python-vs-Lean 4.36.0 differential parity for Cap. 480/487/527/602 EOC discrimination claims (#418)."""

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
from hk_rules_mcp.rules.cap480_cap487_eoc_discrimination_claims import (
    CLAIM_BASES,
    EXEMPTIONS,
    LEAN_THEOREMS,
    ORDINANCES,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_eoc_discrimination_claims_eval"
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
        [str(binary), "cap480-eoc", *args], check=False, text=True, capture_output=True, timeout=10
    )
    return proc.returncode, json.loads(proc.stdout)


def _b(v: bool) -> str:
    return "true" if v else "false"


def _to_cli_args(args: dict[str, Any]) -> list[str]:
    return [
        args["ordinance"],
        args["claim_basis"],
        args["assessment_date"],
        args["act_date"],
        args.get("act_end_date", "-"),
        str(args["employee_count"]),
        args.get("exemption_claimed", "none"),
        _b(args["eoc_complaint_filed"]),
        args.get("eoc_complaint_date", "-"),
        _b(args.get("eoc_disposed", False)),
        args.get("eoc_disposal_date", "-"),
        _b(args["court_proceedings_filed"]),
        args.get("court_filing_date", "-"),
        _b(args["acted_in_course_of_employment"]),
        _b(args["has_written_policy"]),
        _b(args["has_staff_training"]),
        _b(args["has_grievance_mechanism"]),
        _b(args["took_prompt_remedial_action"]),
    ]


def _assert_parity(binary: Path, args: dict[str, Any]) -> None:
    code, lean = _run_lean(binary, _to_cli_args(args))
    assert code == 0, (args, lean)
    py = execute_tool(TOOL, args)
    assert lean == {k: v for k, v in py.items() if k not in PYTHON_ONLY_KEYS}, args
    assert py["lean_theorems"] == list(LEAN_THEOREMS)


def test_eoc_vectors_parity(lean_bin: Path) -> None:
    vec_doc = json.loads(
        (REPO_ROOT / "vectors" / "suites" / "cap480_cap487_eoc_discrimination_claims.json").read_text(
            encoding="utf-8"
        )
    )
    cases = [v["input"] for v in vec_doc["vectors"]]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_eoc_strict_cli_rejections(lean_bin: Path) -> None:
    base = [
        "sdo_cap480",
        "direct_discrimination",
        "2026-01-15",
        "2025-06-15",
        "-",
        "10",
        "none",
        "false",
        "-",
        "false",
        "-",
        "false",
        "-",
        "true",
        "true",
        "true",
        "true",
        "true",
    ]
    bad_mutations = [
        (5, "05"),  # leading zero rejected
        (5, "-1"),
        (2, "2026-01-15 "),  # trailing whitespace rejected
        (3, " 2025-06-15"),  # leading whitespace rejected
        (3, "2026-01-16"),  # act after assessment
    ]
    for idx, val in bad_mutations:
        mut = list(base)
        mut[idx] = val
        code, payload = _run_lean(lean_bin, mut)
        assert code == 1 and payload["ok"] is False, (idx, val, payload)


def test_eoc_fuzz_parity(lean_bin: Path) -> None:
    rng = random.Random(418)
    cases: list[dict[str, Any]] = []
    for _ in range(40):
        year = rng.choice([1995, 1996, 1997, 2009, 2012, 2019, 2020, 2021, 2023, 2024, 2025])
        month = rng.randint(1, 10)
        day = rng.randint(1, 28)
        act_d = f"{year:04d}-{month:02d}-{day:02d}"
        assess_d = f"{year + rng.randint(0, 3):04d}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        if assess_d < act_d:
            assess_d = act_d
        eoc_filed = rng.choice([True, False])
        eoc_disp = eoc_filed and rng.choice([True, False])
        court_filed = rng.choice([True, False])
        c: dict[str, Any] = {
            "ordinance": rng.choice(ORDINANCES),
            "claim_basis": rng.choice(CLAIM_BASES),
            "assessment_date": assess_d,
            "act_date": act_d,
            "employee_count": rng.choice([0, 4, 5, 6, 50, 1000]),
            "exemption_claimed": rng.choice(EXEMPTIONS),
            "eoc_complaint_filed": eoc_filed,
            "eoc_disposed": eoc_disp,
            "court_proceedings_filed": court_filed,
            "acted_in_course_of_employment": rng.choice([True, False]),
            "has_written_policy": rng.choice([True, False]),
            "has_staff_training": rng.choice([True, False]),
            "has_grievance_mechanism": rng.choice([True, False]),
            "took_prompt_remedial_action": rng.choice([True, False]),
        }
        if eoc_filed:
            c["eoc_complaint_date"] = act_d
        if eoc_disp:
            c["eoc_disposal_date"] = assess_d
        if court_filed:
            c["court_filing_date"] = assess_d
        cases.append(c)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))
