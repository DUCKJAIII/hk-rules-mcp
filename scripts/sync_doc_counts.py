#!/usr/bin/env python3
"""Synchronize live tool/fact/vector/theorem counts and tool-table coverage in README.md and AGENTS.md.

Usage:
  python3 scripts/sync_doc_counts.py [--check] [--github-output PATH]

Exit codes:
  0  Clean (or updated successfully in apply mode).
  1  Drift detected in --check mode.
  2  Structural/anchor error (e.g., missing or ambiguous doc pattern, bad pin/vector JSON).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
import json
from pathlib import Path
import re
import sys
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parent.parent
MCP_NAME_MARKER = "<!-- mcp-name: io.github.DUCKJAIII/hk-rules-mcp -->"

AGENTS_SUMMARY_RE = re.compile(
    r"(`)(\d+)(` live MCP tools: `)(\d+)(` core in `hk_rules_mcp/mcp_server\.py` \+ `)"
    r"(\d+)(` auto-discovered plugin tools across `)(\d+)(` modules in `hk_rules_mcp/rules/\*\.py`)"
)
README_INTRO_RE = re.compile(
    r"(\*\*)(\d+)( deterministic calculators and verification tools\*\*)"
)
README_COMPACT_RE = re.compile(
    r"(exposes )(\d+)( low-token routing and verification tools \([^\n]+\) that dispatch all )"
    r"(\d+)( rule calculators and index tools on demand\.[^\n]+to expose all \*\*)(\d+)( tools\*\* directly)"
)
README_HEADING_RE = re.compile(
    r"(## What's Covered \()(\d+)( Live MCP Tools Across )(\d+)( Domain Packs\))"
)
README_FACTS_RE = re.compile(
    r"(\*\*Clean-Room Locked Parameters \(`facts/`\)\*\*: `)(\d+)"
    r"(` `SHA-256`-pinned official & clean-room schedules)"
)
README_VECTORS_RE = re.compile(
    r"(auto-discovered `hk_rules_mcp/rules/\*\.py` plugins \(`)([\d,]+)(` official & clean-room test vectors\))"
)
README_THEOREMS_RE = re.compile(
    r"(zero unproven axioms \(`)([\d,]+)(` theorems auto-discovered via Lake globs)"
)
_TOOL_TOKEN_RE = re.compile(r"`(hk_[a-z0-9_]+)`")
_NEXT_H2_RE = re.compile(r"^##\s+", re.MULTILINE)

# Deterministic fallback row prefixes for README.md's "What's Covered" table.
# If a row contains `<!-- tool-pack:<bucket> -->`, that marker takes precedence.
PACK_ROW_PREFIXES: dict[str, str] = {
    "meta": "| **Progressive Router & Draft Auditor",
    "funds": "| **2026 Fund,",
    "securities": "| **Securities,",
    "accounting": "| **Accounting,",
    "statutes": "| **Corporate Deadlines,",
    "corridor": "| **Cross-Border Corridors**",
}


@dataclass(frozen=True)
class DocCounts:
    total_tools: int
    meta_tools: int
    domain_tools: int
    core_tools: int
    plugin_tools: int
    plugin_modules: int
    domain_packs: int
    fact_schedules: int
    total_vectors: int
    lean_theorems: int
    live_tools: tuple[str, ...]
    meta_tool_names: frozenset[str]
    tool_packs: dict[str, str]


@dataclass(frozen=True)
class SyncResult:
    changed: bool
    files_changed: tuple[str, ...]
    updates: tuple[str, ...]
    missing_tools_added: tuple[str, ...]
    extra_tools_in_readme: tuple[str, ...]
    counts: DocCounts


def _load_lean_audit(repo_root: Path):
    audit_path = repo_root / "scripts" / "lean_audit.py"
    if not audit_path.is_file():
        raise ValueError(f"Missing lean_audit script: {audit_path}")
    spec = importlib.util.spec_from_file_location("sync_doc_counts_lean_audit", audit_path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Could not load module spec for {audit_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _count_fact_schedules(repo_root: Path) -> int:
    lock_path = repo_root / "facts" / "lock.json"
    if not lock_path.is_file():
        raise ValueError(f"Missing fact lock file: {lock_path}")
    lock_doc = json.loads(lock_path.read_text(encoding="utf-8"))
    if not isinstance(lock_doc, dict) or not isinstance(lock_doc.get("pins"), list):
        raise ValueError("facts/lock.json must contain a 'pins' list")
    seen: set[str] = set()
    for pin in lock_doc["pins"]:
        if not isinstance(pin, dict) or not isinstance(pin.get("file"), str):
            raise ValueError(f"Invalid pin entry in facts/lock.json: {pin!r}")
        seen.add(pin["file"])
    pins_dir = repo_root / "facts" / "pins"
    if pins_dir.is_dir():
        for pin_path in sorted(pins_dir.glob("*.json")):
            doc = json.loads(pin_path.read_text(encoding="utf-8"))
            if isinstance(doc, dict) and isinstance(doc.get("pins"), list):
                for pin in doc["pins"]:
                    if not isinstance(pin, dict) or not isinstance(pin.get("file"), str):
                        raise ValueError(f"Invalid pin entry in {pin_path.name}: {pin!r}")
                    seen.add(pin["file"])
            elif isinstance(doc, dict) and isinstance(doc.get("file"), str):
                seen.add(doc["file"])
            else:
                raise ValueError(f"Unexpected schema in facts/pins/{pin_path.name}")
    return len(seen)


def _count_total_vectors(repo_root: Path) -> int:
    vector_files = [repo_root / "vectors" / "official_test_vectors.json"]
    suites_dir = repo_root / "vectors" / "suites"
    if suites_dir.is_dir():
        vector_files.extend(sorted(suites_dir.glob("*.json")))
    total = 0
    for vpath in vector_files:
        if not vpath.is_file():
            raise ValueError(f"Missing vector file: {vpath}")
        doc = json.loads(vpath.read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or not isinstance(doc.get("vectors"), list):
            raise ValueError(f"Vector file {vpath.name} must contain a 'vectors' list")
        total += len(doc["vectors"])
    return total


def compute_live_counts(repo_root: Path = REPO_ROOT) -> DocCounts:
    repo_root_str = str(repo_root.resolve())
    if repo_root_str not in sys.path:
        sys.path.insert(0, repo_root_str)
    from hk_rules_mcp import mcp_server

    total_tools = len(mcp_server.TOOLS)
    meta_names = frozenset(mcp_server.META_TOOL_NAMES)
    meta_tools = len(meta_names)
    domain_tools = len(mcp_server.DOMAIN_TOOL_NAMES)
    core_tools = len(mcp_server._BUILTIN_TOOL_NAMES)
    plugin_tools = len(mcp_server._PLUGIN_TOOLS)
    domain_packs = len(mcp_server.VALID_PACKS)

    if total_tools != meta_tools + domain_tools:
        raise ValueError(f"Tool count mismatch: total={total_tools} != meta={meta_tools} + domain={domain_tools}")
    if total_tools != core_tools + plugin_tools:
        raise ValueError(f"Tool count mismatch: total={total_tools} != core={core_tools} + plugin={plugin_tools}")

    rules_dir = repo_root / "hk_rules_mcp" / "rules"
    plugin_modules = sum(1 for p in rules_dir.glob("*.py") if not p.name.startswith("_"))

    fact_schedules = _count_fact_schedules(repo_root)
    total_vectors = _count_total_vectors(repo_root)

    lean_audit = _load_lean_audit(repo_root)
    lean_theorems = len(lean_audit.public_theorems(root=repo_root))

    live_tools = tuple(t["name"] for t in mcp_server.TOOLS)
    tool_packs = dict(mcp_server._TOOL_PACK_MAP)
    missing_pack_entries = set(live_tools) - set(tool_packs)
    if missing_pack_entries:
        raise ValueError(f"Missing pack mapping for live tools: {sorted(missing_pack_entries)}")

    return DocCounts(
        total_tools=total_tools,
        meta_tools=meta_tools,
        domain_tools=domain_tools,
        core_tools=core_tools,
        plugin_tools=plugin_tools,
        plugin_modules=plugin_modules,
        domain_packs=domain_packs,
        fact_schedules=fact_schedules,
        total_vectors=total_vectors,
        lean_theorems=lean_theorems,
        live_tools=live_tools,
        meta_tool_names=meta_names,
        tool_packs=tool_packs,
    )


def _replace_exactly_once(
    text: str,
    pattern: re.Pattern[str],
    repl: Callable[[re.Match[str]], tuple[str, str | None]],
    label: str,
    updates: list[str],
) -> str:
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"Expected exactly 1 match for {label}, found {len(matches)}")
    match = matches[0]
    replacement, note = repl(match)
    if replacement == match.group(0):
        return text
    if note:
        updates.append(f"{label}: {note}")
    return text[: match.start()] + replacement + text[match.end() :]


def sync_agents_md(text: str, counts: DocCounts) -> tuple[str, list[str]]:
    updates: list[str] = []

    def _repl(m: re.Match[str]) -> tuple[str, str | None]:
        old = (m.group(2), m.group(4), m.group(6), m.group(8))
        new = (
            str(counts.total_tools),
            str(counts.core_tools),
            str(counts.plugin_tools),
            str(counts.plugin_modules),
        )
        out = (
            f"{m.group(1)}{new[0]}{m.group(3)}{new[1]}{m.group(5)}"
            f"{new[2]}{m.group(7)}{new[3]}{m.group(9)}"
        )
        note = (
            f"tools {old[0]}->{new[0]}, core {old[1]}->{new[1]}, "
            f"plugins {old[2]}->{new[2]}, modules {old[3]}->{new[3]}"
            if old != new
            else None
        )
        return out, note

    updated = _replace_exactly_once(text, AGENTS_SUMMARY_RE, _repl, "AGENTS.md summary line", updates)
    return updated, updates


def _target_bucket_for_tool(tool_name: str, counts: DocCounts) -> str:
    pack = counts.tool_packs.get(tool_name, "statutes")
    if tool_name in counts.meta_tool_names or pack == "meta":
        return "meta"
    if tool_name.startswith("hk_corridor_"):
        return "corridor"
    if pack in ("funds", "securities", "accounting", "statutes"):
        return pack
    return "statutes"


def _find_coverage_section_bounds(text: str) -> tuple[int, int]:
    matches = list(README_HEADING_RE.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"Expected exactly 1 'What's Covered' heading in README.md, found {len(matches)}")
    start = matches[0].start()
    next_h2 = _NEXT_H2_RE.search(text, matches[0].end())
    end = next_h2.start() if next_h2 else len(text)
    return start, end


def _split_row_last_cell(line: str) -> tuple[str, str, str]:
    """Split a Markdown table row into `(prefix_before_last_cell, last_cell_body, trailing_suffix)`."""
    stripped_right = line.rstrip(" \t")
    trailing_ws = line[len(stripped_right) :]
    if not stripped_right.startswith("|") or not stripped_right.endswith("|"):
        raise ValueError(f"Malformed Markdown table row in README.md: {line!r}")
    inner_end = len(stripped_right) - 1
    sep_idx = stripped_right.rfind("|", 0, inner_end)
    if sep_idx <= 0:
        raise ValueError(f"Malformed Markdown table row (missing column separator): {line!r}")
    prefix = stripped_right[: sep_idx + 1]
    cell = stripped_right[sep_idx + 1 : inner_end]
    suffix = "|" + trailing_ws
    return prefix, cell, suffix


def _row_matches_bucket(line: str, bucket: str) -> bool:
    marker = f"<!-- tool-pack:{bucket} -->"
    if marker in line:
        return True
    prefix = PACK_ROW_PREFIXES[bucket]
    return line.startswith(prefix)


def sync_readme_tool_table(text: str, counts: DocCounts) -> tuple[str, list[str], list[str]]:
    sec_start, sec_end = _find_coverage_section_bounds(text)
    section = text[sec_start:sec_end]
    lines = section.split("\n")

    row_indices: list[int] = []
    existing_tools: set[str] = set()
    for idx, line in enumerate(lines):
        if not line.startswith("| **"):
            continue
        row_indices.append(idx)
        _, last_cell, _ = _split_row_last_cell(line)
        existing_tools.update(_TOOL_TOKEN_RE.findall(last_cell))

    live_set = set(counts.live_tools)
    missing_tools = sorted(live_set - existing_tools)
    extra_tools = sorted(existing_tools - live_set)
    if not missing_tools:
        return text, [], extra_tools

    by_bucket: dict[str, list[str]] = {}
    for tool_name in missing_tools:
        bucket = _target_bucket_for_tool(tool_name, counts)
        by_bucket.setdefault(bucket, []).append(tool_name)

    for bucket, tools_to_add in sorted(by_bucket.items()):
        marker = f"<!-- tool-pack:{bucket} -->"
        marker_hits = [idx for idx in row_indices if marker in lines[idx]]
        if marker_hits:
            matched_rows = marker_hits
        else:
            matched_rows = [idx for idx in row_indices if _row_matches_bucket(lines[idx], bucket)]
        if len(matched_rows) != 1:
            raise ValueError(
                f"Expected exactly 1 README.md table row for bucket {bucket!r}, found {len(matched_rows)}"
            )
        row_idx = matched_rows[0]
        prefix, last_cell, suffix = _split_row_last_cell(lines[row_idx])
        already_in_row = set(_TOOL_TOKEN_RE.findall(last_cell))
        unique_add = [t for t in tools_to_add if t not in already_in_row]
        if not unique_add:
            continue
        cell_core = last_cell.rstrip(" \t")
        cell_trailing = last_cell[len(cell_core) :]
        if not cell_trailing:
            cell_trailing = " "
        marker_tail = ""
        m_comment = re.search(r"(\s*<!--\s*tool-pack:[a-z0-9_-]+\s*-->)$", cell_core)
        if m_comment:
            marker_tail = m_comment.group(1)
            cell_core = cell_core[: m_comment.start()]
        formatted_add = ", ".join(f"`{t}`" for t in unique_add)
        if cell_core.strip():
            new_cell = f"{cell_core}, {formatted_add}{marker_tail}{cell_trailing}"
        else:
            new_cell = f" {formatted_add}{marker_tail}{cell_trailing}"
        lines[row_idx] = f"{prefix}{new_cell}{suffix}"

    updated_section = "\n".join(lines)
    updated_text = text[:sec_start] + updated_section + text[sec_end:]
    return updated_text, missing_tools, extra_tools


def sync_readme_md(text: str, counts: DocCounts) -> tuple[str, list[str], list[str], list[str]]:
    had_marker = MCP_NAME_MARKER in text
    updates: list[str] = []

    def _repl_single(new_val: str, group_idx: int) -> Callable[[re.Match[str]], tuple[str, str | None]]:
        def _fn(m: re.Match[str]) -> tuple[str, str | None]:
            old_val = m.group(group_idx)
            parts = [m.group(i) for i in range(1, m.lastindex + 1)]
            parts[group_idx - 1] = new_val
            note = f"{old_val}->{new_val}" if old_val != new_val else None
            return "".join(parts), note

        return _fn

    def _repl_compact(m: re.Match[str]) -> tuple[str, str | None]:
        old = (m.group(2), m.group(4), m.group(6))
        new = (str(counts.meta_tools), str(counts.domain_tools), str(counts.total_tools))
        out = (
            f"{m.group(1)}{new[0]}{m.group(3)}{new[1]}{m.group(5)}"
            f"{new[2]}{m.group(7)}"
        )
        note = (
            f"meta {old[0]}->{new[0]}, domain {old[1]}->{new[1]}, total {old[2]}->{new[2]}"
            if old != new
            else None
        )
        return out, note

    def _repl_heading(m: re.Match[str]) -> tuple[str, str | None]:
        old = (m.group(2), m.group(4))
        new = (str(counts.total_tools), str(counts.domain_packs))
        out = f"{m.group(1)}{new[0]}{m.group(3)}{new[1]}{m.group(5)}"
        note = f"tools {old[0]}->{new[0]}, packs {old[1]}->{new[1]}" if old != new else None
        return out, note

    updated = _replace_exactly_once(
        text, README_INTRO_RE, _repl_single(str(counts.total_tools), 2), "README.md intro tool count", updates
    )
    updated = _replace_exactly_once(
        updated, README_COMPACT_RE, _repl_compact, "README.md compact router counts", updates
    )
    updated = _replace_exactly_once(
        updated, README_HEADING_RE, _repl_heading, "README.md What's Covered heading", updates
    )
    updated = _replace_exactly_once(
        updated,
        README_FACTS_RE,
        _repl_single(str(counts.fact_schedules), 2),
        "README.md fact schedule count",
        updates,
    )
    updated = _replace_exactly_once(
        updated,
        README_VECTORS_RE,
        _repl_single(f"{counts.total_vectors:,}", 2),
        "README.md test vector count",
        updates,
    )
    updated = _replace_exactly_once(
        updated,
        README_THEOREMS_RE,
        _repl_single(f"{counts.lean_theorems:,}", 2),
        "README.md Lean theorem count",
        updates,
    )

    updated, missing_added, extra_tools = sync_readme_tool_table(updated, counts)
    if missing_added:
        updates.append(f"README.md tool table added: {', '.join(missing_added)}")

    if had_marker and MCP_NAME_MARKER not in updated:
        raise ValueError(f"MCP registry ownership marker lost from README.md: {MCP_NAME_MARKER}")

    return updated, updates, missing_added, extra_tools


def _read_text_preserve_eol(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text_lf = raw.decode("utf-8").replace("\r\n", "\n")
    return text_lf, eol


def _write_text_preserve_eol(path: Path, text_lf: str, eol: str) -> None:
    payload = text_lf.replace("\n", eol).encode("utf-8")
    path.write_bytes(payload)


def sync_repo_docs(
    repo_root: Path = REPO_ROOT,
    *,
    check: bool = False,
    counts: DocCounts | None = None,
) -> SyncResult:
    live = counts if counts is not None else compute_live_counts(repo_root)
    agents_path = repo_root / "AGENTS.md"
    readme_path = repo_root / "README.md"
    if not agents_path.is_file():
        raise ValueError(f"Missing AGENTS.md: {agents_path}")
    if not readme_path.is_file():
        raise ValueError(f"Missing README.md: {readme_path}")

    agents_text, agents_eol = _read_text_preserve_eol(agents_path)
    readme_text, readme_eol = _read_text_preserve_eol(readme_path)

    new_agents, agents_updates = sync_agents_md(agents_text, live)
    new_readme, readme_updates, missing_added, extra_tools = sync_readme_md(readme_text, live)

    files_changed: list[str] = []
    if new_agents != agents_text:
        files_changed.append("AGENTS.md")
        if not check:
            _write_text_preserve_eol(agents_path, new_agents, agents_eol)
    if new_readme != readme_text:
        files_changed.append("README.md")
        if not check:
            _write_text_preserve_eol(readme_path, new_readme, readme_eol)

    return SyncResult(
        changed=bool(files_changed),
        files_changed=tuple(files_changed),
        updates=tuple(agents_updates + readme_updates),
        missing_tools_added=tuple(missing_added),
        extra_tools_in_readme=tuple(extra_tools),
        counts=live,
    )


def write_github_output(output_path: Path, result: SyncResult) -> None:
    c = result.counts
    lines = [
        f"changed={'true' if result.changed else 'false'}\n",
        f"missing_tools_added={','.join(result.missing_tools_added)}\n",
        f"total_tools={c.total_tools}\n",
        f"plugin_modules={c.plugin_modules}\n",
        f"fact_schedules={c.fact_schedules}\n",
        f"total_vectors={c.total_vectors}\n",
        f"lean_theorems={c.lean_theorems}\n",
    ]
    with output_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.writelines(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sync live tool, fact, vector, theorem counts and tool-table coverage in README.md and AGENTS.md."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify README.md and AGENTS.md are up to date without modifying files (exits 1 on drift).",
    )
    parser.add_argument(
        "--github-output",
        type=Path,
        default=None,
        help="Optional path to $GITHUB_OUTPUT file for GitHub Actions step outputs.",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root path (defaults to parent of scripts/).",
    )
    args = parser.parse_args(argv)

    try:
        result = sync_repo_docs(repo_root=args.repo_root.resolve(), check=args.check)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2

    if args.github_output is not None:
        write_github_output(args.github_output, result)

    if result.extra_tools_in_readme:
        print(
            f"WARN: Tools listed in README.md but absent from live registry: "
            f"{', '.join(result.extra_tools_in_readme)}",
            file=sys.stderr,
        )

    c = result.counts
    counts_summary = (
        f"tools={c.total_tools} (core={c.core_tools}, plugins={c.plugin_tools}/{c.plugin_modules} modules, "
        f"meta={c.meta_tools}, domain={c.domain_tools}), facts={c.fact_schedules}, "
        f"vectors={c.total_vectors}, theorems={c.lean_theorems}"
    )
    if result.changed:
        verb = "DRIFT" if args.check else "UPDATED"
        print(f"{verb}: {', '.join(result.files_changed)} ({counts_summary})")
        for note in result.updates:
            print(f"  - {note}")
        return 1 if args.check else 0

    print(f"PASS: README.md and AGENTS.md in sync ({counts_summary})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
