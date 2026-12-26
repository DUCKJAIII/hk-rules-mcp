"""Python-vs-Lean 4.36.0 differential parity for Cap. 362 Trade Descriptions Ordinance (#362)."""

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
from hk_rules_mcp.rules.cap362_tdo_penalties_enforcement import (
    CONDUCT_TYPES,
    CONVICTION_MODES,
    EXCLUDED_PRODUCTS,
    EXEMPT_PERSONS,
    LEAN_THEOREMS,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap362_tdo_eval"
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap362_tdo_penalties_enforcement.json"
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
            raise FileNotFoundError(
                f"Lean binary required by HK_RULES_REQUIRE_LEAN=1 but missing at {binary}"
            )
        pytest.skip("Lean binary not built (--fast mode)")
    return binary


def _b(v: bool) -> str:
    return "true" if v else "false"


def _payload_to_cli_args(payload: dict[str, Any]) -> list[str]:
    return [
        "cap362-tdo",
        payload["offence_date"],
        payload["conduct_type"],
        payload.get("exempt_person_category", "none"),
        payload.get("excluded_product_category", "none"),
        _b(payload.get("is_telecom_or_broadcasting_licensee", False)),
        payload.get("discovery_date", "-"),
        payload.get("prosecution_date", "-"),
        payload.get("conviction_mode", "summary"),
        _b(payload.get("undertaking_accepted_s30l", False)),
        str(payload["civil_claim_loss_cents"]) if "civil_claim_loss_cents" in payload else "-",
        payload.get("civil_accrual_date", "-"),
        payload.get("civil_filing_date", "-"),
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
    if isinstance(obj, list):
        return [_strip_python_only(x) for x in obj]
    return obj


def _assert_parity(lean_bin: Path, payload: dict[str, Any], label: str) -> dict[str, Any]:
    py_res = execute_tool(TOOL, payload)
    proc = _run_lean(lean_bin, _payload_to_cli_args(payload))
    assert proc.returncode == 0, f"{label}: rc={proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}"
    lean_res = json.loads(proc.stdout)
    py_cmp = _strip_python_only(py_res)
    lean_cmp = _strip_python_only(lean_res)
    assert lean_cmp == py_cmp, f"{label}: mismatch\nLean:   {lean_cmp}\nPython: {py_cmp}"
    assert py_res["verification_tier"] == "tier3_lean4_proved"
    return py_res


def _assert_lean_reject(lean_bin: Path, args: list[str], label: str) -> None:
    proc = _run_lean(lean_bin, args)
    assert proc.returncode == 1, f"{label}: expected rc=1, got {proc.returncode} stdout={proc.stdout!r}"
    body = json.loads(proc.stdout)
    assert body["ok"] is False, f"{label}: expected ok=false, got {body!r}"


def test_theorem_kinds_registered() -> None:
    assert len(LEAN_THEOREMS) == 13
    for fq in LEAN_THEOREMS:
        assert LEAN_THEOREM_KINDS.get(fq) == GENERAL_PROPERTY, f"Expected general_property for {fq}"


def test_all_suite_vectors_parity(lean_bin: Path) -> None:
    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    assert len(vectors) >= 8
    for vec in vectors:
        _assert_parity(lean_bin, vec["input"], vec["id"])


def test_boundary_and_cutoff_parity(lean_bin: Path) -> None:
    for off in ("1981-04-01", "2013-07-18", "2013-07-19", "2020-02-29", "2024-02-29", "2099-12-31"):
        for conduct in ("false_td_goods", "false_td_services", "misleading_omission"):
            for conv in CONVICTION_MODES:
                _assert_parity(
                    lean_bin,
                    {"offence_date": off, "conduct_type": conduct, "conviction_mode": conv},
                    f"cutoff-{off}-{conduct}-{conv}",
                )
    # s. 16E regulator routing & pre-2013-07-19 s. 30L gate
    for label, payload in (
        ("ofca_in_scope_service", {"offence_date": "2025-01-01", "conduct_type": "misleading_omission", "is_telecom_or_broadcasting_licensee": True}),
        ("ced_telecom_goods", {"offence_date": "2025-01-01", "conduct_type": "false_td_goods", "is_telecom_or_broadcasting_licensee": True}),
        ("ced_telecom_excluded", {"offence_date": "2025-01-01", "conduct_type": "misleading_omission", "excluded_product_category": "banking_cap155", "is_telecom_or_broadcasting_licensee": True}),
        ("pre_2013_s30l_false", {"offence_date": "2013-07-18", "conduct_type": "false_td_goods", "undertaking_accepted_s30l": True}),
    ):
        _assert_parity(lean_bin, payload, label)
    for forum_date in ("2018-12-02", "2018-12-03"):
        for loss in (
            0,
            4_999_999,
            5_000_000,
            5_000_001,
            7_499_999,
            7_500_000,
            7_500_001,
            99_999_999,
            100_000_000,
            100_000_001,
            299_999_999,
            300_000_000,
            300_000_001,
            10_000_000_000_000,
        ):
            _assert_parity(
                lean_bin,
                {
                    "offence_date": "2017-03-01",
                    "conduct_type": "wrongly_accepting_payment",
                    "civil_claim_loss_cents": loss,
                    "civil_filing_date": forum_date,
                },
                f"forum-{forum_date}-{loss}",
            )


def test_randomized_differential_fuzz(lean_bin: Path) -> None:
    rng = random.Random(362)
    base_ord = date(1981, 4, 1).toordinal()
    max_ord = date(2090, 12, 31).toordinal()
    for i in range(60):
        off = date.fromordinal(rng.randint(base_ord, max_ord))
        payload: dict[str, Any] = {
            "offence_date": off.isoformat(),
            "conduct_type": rng.choice(CONDUCT_TYPES),
            "exempt_person_category": rng.choice(EXEMPT_PERSONS if rng.random() < 0.25 else ("none",)),
            "excluded_product_category": rng.choice(EXCLUDED_PRODUCTS if rng.random() < 0.25 else ("none",)),
            "is_telecom_or_broadcasting_licensee": rng.choice([False, True]),
            "conviction_mode": rng.choice(CONVICTION_MODES),
            "undertaking_accepted_s30l": rng.choice([False, True]),
        }
        if rng.random() < 0.6:
            payload["discovery_date"] = (off + timedelta(days=rng.randint(0, 1200))).isoformat()
        if rng.random() < 0.6:
            payload["prosecution_date"] = (off + timedelta(days=rng.randint(0, 1500))).isoformat()
        if rng.random() < 0.6:
            payload["civil_claim_loss_cents"] = rng.choice(
                [0, 7_500_000, 7_500_001, 300_000_000, 300_000_001, rng.randint(1, 500_000_000)]
            )
        if rng.random() < 0.4:
            acc = off + timedelta(days=rng.randint(0, 365))
            payload["civil_accrual_date"] = acc.isoformat()
            if rng.random() < 0.7:
                payload["civil_filing_date"] = (acc + timedelta(days=rng.randint(0, 2500))).isoformat()
        _assert_parity(lean_bin, payload, f"fuzz-{i}")


def test_strict_cli_rejections(lean_bin: Path) -> None:
    base = [
        "cap362-tdo",
        "2025-05-01",
        "misleading_omission",
        "none",
        "none",
        "false",
        "-",
        "-",
        "summary",
        "false",
        "-",
        "-",
        "-",
    ]
    bad_cases = [
        ("short_arity", base[:-1]),
        ("extra_arity", [*base, "extra"]),
        ("leading_space_date", [base[0], " 2025-05-01", *base[2:]]),
        ("trailing_space_date", [base[0], "2025-05-01 ", *base[2:]]),
        ("unpadded_date", [base[0], "2025-5-1", *base[2:]]),
        ("pre_1981_date", [base[0], "1981-03-31", *base[2:]]),
        ("invalid_feb29", [base[0], "2025-02-29", *base[2:]]),
        ("padded_dash", [*base[:6], " -", *base[7:]]),
        ("none_date_sentinel", [*base[:6], "none", *base[7:]]),
        ("leading_zero_loss", [*base[:10], "0100", *base[11:]]),
        ("double_zero_loss", [*base[:10], "00", *base[11:]]),
        ("neg_zero_loss", [*base[:10], "-0", *base[11:]]),
        ("underscore_loss", [*base[:10], "1_000", *base[11:]]),
        ("whitespace_loss", [*base[:10], " 100", *base[11:]]),
        ("overflow_loss", [*base[:10], "10000000000001", *base[11:]]),
        ("discovery_before_offence", [*base[:6], "2025-04-30", *base[7:]]),
        ("prosecution_before_offence", [*base[:7], "2025-04-30", *base[8:]]),
        ("accrual_before_offence", [*base[:11], "2025-04-30", base[12]]),
        ("filing_before_accrual", [*base[:11], "2025-06-01", "2025-05-31"]),
        ("padded_bool", [*base[:5], " false", *base[6:]]),
        ("bad_enum", [base[0], base[1], " bogus", *base[3:]]),
    ]
    for label, args in bad_cases:
        _assert_lean_reject(lean_bin, args, label)
