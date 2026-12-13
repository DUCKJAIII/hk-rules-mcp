"""Auto-discovery registry and zero-float helpers for modular statutory rule plugins (`server/rules/*.py`)."""

from __future__ import annotations

import datetime as dt
import importlib
import json
from pathlib import Path
from typing import Any, Callable

ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]
RULES_DIR = Path(__file__).resolve().parent
_UNSET = object()


def discover_rule_plugins() -> tuple[list[dict[str, Any]], dict[str, ToolHandler]]:
    """Discover sorted `server/rules/*.py` modules exporting `TOOLS` and `HANDLERS`."""
    tools: list[dict[str, Any]] = []
    handlers: dict[str, ToolHandler] = {}
    seen_names: set[str] = set()
    for mod_path in sorted(RULES_DIR.glob("*.py")):
        if mod_path.name.startswith("_"):
            continue
        mod = importlib.import_module(f"server.rules.{mod_path.stem}")
        mod_tools: list[dict[str, Any]] = list(getattr(mod, "TOOLS", ()))
        mod_handlers: dict[str, ToolHandler] = dict(getattr(mod, "HANDLERS", {}))
        for schema in mod_tools:
            tname = schema["name"]
            if tname in seen_names:
                raise RuntimeError(f"Duplicate MCP tool {tname!r} in {mod_path.name}")
            if tname not in mod_handlers:
                raise RuntimeError(f"Tool {tname!r} in {mod_path.name} missing HANDLERS entry")
            seen_names.add(tname)
            tools.append(schema)
        for hname, fn in mod_handlers.items():
            if hname in handlers:
                raise RuntimeError(f"Duplicate handler {hname!r} in {mod_path.name}")
            handlers[hname] = fn
    return tools, handlers


def load_fact_json(rel_file: str) -> dict[str, Any]:
    """Load a JSON schedule from `facts/` (supporting repo checkout and bundled wheel `_data/`)."""
    from server import mcp_server

    name = rel_file.split("/", 1)[1] if rel_file.startswith("facts/") else rel_file
    return json.loads(mcp_server.FACTS_DIR.joinpath(name).read_text(encoding="utf-8"))


def fact_pin_for(rel_file: str) -> dict[str, Any]:
    from server import mcp_server

    return mcp_server.fact_pin_for(rel_file)


def req_int(
    arguments: dict[str, Any],
    key: str,
    *,
    default: Any = _UNSET,
    min_val: int = 0,
    max_val: int | None = None,
) -> int:
    from server import mcp_server

    kw: dict[str, Any] = {"min_val": min_val}
    if default is not _UNSET:
        kw["default"] = default
    if max_val is not None:
        kw["max_val"] = max_val
    return mcp_server._req_int(arguments, key, **kw)


def req_bool(arguments: dict[str, Any], key: str, *, default: bool) -> bool:
    from server import mcp_server

    return mcp_server._req_bool(arguments, key, default=default)


def req_enum(arguments: dict[str, Any], key: str, allowed: tuple[str, ...], *, default: str | None = None) -> str:
    from server import mcp_server

    return mcp_server._req_enum(arguments, key, allowed, default=default)


def req_iso_date(raw: Any, field: str) -> dt.date:
    from server import mcp_server

    return mcp_server._req_iso_date(raw, field)
