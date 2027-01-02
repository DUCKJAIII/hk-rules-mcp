"""Differential parity tests between Python plugin and Lean 4.36.0 `hk-rules cap112-double-tax-credit`."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.mcp_server import RATE_LIMITER, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap112_double_tax_credit_s50.json"
TOOL = "hk_cap112_double_tax_credit_eval"


def _find_lean_binary() -> Path | None:
    env_bin = os.environ.get("HK_RULES_BIN")
    if env_bin:
        candidate = Path(env_bin)
        if candidate.is_file():
            if sys.platform == "win32" and candidate.read_bytes()[:4] == b"\x7fELF":
                raise RuntimeError(f"HK_RULES_BIN points to an ELF binary on Windows: {candidate}")
            return candidate
        return None
    names = ("hk-rules.exe", "hk-rules") if sys.platform == "win32" else ("hk-rules", "hk-rules.exe")
    for name in names:
        candidate = REPO_ROOT / ".lake" / "build" / "bin" / name
        if candidate.is_file():
            if sys.platform == "win32" and candidate.read_bytes()[:4] == b"\x7fELF":
                continue
            return candidate
    return None


def _require_binary() -> Path:
    binary = _find_lean_binary()
    if binary is None:
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            pytest.fail("HK_RULES_REQUIRE_LEAN=1 but usable hk-rules binary was not found")
        pytest.skip("hk-rules Lean binary not built")
    return binary


def _b(v: bool | None, default: bool = False) -> str:
    val = default if v is None else v
    return "true" if val else "false"


def _s(v: Any, default: str = "") -> str:
    return default if v is None else str(v)


def _to_cli_args(payload: dict[str, Any]) -> list[str]:
    mode = str(payload["mode"])
    if mode == "credit_cap_and_deduction":
        return [
            "cap112-double-tax-credit",
            mode,
            _s(payload.get("arrangement_type")),
            _s(payload.get("income_class")),
            _s(payload.get("ya_start_year")),
            _s(payload.get("income_date")),
            _b(payload.get("is_hk_resident"), default=True),
            _s(payload.get("foreign_tax_paid_cents")),
            _s(payload.get("underlying_foreign_tax_cents"), "0"),
            _s(payload.get("dividend_equity_holding_bps"), "0"),
            _s(payload.get("minimized_foreign_tax_cents"), ""),
            _s(payload.get("hk_tax_attributable_cents")),
            _s(payload.get("foreign_top_up_tax_kind"), "none"),
        ]
    if mode == "claim_window_s50_9":
        return [
            "cap112-double-tax-credit",
            mode,
            _s(payload.get("arrangement_type"), "cdta_s50"),
            _s(payload.get("ya_start_year")),
            _s(payload.get("hk_assessment_notice_date"), ""),
            _s(payload.get("claim_date")),
        ]
    return [
        "cap112-double-tax-credit",
        mode,
        _s(payload.get("adjustment_direction")),
        _s(payload.get("ya_start_year")),
        _s(payload.get("adjustment_date")),
        _s(payload.get("action_date")),
        _s(payload.get("excess_relief_cents"), "0"),
        _b(payload.get("has_reasonable_excuse"), default=False),
    ]


def _run_lean(binary: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(binary), *args],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def test_lean_parity_all_vectors() -> None:
    binary = _require_binary()
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
        for vec in doc["vectors"]:
            py_res = dict(execute_tool(TOOL, vec["input"]))
            py_res.pop("fact_provenance", None)
            py_res.pop("lean_theorem_kinds", None)
            proc = _run_lean(binary, _to_cli_args(vec["input"]))
            assert proc.returncode == 0, f"{vec['id']} failed: {proc.stdout} {proc.stderr}"
            lean_res = json.loads(proc.stdout)
            assert lean_res == py_res, f"{vec['id']} mismatch:\nLEAN={lean_res}\nPY={py_res}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_lean_parity_boundary_cliffs() -> None:
    binary = _require_binary()
    cases: list[dict[str, Any]] = [
        # 999 / 1000 / 1001 bps underlying dividend threshold
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2024,
            "arrangement_type": "cdta_s50",
            "income_class": "dividend",
            "income_date": "2024-05-01",
            "is_hk_resident": True,
            "foreign_tax_paid_cents": 100000,
            "underlying_foreign_tax_cents": 500000,
            "dividend_equity_holding_bps": 999,
            "hk_tax_attributable_cents": 1000000,
        },
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2025,
            "arrangement_type": "non_cdta_fsie_s50aaa",
            "income_class": "dividend",
            "income_date": "2025-01-01",
            "is_hk_resident": True,
            "foreign_tax_paid_cents": 100000,
            "underlying_foreign_tax_cents": 500000,
            "dividend_equity_holding_bps": 1000,
            "hk_tax_attributable_cents": 300000,
            "foreign_top_up_tax_kind": "foreign_qdmtt_investee_dividend",
        },
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2025,
            "arrangement_type": "cdta_s50",
            "income_class": "interest",
            "income_date": "2025-01-01",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
            "foreign_top_up_tax_kind": "foreign_dmtt_non_qualified",
        },
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2024,
            "arrangement_type": "non_cdta_general",
            "income_class": "interest",
            "income_date": "2024-06-01",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
        },
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2024,
            "arrangement_type": "non_cdta_fsie_s50aaa",
            "income_class": "business_profits",
            "income_date": "2024-06-01",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
        },
        {
            "mode": "credit_cap_and_deduction",
            "ya_start_year": 2022,
            "arrangement_type": "non_cdta_fsie_s50aaa",
            "income_class": "interest",
            "income_date": "2022-12-31",
            "foreign_tax_paid_cents": 100000,
            "hk_tax_attributable_cents": 200000,
        },
        {
            "mode": "claim_window_s50_9",
            "ya_start_year": 2018,
            "arrangement_type": "cdta_s50",
            "hk_assessment_notice_date": "2023-08-31",
            "claim_date": "2024-02-29",
        },
        {
            "mode": "claim_window_s50_9",
            "ya_start_year": 2018,
            "arrangement_type": "cdta_s50",
            "hk_assessment_notice_date": "2025-08-31",
            "claim_date": "2026-03-01",
        },
        {
            "mode": "foreign_tax_adjustment_s50_10_s50aa_5",
            "ya_start_year": 2018,
            "adjustment_direction": "credit_excessive_foreign_tax_reduced",
            "adjustment_date": "2018-07-12",
            "action_date": "2018-10-12",
            "excess_relief_cents": 200000,
            "has_reasonable_excuse": False,
        },
        {
            "mode": "foreign_tax_adjustment_s50_10_s50aa_5",
            "ya_start_year": 2017,
            "adjustment_direction": "credit_excessive_foreign_tax_reduced",
            "adjustment_date": "2020-01-15",
            "action_date": "2022-01-16",
            "excess_relief_cents": 200000,
            "has_reasonable_excuse": False,
        },
    ]
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        for idx, case in enumerate(cases):
            py_res = dict(execute_tool(TOOL, case))
            py_res.pop("fact_provenance", None)
            py_res.pop("lean_theorem_kinds", None)
            proc = _run_lean(binary, _to_cli_args(case))
            assert proc.returncode == 0, f"case {idx} failed: {proc.stdout} {proc.stderr}"
            assert json.loads(proc.stdout) == py_res, f"case {idx} mismatch"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_lean_cli_rejects_bad_inputs_with_json_error() -> None:
    binary = _require_binary()
    bad_arg_lists = [
        ["cap112-double-tax-credit"],
        ["cap112-double-tax-credit", "bogus_mode"],
        ["cap112-double-tax-credit", "claim_window_s50_9", "cdta_s50", "2024", "", " 2026-01-01"],
        ["cap112-double-tax-credit", "claim_window_s50_9", "cdta_s50", "2024", "", "2026-01-01 "],
        ["cap112-double-tax-credit", "claim_window_s50_9", "cdta_s50", "2024", "", "2025-02-29"],
        ["cap112-double-tax-credit", "claim_window_s50_9", "non_cdta_general", "2024", "", "2026-01-01"],
        ["cap112-double-tax-credit", "claim_window_s50_9", "cdta_s50", "1899", "", "2026-01-01"],
        [
            "cap112-double-tax-credit",
            "credit_cap_and_deduction",
            "cdta_s50",
            "dividend",
            "2024",
            "2024-06-01",
            "true",
            "-1",
            "0",
            "0",
            "",
            "100",
            "none",
        ],
        [
            "cap112-double-tax-credit",
            "credit_cap_and_deduction",
            "cdta_s50",
            "dividend",
            "2024",
            "2024-06-01",
            "true",
            "100",
            "0",
            "10001",
            "",
            "100",
            "none",
        ],
    ]
    for args in bad_arg_lists:
        proc = _run_lean(binary, args)
        assert proc.returncode == 1, f"Expected exit 1 for {args!r}, got {proc.returncode}: {proc.stdout}"
        parsed = json.loads(proc.stdout)
        assert parsed["ok"] is False
        assert isinstance(parsed["error"], str) and parsed["error"]
