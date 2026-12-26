"""Python-vs-Lean 4.36.0 differential parity for Cap. 511 Estate Agents gates (#372)."""

from __future__ import annotations

import json
import os
import random
import subprocess
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.lean_theorem_kinds import GENERAL_PROPERTY, LEAN_THEOREM_KINDS
from hk_rules_mcp.mcp_server import execute_tool
from hk_rules_mcp.rules.cap511_estate_agents_gates import (
    ACTIVITY_SCOPES,
    CAP511_LEAN_THEOREMS,
    CLIENT_ROLES,
    LICENCE_TYPES,
    PROPERTY_TYPES,
    TOOL,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap511_estate_agents_gates.json"
PYTHON_ONLY_KEYS = {"fact_provenance", "lean_theorem_kinds"}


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
            raise FileNotFoundError(f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {binary}")
        pytest.skip("Lean binary not built (--fast mode)")
    return binary


def _b(v: bool) -> str:
    return "true" if v else "false"


def _to_cli_args(payload: dict[str, Any]) -> list[str]:
    days_vl = payload.get("days_to_vendor_landlord_signing")
    return [
        "cap511-eaa",
        payload["activity_scope"],
        payload["licence_type"],
        _b(payload.get("is_independent_principal", False)),
        _b(payload.get("has_licensed_supervisor", False)),
        _b(payload.get("non_local_disclaimer_stated", False)),
        str(payload.get("places_of_business_count", 1)),
        str(payload.get("valid_spob_count", 1)),
        _b(payload.get("spob_displayed_at_all_offices", True)),
        _b(payload.get("has_office_manager_per_place", True)),
        _b(payload.get("is_undischarged_bankrupt", False)),
        _b(payload.get("has_corporate_bankrupt_director", False)),
        payload.get("property_type", "hk_residential"),
        payload.get("role", "vendor"),
        _b(payload.get("is_dual_agency", False)),
        _b(payload.get("info_form_provided", True)),
        _b(payload.get("agency_agreement_signed", True)),
        "-" if days_vl is None else str(days_vl),
        _b(payload.get("dual_agency_written_disclosure_signed", False)),
        _b(payload.get("dual_agency_other_party_commission_disclosed", False)),
        str(payload.get("commission_claim_cents", 0)),
        _b(payload.get("both_parties_consent_eaa_dispute", False)),
        str(payload.get("retained_months", 36)),
        str(payload.get("proposed_disciplinary_fine_cents", 0)),
        str(payload.get("proposed_suspension_months", 0)),
        payload.get("notice_date") or "-",
        payload.get("appeal_filed_date") or "-",
    ]


def _run_lean(binary: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(binary), *args], capture_output=True, text=True, encoding="utf-8", timeout=10)


def _assert_parity(binary: Path, payload: dict[str, Any]) -> None:
    py_res = execute_tool(TOOL, payload)
    proc = _run_lean(binary, _to_cli_args(payload))
    assert proc.returncode == 0, (payload, proc.stdout, proc.stderr)
    lean_res = json.loads(proc.stdout)
    assert lean_res["ok"] is True
    assert {k: v for k, v in py_res.items() if k not in PYTHON_ONLY_KEYS} == lean_res, payload


def test_cap511_theorem_kinds_all_general_property() -> None:
    for name in CAP511_LEAN_THEOREMS:
        assert LEAN_THEOREM_KINDS.get(name) == GENERAL_PROPERTY, name


def test_cap511_vectors_lean_parity(lean_bin: Path) -> None:
    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    for v in vectors:
        _assert_parity(lean_bin, v["input"])


def test_cap511_s49_and_s55_edge_cases_lean_parity(lean_bin: Path) -> None:
    for payload in (
        {
            "activity_scope": "non_local_only",
            "licence_type": "none",
            "non_local_disclaimer_stated": True,
            "property_type": "outside_hk",
            "commission_claim_cents": 10_000_000,
            "both_parties_consent_eaa_dispute": True,
        },
        {
            "activity_scope": "local_hk",
            "licence_type": "salesperson_s",
            "is_independent_principal": False,
            "has_licensed_supervisor": True,
            "property_type": "hk_residential",
            "commission_claim_cents": 10_000_000,
            "both_parties_consent_eaa_dispute": True,
        },
        {
            "activity_scope": "local_hk",
            "licence_type": "salesperson_s",
            "is_independent_principal": False,
            "has_licensed_supervisor": False,
            "property_type": "hk_residential",
        },
    ):
        _assert_parity(lean_bin, payload)


def test_cap511_randomized_differential_sweep(lean_bin: Path) -> None:
    rng = random.Random(511)
    for _ in range(40):
        offices = rng.randint(0, 5)
        valid_spob = rng.randint(0, offices)
        has_notice = rng.random() < 0.7
        notice = None
        appeal = None
        if has_notice:
            nd = date(2020, 1, 1) + timedelta(days=rng.randint(0, 2500))
            notice = nd.isoformat()
            if rng.random() < 0.7:
                appeal = (nd + timedelta(days=rng.randint(0, 45))).isoformat()
        activity_scope = rng.choice(ACTIVITY_SCOPES)
        property_type = "outside_hk" if activity_scope == "non_local_only" else rng.choice(PROPERTY_TYPES)
        payload: dict[str, Any] = {
            "activity_scope": activity_scope,
            "licence_type": rng.choice(LICENCE_TYPES),
            "is_independent_principal": rng.choice([True, False]),
            "has_licensed_supervisor": rng.choice([True, False]),
            "non_local_disclaimer_stated": rng.choice([True, False]),
            "places_of_business_count": offices,
            "valid_spob_count": valid_spob,
            "spob_displayed_at_all_offices": rng.choice([True, False]),
            "has_office_manager_per_place": rng.choice([True, False]),
            "is_undischarged_bankrupt": rng.choice([True, False]),
            "has_corporate_bankrupt_director": rng.choice([True, False]),
            "property_type": property_type,
            "role": rng.choice(CLIENT_ROLES),
            "is_dual_agency": rng.choice([True, False]),
            "info_form_provided": rng.choice([True, False]),
            "agency_agreement_signed": rng.choice([True, False]),
            "dual_agency_written_disclosure_signed": rng.choice([True, False]),
            "dual_agency_other_party_commission_disclosed": rng.choice([True, False]),
            "commission_claim_cents": rng.choice([0, 29_999_999, 30_000_000, 30_000_001, 100_000_000]),
            "both_parties_consent_eaa_dispute": rng.choice([True, False]),
            "retained_months": rng.choice([0, 35, 36, 37, 84]),
            "proposed_disciplinary_fine_cents": rng.choice([0, 29_999_999, 30_000_000, 30_000_001]),
            "proposed_suspension_months": rng.choice([0, 23, 24, 25]),
        }
        if rng.random() < 0.6:
            payload["days_to_vendor_landlord_signing"] = rng.choice([0, 6, 7, 8, 30])
        if notice is not None:
            payload["notice_date"] = notice
        if appeal is not None:
            payload["appeal_filed_date"] = appeal
        _assert_parity(lean_bin, payload)


def test_cap511_lean_cli_rejects_invalid_inputs(lean_bin: Path) -> None:
    base = _to_cli_args({"activity_scope": "local_hk", "licence_type": "estate_agent_individual_e"})
    cases = [
        ("bad_scope", [base[0], "bad", *base[2:]]),
        ("spob_exceeds_offices", [*base[:6], "1", "2", *base[8:]]),
        ("appeal_without_notice", [*base[:-2], "-", "2026-06-10"]),
        ("appeal_before_notice", [*base[:-2], "2026-06-10", "2026-06-09"]),
        ("padded_iso_date", [*base[:-2], " 2026-06-10", "-"]),
        ("non_local_with_hk_res", [base[0], "non_local_only", "none", *base[3:12], "hk_residential", *base[13:]]),
        ("non_local_with_hk_non_res", [base[0], "non_local_only", "none", *base[3:12], "hk_non_residential", *base[13:]]),
    ]
    for label, args in cases:
        proc = _run_lean(lean_bin, args)
        assert proc.returncode == 1, (label, proc.returncode, proc.stdout)
        body = json.loads(proc.stdout)
        assert body["ok"] is False, (label, body)
