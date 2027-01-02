"""Differential parity tests between Python plugin and Lean 4.36.0 `hk-rules cap159-barristers`."""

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
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap159_barristers_pupillage_admission.json"
TOOL_NAME = "hk_cap159_barristers_pupillage_eval"


def _is_runnable_binary(p: Path) -> bool:
    if not p.is_file():
        return False
    try:
        with p.open("rb") as fh:
            magic = fh.read(4)
    except OSError:
        return False
    if sys.platform == "win32":
        return magic != b"\x7fELF"
    return not magic.startswith(b"MZ") and os.access(p, os.X_OK)


def _find_lean_binary() -> Path | None:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override:
        p = Path(override)
        if not _is_runnable_binary(p):
            raise FileNotFoundError(f"HK_RULES_BIN={override!r} is missing or not runnable on {sys.platform}")
        return p
    names = ("hk-rules.exe", "hk-rules") if sys.platform == "win32" else ("hk-rules",)
    for name in names:
        candidate = REPO_ROOT / ".lake" / "build" / "bin" / name
        if _is_runnable_binary(candidate):
            return candidate
    return None


def _require_binary() -> Path:
    binary = _find_lean_binary()
    if binary is None:
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            pytest.fail("HK_RULES_REQUIRE_LEAN=1 but hk-rules binary was not found under .lake/build/bin/")
        pytest.skip("hk-rules Lean binary not built")
    return binary


def _b(v: bool) -> str:
    return "true" if v else "false"


def _s(v: Any) -> str:
    return "" if v is None else str(v)


def _to_cli_args(payload: dict[str, Any]) -> list[str]:
    mode = _s(payload.get("mode"))
    if mode == "admission_eligibility":
        route = _s(payload.get("admission_route"))
        app_d = _s(payload.get("application_date"))
        act_sol = _b(bool(payload.get("currently_practising_as_hk_solicitor", False)))
        if route == "ad_hoc_overseas":
            return [
                "cap159-barristers",
                mode,
                route,
                app_d,
                act_sol,
                _b(bool(payload.get("equivalent_overseas_advocacy_qualification"))),
                _b(bool(payload.get("substantial_court_advocacy_experience"))),
                _b(bool(payload.get("case_concerns_national_security", False))),
                _b(bool(payload.get("ce_notice_of_permission_to_proceed", False))),
                _b(bool(payload.get("ce_art47_certificate_granted", False))),
            ]
        common = [
            app_d,
            act_sol,
            _s(payload.get("completed_approved_pupillage_months", 0)),
            _s(payload.get("cj_pupillage_reduction_months", 0)),
            _s(payload.get("hk_consecutive_residence_months", 0)),
            _s(payload.get("hk_ordinary_residence_years", 0)),
            _s(payload.get("hk_180d_presence_years_in_last_10", 0)),
            _s(payload.get("hk_min_days_per_qualifying_year", 180)),
        ]
        if route == "pcll":
            return ["cap159-barristers", mode, route, *common, _b(bool(payload.get("holds_pcll")))]
        if route == "hk_solicitor_transfer":
            return [
                "cap159-barristers",
                mode,
                route,
                *common,
                _s(payload.get("hk_solicitor_admitted_months")),
                _s(payload.get("months_since_last_solicitor_practice_or_doj", 0)),
                _b(bool(payload.get("active_solicitor_or_cap87_legal_officer"))),
            ]
        common_law = bool(payload.get("is_common_law_jurisdiction", False))
        exempt = payload.get("bqe_exempt_papers", 1 if common_law else 0)
        return [
            "cap159-barristers",
            mode,
            route,
            *common,
            _b(bool(payload.get("valid_overseas_admission_certificate"))),
            _s(payload.get("overseas_practice_months")),
            _b(bool(payload.get("overseas_good_standing"))),
            _s(exempt),
            _s(payload.get("bqe_passed_papers")),
            _s(payload.get("bqe_failed_papers_in_single_sitting", 0)),
            _s(payload.get("bqe_elapsed_months_since_first_sitting", 0)),
        ]

    if mode == "pupillage_compliance":
        return [
            "cap159-barristers",
            mode,
            _s(payload.get("pupillage_track")),
            _s(payload.get("application_date")),
            _s(payload.get("pupillage_start_date")),
            _b(bool(payload.get("holds_valid_pupillage_eligibility_cert", True))),
            _b(bool(payload.get("bar_council_approved_pupil_master", True))),
            _s(payload.get("pupil_master_standing_months")),
            _s(payload.get("chambers_months")),
            _s(payload.get("doj_months", 0)),
            _s(payload.get("lad_secondment_months", 0)),
            _s(payload.get("judges_marshall_months", 0)),
            _b(bool(payload.get("marshall_bar_council_approved", True))),
            _s(payload.get("cj_pupillage_reduction_months", 0)),
            _b(bool(payload.get("s14_disqualified", False))),
            _b(bool(payload.get("pupil_master_certificates_obtained", True))),
            _s(payload.get("senior_counsel_pupillage_months", 0)),
            _s(payload.get("min_single_master_months", 3)),
            _s(payload.get("civil_work_months", 3)),
            _s(payload.get("criminal_work_months", 3)),
            _s(payload.get("pupillage_fee_charged_cents", 0)),
            _s(payload.get("monthly_honorarium_cents", 600000)),
        ]

    if mode == "practising_certificate":
        ctype = _s(payload.get("certificate_type"))
        base = [
            "cap159-barristers",
            mode,
            ctype,
            _s(payload.get("application_date")),
            _b(bool(payload.get("admitted_as_barrister", True))),
            _b(bool(payload.get("membership_subscription_paid_or_exempt", True))),
        ]
        if ctype == "employed_barrister":
            return [
                *base,
                _b(bool(payload.get("suspended_under_s37", False))),
                _b(bool(payload.get("on_roll_of_solicitors", False))),
                _b(bool(payload.get("for_next_calendar_year", False))),
                _b(bool(payload.get("previously_held_s30_pc", False))),
                _b(bool(payload.get("completed_approved_pupillage", False))),
                _s(payload.get("employed_barrister_hk_months", 0)),
            ]
        base_pii = [
            *base,
            _b(bool(payload.get("pii_master_policy_paid_or_exempt", True))),
            _b(bool(payload.get("suspended_under_s37", False))),
            _b(bool(payload.get("on_roll_of_solicitors", False))),
            _b(bool(payload.get("for_next_calendar_year", False))),
        ]
        if ctype == "ad_hoc_case":
            return [
                *base_pii,
                _b(bool(payload.get("case_concerns_national_security", False))),
                _b(bool(payload.get("ce_art47_certificate_in_effect", False))),
            ]
        pup_args = [
            _s(payload.get("completed_approved_pupillage_months")),
            _s(payload.get("cj_pupillage_reduction_months", 0)),
            _s(payload.get("ale_points_earned", 0)),
            _b(bool(payload.get("ale_exempted_by_bar_council", False))),
            _b(bool(payload.get("is_employed_barrister", False))),
        ]
        if ctype == "full_practice":
            return [*base_pii, *pup_args]
        return [*base_pii, *pup_args, _b(bool(payload.get("has_pupil_master_consent", True)))]

    # senior_counsel
    kind = _s(payload.get("appointment_kind", "substantive_sc"))
    if kind == "honorary_sc":
        return [
            "cap159-barristers",
            mode,
            kind,
            _s(payload.get("appointment_date")),
            _s(payload.get("applicant_category")),
            _s(payload.get("honorary_qualifying_office")),
            _b(bool(payload.get("distinguished_service_satisfied", True))),
        ]
    return [
        "cap159-barristers",
        mode,
        kind,
        _s(payload.get("appointment_date")),
        _s(payload.get("applicant_category")),
        _s(payload.get("hk_bar_practice_months", 0)),
        _s(payload.get("cap87_legal_officer_advocate_months", 0)),
        _b(bool(payload.get("currently_practising_hk_bar_or_legal_officer_advocate"))),
        _b(bool(payload.get("cj_ability_standing_knowledge_satisfied", True))),
    ]


def _run_lean(binary: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(binary), *args],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


def _assert_parity(binary: Path, payload: dict[str, Any], label: str) -> None:
    py_res = dict(execute_tool(TOOL_NAME, payload))
    py_res.pop("fact_provenance", None)
    kinds = py_res.pop("lean_theorem_kinds", None)
    if py_res["verification_tier"] == "tier3_lean4_proved":
        assert isinstance(kinds, dict) and kinds
        assert all(v == "general_property" for v in kinds.values())
    else:
        assert py_res["lean_theorems"] == []
    proc = _run_lean(binary, _to_cli_args(payload))
    assert proc.returncode == 0, f"{label}: Lean exited {proc.returncode}: stdout={proc.stdout!r} stderr={proc.stderr!r}"
    lean_res = json.loads(proc.stdout)
    assert lean_res == py_res, f"{label}: Lean vs Python mismatch:\nLean={lean_res}\nPy  ={py_res}"


def test_lean_parity_all_vectors() -> None:
    binary = _require_binary()
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
        for vec in doc["vectors"]:
            _assert_parity(binary, vec["input"], vec["id"])
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_lean_parity_boundary_sweeps_and_whitespace_rejection() -> None:
    binary = _require_binary()
    RATE_LIMITER.configure(limit_rpm=None)
    cases: list[tuple[str, dict[str, Any]]] = [
        (
            "sc_cutoff_2021_09_02",
            {
                "mode": "senior_counsel",
                "appointment_date": "2021-09-02",
                "applicant_category": "non_barrister_cap87_legal_officer",
                "cap87_legal_officer_advocate_months": 120,
                "currently_practising_hk_bar_or_legal_officer_advocate": True,
            },
        ),
        (
            "sc_cutoff_2021_09_03",
            {
                "mode": "senior_counsel",
                "appointment_date": "2021-09-03",
                "applicant_category": "non_barrister_cap87_legal_officer",
                "cap87_legal_officer_advocate_months": 120,
                "currently_practising_hk_bar_or_legal_officer_advocate": True,
            },
        ),
        (
            "sc_119m_floor",
            {
                "mode": "senior_counsel",
                "appointment_date": "2026-01-01",
                "applicant_category": "barrister",
                "hk_bar_practice_months": 119,
                "currently_practising_hk_bar_or_legal_officer_advocate": True,
            },
        ),
        (
            "sc_private_non_barrister",
            {
                "mode": "senior_counsel",
                "appointment_date": "2026-01-01",
                "applicant_category": "other_non_barrister",
                "cap87_legal_officer_advocate_months": 200,
                "currently_practising_hk_bar_or_legal_officer_advocate": True,
            },
        ),
        (
            "hon_sc_legal_officer_rejected",
            {
                "mode": "senior_counsel",
                "appointment_kind": "honorary_sc",
                "appointment_date": "2026-01-01",
                "applicant_category": "non_barrister_cap87_legal_officer",
                "honorary_qualifying_office": "legal_aid_directorate",
                "distinguished_service_satisfied": True,
            },
        ),
        (
            "pup_honorarium_pre_2019_09_01",
            {
                "mode": "pupillage_compliance",
                "pupillage_track": "private_chambers",
                "application_date": "2019-08-01",
                "pupillage_start_date": "2019-08-31",
                "pupil_master_standing_months": 60,
                "chambers_months": 12,
                "monthly_honorarium_cents": 0,
            },
        ),
        (
            "pup_honorarium_on_2019_09_01",
            {
                "mode": "pupillage_compliance",
                "pupillage_track": "private_chambers",
                "application_date": "2019-08-01",
                "pupillage_start_date": "2019-09-01",
                "pupil_master_standing_months": 60,
                "chambers_months": 12,
                "monthly_honorarium_cents": 0,
            },
        ),
        (
            "pc_ad_hoc_ns_2023_05_12_no_ce",
            {
                "mode": "practising_certificate",
                "certificate_type": "ad_hoc_case",
                "application_date": "2023-05-12",
                "case_concerns_national_security": True,
                "ce_art47_certificate_in_effect": False,
            },
        ),
        (
            "pc_ad_hoc_ns_2023_05_12_with_ce",
            {
                "mode": "practising_certificate",
                "certificate_type": "ad_hoc_case",
                "application_date": "2023-05-12",
                "case_concerns_national_security": True,
                "ce_art47_certificate_in_effect": True,
            },
        ),
        (
            "pc_full_practice_14_ale_ok",
            {
                "mode": "practising_certificate",
                "certificate_type": "full_practice",
                "application_date": "2026-09-01",
                "completed_approved_pupillage_months": 12,
                "ale_points_earned": 14,
            },
        ),
    ]
    try:
        for label, payload in cases:
            _assert_parity(binary, payload, label)

        # Strict whitespace & invalid date parity: Lean CLI must reject whitespace-padded ISO dates
        bad_proc = _run_lean(
            binary,
            [
                "cap159-barristers",
                "senior_counsel",
                "substantive_sc",
                " 2026-05-01 ",
                "barrister",
                "120",
                "0",
                "true",
                "true",
            ],
        )
        assert bad_proc.returncode == 1
        assert json.loads(bad_proc.stdout)["ok"] is False
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
