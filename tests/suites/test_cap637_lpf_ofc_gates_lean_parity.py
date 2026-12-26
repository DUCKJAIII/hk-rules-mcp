"""Differential parity tests between Python hk_cap637_lpf_ofc_eval and Lean CLI."""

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
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap637_lpf_ofc_gates.json"

PARITY_FIELDS: tuple[str, ...] = (
    "ok",
    "rule_id",
    "verification_tier",
    "lean_theorems",
    "vehicle_type",
    "assessment_date",
    "regime_commencement_date",
    "separate_legal_personality",
    "is_public_ofc",
    "is_redomiciliation",
    "redomiciliation_regime_active",
    "redomiciliation_dereg_deadline_days",
    "total_partner_count",
    "applicable_change_notice_days",
    "applicable_annual_return_days",
    "applicable_dissolution_notice_days",
    "applicable_record_retention_years",
    "applicable_annual_report_months",
    "applicable_interim_report_months",
    "structure_gates_ok",
    "filing_deadlines_ok",
    "redomiciliation_ok",
    "all_gates_passed",
    "primary_form_refs",
    "authority_note",
    "deficiencies",
)


def _resolve_lean_bin() -> Path | None:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override and Path(override).is_file():
        return Path(override)
    cand_name = "hk-rules.exe" if sys.platform == "win32" else "hk-rules"
    cand = REPO_ROOT / ".lake" / "build" / "bin" / cand_name
    if cand.is_file():
        return cand
    if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
        raise FileNotFoundError(
            f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {cand}"
        )
    return None


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    binary = _resolve_lean_bin()
    if binary is None:
        pytest.skip("Lean binary not built (--fast mode)")
    RATE_LIMITER.configure(limit_rpm=None)
    return binary


def _opt_int(inp: dict[str, Any], key: str) -> str:
    return "-" if inp.get(key) is None else str(int(inp[key]))


def _bool_str(inp: dict[str, Any], key: str, default: bool = False) -> str:
    return "true" if inp.get(key, default) else "false"


def _to_cli_args(inp: dict[str, Any]) -> list[str]:
    return [
        "cap637-lpf-ofc",
        str(inp["vehicle_type"]),
        str(inp["assessment_date"]),
        _bool_str(inp, "is_redomiciliation", False),
        _opt_int(inp, "foreign_deregistration_days_after_reg"),
        str(int(inp.get("general_partner_count", 0))),
        str(int(inp.get("limited_partner_count", 0))),
        _bool_str(inp, "has_hk_registered_office", False),
        _bool_str(inp, "has_investment_manager", False),
        _bool_str(inp, "has_aml_responsible_person", False),
        _bool_str(inp, "has_hk_auditor", False),
        str(int(inp.get("record_retention_years", 0))),
        _opt_int(inp, "change_notice_days"),
        _opt_int(inp, "annual_return_days"),
        _opt_int(inp, "dissolution_notice_days"),
        str(int(inp.get("individual_director_count", 0))),
        str(int(inp.get("independent_director_count", 0))),
        _bool_str(inp, "has_corporate_director", False),
        _bool_str(inp, "has_sfc_type9_manager", False),
        _bool_str(inp, "has_qualified_custodian", False),
        _bool_str(inp, "custodian_independent_from_manager", False),
        _bool_str(inp, "is_public_ofc", False),
        _opt_int(inp, "annual_report_months"),
        _opt_int(inp, "interim_report_months"),
    ]


def _run_lean(lean_bin: Path, inp: dict[str, Any]) -> dict[str, Any]:
    proc = subprocess.run(
        [str(lean_bin), *_to_cli_args(inp)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, f"Lean CLI failed ({proc.returncode}): {proc.stdout} {proc.stderr}"
    return json.loads(proc.stdout)


def test_cap637_lpf_ofc_lean_parity_all_vectors(lean_bin: Path) -> None:
    suite = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    for vec in suite["vectors"]:
        inp = vec["input"]
        py_res = execute_tool("hk_cap637_lpf_ofc_eval", inp)
        lean_res = _run_lean(lean_bin, inp)
        for field in PARITY_FIELDS:
            assert lean_res[field] == py_res[field], (
                f"{vec['id']}: field {field!r} mismatch lean={lean_res[field]!r} vs py={py_res[field]!r}"
            )


def test_cap637_lpf_ofc_lean_parity_boundary_sweeps(lean_bin: Path) -> None:
    cases: list[dict[str, Any]] = [
        # LPF partner & s.72 6y retention cliffs
        {
            "vehicle_type": "lpf",
            "assessment_date": "2020-08-31",
            "general_partner_count": 0,
            "limited_partner_count": 0,
            "record_retention_years": 5,
        },
        {
            "vehicle_type": "lpf",
            "assessment_date": "2021-10-31",
            "is_redomiciliation": True,
            "foreign_deregistration_days_after_reg": 60,
            "general_partner_count": 1,
            "limited_partner_count": 1,
            "has_hk_registered_office": True,
            "has_investment_manager": True,
            "has_aml_responsible_person": True,
            "has_hk_auditor": True,
            "record_retention_years": 6,
            "change_notice_days": 15,
            "annual_return_days": 42,
            "dissolution_notice_days": 15,
        },
        {
            "vehicle_type": "lpf",
            "assessment_date": "2021-11-01",
            "is_redomiciliation": True,
            "foreign_deregistration_days_after_reg": 61,
            "general_partner_count": 2,
            "limited_partner_count": 4,
            "has_hk_registered_office": True,
            "has_investment_manager": True,
            "has_aml_responsible_person": True,
            "has_hk_auditor": True,
            "record_retention_years": 10,
            "change_notice_days": 16,
            "annual_return_days": 43,
            "dissolution_notice_days": 16,
        },
        {
            "vehicle_type": "lpf",
            "assessment_date": "2026-01-01",
            "is_redomiciliation": True,
            "general_partner_count": 1,
            "limited_partner_count": 1,
            "has_hk_registered_office": True,
            "has_investment_manager": True,
            "has_aml_responsible_person": True,
            "has_hk_auditor": True,
            "record_retention_years": 6,
        },
        # OFC director, corporate ban, report & re-domiciliation cliffs
        {
            "vehicle_type": "ofc",
            "assessment_date": "2018-07-30",
            "individual_director_count": 2,
            "independent_director_count": 0,
            "has_corporate_director": True,
            "has_sfc_type9_manager": True,
            "has_qualified_custodian": True,
            "custodian_independent_from_manager": False,
            "annual_report_months": 4,
            "interim_report_months": 2,
        },
        {
            "vehicle_type": "ofc",
            "assessment_date": "2021-11-01",
            "is_redomiciliation": True,
            "foreign_deregistration_days_after_reg": 60,
            "individual_director_count": 3,
            "independent_director_count": 2,
            "has_corporate_director": False,
            "has_sfc_type9_manager": True,
            "has_qualified_custodian": True,
            "custodian_independent_from_manager": True,
            "is_public_ofc": True,
            "annual_report_months": 5,
            "interim_report_months": 3,
        },
    ]
    for idx, inp in enumerate(cases):
        py_res = execute_tool("hk_cap637_lpf_ofc_eval", inp)
        lean_res = _run_lean(lean_bin, inp)
        for field in PARITY_FIELDS:
            assert lean_res[field] == py_res[field], (
                f"case[{idx}]: field {field!r} mismatch lean={lean_res[field]!r} vs py={py_res[field]!r}"
            )


def test_cap637_lpf_ofc_lean_rejects_invalid_and_whitespace_inputs(lean_bin: Path) -> None:
    base_args = _to_cli_args({"vehicle_type": "lpf", "assessment_date": "2026-06-01"})

    def _mut(idx: int, val: str) -> list[str]:
        out = list(base_args)
        out[idx] = val
        return out

    bad_json_cases = [
        _to_cli_args({"vehicle_type": "lpf", "assessment_date": "2020-08-30"}),
        _to_cli_args({"vehicle_type": "ofc", "assessment_date": "2018-07-29"}),
        _to_cli_args(
            {
                "vehicle_type": "ofc",
                "assessment_date": "2026-01-01",
                "individual_director_count": 1,
                "independent_director_count": 2,
            }
        ),
        # Whitespace-padded tokens rejected strictly without trimming
        _mut(1, " lpf"),
        _mut(1, "lpf "),
        _mut(1, "\tlpf"),
        _mut(2, " 2026-06-01"),
        _mut(2, "2026-06-01 "),
        _mut(2, "\u00a02026-06-01"),
        _mut(3, "false "),
        _mut(4, " -"),
        _mut(5, " 1"),
        _mut(5, "1 "),
    ]
    for args in bad_json_cases:
        proc = subprocess.run(
            [str(lean_bin), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 1, f"Expected exit 1 for {args!r}, got {proc.returncode}: {proc.stdout}"
        err_doc = json.loads(proc.stdout)
        assert err_doc["ok"] is False

    # Bad arity (22 and 24 positional args) rejected
    for bad_arity in (base_args[:-1], base_args + ["extra"]):
        proc = subprocess.run(
            [str(lean_bin), *bad_arity],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 1, f"Expected exit 1 for arity {len(bad_arity) - 1}"
