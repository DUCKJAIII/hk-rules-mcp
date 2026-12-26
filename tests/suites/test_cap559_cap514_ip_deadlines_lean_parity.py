"""Python-vs-Lean 4.36.0 differential parity for Cap. 559 Trade Marks & Cap. 514 Patents (#374)."""

from __future__ import annotations

import json
import os
import random
import subprocess
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from hk_rules_mcp.lean_theorem_kinds import (
    GENERAL_PROPERTY,
    KERNEL_CHECKED_EXAMPLE,
    LEAN_THEOREM_KINDS,
)
from hk_rules_mcp.mcp_server import execute_tool
from hk_rules_mcp.rules.cap559_cap514_ip_deadlines import (
    PATENT_DEADLINE_THEOREMS,
    PATENT_RENEWAL_THEOREMS,
    TM_DEADLINE_THEOREMS,
    TM_RENEWAL_THEOREMS,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap559_cap514_ip_eval"
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap559_cap514_ip_deadlines.json"
PYTHON_ONLY_KEYS = {"fact_provenance", "lean_theorem_kinds", "caveat"}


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
    if mode == "trademark_renewal":
        return [
            "cap559-cap514-ip",
            "trademark_renewal",
            payload["filing_date"],
            payload["action_date"],
            str(payload["class_count"]) if "class_count" in payload else "-",
            str(payload["renewal_cycle"]) if "renewal_cycle" in payload else "-",
            payload.get("removal_date", "-"),
        ]
    if mode == "trademark_deadlines":
        return [
            "cap559-cap514-ip",
            "trademark_deadlines",
            payload["deadline_kind"],
            payload["anchor_date"],
            payload["action_date"],
            _b(payload["extension_granted"]) if "extension_granted" in payload else "-",
        ]
    if mode == "patent_renewal":
        return [
            "cap559-cap514-ip",
            "patent_renewal",
            payload["patent_kind"],
            payload["filing_date"],
            payload["action_date"],
            str(payload["renewal_year"]) if "renewal_year" in payload else "-",
            payload.get("grant_date", "-"),
        ]
    if mode == "patent_deadlines":
        return [
            "cap559-cap514-ip",
            "patent_deadlines",
            payload["deadline_kind"],
            payload["anchor_date"],
            payload.get("secondary_anchor_date", "-"),
            payload["action_date"],
        ]
    raise ValueError(f"Unsupported mode: {mode}")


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


def _assert_parity(lean_bin: Path, payload: dict[str, Any], label: str) -> dict[str, Any]:
    py_res = execute_tool(TOOL, payload)
    proc = _run_lean(lean_bin, _payload_to_cli_args(payload))
    assert proc.returncode == 0, f"{label}: Lean rc={proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}"
    lean_res = json.loads(proc.stdout)
    assert _strip_python_only(lean_res) == _strip_python_only(py_res), (
        f"{label}: mismatch\nLean:   {lean_res}\nPython: {py_res}"
    )
    if py_res["verification_tier"] == "tier3_lean4_proved":
        assert py_res["lean_theorems"]
        assert py_res.get("lean_theorem_kinds")
        assert "caveat" not in py_res
    else:
        assert py_res["verification_tier"] == "tier1_official_vectors"
        assert py_res["lean_theorems"] == []
        assert not py_res.get("lean_theorem_kinds")
        assert py_res.get("caveat")
    return py_res


def _assert_lean_reject(lean_bin: Path, args: list[str], label: str) -> None:
    proc = _run_lean(lean_bin, args)
    assert proc.returncode == 1, f"{label}: expected rc=1, got {proc.returncode} stdout={proc.stdout!r}"
    body = json.loads(proc.stdout)
    assert body["ok"] is False, f"{label}: expected ok=false, got {body!r}"


def test_theorem_kinds_registered() -> None:
    all_thms = set(TM_RENEWAL_THEOREMS) | set(TM_DEADLINE_THEOREMS) | set(PATENT_RENEWAL_THEOREMS) | set(PATENT_DEADLINE_THEOREMS)
    assert len(all_thms) == 16
    examples = {
        "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified",
        "HKRules.Rules.IP.TradeMarksPatents.patent_short_term_fee_exceeds_max_standard",
    }
    for fq in all_thms:
        expected = KERNEL_CHECKED_EXAMPLE if fq in examples else GENERAL_PROPERTY
        assert LEAN_THEOREM_KINDS.get(fq) == expected, f"Expected {expected} for {fq}"


def test_all_suite_vectors_parity(lean_bin: Path) -> None:
    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    assert len(vectors) == 12
    for v in vectors:
        res = _assert_parity(lean_bin, v["input"], v["id"])
        assert res["verification_tier"] == "tier3_lean4_proved"


def test_stepdown_cases_parity(lean_bin: Path) -> None:
    # TM post-grace without removal_date steps down to Tier 1
    r1 = _assert_parity(
        lean_bin,
        {"mode": "trademark_renewal", "filing_date": "2016-03-15", "action_date": "2026-09-15"},
        "tm-missing-removal-post-grace",
    )
    assert r1["verification_tier"] == "tier1_official_vectors"

    # TM post-grace WITH removal_date stays Tier 3
    r2 = _assert_parity(
        lean_bin,
        {"mode": "trademark_renewal", "filing_date": "2016-03-15", "action_date": "2026-09-15", "removal_date": "2026-09-14"},
        "tm-explicit-removal-post-grace",
    )
    assert r2["verification_tier"] == "tier3_lean4_proved"

    # Patent delayed grant_date steps down to Tier 1
    r3 = _assert_parity(
        lean_bin,
        {"mode": "patent_renewal", "patent_kind": "standard", "filing_date": "2020-06-01", "action_date": "2025-06-01", "renewal_year": 6, "grant_date": "2024-07-01"},
        "patent-delayed-grant",
    )
    assert r3["verification_tier"] == "tier1_official_vectors"

    # Patent timely grant_date stays Tier 3
    r4 = _assert_parity(
        lean_bin,
        {"mode": "patent_renewal", "patent_kind": "standard", "filing_date": "2020-06-01", "action_date": "2025-06-01", "renewal_year": 6, "grant_date": "2022-12-01"},
        "patent-timely-grant",
    )
    assert r4["verification_tier"] == "tier3_lean4_proved"


def test_randomized_differential_fuzz(lean_bin: Path) -> None:
    rng = random.Random(559514)
    base_ord = date(2005, 1, 1).toordinal()

    for i in range(30):
        filing = date.fromordinal(base_ord + rng.randint(0, 6000))
        cycle = rng.randint(1, 3)
        action = filing + timedelta(days=rng.choice([0, 365 * 9, 365 * 10 - 190, 365 * 10 - 1, 365 * 10, 365 * 10 + 185, 365 * 11 + 5, 365 * 12]))
        if action.year > 2098:
            action = date(2098, 12, 31)
        if action < filing:
            action = filing
        payload: dict[str, Any] = {
            "mode": "trademark_renewal",
            "filing_date": filing.isoformat(),
            "action_date": action.isoformat(),
        }
        if rng.random() < 0.7:
            payload["class_count"] = rng.choice([1, 2, 10, 45])
        if rng.random() < 0.5:
            payload["renewal_cycle"] = cycle
        if rng.random() < 0.5:
            # Compute valid removal_date >= grace_deadline
            probe = execute_tool(TOOL, {k: v for k, v in payload.items() if k != "removal_date"})
            grace = date.fromisoformat(probe["grace_deadline"])
            rm = grace + timedelta(days=rng.choice([0, 1, 15, 60]))
            if rm.year <= 2099:
                payload["removal_date"] = rm.isoformat()
        _assert_parity(lean_bin, payload, f"fuzz-tm-ren-{i}")

    for i in range(25):
        kind = rng.choice(["opposition", "non_use_revocation", "paris_priority"])
        anchor = date.fromordinal(base_ord + rng.randint(0, 7000))
        action = anchor + timedelta(days=rng.choice([0, 89, 90, 92, 150, 153, 180, 184, 1095, 1096, 1097]))
        payload = {
            "mode": "trademark_deadlines",
            "deadline_kind": kind,
            "anchor_date": anchor.isoformat(),
            "action_date": action.isoformat(),
        }
        if kind == "opposition" and rng.random() < 0.6:
            payload["extension_granted"] = rng.choice([False, True])
        _assert_parity(lean_bin, payload, f"fuzz-tm-dl-{i}")

    for i in range(30):
        pk = rng.choice(["standard", "short_term"])
        filing = date.fromordinal(base_ord + rng.randint(0, 6000))
        yr = rng.randint(4, 20) if pk == "standard" else 5
        action = filing + timedelta(days=(yr - 1) * 365 + rng.choice([-100, -90, 0, 1, 180, 185, 540, 560]))
        if action < filing:
            action = filing
        if action.year > 2098:
            action = date(2098, 12, 31)
        payload = {
            "mode": "patent_renewal",
            "patent_kind": pk,
            "filing_date": filing.isoformat(),
            "action_date": action.isoformat(),
        }
        if pk == "standard" or rng.random() < 0.5:
            payload["renewal_year"] = yr
        if rng.random() < 0.5:
            gd = filing + timedelta(days=rng.choice([180, 700, 1200, 2000]))
            if gd.year <= 2099:
                payload["grant_date"] = gd.isoformat()
        _assert_parity(lean_bin, payload, f"fuzz-pat-ren-{i}")

    for i in range(25):
        kind = rng.choice(["request_to_record", "request_for_registration_grant", "paris_priority"])
        anchor = date.fromordinal(base_ord + rng.randint(0, 7000))
        payload = {
            "mode": "patent_deadlines",
            "deadline_kind": kind,
            "anchor_date": anchor.isoformat(),
        }
        earliest = anchor
        if kind == "request_for_registration_grant" and rng.random() < 0.6:
            sec = anchor + timedelta(days=rng.randint(-90, 90))
            payload["secondary_anchor_date"] = sec.isoformat()
            earliest = min(anchor, sec)
        action = earliest + timedelta(days=rng.choice([0, 100, 181, 184, 364, 366]))
        payload["action_date"] = action.isoformat()
        _assert_parity(lean_bin, payload, f"fuzz-pat-dl-{i}")


def test_strict_negative_parity(lean_bin: Path) -> None:
    bad_payloads = [
        {"mode": "trademark_renewal", "filing_date": "2026-05-01", "action_date": "2026-04-30"},
        {"mode": "trademark_renewal", "filing_date": "2026-01-01 ", "action_date": "2026-02-01"},
        {"mode": "trademark_renewal", "filing_date": " 2026-01-01", "action_date": "2026-02-01"},
        {"mode": "trademark_renewal", "filing_date": "2026-01-01\n", "action_date": "2026-02-01"},
        {"mode": "trademark_renewal", "filing_date": "2016-03-15", "action_date": "2026-09-15", "removal_date": "2026-09-13"},
        {"mode": "trademark_renewal", "filing_date": "2026-01-01", "action_date": "2026-02-01", "class_count": 0},
        {"mode": "trademark_renewal", "filing_date": "2026-01-01", "action_date": "2026-02-01", "class_count": 46},
        {"mode": "trademark_renewal", "filing_date": "2026-01-01", "action_date": "2026-02-01", "renewal_cycle": 21},
        {"mode": "trademark_renewal", "filing_date": "1989-12-31", "action_date": "2026-02-01"},
        {"mode": "trademark_deadlines", "deadline_kind": "paris_priority", "anchor_date": "2026-01-01", "action_date": "2026-02-01", "extension_granted": False},
        {"mode": "patent_renewal", "patent_kind": "standard", "filing_date": "2020-01-01", "action_date": "2025-01-01"},
        {"mode": "patent_renewal", "patent_kind": "standard", "filing_date": "2020-01-01", "action_date": "2025-01-01", "renewal_year": 21},
        {"mode": "patent_renewal", "patent_kind": "standard", "filing_date": "2020-01-01", "action_date": "2025-01-01", "renewal_year": 6, "grant_date": "2019-12-31"},
        {"mode": "patent_renewal", "patent_kind": "short_term", "filing_date": "2020-01-01", "action_date": "2025-01-01", "renewal_year": 4},
        {"mode": "patent_deadlines", "deadline_kind": "request_to_record", "anchor_date": "2026-01-01", "secondary_anchor_date": "2026-02-01", "action_date": "2026-03-01"},
        {"mode": "patent_deadlines", "deadline_kind": "request_for_registration_grant", "anchor_date": "2026-03-01", "secondary_anchor_date": "2026-02-01", "action_date": "2026-01-31"},
    ]
    for i, payload in enumerate(bad_payloads):
        with pytest.raises(ValueError):
            execute_tool(TOOL, payload)
        _assert_lean_reject(lean_bin, _payload_to_cli_args(payload), f"bad-payload-{i}")

    strict_cli_bad = [
        ("empty", ["cap559-cap514-ip"]),
        ("bad_mode", ["cap559-cap514-ip", "unknown"]),
        ("leading_zero_class", ["cap559-cap514-ip", "trademark_renewal", "2020-01-01", "2025-01-01", "01", "-", "-"]),
        ("padded_date_lead", ["cap559-cap514-ip", "trademark_renewal", " 2020-01-01", "2025-01-01", "-", "-", "-"]),
        ("padded_date_trail", ["cap559-cap514-ip", "trademark_renewal", "2020-01-01 ", "2025-01-01", "-", "-", "-"]),
        ("none_sentinel", ["cap559-cap514-ip", "trademark_renewal", "2020-01-01", "2025-01-01", "none", "-", "-"]),
        ("padded_bool", ["cap559-cap514-ip", "trademark_deadlines", "opposition", "2026-01-01", "2026-02-01", " true"]),
        ("trailing_arg", ["cap559-cap514-ip", "patent_renewal", "short_term", "2022-01-01", "2026-01-01", "-", "-", "extra"]),
    ]
    for label, args in strict_cli_bad:
        _assert_lean_reject(lean_bin, args, label)
