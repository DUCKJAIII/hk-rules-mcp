"""Unit tests for scripts/sync_doc_counts.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import re
import shutil
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_sync_module():
    spec = importlib.util.spec_from_file_location("sync_doc_counts", REPO_ROOT / "scripts" / "sync_doc_counts.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


sdc = _load_sync_module()


def _copy_docs(tmp_path: Path, *, eol: str = "\n") -> Path:
    for name in ("README.md", "AGENTS.md"):
        text = (REPO_ROOT / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
        (tmp_path / name).write_bytes(text.replace("\n", eol).encode("utf-8"))
    return tmp_path


def _parse_readme_table_tools_by_row(readme_text: str) -> dict[str, list[str]]:
    start, end = sdc._find_coverage_section_bounds(readme_text)
    rows: dict[str, list[str]] = {}
    for line in readme_text[start:end].splitlines():
        if not line.startswith("| **"):
            continue
        first_cell = line.split("|", 2)[1].strip()
        _, last_cell, _ = sdc._split_row_last_cell(line)
        rows[first_cell] = re.findall(r"`(hk_[a-z0-9_]+)`", last_cell)
    return rows


def test_live_repo_check_is_clean_and_writes_github_output(tmp_path: Path) -> None:
    counts = sdc.compute_live_counts(REPO_ROOT)
    assert counts.total_tools == counts.meta_tools + counts.domain_tools
    assert counts.total_tools == counts.core_tools + counts.plugin_tools
    assert len(counts.live_tools) == counts.total_tools
    assert counts.fact_schedules >= 100
    assert counts.total_vectors >= 1000
    assert counts.lean_theorems >= 1000

    gh_out = tmp_path / "github_output.txt"
    rc = sdc.main(["--check", "--github-output", str(gh_out)])
    assert rc == 0

    kv = dict(line.split("=", 1) for line in gh_out.read_text(encoding="utf-8").splitlines())
    assert kv["changed"] == "false"
    assert kv["missing_tools_added"] == ""
    assert kv["total_tools"] == str(counts.total_tools)
    assert kv["plugin_modules"] == str(counts.plugin_modules)
    assert kv["fact_schedules"] == str(counts.fact_schedules)
    assert kv["total_vectors"] == str(counts.total_vectors)
    assert kv["lean_theorems"] == str(counts.lean_theorems)


def test_repairs_synthetic_stale_counts_and_is_idempotent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    counts = sdc.compute_live_counts(REPO_ROOT)
    _copy_docs(tmp_path, eol="\n")

    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    agents_stale = agents.replace(
        f"`{counts.total_tools}` live MCP tools: `{counts.core_tools}` core in `hk_rules_mcp/mcp_server.py` + "
        f"`{counts.plugin_tools}` auto-discovered plugin tools across `{counts.plugin_modules}` modules",
        "`99` live MCP tools: `10` core in `hk_rules_mcp/mcp_server.py` + "
        "`89` auto-discovered plugin tools across `88` modules",
    )
    assert agents_stale != agents
    (tmp_path / "AGENTS.md").write_text(agents_stale, encoding="utf-8", newline="\n")

    readme = (tmp_path / "README.md").read_text(encoding="utf-8")
    readme_stale = (
        readme.replace(
            f"**{counts.total_tools} deterministic calculators and verification tools**",
            "**99 deterministic calculators and verification tools**",
        )
        .replace(
            f"exposes {counts.meta_tools} low-token routing and verification tools",
            "exposes 3 low-token routing and verification tools",
        )
        .replace(
            f"dispatch all {counts.domain_tools} rule calculators and index tools on demand",
            "dispatch all 96 rule calculators and index tools on demand",
        )
        .replace(
            f"expose all **{counts.total_tools} tools** directly",
            "expose all **99 tools** directly",
        )
        .replace(
            f"## What's Covered ({counts.total_tools} Live MCP Tools Across {counts.domain_packs} Domain Packs)",
            "## What's Covered (99 Live MCP Tools Across 3 Domain Packs)",
        )
        .replace(
            f"`{counts.fact_schedules}` `SHA-256`-pinned official & clean-room schedules",
            "`77` `SHA-256`-pinned official & clean-room schedules",
        )
        .replace(
            f"(`{counts.total_vectors:,}` official & clean-room test vectors)",
            "(`900` official & clean-room test vectors)",
        )
        .replace(
            f"(`{counts.lean_theorems:,}` theorems auto-discovered via Lake globs",
            "(`1,234` theorems auto-discovered via Lake globs",
        )
    )
    assert readme_stale != readme
    (tmp_path / "README.md").write_text(readme_stale, encoding="utf-8", newline="\n")

    monkeypatch.setattr(sdc, "compute_live_counts", lambda _root=REPO_ROOT: counts)

    gh_check = tmp_path / "check_out.txt"
    assert sdc.main(["--check", "--repo-root", str(tmp_path), "--github-output", str(gh_check)]) == 1
    assert "changed=true\n" in gh_check.read_text(encoding="utf-8")
    # --check must not modify files
    assert (tmp_path / "AGENTS.md").read_text(encoding="utf-8") == agents_stale
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == readme_stale

    gh_apply = tmp_path / "apply_out.txt"
    assert sdc.main(["--repo-root", str(tmp_path), "--github-output", str(gh_apply)]) == 0
    assert "changed=true\n" in gh_apply.read_text(encoding="utf-8")

    repaired_agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    repaired_readme = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert repaired_agents == agents
    assert repaired_readme == readme
    assert "Cap. 128" in repaired_readme
    assert sdc.MCP_NAME_MARKER in repaired_readme

    # Second run is a no-op
    gh_second = tmp_path / "second_out.txt"
    assert sdc.main(["--repo-root", str(tmp_path), "--github-output", str(gh_second)]) == 0
    assert "changed=false\n" in gh_second.read_text(encoding="utf-8")


def test_appends_missing_tools_to_matching_pack_rows_without_duplicates(tmp_path: Path) -> None:
    base = sdc.compute_live_counts(REPO_ROOT)
    _copy_docs(tmp_path, eol="\n")

    new_tools = {
        "hk_rules_synth_meta": "meta",
        "hk_synth_fund_eval": "funds",
        "hk_synth_sec_eval": "securities",
        "hk_synth_acct_eval": "accounting",
        "hk_synth_statute_eval": "statutes",
        "hk_corridor_synth_eval": "securities",
    }
    augmented_packs = dict(base.tool_packs)
    augmented_packs.update(new_tools)
    augmented = sdc.DocCounts(
        total_tools=base.total_tools + len(new_tools),
        meta_tools=base.meta_tools + 1,
        domain_tools=base.domain_tools + len(new_tools) - 1,
        core_tools=base.core_tools,
        plugin_tools=base.plugin_tools + len(new_tools),
        plugin_modules=base.plugin_modules + len(new_tools),
        domain_packs=base.domain_packs,
        fact_schedules=base.fact_schedules + 1,
        total_vectors=base.total_vectors + 18,
        lean_theorems=base.lean_theorems + 24,
        live_tools=base.live_tools + tuple(new_tools.keys()),
        meta_tool_names=base.meta_tool_names | {"hk_rules_synth_meta"},
        tool_packs=augmented_packs,
    )

    before_rows = _parse_readme_table_tools_by_row((tmp_path / "README.md").read_text(encoding="utf-8"))

    res1 = sdc.sync_repo_docs(repo_root=tmp_path, check=False, counts=augmented)
    assert res1.changed is True
    assert set(res1.missing_tools_added) == set(new_tools.keys())

    after_readme = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert sdc.MCP_NAME_MARKER in after_readme
    after_rows = _parse_readme_table_tools_by_row(after_readme)

    all_tools = [t for tools in after_rows.values() for t in tools]
    assert len(all_tools) == len(set(all_tools)) == augmented.total_tools

    # Existing tool ordering stays untouched; new tools append to matching rows only
    expected_bucket_prefix = {
        "hk_rules_synth_meta": "**Progressive Router & Draft Auditor",
        "hk_synth_fund_eval": "**2026 Fund,",
        "hk_synth_sec_eval": "**Securities,",
        "hk_synth_acct_eval": "**Accounting,",
        "hk_synth_statute_eval": "**Corporate Deadlines,",
        "hk_corridor_synth_eval": "**Cross-Border Corridors**",
    }
    for first_cell, prev_list in before_rows.items():
        curr_list = after_rows[first_cell]
        assert curr_list[: len(prev_list)] == prev_list
        added_here = curr_list[len(prev_list) :]
        for tool_name, row_prefix in expected_bucket_prefix.items():
            if first_cell.startswith(row_prefix):
                assert tool_name in added_here
            else:
                assert tool_name not in added_here

    # Second run is completely idempotent
    res2 = sdc.sync_repo_docs(repo_root=tmp_path, check=False, counts=augmented)
    assert res2.changed is False
    assert res2.missing_tools_added == ()
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == after_readme


def test_preserves_crlf_and_lf_and_supports_pack_marker(tmp_path: Path) -> None:
    base = sdc.compute_live_counts(REPO_ROOT)
    _copy_docs(tmp_path, eol="\r\n")
    readme_bytes = (tmp_path / "README.md").read_bytes()
    assert b"\r\n" in readme_bytes

    # Add optional HTML marker inside the funds row cell and a synthetic funds tool
    marked_readme = readme_bytes.decode("utf-8").replace(
        "`hk_cap637_lpf_ofc_eval` |",
        "`hk_cap637_lpf_ofc_eval` <!-- tool-pack:funds --> |",
        1,
    )
    (tmp_path / "README.md").write_bytes(marked_readme.encode("utf-8"))

    augmented = sdc.DocCounts(
        total_tools=base.total_tools + 1,
        meta_tools=base.meta_tools,
        domain_tools=base.domain_tools + 1,
        core_tools=base.core_tools,
        plugin_tools=base.plugin_tools + 1,
        plugin_modules=base.plugin_modules + 1,
        domain_packs=base.domain_packs,
        fact_schedules=base.fact_schedules,
        total_vectors=base.total_vectors,
        lean_theorems=base.lean_theorems,
        live_tools=base.live_tools + ("hk_marked_fund_eval",),
        meta_tool_names=base.meta_tool_names,
        tool_packs={**base.tool_packs, "hk_marked_fund_eval": "funds"},
    )
    res = sdc.sync_repo_docs(repo_root=tmp_path, check=False, counts=augmented)
    assert res.changed is True
    assert res.missing_tools_added == ("hk_marked_fund_eval",)

    raw_after = (tmp_path / "README.md").read_bytes()
    assert b"\r\n" in raw_after
    assert b"\n" not in raw_after.replace(b"\r\n", b"")
    text_after = raw_after.decode("utf-8").replace("\r\n", "\n")
    rows = _parse_readme_table_tools_by_row(text_after)
    funds_key = next(k for k in rows if "2026 Fund," in k)
    assert "hk_marked_fund_eval" in rows[funds_key]
    assert "`hk_cap637_lpf_ofc_eval`, `hk_marked_fund_eval` <!-- tool-pack:funds --> |" in text_after


def test_missing_anchor_exits_with_code_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    counts = sdc.compute_live_counts(REPO_ROOT)
    _copy_docs(tmp_path, eol="\n")
    shutil.copy2(REPO_ROOT / "README.md", tmp_path / "README.md")
    (tmp_path / "AGENTS.md").write_text("# Broken AGENTS\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(sdc, "compute_live_counts", lambda _root=REPO_ROOT: counts)

    rc = sdc.main(["--check", "--repo-root", str(tmp_path)])
    assert rc == 2
