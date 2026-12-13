"""Verification tests for conflict-free `server/rules/*.py` and `tests/suites/test_*.py` auto-discovery."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

import server.rules as rules_pkg


def test_rule_plugin_discovery_registers_and_dispatches(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_pkg_dir = tmp_path / "fake_rules"
    fake_pkg_dir.mkdir()
    mod_file = fake_pkg_dir / "sample_rule.py"
    mod_file.write_text(
        """
TOOLS = [
    {
        "name": "hk_sample_plugin_eval",
        "description": "Synthetic zero-float plugin smoke test.",
        "inputSchema": {"type": "object", "properties": {"amount_cents": {"type": "integer"}}, "required": ["amount_cents"]},
    }
]

def _handle(arguments: dict) -> dict:
    return {"ok": True, "doubled_cents": int(arguments["amount_cents"]) * 2}

HANDLERS = {"hk_sample_plugin_eval": _handle}
""",
        encoding="utf-8",
    )

    real_import = importlib.import_module

    def _fake_import(name: str):
        if name == "server.rules.sample_rule":
            spec = importlib.util.spec_from_file_location(name, mod_file)
            assert spec and spec.loader
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
            return mod
        return real_import(name)

    monkeypatch.setattr(rules_pkg, "RULES_DIR", fake_pkg_dir)
    monkeypatch.setattr(importlib, "import_module", _fake_import)
    try:
        tools, handlers = rules_pkg.discover_rule_plugins()
        assert [t["name"] for t in tools] == ["hk_sample_plugin_eval"]
        assert handlers["hk_sample_plugin_eval"]({"amount_cents": 250}) == {"ok": True, "doubled_cents": 500}
    finally:
        sys.modules.pop("server.rules.sample_rule", None)


def test_rule_plugin_helpers_roundtrip() -> None:
    assert rules_pkg.req_int({"x": 4200}, "x") == 4200
    assert rules_pkg.req_bool({}, "flag", default=False) is False
    assert rules_pkg.req_enum({"mode": "a"}, "mode", ("a", "b")) == "a"
    assert rules_pkg.req_iso_date("2026-05-01", "d").isoformat() == "2026-05-01"
    pin = rules_pkg.fact_pin_for("facts/hk_public_holidays.json")
    assert pin["file"] == "facts/hk_public_holidays.json"
