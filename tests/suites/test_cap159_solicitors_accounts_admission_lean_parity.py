"""Python-vs-Lean 4.36.0 differential parity for Cap. 159 solicitors gates (#371)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.lean_theorem_kinds import (
    GENERAL_PROPERTY,
    KERNEL_CHECKED_EXAMPLE,
    LEAN_THEOREM_KINDS,
)
from hk_rules_mcp.mcp_server import execute_tool
from hk_rules_mcp.rules.cap159_solicitors_accounts_admission import (
    ACCOUNTANTS_REPORT_LEAN_THEOREMS,
    ADMISSION_LEAN_THEOREMS,
    CPD_LEAN_THEOREMS,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap159_solicitors_gates_eval"
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap159_solicitors_accounts_admission.json"
PYTHON_ONLY_KEYS = {"fact_provenance", "lean_theorem_kinds", "scope_note"}


def _default_lean_bin() -> Path:
    name = "hk-rules.exe" if os.name == "nt" else "hk-rules"
    candidate = REPO_ROOT / ".lake" / "build" / "bin" / name
    if not candidate.is_file() and name.endswith(".exe"):
        alt = REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules"
        if alt.is_file():
            return alt
    return candidate


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    binary = Path(override) if override else _default_lean_bin()
    if not binary.is_file():
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            raise FileNotFoundError(
                f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {binary}"
            )
        pytest.skip("Lean binary not built (--fast mode)")
    return binary


def _b(v: bool) -> str:
    return "true" if v else "false"


def _payload_to_cli_args(payload: dict[str, Any]) -> list[str]:
    mode = payload["mode"]
    if mode == "accountants_report":
        return [
            "cap159-solicitors",
            "accountants_report",
            payload["accounting_period_start"],
            payload["accounting_period_end"],
            payload["delivery_date"],
            _b(payload.get("ceased_practice", False)),
            payload.get("cessation_date", "-"),
            payload.get("last_book_entry_date", "-"),
            str(payload.get("council_shorter_deadline_months", 6)),
            _b(payload.get("is_first_report_or_changed_period", False)),
        ]
    if mode == "admission_and_practice":
        stage = payload["stage"]
        if stage == "trainee_contract":
            return [
                "cap159-solicitors",
                "admission_and_practice",
                stage,
                str(payload.get("prior_relevant_years", 0)),
                _b(payload.get("prior_experience_within_10_years", True)),
                str(payload.get("completed_contract_months", 0)),
                str(payload.get("secondment_months", 0)),
                str(payload["approved_reduction_months"]) if "approved_reduction_months" in payload else "-",
                str(payload.get("excess_leave_working_days", 0)),
            ]
        if stage == "unconditional_pc":
            return [
                "cap159-solicitors",
                "admission_and_practice",
                stage,
                payload.get("application_date", "-"),
                str(payload.get("post_admission_hk_employment_months", 0)),
                _b(payload.get("qualifying_gap_over_30_days", False)),
                _b(payload.get("practice_management_course_done", False)),
                str(payload.get("substantial_experience_waiver_months", 0)),
                str(payload.get("total_legal_experience_years", 0)),
            ]
        if stage == "supervise_office":
            return [
                "cap159-solicitors",
                "admission_and_practice",
                stage,
                _b(payload.get("holds_unconditional_pc", False)),
                str(payload.get("months_since_admission", 0)),
                _b(payload.get("is_principal_or_employed_solicitor", False)),
                _b(payload.get("in_normal_attendance_open_days", False)),
            ]
        return [
            "cap159-solicitors",
            "admission_and_practice",
            stage,
            str(payload.get("continuous_hk_practice_months", 0)),
            _b(payload.get("has_society_special_leave", False)),
        ]
    return [
        "cap159-solicitors",
        "cpd",
        payload["practitioner_role"],
        str(payload.get("practice_year_months_active", 12)),
        str(payload["cpd_points_earned"]),
        str(payload["cpd_practice_year_start_year"]) if "cpd_practice_year_start_year" in payload else "-",
    ]


def _run_lean(lean_bin: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(lean_bin), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _strip_python_only(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_python_only(v) for k, v in obj.items() if k not in PYTHON_ONLY_KEYS}
    return obj


def _assert_parity(lean_bin: Path, payload: dict[str, Any], label: str) -> None:
    py_res = execute_tool(TOOL, payload)
    proc = _run_lean(lean_bin, _payload_to_cli_args(payload))
    assert proc.returncode == 0, f"{label}: rc={proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}"
    lean_res = json.loads(proc.stdout)
    assert _strip_python_only(lean_res) == _strip_python_only(py_res), (
        f"{label}: mismatch\nLean:   {_strip_python_only(lean_res)}\nPython: {_strip_python_only(py_res)}"
    )
    if py_res["verification_tier"] == "tier3_lean4_proved":
        assert py_res["lean_theorems"]
        assert py_res.get("lean_theorem_kinds")
    else:
        assert py_res["verification_tier"] == "tier1_official_vectors"
        assert py_res["lean_theorems"] == []


def test_theorem_kinds_registered() -> None:
    all_theorems = set(ACCOUNTANTS_REPORT_LEAN_THEOREMS) | set(ADMISSION_LEAN_THEOREMS) | set(CPD_LEAN_THEOREMS)
    assert len(all_theorems) == 19
    const_fq = "HKRules.Rules.Professions.SolicitorsGates.cap159_statutory_constants_exact"
    for fq in all_theorems:
        want = KERNEL_CHECKED_EXAMPLE if fq == const_fq else GENERAL_PROPERTY
        assert LEAN_THEOREM_KINDS.get(fq) == want, f"Expected {want} for {fq}"


def test_all_suite_vectors_parity(lean_bin: Path) -> None:
    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    assert len(vectors) >= 18
    for vec in vectors:
        _assert_parity(lean_bin, vec["input"], vec["id"])


def test_boundary_sweeps_parity(lean_bin: Path) -> None:
    for m in range(1, 13):
        _assert_parity(
            lean_bin,
            {"mode": "cpd", "practitioner_role": "solicitor", "practice_year_months_active": m, "cpd_points_earned": m},
            f"cpd-months-{m}",
        )
    for yrs in (0, 2, 3, 4, 8, 10):
        _assert_parity(
            lean_bin,
            {
                "mode": "admission_and_practice",
                "stage": "trainee_contract",
                "prior_relevant_years": yrs,
                "completed_contract_months": 20,
                "secondment_months": 12 if yrs % 2 == 0 else 13,
                "excess_leave_working_days": 0 if yrs % 2 == 0 else 3,
            },
            f"trainee-yrs-{yrs}",
        )
    for app_date in ("2023-07-02", "2023-07-03"):
        for pmc in (False, True):
            _assert_parity(
                lean_bin,
                {
                    "mode": "admission_and_practice",
                    "stage": "unconditional_pc",
                    "application_date": app_date,
                    "post_admission_hk_employment_months": 24,
                    "practice_management_course_done": pmc,
                },
                f"uncond-{app_date}-{pmc}",
            )
    for m in (1, 3, 6):
        _assert_parity(
            lean_bin,
            {
                "mode": "accountants_report",
                "accounting_period_start": "2024-02-29",
                "accounting_period_end": "2025-02-28",
                "delivery_date": "2025-08-28",
                "council_shorter_deadline_months": m,
            },
            f"report-win-{m}",
        )


@pytest.mark.parametrize(
    "bad_args",
    [
        ["cap159-solicitors", "unknown"],
        ["cap159-solicitors", "accountants_report", "2026-01-01", "2025-12-31", "2026-02-01", "false", "-", "-", "6", "false"],
        ["cap159-solicitors", "accountants_report", "2025-11-01", "2026-10-31", "2026-11-01", "true", "2026-12-01", "-", "6", "false"],
        ["cap159-solicitors", "accountants_report", " 2025-11-01 ", "2026-10-31", "2027-04-30", "false", "-", "-", "6", "false"],
        ["cap159-solicitors", "accountants_report", "\u00a02025-11-01", "2026-10-31", "2027-04-30", "false", "-", "-", "6", "false"],
        ["cap159-solicitors", "accountants_report", "2025-11-01", "2026-10-31", "2026-11-01", "false", "-", "-", "06", "false"],
        ["cap159-solicitors", "accountants_report", "2025-11-01", "2026-10-31", "2026-11-01", "false", "-", "-", "7", "false"],
        ["cap159-solicitors", "admission_and_practice", "trainee_contract", "5", "true", "24", "0", "7", "0"],
        ["cap159-solicitors", "admission_and_practice", "trainee_contract", "5", "true", "24", "0", "00", "000"],
        ["cap159-solicitors", "admission_and_practice", "unconditional_pc", "\u20032023-07-03", "24", "false", "true", "0", "2"],
        ["cap159-solicitors", "cpd", "solicitor", "012", "15", "-"],
        ["cap159-solicitors", "cpd", "solicitor", "13", "15", "-"],
        ["cap159-solicitors", "cpd", "barrister", "12", "15", "-"],
    ],
)
def test_lean_cli_rejects_invalid_inputs(lean_bin: Path, bad_args: list[str]) -> None:
    proc = _run_lean(lean_bin, bad_args)
    assert proc.returncode == 1
    body = json.loads(proc.stdout)
    assert body["ok"] is False
