"""Differential parity tests between Python plugin and Lean 4.36.0 `hk-rules cap112-aircraft-ship-leasing`."""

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
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap112_aircraft_ship_leasing_concessions.json"
TOOL_NAME = "hk_cap112_leasing_concessions_eval"


def _is_runnable_binary(p: Path) -> bool:
    if not p.is_file():
        return False
    if sys.platform == "win32":
        try:
            with p.open("rb") as fh:
                if fh.read(4) == b"\x7fELF":
                    return False
        except OSError:
            return False
    return True


def _find_lean_binary() -> Path | None:
    override = os.environ.get("HK_RULES_BIN", "").strip()
    if override:
        p = Path(override)
        if _is_runnable_binary(p):
            return p
    if sys.platform == "win32":
        exe_candidate = REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules.exe"
        if _is_runnable_binary(exe_candidate):
            return exe_candidate
    candidate = REPO_ROOT / ".lake" / "build" / "bin" / "hk-rules"
    if _is_runnable_binary(candidate):
        return candidate
    return None


def _b(v: bool) -> str:
    return "true" if v else "false"


def _to_cli_args(payload: dict[str, Any]) -> list[str]:
    mode = payload["mode"]
    if mode == "aircraft_lessor":
        return [
            "cap112-aircraft-ship-leasing",
            "aircraft_lessor",
            payload["governing_date"],
            str(payload["year_of_assessment_start"]),
            payload["lease_type"],
            str(payload["net_lease_payments_cents"]),
            str(payload["acquisition_cost_cents"]),
            str(payload["hk_fte_count"]),
            str(payload["hk_opex_cents"]),
            _b(payload.get("election_made", True)),
            _b(payload.get("acquired_before_ya_2023_24", False)),
            _b(payload.get("used_in_qualifying_before_ya_2023_24", False)),
            _b(payload.get("elected_actual_basis", False)),
            str(payload.get("lease_term_months", 12)),
            _b(payload.get("connected_foreign_allowance", False)),
            str(payload.get("prior_notional_allowance_cents", 0)),
        ]
    if mode == "ship_lessor":
        return [
            "cap112-aircraft-ship-leasing",
            "ship_lessor",
            payload["governing_date"],
            str(payload["year_of_assessment_start"]),
            payload["lease_type"],
            str(payload["net_lease_payments_cents"]),
            str(payload["acquisition_cost_cents"]),
            str(payload["hk_fte_count"]),
            str(payload["hk_opex_cents"]),
            _b(payload.get("election_made", True)),
            _b(payload.get("elect_15pct_rate", False)),
            str(payload.get("prior_s14r2_years", 0)),
            str(payload.get("disposal_consideration_cents", 0)),
            str(payload.get("s14r2_completed_months", 0)),
            str(payload.get("s14ra_completed_months", 0)),
            str(payload.get("prior_da_granted_cents", 0)),
        ]
    if mode == "leasing_manager":
        return [
            "cap112-aircraft-ship-leasing",
            "leasing_manager",
            payload["governing_date"],
            str(payload["year_of_assessment_start"]),
            payload["asset_class"],
            str(payload["management_profits_cents"]),
            str(payload["hk_fte_count"]),
            str(payload["hk_opex_cents"]),
            _b(payload.get("election_made", True)),
            _b(payload.get("is_associated_lessor", True)),
            _b(payload.get("elect_15pct_rate", False)),
            _b(payload.get("safe_harbour_passed", True)),
        ]
    return [
        "cap112-aircraft-ship-leasing",
        "manager_safe_harbour",
        payload["governing_date"],
        payload["asset_class"],
        str(payload["years_in_hk_business"]),
        str(payload["qualifying_profits_y0_cents"]),
        str(payload["total_profits_y0_cents"]),
        str(payload["qualifying_assets_y0_cents"]),
        str(payload["total_assets_y0_cents"]),
        str(payload.get("qualifying_profits_y1_cents", 0)),
        str(payload.get("total_profits_y1_cents", 0)),
        str(payload.get("qualifying_assets_y1_cents", 0)),
        str(payload.get("total_assets_y1_cents", 0)),
        str(payload.get("qualifying_profits_y2_cents", 0)),
        str(payload.get("total_profits_y2_cents", 0)),
        str(payload.get("qualifying_assets_y2_cents", 0)),
        str(payload.get("total_assets_y2_cents", 0)),
    ]


def _get_binary_or_skip() -> Path:
    binary = _find_lean_binary()
    if binary is None:
        if os.environ.get("HK_RULES_REQUIRE_LEAN") == "1":
            pytest.fail("HK_RULES_REQUIRE_LEAN=1 but no runnable hk-rules Lean binary found")
        pytest.skip("Lean binary not built locally")
    return binary


def test_python_lean_differential_parity_vectors() -> None:
    binary = _get_binary_or_skip()
    vectors = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))["vectors"]
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        for vec in vectors:
            py_res = execute_tool(vec["tool"], vec["input"])
            assert all(k == "general_property" for k in py_res["lean_theorem_kinds"].values())
            py_cmp = {k: v for k, v in py_res.items() if k not in ("fact_provenance", "lean_theorem_kinds")}
            proc = subprocess.run(
                [str(binary), *_to_cli_args(vec["input"])],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            assert proc.returncode == 0, f"{vec['id']} failed: {proc.stdout} {proc.stderr}"
            lean_res = json.loads(proc.stdout)
            assert lean_res == py_cmp, f"Parity mismatch on {vec['id']}:\nPY:   {py_cmp}\nLEAN: {lean_res}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)


@pytest.mark.parametrize(
    "bad_args",
    [
        # Wrong arity
        ["cap112-aircraft-ship-leasing", "aircraft_lessor"],
        # Leading whitespace on canonical ISO date
        [
            "cap112-aircraft-ship-leasing", "manager_safe_harbour", " 2026-03-31", "aircraft",
            "1", "75", "100", "75", "100", "0", "0", "0", "0", "0", "0", "0", "0",
        ],
        # Trailing whitespace on canonical ISO date
        [
            "cap112-aircraft-ship-leasing", "manager_safe_harbour", "2026-03-31 ", "aircraft",
            "1", "75", "100", "75", "100", "0", "0", "0", "0", "0", "0", "0", "0",
        ],
        # Invalid calendar date
        [
            "cap112-aircraft-ship-leasing", "manager_safe_harbour", "2026-02-29", "aircraft",
            "1", "75", "100", "75", "100", "0", "0", "0", "0", "0", "0", "0", "0",
        ],
        # Invalid enum
        [
            "cap112-aircraft-ship-leasing", "manager_safe_harbour", "2026-03-31", "helicopter",
            "1", "75", "100", "75", "100", "0", "0", "0", "0", "0", "0", "0", "0",
        ],
        # Leading plus on integer
        [
            "cap112-aircraft-ship-leasing", "manager_safe_harbour", "2026-03-31", "aircraft",
            "+1", "75", "100", "75", "100", "0", "0", "0", "0", "0", "0", "0", "0",
        ],
        # Negative integer
        [
            "cap112-aircraft-ship-leasing", "manager_safe_harbour", "2026-03-31", "aircraft",
            "1", "-5", "100", "75", "100", "0", "0", "0", "0", "0", "0", "0", "0",
        ],
        # Invalid bool
        [
            "cap112-aircraft-ship-leasing", "leasing_manager", "2026-03-31", "2025", "ship",
            "100", "1", "50000000", "yes", "true", "false", "true",
        ],
    ],
)
def test_lean_cli_rejects_bad_inputs(bad_args: list[str]) -> None:
    binary = _get_binary_or_skip()
    proc = subprocess.run(
        [str(binary), *bad_args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 1, f"Expected exit 1 for {bad_args!r}, got {proc.returncode}: {proc.stdout}"
    payload = json.loads(proc.stdout)
    assert payload.get("ok") is False
    assert isinstance(payload.get("error"), str) and payload["error"]
