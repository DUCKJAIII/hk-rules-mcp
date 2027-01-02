"""Differential parity tests between Python plugin and Lean 4.36.0 `hk-rules cap227-magistrates-bars` binary."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.mcp_server import RATE_LIMITER, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap383_cap227_magistrates_summary_bars.json"
TOOL_NAME = "hk_cap383_cap227_magistrates_bars_eval"


def _find_lean_binary() -> Path | None:
    for name in ("hk-rules", "hk-rules.exe"):
        candidate = REPO_ROOT / ".lake" / "build" / "bin" / name
        if candidate.is_file():
            return candidate
    return None


def _b(v: bool | None) -> str:
    if v is None:
        return ""
    return "true" if v else "false"


def _s(v: Any) -> str:
    if v is None:
        return ""
    return str(v)


def _dates(v: Any) -> str:
    return ",".join(v) if isinstance(v, list) else ""


def _to_cli_args(payload: dict[str, Any]) -> list[str]:
    return [
        "cap227-magistrates-bars",
        _s(payload.get("mode")),
        _s(payload.get("governing_date")),
        _s(payload.get("offence_category")),
        _s(payload.get("offence_date")),
        _s(payload.get("information_laid_date")),
        _s(payload.get("override_months")),
        _s(payload.get("fine_level")),
        _s(payload.get("legacy_fine_cents")),
        _s(payload.get("proposed_fine_cents")),
        _s(payload.get("challenge_route")),
        _s(payload.get("determination_date")),
        _s(payload.get("filing_date")),
        _b(payload.get("pleaded_guilty")),
        _s(payload.get("appeal_target")),
        _b(payload.get("extension_granted")),
        _s(payload.get("cleanliness_offence_class")),
        _s(payload.get("notice_stage")),
        _s(payload.get("notice_date")),
        _s(payload.get("payment_date")),
        _dates(payload.get("holiday_dates")),
        _dates(payload.get("severe_weather_dates")),
    ]


def _run_lean(binary: Path, payload: dict[str, Any]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(binary), *_to_cli_args(payload)],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def _require_binary() -> Path:
    binary = _find_lean_binary()
    if binary is None:
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            pytest.fail("HK_RULES_REQUIRE_LEAN=1 but hk-rules binary was not found under .lake/build/bin/")
        pytest.skip("hk-rules Lean binary not built")
    return binary


def test_lean_parity_all_vectors() -> None:
    binary = _require_binary()
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
        for vec in doc["vectors"]:
            py_res = dict(execute_tool(TOOL_NAME, vec["input"]))
            py_res.pop("fact_provenance", None)
            py_res.pop("lean_theorem_kinds", None)
            proc = _run_lean(binary, vec["input"])
            assert proc.returncode == 0, f"{vec['id']} lean failed: {proc.stdout} {proc.stderr}"
            lean_res = json.loads(proc.stdout)
            assert lean_res == py_res, f"{vec['id']} mismatch:\nLEAN={lean_res}\nPY={py_res}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_lean_parity_boundary_cliffs() -> None:
    binary = _require_binary()
    cases: list[dict[str, Any]] = [
        # Leap-year clamping & non-holiday Saturday
        {
            "mode": "summary_prosecution_bar",
            "governing_date": "2024-03-10",
            "offence_category": "summary",
            "offence_date": "2023-08-31",
            "information_laid_date": "2024-02-29",
        },
        {
            "mode": "summary_prosecution_bar",
            "governing_date": "2026-03-10",
            "offence_category": "summary",
            "offence_date": "2025-08-31",
        },
        # Cap. 221 s. 113C threshold edges
        {
            "mode": "cap221_fine_level",
            "governing_date": "1994-07-08",
            "legacy_fine_cents": 200000,
            "proposed_fine_cents": 200001,
        },
        {
            "mode": "cap221_fine_level",
            "governing_date": "1994-07-08",
            "legacy_fine_cents": 200001,
        },
        {
            "mode": "cap221_fine_level",
            "governing_date": "2026-06-01",
            "legacy_fine_cents": 5000001,
            "proposed_fine_cents": 10000000,
        },
        # Cap. 227 Sunday rollover & guilty plea sentence appeal
        {
            "mode": "review_appeal_window",
            "governing_date": "2026-06-30",
            "challenge_route": "s113_s114_appeal",
            "determination_date": "2026-06-07",
            "filing_date": "2026-06-22",
            "pleaded_guilty": True,
            "appeal_target": "sentence",
        },
        {
            "mode": "review_appeal_window",
            "governing_date": "2026-06-30",
            "challenge_route": "s104_review",
            "determination_date": "2026-06-01",
            "holiday_dates": ["2026-06-16", "2026-06-17"],
        },
        # Cap. 570 pre-2023 boundary & Form 2 10d
        {
            "mode": "fixed_penalty_escalation",
            "governing_date": "2023-10-21",
            "cleanliness_offence_class": "shopfront_or_large_waste",
            "notice_stage": "form2_demand",
            "notice_date": "2023-10-01",
            "payment_date": "2023-10-12",
        },
        {
            "mode": "fixed_penalty_escalation",
            "governing_date": "2023-10-22",
            "cleanliness_offence_class": "individual_cleanliness",
            "notice_stage": "magistrate_order",
        },
    ]
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        for idx, payload in enumerate(cases):
            py_res = dict(execute_tool(TOOL_NAME, payload))
            py_res.pop("fact_provenance", None)
            py_res.pop("lean_theorem_kinds", None)
            proc = _run_lean(binary, payload)
            assert proc.returncode == 0, f"case {idx} lean failed: {proc.stdout} {proc.stderr}"
            lean_res = json.loads(proc.stdout)
            assert lean_res == py_res, f"case {idx} mismatch:\nLEAN={lean_res}\nPY={py_res}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


def test_lean_cli_rejects_bad_inputs() -> None:
    binary = _require_binary()
    bad_payloads: list[dict[str, Any]] = [
        {
            "mode": "summary_prosecution_bar",
            "governing_date": " 2026-06-01",
            "offence_category": "summary",
            "offence_date": "2026-01-01",
        },
        {
            "mode": "cap221_fine_level",
            "governing_date": "1994-07-07",
            "fine_level": 1,
        },
        {
            "mode": "cap221_fine_level",
            "governing_date": "2026-06-01",
            "fine_level": 1,
            "legacy_fine_cents": 100000,
        },
        {
            "mode": "review_appeal_window",
            "governing_date": "2026-06-30",
            "challenge_route": "s104_review",
            "determination_date": "2026-06-01",
            "extension_granted": True,
        },
        {
            "mode": "fixed_penalty_escalation",
            "governing_date": "2016-09-23",
            "cleanliness_offence_class": "shopfront_or_large_waste",
            "notice_stage": "form1_initial",
        },
    ]
    for idx, payload in enumerate(bad_payloads):
        proc = _run_lean(binary, payload)
        assert proc.returncode != 0, f"bad case {idx} unexpectedly succeeded: {proc.stdout}"
