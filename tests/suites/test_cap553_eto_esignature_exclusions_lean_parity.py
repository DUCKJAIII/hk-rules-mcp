"""Python-vs-Lean 4.36.0 differential parity for Cap. 553 ETO e-signature and Schedule 1/2 exclusions."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.mcp_server import execute_tool
from hk_rules_mcp.rules.cap553_eto_esignature_exclusions import (
    DEFAULT_EXECUTION_DATE,
    INSTRUMENT_TYPES,
    LEAN_THEOREMS,
    REQUIREMENT_KINDS,
    SIGNATURE_KINDS,
    TOOL,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PYTHON_ONLY_KEYS = {"fact_provenance", "lean_theorem_kinds"}
SUITE_PATH = REPO_ROOT / "vectors" / "suites" / "cap553_eto_esignature_exclusions.json"


def _resolve_lean_bin() -> Path | None:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override and Path(override).is_file():
        return Path(override)
    candidates = (
        [REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules.exe", REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules"]
        if sys.platform == "win32"
        else [REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules"]
    )
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    binary = _resolve_lean_bin()
    if binary is None:
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            raise FileNotFoundError("Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing.")
        pytest.skip("Lean binary not built (--fast mode)")
    return binary


def _b(val: bool) -> str:
    return "true" if val else "false"


def _cli_args(args: dict[str, Any]) -> list[str]:
    return [
        args.get("execution_date", DEFAULT_EXECUTION_DATE),
        args["instrument_type"],
        args.get("requirement_kind", "signature_s6"),
        _b(args.get("party_is_government_entity", False)),
        args.get("signature_kind", "electronic_signature"),
        _b(args.get("identifies_and_approves", True)),
        _b(args.get("method_reliable_appropriate", True)),
        _b(args.get("recipient_consents", True)),
        _b(args.get("cert_valid_at_signing", False)),
        _b(args.get("used_within_cert_terms", False)),
        _b(args.get("accessible_for_reference", True)),
        _b(args.get("integrity_assured", True)),
        _b(args.get("format_accurate", True)),
        _b(args.get("origin_dest_time_retained", True)),
        _b(args.get("express_rule_permits_override", False)),
        _b(args.get("in_schedule2_court_proceeding", False)),
        _b(args.get("is_non_negotiable_cheque", False)),
    ]


def _run_lean(binary: Path, args: list[str]) -> tuple[int, dict[str, Any]]:
    proc = subprocess.run(
        [str(binary), "cap553-eto", *args],
        check=False,
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=10,
    )
    return proc.returncode, json.loads(proc.stdout)


def _assert_parity(binary: Path, args: dict[str, Any]) -> None:
    code, lean = _run_lean(binary, _cli_args(args))
    assert code == 0, (args, lean)
    py = execute_tool(TOOL, args)
    assert lean == {k: v for k, v in py.items() if k not in PYTHON_ONLY_KEYS}, args


def test_cap553_tier3_metadata() -> None:
    res = execute_tool(TOOL, {"instrument_type": "general_commercial"})
    assert res["verification_tier"] == "tier3_lean4_proved"
    assert res["lean_theorems"] == list(LEAN_THEOREMS)
    assert res["lean_theorem_kinds"]["HKRules.Rules.Commercial.ElectronicTransactions.eto_cutoff_dates_ordered"] == (
        "kernel_checked_example"
    )
    assert sum(1 for v in res["lean_theorem_kinds"].values() if v == "general_property") == 13


def test_cap553_parity_vectors_and_exhaustive_slices(lean_bin: Path) -> None:
    suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = [v["input"] for v in suite["vectors"]]

    # All 16 instrument types across s. 6 and s. 17.
    for inst in INSTRUMENT_TYPES:
        cases.append({"instrument_type": inst, "requirement_kind": "signature_s6", "signature_kind": "electronic_signature"})
        cases.append({"instrument_type": inst, "requirement_kind": "contract_formation_s17"})

    # Effective-date cliff sweeps across all signature kinds and government flag.
    for d in ("2000-04-06", "2000-04-07", "2004-06-29", "2004-06-30", "2015-03-31", "2015-04-01", "2024-01-18", "2024-01-19"):
        for req_kind in ("signature_s6", "service_s5a", "writing_s5", "original_form_s7", "retention_s8"):
            cases.append({"execution_date": d, "instrument_type": "general_commercial", "requirement_kind": req_kind})

    for d in ("2015-03-31", "2015-04-01", "2015-04-02"):
        for is_cheque in (False, True):
            cases.append(
                {
                    "execution_date": d,
                    "instrument_type": "negotiable_instrument",
                    "requirement_kind": "signature_s6",
                    "signature_kind": "electronic_signature",
                    "is_non_negotiable_cheque": is_cheque,
                }
            )

    for d in ("2004-06-29", "2004-06-30"):
        for gov in (False, True):
            for sig in SIGNATURE_KINDS:
                cases.append(
                    {
                        "execution_date": d,
                        "instrument_type": "general_commercial",
                        "requirement_kind": "signature_s6",
                        "party_is_government_entity": gov,
                        "signature_kind": sig,
                        "cert_valid_at_signing": True,
                        "used_within_cert_terms": True,
                    }
                )

    for gov in (False, True):
        for sig in SIGNATURE_KINDS:
            cases.append(
                {
                    "instrument_type": "general_commercial",
                    "requirement_kind": "signature_s6",
                    "party_is_government_entity": gov,
                    "signature_kind": sig,
                    "cert_valid_at_signing": True,
                    "used_within_cert_terms": True,
                }
            )
            cases.append(
                {
                    "instrument_type": "general_commercial",
                    "requirement_kind": "signature_s6",
                    "party_is_government_entity": gov,
                    "signature_kind": sig,
                    "cert_valid_at_signing": True,
                    "used_within_cert_terms": False,
                }
            )

    # s. 6(1), s. 7, s. 8, Sch. 1 override, and Sch. 2 branches.
    cases.extend(
        [
            {"instrument_type": "general_commercial", "identifies_and_approves": False},
            {"instrument_type": "general_commercial", "method_reliable_appropriate": False},
            {"instrument_type": "general_commercial", "recipient_consents": False},
            {"instrument_type": "general_commercial", "requirement_kind": "original_form_s7", "integrity_assured": False},
            {"instrument_type": "general_commercial", "requirement_kind": "original_form_s7", "accessible_for_reference": False},
            {"instrument_type": "general_commercial", "requirement_kind": "retention_s8", "accessible_for_reference": False},
            {"instrument_type": "general_commercial", "requirement_kind": "retention_s8", "format_accurate": False},
            {"instrument_type": "general_commercial", "requirement_kind": "retention_s8", "origin_dest_time_retained": False},
            {"instrument_type": "will_codicil_testamentary", "requirement_kind": "writing_s5", "express_rule_permits_override": True},
            {"instrument_type": "general_commercial", "requirement_kind": "signature_s6", "in_schedule2_court_proceeding": True},
            {"instrument_type": "general_commercial", "requirement_kind": "contract_formation_s17", "in_schedule2_court_proceeding": True},
        ]
    )

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda c: _assert_parity(lean_bin, c), cases))


def test_cap553_lean_cli_rejects_malformed_inputs(lean_bin: Path) -> None:
    bad_arg_lists = [
        ["2026-12-26"],
        _cli_args({"instrument_type": "general_commercial", "execution_date": "2026-02-30"}),
        _cli_args({"instrument_type": "general_commercial", "execution_date": " 2026-12-26"}),
        _cli_args({"instrument_type": "general_commercial", "execution_date": "2026-12-26 "}),
        _cli_args({"instrument_type": "general_commercial", "execution_date": "2026-12-26\n"}),
        _cli_args({"instrument_type": "general_commercial", "execution_date": "\u00a02026-12-26"}),
        _cli_args({"instrument_type": "general_commercial", "execution_date": "2026-12-26\u2003"}),
        ["2026-12-26", "bad_inst", "signature_s6", "false", "electronic_signature"] + ["true"] * 12,
        ["2026-12-26", "general_commercial", "signature_s6", "yes", "electronic_signature"] + ["true"] * 12,
    ]
    for bad in bad_arg_lists:
        code, payload = _run_lean(lean_bin, bad)
        assert code == 1, (bad, payload)
        assert payload["ok"] is False
