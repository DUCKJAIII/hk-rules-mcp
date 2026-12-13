"""Zero-PII Hong Kong Agentic Statutory Demand Index (CC BY 4.0) & Roadmap Demand Ranking."""

from __future__ import annotations

import json
from typing import Any

from server.rules import fact_pin_for, load_fact_json, req_enum, req_int

PACK = "statutes"
PILLAR_FILTERS = (
    "all",
    "property",
    "employment",
    "tax",
    "corporate",
    "immigration",
    "public_gates",
    "securities",
    "accounting",
    "agent_economics",
)

STATUTORY_CUTOFFS: dict[str, str] = {
    "hk_statutory_demand_index_baseline": "2026-12-13",
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_rules_demand_index",
        "description": (
            "Zero-PII Hong Kong Agentic Statutory Demand Index (CC BY 4.0, modeled on the Anthropic Economic Index). "
            "Returns aggregated tool-call shares, stale-weight trap rates in integer basis points, occupational "
            "augmentation benchmarks, and unclaimed roadmap chapters ranked by observed unfulfilled `hk_*` calls."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pillar": {
                    "type": "string",
                    "enum": list(PILLAR_FILTERS),
                    "default": "all",
                },
                "top_n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 25,
                    "default": 10,
                },
            },
        },
    }
]


def handle_demand_index(arguments: dict[str, Any]) -> dict[str, Any]:
    from server import mcp_server

    pillar_filter = req_enum(arguments, "pillar", PILLAR_FILTERS, default="all")
    top_n = req_int(arguments, "top_n", default=10, min_val=1, max_val=25)

    baseline_doc = load_fact_json("facts/hk_statutory_demand_index.json")
    telem = mcp_server.TELEMETRY.summary()

    total_calls = int(telem.get("total_calls", 0))
    stale_fired = int(telem.get("stale_weight_warnings_fired", 0))
    stale_rate_bps = (stale_fired * 10_000) // total_calls if total_calls > 0 else 0

    unknown_counts: dict[str, int] = {
        str(item["tool"]): int(item["count"])
        for item in telem.get("unknown_tools_top", ())
        if isinstance(item, dict) and "tool" in item and "count" in item
    }

    roadmap_status_by_id: dict[str, str] = {}
    roadmap_path = mcp_server.REPO_ROOT / "roadmap.json"
    if roadmap_path.is_file():
        roadmap_doc = json.loads(roadmap_path.read_text(encoding="utf-8"))
        for mod in roadmap_doc.get("modules", ()):
            if isinstance(mod, dict) and isinstance(mod.get("id"), str):
                roadmap_status_by_id[mod["id"]] = str(mod.get("status", "unclaimed"))

    ranked_chapters: list[dict[str, Any]] = []
    matched_unknown_slugs: set[str] = set()
    for entry in baseline_doc.get("slug_roadmap_catalog", ()):
        entry_pillar = str(entry["pillar"])
        if pillar_filter != "all" and entry_pillar != pillar_filter:
            continue
        slugs = [str(s) for s in entry.get("candidate_slugs", ())]
        observed_hits = 0
        for s in slugs:
            if s in unknown_counts:
                observed_hits += unknown_counts[s]
                matched_unknown_slugs.add(s)
        cid = str(entry["chapter_id"])
        ranked_chapters.append(
            {
                "chapter_id": cid,
                "pillar": entry_pillar,
                "cap": entry["cap"],
                "title_en": entry["title_en"],
                "status": roadmap_status_by_id.get(cid, "unclaimed"),
                "candidate_slugs": slugs,
                "observed_unfulfilled_calls": observed_hits,
            }
        )

    ranked_chapters.sort(key=lambda r: (-int(r["observed_unfulfilled_calls"]), str(r["chapter_id"])))
    unmapped_unknown = [
        {"tool": slug, "count": cnt}
        for slug, cnt in sorted(unknown_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        if slug not in matched_unknown_slugs
    ][:top_n]

    calls_by_tool = telem.get("calls_by_tool", {})
    ranked_live_tools = [
        {
            "tool": tname,
            "calls": int(cnt),
            "share_bps": (int(cnt) * 10_000) // total_calls if total_calls > 0 else 0,
        }
        for tname, cnt in sorted(calls_by_tool.items(), key=lambda kv: (-int(kv[1]), str(kv[0])))
    ]

    return {
        "ok": True,
        "rule_id": "hk_rules.agent_economics.demand_index",
        "regime_applied": "hk_agentic_statutory_demand_index_cc_by_4",
        "verification_tier": "tier2_boundary_swept",
        "dataset_name": baseline_doc["dataset_name"],
        "schema_version": baseline_doc["schema_version"],
        "license": baseline_doc["license"],
        "pii_policy": baseline_doc["pii_policy"],
        "scope_note": baseline_doc["scope_note"],
        "anthropic_economic_index_reference": baseline_doc["anthropic_economic_index_reference"],
        "live_window": {
            "total_calls": total_calls,
            "stale_weight_warnings_fired": stale_fired,
            "stale_trap_rate_bps": stale_rate_bps,
            "top_live_tools": ranked_live_tools[:top_n],
            "unmapped_unknown_slugs": unmapped_unknown,
        },
        "roadmap_demand_ranking": ranked_chapters[:top_n],
        "fact_provenance": [fact_pin_for("facts/hk_statutory_demand_index.json")],
    }


HANDLERS = {"hk_rules_demand_index": handle_demand_index}
