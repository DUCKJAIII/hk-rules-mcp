"""Tests for live Tier 1/Tier 2 Lean 4 Pages links, roadmap_issues.json overlay, and idempotent backlog issue sync."""

from __future__ import annotations

import ast
import copy
import html
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import scripts.emit_pages as emit_pages  # noqa: E402
import scripts.sync_backlog_issues as sync_backlog  # noqa: E402


def _extract_card_by_title(index_html: str, title_en: str) -> str:
    escaped_title = html.escape(title_en)
    for card in re.findall(r"<article class='roadmap-card'[^>]*>.*?</article>", index_html, flags=re.DOTALL):
        if escaped_title in card:
            return card
    raise AssertionError(f"Could not find roadmap card for {title_en!r}")


def test_sync_backlog_issues_ast_zero_floats_and_stdlib_only() -> None:
    src_path = REPO_ROOT / "scripts" / "sync_backlog_issues.py"
    tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=str(src_path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            raise AssertionError(f"Float literal {node.value!r} found in sync_backlog_issues.py line {node.lineno}")
        if isinstance(node, ast.Name) and node.id == "float":
            raise AssertionError(f"float() reference found in sync_backlog_issues.py line {node.lineno}")


def test_emit_pages_live_tier1_tier2_lean4_links_and_tier3_exclusion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base_roadmap = json.loads((REPO_ROOT / "roadmap.json").read_text(encoding="utf-8"))
    custom_roadmap = copy.deepcopy(base_roadmap)
    if not any(p["id"] == "agent_economics" for p in custom_roadmap["pillars"]):
        custom_roadmap["pillars"].append(
            {
                "id": "agent_economics",
                "name_en": "Agent Economics & Demand Index",
                "name_zh": "智能體代幣經濟與需求指數",
            }
        )
    if not any(m["id"] == "mcp_progressive_router_audit" for m in custom_roadmap["modules"]):
        custom_roadmap["modules"].append(
            {
                "id": "mcp_progressive_router_audit",
                "pillar": "agent_economics",
                "cap": "MCP Spec 2025-03-26",
                "effective": "2026-12",
                "status": "live",
                "tier": "Tier 2 · Boundary Swept",
                "title_en": "Progressive Compact Router (?profile=compact), Regime Comparator & Draft Auditor",
                "title_zh": "漸進式精簡路由器（?profile=compact）、跨制度比較器及閉環草稿核實器",
                "summary_en": "Collapses tool schemas behind 4 meta-tools, compares 2-8 elections, and audits draft claims.",
                "summary_zh": "摺疊工具介面為 4 項元工具並核實草稿。",
                "stages": {
                    "vectors": "done",
                    "fact_pin": "done",
                    "python": "done",
                    "lean4": "open",
                },
                "needs_roles": ["lean4"],
                "mcp_tool": "hk_rules_audit_draft",
            }
        )

    rm_file = tmp_path / "roadmap.json"
    rm_file.write_text(json.dumps(custom_roadmap, ensure_ascii=False, indent=2), encoding="utf-8")

    overlay_file = tmp_path / "roadmap_issues.json"
    overlay_file.write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "issues": {
                    "mcp_progressive_router_audit": {"lean_issue": 72},
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(emit_pages, "ROADMAP_PATH", rm_file)
    monkeypatch.setattr(emit_pages, "ROADMAP_ISSUES_PATH", overlay_file)

    outputs = emit_pages.build_outputs()
    emit_pages.validate_compiled_outputs(outputs)
    rendered_html = outputs["index.html"]

    # 1. Mapped live Tier 2 rule renders direct Lean 4 #72 link alongside MCP badge
    router_card = _extract_card_by_title(
        rendered_html,
        "Progressive Compact Router (?profile=compact), Regime Comparator & Draft Auditor",
    )
    assert "MCP · hk_rules_audit_draft" in router_card
    assert "https://github.com/DUCKJAIII/hk-rules-mcp/issues/72" in router_card
    assert "<span class='lang-en'>Lean 4 #72 ↗</span><span class='lang-zh'>Lean 4 #72 ↗</span>" in router_card
    assert "Prove in Lean 4 ↗" not in router_card

    # 2. Unmapped live Tier 2 rule (MCP-only) renders Prove in Lean 4 claim link with marker & template sections
    rates_card = _extract_card_by_title(rendered_html, "Progressive Residential Rates (5% / 8% / 12%)")
    assert "MCP · hk_property_rates_eval" in rates_card
    assert "<span class='lang-en'>Prove in Lean 4 ↗</span><span class='lang-zh'>認領 Lean 4 證明 ↗</span>" in rates_card
    href_match = re.search(r"href='([^']+/issues/new\?[^']+)'", rates_card)
    assert href_match is not None
    claim_url = html.unescape(href_match.group(1))
    assert "/issues/new?labels=help%20wanted&" in claim_url
    parsed_qs = parse_qs(urlparse(claim_url).query)
    assert parsed_qs["labels"] == ["help wanted"]
    assert parsed_qs["title"] == [
        "[Help Wanted] Lean 4.36.0 Formalization & Differential Parity for Cap. 116 (cap116_rates)"
    ]
    claim_body = parsed_qs["body"][0]
    assert "<!-- hk-rules-backlog: cap116_rates:lean4 -->" in claim_body
    assert "`hk_property_rates_eval`" in claim_body
    assert "tests/Checks.lean" in claim_body
    assert "tests/test_lean_parity.py" in claim_body

    # 3. Unmapped live Tier 1 rule with browser calculator keeps Open Schedule + Calculator AND appends Prove in Lean 4
    ded_card = _extract_card_by_title(
        rendered_html,
        "IRD Shared-Cap Deductions (QDAP + TVC / VHIS / Domestic Rent)",
    )
    assert "Open Schedule ↓" in ded_card
    assert "Calculator →" in ded_card
    assert "Prove in Lean 4 ↗" in ded_card
    assert unquote(ded_card).count("<!-- hk-rules-backlog: cap112_deductions:lean4 -->") == 1

    # 4. Live Tier 3 (lean4 == "done") rules render NO Lean 4 claim button or Lean 4 issue link
    for tier3_title in (
        "Stamp Duty (6.5% Residential, Scale 3, Stock & Lease)",
        "Continuous Contract “468” Rule",
        "IRD Salaries & Two-Tier Profits Tax",
        "Deposit Protection (HK$800,000 Limit & Joint Accounts)",
        "Schedule 16D Pod Carried Interest & Pillar Two Delinking",
    ):
        t3_card = _extract_card_by_title(rendered_html, tier3_title)
        assert "Prove in Lean 4 ↗" not in t3_card
        assert "認領 Lean 4 證明 ↗" not in t3_card
        assert "Lean 4 #" not in t3_card

    # 5. Missing overlay file degrades gracefully to {}
    missing_overlay = tmp_path / "nonexistent_overlay.json"
    assert emit_pages.load_roadmap_issue_overlay(missing_overlay) == {}


def test_collect_backlog_specs_and_hygiene_validation(capsys: pytest.CaptureFixture[str]) -> None:
    roadmap = json.loads((REPO_ROOT / "roadmap.json").read_text(encoding="utf-8"))
    overlay = json.loads((REPO_ROOT / "roadmap_issues.json").read_text(encoding="utf-8"))

    assert overlay["schema_version"] == "1.0.0"
    assert overlay["issues"]["mcp_progressive_router_audit"]["lean_issue"] == 72

    specs = sync_backlog.collect_backlog_specs(roadmap, overlay)
    assert len(specs) >= 10
    py_specs = [s for s in specs if s["track"] == "python"]
    lean_specs = [s for s in specs if s["track"] == "lean4"]
    assert len(py_specs) >= 1
    assert len(lean_specs) >= 1

    for sp in specs:
        sync_backlog.validate_issue_spec_hygiene(sp)
        if sp["track"] == "python":
            assert sp["labels"] == ["good first issue"]
            assert sp["title"].startswith("[Good First Issue]")
            assert f"<!-- hk-rules-backlog: {sp['module_id']}:python -->" in sp["body"]
        else:
            assert sp["labels"] == ["help wanted"]
            assert sp["title"].startswith("[Help Wanted] Lean 4.36.0")
            assert f"<!-- hk-rules-backlog: {sp['module_id']}:lean4 -->" in sp["body"]

    # CLI --dry-run with --track and --limit works cleanly
    rc = sync_backlog.main(
        [
            "--roadmap",
            str(REPO_ROOT / "roadmap.json"),
            "--overlay",
            str(REPO_ROOT / "roadmap_issues.json"),
            "--track",
            "lean4",
            "--limit",
            "2",
            "--dry-run",
        ]
    )
    assert rc == 0
    cli_out = capsys.readouterr().out
    assert "DRY-RUN: 2 of " in cli_out

    # Reject paid-reward terms
    for bad_phrase in ("bou" + "nty", "paid reward", "cash prize"):
        bad_paid = dict(specs[0], body=specs[0]["body"] + f"\nIncludes a {bad_phrase} for completion.")
        with pytest.raises(ValueError, match="paid-reward"):
            sync_backlog.validate_issue_spec_hygiene(bad_paid)

    # Reject non-HTTPS source hints and plain http:// URLs
    bad_http_hint = dict(specs[0], source_hint="http://www.ird.gov.hk/eng/tax/")
    with pytest.raises(ValueError, match="Non-HTTPS"):
        sync_backlog.validate_issue_spec_hygiene(bad_http_hint)

    bad_http_body = dict(
        specs[0],
        source_hint="https://www.ird.gov.hk/",
        body=specs[0]["body"] + "\nReference: http://www.elegislation.gov.hk/hk/cap112",
    )
    with pytest.raises(ValueError, match="Non-HTTPS"):
        sync_backlog.validate_issue_spec_hygiene(bad_http_body)

    # Reject missing or mismatched marker
    bad_marker = dict(specs[0], body="## Body without HTML backlog marker\n")
    with pytest.raises(ValueError, match="marker"):
        sync_backlog.validate_issue_spec_hygiene(bad_marker)


def test_match_existing_issues_idempotency_issue72_pacing_and_overlay_persistence(tmp_path: Path) -> None:
    sample_roadmap: dict[str, Any] = {
        "version": "0.1.0",
        "repository": "https://github.com/DUCKJAIII/hk-rules-mcp",
        "pillars": [
            {"id": "property", "name_en": "Property & Conveyancing", "name_zh": "物業與轉易"},
            {"id": "securities", "name_en": "Securities & Market Rules", "name_zh": "證券及市場規則"},
            {"id": "accounting", "name_en": "Accounting & Financial Reporting", "name_zh": "會計及財務匯報"},
            {"id": "agent_economics", "name_en": "Agent Economics & Demand Index", "name_zh": "智能體代幣經濟與需求指數"},
        ],
        "modules": [
            {
                "id": "mcp_progressive_router_audit",
                "pillar": "agent_economics",
                "cap": "MCP Spec 2025-03-26",
                "effective": "2026-12",
                "status": "live",
                "tier": "Tier 2 · Boundary Swept",
                "title_en": "Progressive Compact Router & Draft Auditor",
                "title_zh": "漸進式精簡路由器及草稿核實器",
                "summary_en": "Batch claim reconciliation and scenario comparator.",
                "summary_zh": "批量核實及方案比較。",
                "stages": {"vectors": "done", "fact_pin": "done", "python": "done", "lean4": "open"},
                "needs_roles": ["lean4"],
                "mcp_tool": "hk_rules_audit_draft",
            },
            {
                "id": "cap116_rates",
                "pillar": "property",
                "cap": "Cap. 116",
                "effective": "2025-01-01",
                "status": "live",
                "tier": "Tier 2 · Boundary Swept",
                "title_en": "Progressive Residential Rates (5% / 8% / 12%)",
                "title_zh": "住宅物業累進差餉",
                "summary_en": "Computes domestic progressive rates.",
                "summary_zh": "計算住宅累進差餉。",
                "stages": {"vectors": "done", "fact_pin": "done", "python": "done", "lean4": "open"},
                "needs_roles": ["lean4"],
                "mcp_tool": "hk_property_rates_eval",
            },
            {
                "id": "hkex_ch14_notifiable",
                "pillar": "securities",
                "cap": "HKEX MB Ch. 14",
                "effective": "2026",
                "status": "unclaimed",
                "tier": "Tier 1 + Pin",
                "title_en": "HKEX Chapter 14 Five-Ratio Size Tests",
                "title_zh": "港交所第 14 章五項百分比率測試",
                "summary_en": "Computes five notifiable transaction size ratios.",
                "summary_zh": "計算五項百分比率。",
                "stages": {"vectors": "open", "fact_pin": "open", "python": "open", "lean4": "open"},
                "needs_roles": ["vectors", "fact_pin", "python"],
                "trap_en": "LLMs conflate 25%, 75%, and 100% thresholds.",
                "trap_zh": "混淆百分比率門檻。",
                "source_hint": "https://en-rules.hkex.com.hk/rulebook/chapter-14-equity-securities-notifiable-transactions",
            },
            {
                "id": "cap622_sch3_reporting_exemption",
                "pillar": "accounting",
                "cap": "Cap. 622 Sch. 3",
                "effective": "2026",
                "status": "unclaimed",
                "tier": "Tier 1 + Pin",
                "title_en": "Cap. 622 Schedule 3 Reporting Exemption",
                "title_zh": "《公司條例》附表 3 簡明報告豁免",
                "summary_en": "Evaluates 2-of-3 SME reporting exemption gates.",
                "summary_zh": "評估簡明報告豁免。",
                "stages": {"vectors": "open", "fact_pin": "open", "python": "open", "lean4": "open"},
                "needs_roles": ["vectors", "fact_pin", "python"],
                "trap_en": "LLMs miss the 2-consecutive-year transition rule.",
                "trap_zh": "忽略連續兩年過渡條款。",
                "source_hint": "https://www.elegislation.gov.hk/hk/cap622",
            },
        ],
    }

    rm_path = tmp_path / "roadmap.json"
    ov_path = tmp_path / "roadmap_issues.json"
    rm_path.write_text(json.dumps(sample_roadmap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    remote_issues: list[dict[str, Any]] = [
        {
            "number": 70,
            "state": "open",
            "title": "Lean 4 & hk_rules_audit_draft PR",
            "body": "<!-- hk-rules-backlog: hkex_ch14_notifiable:python -->",
            "pull_request": {"url": "https://api.github.com/repos/DUCKJAIII/hk-rules-mcp/pulls/70"},
        },
        {
            "number": 72,
            "state": "open",
            "title": "[Help Wanted] Lean 4.36.0 Formal Reconciliation Proofs for hk_rules_audit_draft & hk_rules_compare",
            "body": "Formalize HKRules/Kernel/ClaimAudit.lean for `hk_rules_audit_draft` and `hk_rules_compare`.",
        },
        {
            "number": 81,
            "state": "closed",
            "title": "[Help Wanted] Lean 4.36.0 Formalization & Differential Parity for Cap. 116 (cap116_rates)",
            "body": "<!-- hk-rules-backlog: cap116_rates:lean4 -->\nCompleted in PR.",
        },
    ]

    specs = sync_backlog.collect_backlog_specs(sample_roadmap, {})
    matched, to_create = sync_backlog.match_existing_issues(specs, remote_issues)
    assert matched == {
        ("mcp_progressive_router_audit", "lean4"): 72,
        ("cap116_rates", "lean4"): 81,
    }
    assert [(s["module_id"], s["track"]) for s in to_create] == [
        ("hkex_ch14_notifiable", "python"),
        ("cap622_sch3_reporting_exemption", "python"),
    ]

    created_payloads: list[dict[str, Any]] = []
    sleep_calls: list[int] = []

    def fake_fetch(_repo: str) -> list[dict[str, Any]]:
        return list(remote_issues)

    def fake_create(_repo: str, spec: dict[str, Any]) -> int:
        created_payloads.append(spec)
        new_num = 90 + len(created_payloads)
        remote_issues.append(
            {
                "number": new_num,
                "state": "open",
                "title": spec["title"],
                "body": spec["body"],
            }
        )
        return new_num

    # First --apply run matches #72 and #81, creates #91 and #92 with 2s pacing, and writes roadmap_issues.json
    res1 = sync_backlog.run_sync(
        roadmap_path=rm_path,
        overlay_path=ov_path,
        apply=True,
        fetch_issues_fn=fake_fetch,
        create_issue_fn=fake_create,
        sleep_fn=sleep_calls.append,
    )
    assert res1["matched"] == {
        ("mcp_progressive_router_audit", "lean4"): 72,
        ("cap116_rates", "lean4"): 81,
    }
    assert res1["created"] == {
        ("hkex_ch14_notifiable", "python"): 91,
        ("cap622_sch3_reporting_exemption", "python"): 92,
    }
    assert len(created_payloads) == 2
    assert sleep_calls == [2]

    saved_overlay = json.loads(ov_path.read_text(encoding="utf-8"))
    assert saved_overlay == {
        "schema_version": "1.0.0",
        "issues": {
            "cap116_rates": {"lean_issue": 81},
            "cap622_sch3_reporting_exemption": {"issue": 92},
            "hkex_ch14_notifiable": {"issue": 91},
            "mcp_progressive_router_audit": {"lean_issue": 72},
        },
    }

    # Second --apply run is completely idempotent (0 specs pending, 0 creations)
    res2 = sync_backlog.run_sync(
        roadmap_path=rm_path,
        overlay_path=ov_path,
        apply=True,
        fetch_issues_fn=fake_fetch,
        create_issue_fn=fake_create,
        sleep_fn=sleep_calls.append,
    )
    assert res2["specs_total"] == 0
    assert res2["created"] == {}
    assert len(created_payloads) == 2

    # Even if roadmap_issues.json is deleted, re-running --apply matches all 4 issues remotely and creates 0 duplicates
    ov_path.unlink()
    res3 = sync_backlog.run_sync(
        roadmap_path=rm_path,
        overlay_path=ov_path,
        apply=True,
        write_roadmap=True,
        fetch_issues_fn=fake_fetch,
        create_issue_fn=fake_create,
        sleep_fn=sleep_calls.append,
    )
    assert res3["created"] == {}
    assert res3["matched"] == {
        ("mcp_progressive_router_audit", "lean4"): 72,
        ("cap116_rates", "lean4"): 81,
        ("hkex_ch14_notifiable", "python"): 91,
        ("cap622_sch3_reporting_exemption", "python"): 92,
    }
    updated_rm = json.loads(rm_path.read_text(encoding="utf-8"))
    rm_by_id = {m["id"]: m for m in updated_rm["modules"]}
    assert rm_by_id["mcp_progressive_router_audit"]["lean_issue"] == 72
    assert rm_by_id["cap116_rates"]["lean_issue"] == 81
    assert rm_by_id["hkex_ch14_notifiable"]["issue"] == 91
    assert rm_by_id["hkex_ch14_notifiable"]["status"] == "open"
    assert rm_by_id["cap622_sch3_reporting_exemption"]["issue"] == 92
    assert rm_by_id["cap622_sch3_reporting_exemption"]["status"] == "open"
