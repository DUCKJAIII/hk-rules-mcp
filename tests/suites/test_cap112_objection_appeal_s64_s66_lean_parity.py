"""Differential parity tests between Python plugin and Lean 4.36.0 `cap112-objection-appeal` CLI."""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.lean_theorem_kinds import GENERAL_PROPERTY, LEAN_THEOREM_KINDS
from hk_rules_mcp.mcp_server import RATE_LIMITER, execute_tool, load_holiday_coverage_years, load_holidays
from hk_rules_mcp.rules.cap112_objection_appeal_s64_s66 import (
    BREACH_KINDS,
    ERROR_KINDS,
    S64_LEAN_THEOREMS,
    S66_LEAN_THEOREMS,
    S70A_LEAN_THEOREMS,
    S71_LEAN_THEOREMS,
    S82A_LEAN_THEOREMS,
    TOOL,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap112_objection_appeal_s64_s66.json"
HOLIDAYS_CSV = ",".join(sorted(load_holidays().keys()))
COVERAGE_YEARS_CSV = ",".join(str(y) for y in sorted(load_holiday_coverage_years()))
PYTHON_ONLY_KEYS = {"fact_provenance", "lean_theorem_kinds", "stale_weight_warning"}


def _default_lean_bin() -> Path:
    candidates = ("hk-rules.exe", "hk-rules") if sys.platform == "win32" else ("hk-rules",)
    for name in candidates:
        p = REPO_ROOT / ".lake" / "build" / "bin" / name
        if p.is_file():
            return p
    return REPO_ROOT / ".lake" / "build" / "bin" / candidates[0]


@pytest.fixture(scope="module")
def lean_bin() -> Path:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    binary = Path(override) if override else _default_lean_bin()
    if not binary.is_file():
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            raise FileNotFoundError(f"HK_RULES_REQUIRE_LEAN=1 but Lean binary missing at {binary}")
        pytest.skip("Lean binary not built (--fast mode)")
    if sys.platform == "win32":
        with binary.open("rb") as fh:
            if fh.read(4) == b"\x7fELF":
                raise RuntimeError(f"Refusing ELF binary on Windows host: {binary}")
    return binary


def _b(v: bool) -> str:
    return "true" if v else "false"


def _weather_args(payload: dict[str, Any]) -> list[str]:
    dates = payload.get("severe_weather_dates", [])
    return [str(len(dates)), *dates]


def _to_cli_args(payload: dict[str, Any]) -> list[str]:
    mode = payload["mode"]
    if mode == "s64_objection":
        return [
            "cap112-objection-appeal",
            mode,
            payload["notice_date"],
            payload["filing_date"],
            _b(payload["is_estimated_s59_3"]),
            _b(payload["return_enclosed"]),
            _b(payload["grounds_stated_precisely"]),
            _b(payload["reasonable_cause"]),
            HOLIDAYS_CSV,
            COVERAGE_YEARS_CSV,
            *_weather_args(payload),
        ]
    if mode == "s66_bor_appeal":
        return [
            "cap112-objection-appeal",
            mode,
            payload["determination_date"],
            payload["appeal_date"],
            _b(payload["has_determination_copy"]),
            _b(payload["has_reasons_and_facts"]),
            _b(payload["has_grounds_statement"]),
            _b(payload["served_on_commissioner"]),
            _b(payload["reasonable_cause"]),
            HOLIDAYS_CSV,
            COVERAGE_YEARS_CSV,
            *_weather_args(payload),
        ]
    if mode == "s70a_error_claim":
        return [
            "cap112-objection-appeal",
            mode,
            payload["year_of_assessment"],
            payload["notice_served_date"],
            payload["claim_date"],
            payload["error_kind"],
            _b(payload["matches_prevailing_practice"]),
            HOLIDAYS_CSV,
            COVERAGE_YEARS_CSV,
            *_weather_args(payload),
        ]
    if mode == "s71_surcharge":
        return [
            "cap112-objection-appeal",
            mode,
            payload["due_date"],
            payload["as_of_date"],
            str(payload["tax_due_cents"]),
            str(payload["held_over_cents"]),
            str(payload["paid_on_time_cents"]),
            str(payload["paid_after_due_within_6m_cents"]),
        ]
    if mode == "s82a_penalty_appeal":
        return [
            "cap112-objection-appeal",
            mode,
            payload["breach_kind"],
            payload["breach_date"],
            str(payload["undercharged_tax_cents"]),
            _b(payload["reasonable_excuse"]),
            _b(payload["prosecuted_same_facts"]),
            payload["notice_of_intention_date"],
            payload["representation_due_date"],
            payload["additional_tax_notice_date"],
            payload["appeal_date"],
            _b(payload["has_intention_and_reps_copy"]),
            _b(payload["has_grounds_statement"]),
            _b(payload["served_on_commissioner"]),
            HOLIDAYS_CSV,
            COVERAGE_YEARS_CSV,
            *_weather_args(payload),
        ]
    raise AssertionError(f"Unknown mode: {mode}")


def _assert_parity(binary: Path, payload: dict[str, Any], label: str) -> None:
    py_res = {k: v for k, v in execute_tool(TOOL, payload).items() if k not in PYTHON_ONLY_KEYS}
    proc = subprocess.run(
        [str(binary), *_to_cli_args(payload)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert proc.returncode == 0, f"{label} Lean exited {proc.returncode}: {proc.stdout} {proc.stderr}"
    lean_res = json.loads(proc.stdout)
    assert lean_res == py_res, f"{label} mismatch:\nLEAN={lean_res}\nPY={py_res}"


def test_cited_theorems_are_all_general_property() -> None:
    for group in (S64_LEAN_THEOREMS, S66_LEAN_THEOREMS, S70A_LEAN_THEOREMS, S71_LEAN_THEOREMS, S82A_LEAN_THEOREMS):
        for thm in group:
            assert LEAN_THEOREM_KINDS.get(thm) == GENERAL_PROPERTY, f"{thm} not classified as general_property"


def test_lean_parity_all_vectors(lean_bin: Path) -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
        for vec in doc["vectors"]:
            _assert_parity(lean_bin, vec["input"], vec["id"])
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_lean_parity_randomized_cross_checks(lean_bin: Path) -> None:
    rng = random.Random(449)
    base = date(2025, 1, 1)
    for i in range(40):
        mode = i % 5
        d0 = base + timedelta(days=rng.randint(0, 500))
        d1 = d0 + timedelta(days=rng.randint(0, 90))
        if mode == 0:
            p = {
                "mode": "s64_objection",
                "notice_date": d0.isoformat(),
                "filing_date": d1.isoformat(),
                "is_estimated_s59_3": rng.choice([True, False]),
                "return_enclosed": rng.choice([True, False]),
                "grounds_stated_precisely": rng.choice([True, False]),
                "reasonable_cause": rng.choice([True, False]),
            }
        elif mode == 1:
            det = date(2016, 3, 30) + timedelta(days=i) if i < 10 else d0
            app = det + timedelta(days=rng.randint(0, 45))
            p = {
                "mode": "s66_bor_appeal",
                "determination_date": det.isoformat(),
                "appeal_date": app.isoformat(),
                "has_determination_copy": rng.choice([True, False]),
                "has_reasons_and_facts": rng.choice([True, False]),
                "has_grounds_statement": rng.choice([True, False]),
                "served_on_commissioner": rng.choice([True, False]),
                "reasonable_cause": rng.choice([True, False]),
            }
        elif mode == 2:
            sy = rng.randint(2018, 2023)
            served = date(sy + 1, 5, 1) + timedelta(days=rng.randint(0, 2200))
            claim = served + timedelta(days=rng.randint(0, 500))
            p = {
                "mode": "s70a_error_claim",
                "year_of_assessment": f"{sy}/{(sy + 1) % 100:02d}",
                "notice_served_date": served.isoformat(),
                "claim_date": claim.isoformat(),
                "error_kind": rng.choice(ERROR_KINDS),
                "matches_prevailing_practice": rng.choice([True, False]),
            }
        elif mode == 3:
            due = d0
            as_of = due + timedelta(days=rng.randint(0, 260))
            tax = rng.randint(1, 50_000_000)
            held = rng.randint(0, tax)
            p0 = rng.randint(0, tax)
            p6 = 0 if as_of <= due else rng.randint(0, tax)
            p = {
                "mode": "s71_surcharge",
                "due_date": due.isoformat(),
                "as_of_date": as_of.isoformat(),
                "tax_due_cents": tax,
                "held_over_cents": held,
                "paid_on_time_cents": p0,
                "paid_after_due_within_6m_cents": p6,
            }
        else:
            bdt = date(2018, 7, 10) + timedelta(days=rng.randint(0, 2800))
            noi = d0
            rep = noi + timedelta(days=rng.randint(18, 28))
            at = noi + timedelta(days=rng.randint(25, 60))
            app = at + timedelta(days=rng.randint(0, 45))
            p = {
                "mode": "s82a_penalty_appeal",
                "breach_kind": rng.choice(BREACH_KINDS),
                "breach_date": bdt.isoformat(),
                "undercharged_tax_cents": rng.randint(0, 20_000_000),
                "reasonable_excuse": rng.choice([True, False]),
                "prosecuted_same_facts": rng.choice([True, False]),
                "notice_of_intention_date": noi.isoformat(),
                "representation_due_date": rep.isoformat(),
                "additional_tax_notice_date": at.isoformat(),
                "appeal_date": app.isoformat(),
                "has_intention_and_reps_copy": rng.choice([True, False]),
                "has_grounds_statement": rng.choice([True, False]),
                "served_on_commissioner": rng.choice([True, False]),
            }
        _assert_parity(lean_bin, p, f"rand_{i}")


def test_lean_cli_rejects_bad_inputs(lean_bin: Path) -> None:
    bad_argvs = [
        ["cap112-objection-appeal", "unknown"],
        ["cap112-objection-appeal", "s64_objection", " 2026-03-04 ", "2026-04-08", "false", "false", "true", "false", "-", "-", "0"],
        ["cap112-objection-appeal", "s71_surcharge", "2012-02-08", "2026-01-01", "100", "0", "0", "0"],
        ["cap112-objection-appeal", "s70a_error_claim", "2020/22", "2021-01-01", "2022-01-01", "arithmetical_error", "false", "-", "-", "0"],
    ]
    for argv in bad_argvs:
        proc = subprocess.run([str(lean_bin), *argv], capture_output=True, text=True, timeout=15, check=False)
        assert proc.returncode == 1, f"Expected exit 1 for {argv}, got {proc.returncode}: {proc.stdout}"
        err = json.loads(proc.stdout)
        assert err["ok"] is False and isinstance(err["error"], str) and err["error"]
