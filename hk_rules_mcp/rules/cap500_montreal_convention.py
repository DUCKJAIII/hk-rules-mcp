"""Cap. 500 Carriage by Air Ordinance: Montreal Convention SDR limits,
complaint windows and the two year suit bar (Tier 3, Lean 4.36.0).

Scope (clean room, numbers and dates only, no statutory text reproduced):

* Routing between Part IA / Schedule 1A (Montreal Convention,
international carriage), Part III / Schedule 3 (Montreal Convention as
adapted for non international carriage and mail or postal packages),
Part II / Schedule 1 (amended Warsaw Convention) and Part III /
Schedule 4 (Warsaw Convention).  Only the two Montreal routes carry
SDR limits in this tool; the Warsaw routes are flagged for the franc
based Schedule 1 and Schedule 4 limits instead of inventing an SDR
figure.
* The revised SDR limits effective 28 December 2024 (L.N. 188 of
2024, following the ICAO Article 24 review): death or injury strict
liability threshold 151880 SDR (was 128821), passenger delay 6303 SDR
(was 5346), baggage 1519 SDR (was 1288), cargo 26 SDR per kilogram
(was 22).  The pre revision figures apply to earlier incident dates.
* Article 31 complaint windows: checked baggage damage 7 days, cargo
damage 14 days, baggage or cargo delay 21 days, each from receipt.
A late or missing complaint bars the action save in the case of fraud
on the part of the carrier.
* Article 35 / section 2D two year extinction: the right to damages
is extinguished if an action is not brought within two years reckoned
from arrival at destination, the date the aircraft ought to have
arrived, or the date carriage stopped, whichever trigger is supplied.
Contribution proceedings between tortfeasors are outside Article 35
(section 2D(2)).

Out of scope: SDR to HKD conversion (Monetary Authority certificate,
section 2C(4)), declared value for baggage or cargo, the Article
22(5) intent or recklessness exception for delay and baggage, and
jurisdiction.  Those are surfaced as flags, never computed.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from . import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

TOOL = "hk_cap500_montreal_convention_eval"
FACT_FILE = "facts/cap500_montreal_convention.json"

REGIMES = (
    "montreal_international",
    "montreal_non_international",
    "amended_warsaw",
    "warsaw_schedule4",
)
CLAIM_TYPES = ("death_injury", "passenger_delay", "baggage", "cargo")
COMPLAINT_KINDS = (
    "none",
    "baggage_damage",
    "cargo_damage",
    "baggage_delay",
    "cargo_delay",
)
TRIGGERS = ("arrival", "scheduled_arrival", "carriage_stopped")

MIN_DATE = "1997-01-01"
MAX_DATE = "2100-12-31"
MAX_SDR = 100_000_000
MAX_KG = 1_000_000

CAP500_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_revised_limits_exact",
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_pre_revision_limits_exact",
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_revised_limits_exceed_pre_revision",
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_cargo_limit_scales_with_weight",
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_recoverable_never_exceeds_limit",
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_complaint_windows_exact",
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_suit_bar_two_years_exact",
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_action_on_bar_date_timely",
    "HKRules.Rules.Statutes.Cap500MontrealConvention.cap500_action_after_bar_date_extinguished",
)


def _prop(kind: str, description: str, **extra: Any) -> dict[str, Any]:
    return {"type": kind, "description": description, **extra}


TOOLS: list[dict[str, Any]] = [
    {
        "name": TOOL,
        "description": (
            "Cap. 500 Carriage by Air Ordinance (Montreal Convention, "
            "Schedules 1A and 3): route the carriage regime, apply the "
            "SDR liability limits revised with effect from 2024-12-28 "
            "(death or injury threshold 151880 SDR, passenger delay "
            "6303 SDR, baggage 1519 SDR, cargo 26 SDR per kg; earlier "
            "128821 / 5346 / 1288 / 22), check the Article 31 complaint "
            "windows (7 / 14 / 21 days) and the Article 35 two year "
            "suit bar from arrival, scheduled arrival or carriage "
            "stopped. Warsaw routes are flagged, not converted. No "
            "SDR to HKD conversion."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "carriage_regime": _prop(
                    "string",
                    "montreal_international (Part IA, Schedule 1A), "
                    "montreal_non_international (Part III, Schedule 3), "
                    "amended_warsaw (Part II, Schedule 1) or "
                    "warsaw_schedule4 (Part III, Schedule 4).",
                    enum=list(REGIMES),
                ),
                "claim_type": _prop(
                    "string",
                    "death_injury, passenger_delay, baggage or cargo.",
                    enum=list(CLAIM_TYPES),
                ),
                "incident_date": _prop(
                    "string",
                    "Date of the incident or carriage giving rise to "
                    "the claim, YYYY-MM-DD. Selects the SDR limit "
                    "generation around 2024-12-28.",
                ),
                "damages_sdr": _prop(
                    "integer",
                    "Damages claimed in whole SDR (0 if not yet "
                    "quantified).",
                    minimum=0,
                    maximum=MAX_SDR,
                ),
                "cargo_weight_kg": _prop(
                    "integer",
                    "Cargo weight in whole kilograms for the per kg "
                    "cargo limit (cargo claims only).",
                    minimum=0,
                    maximum=MAX_KG,
                ),
                "complaint_kind": _prop(
                    "string",
                    "Article 31 complaint category: none, "
                    "baggage_damage (7 days), cargo_damage (14 days), "
                    "baggage_delay or cargo_delay (21 days).",
                    enum=list(COMPLAINT_KINDS),
                ),
                "receipt_date": _prop(
                    "string",
                    "Date baggage or cargo was received or placed at "
                    "the disposal of the person entitled, YYYY-MM-DD. "
                    "Required when complaint_kind is not none.",
                ),
                "complaint_date": _prop(
                    "string",
                    "Date the written complaint was given or "
                    "dispatched, YYYY-MM-DD. Omit if no complaint "
                    "was made.",
                ),
                "carrier_fraud": _prop(
                    "boolean",
                    "Fraud on the part of the carrier is alleged "
                    "(Article 31(4) saving for late complaints).",
                ),
                "suit_trigger": _prop(
                    "string",
                    "Article 35 reckoning date supplied: arrival, "
                    "scheduled_arrival or carriage_stopped.",
                    enum=list(TRIGGERS),
                ),
                "trigger_date": _prop(
                    "string",
                    "The Article 35 reckoning date, YYYY-MM-DD.",
                ),
                "action_date": _prop(
                    "string",
                    "Date the action was or will be brought, "
                    "YYYY-MM-DD. Omit to only compute the bar date.",
                ),
                "contribution_proceedings": _prop(
                    "boolean",
                    "Proceedings for contribution between "
                    "tortfeasors (section 2D(2): Article 35 does "
                    "not apply).",
                ),
            },
            "required": ["carriage_regime", "claim_type", "incident_date"],
        },
    }
]


def _opt_date(args: dict[str, Any], name: str) -> date | None:
    if args.get(name) is None:
        return None
    day = req_iso_date(args.get(name), name)
    if not (date.fromisoformat(MIN_DATE) <= day <= date.fromisoformat(MAX_DATE)):
        raise ValueError(f"{name} out of supported range")
    return day


def _add_years(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        # 29 February reckoning date: the corresponding date two
        # years on is 28 February (no 29 February that year).
        return day.replace(year=day.year + years, day=28)


def eval_cap500_montreal_convention(args: dict[str, Any]) -> dict[str, Any]:
    facts = load_fact_json(FACT_FILE)
    regime = req_enum(args, "carriage_regime", REGIMES)
    claim = req_enum(args, "claim_type", CLAIM_TYPES)
    incident = _opt_date(args, "incident_date")
    assert incident is not None
    damages = req_int(args, "damages_sdr", default=0, min_val=0, max_val=MAX_SDR)
    weight = req_int(args, "cargo_weight_kg", default=0, min_val=0, max_val=MAX_KG)
    complaint_kind = req_enum(args, "complaint_kind", COMPLAINT_KINDS, default="none")
    receipt = _opt_date(args, "receipt_date")
    complaint = _opt_date(args, "complaint_date")
    fraud = req_bool(args, "carrier_fraud", default=False)
    trigger = req_enum(args, "suit_trigger", TRIGGERS, default="arrival")
    trigger_date = _opt_date(args, "trigger_date")
    action = _opt_date(args, "action_date")
    contribution = req_bool(args, "contribution_proceedings", default=False)
    if complaint_kind != "none" and receipt is None:
        raise ValueError("receipt_date is required when complaint_kind is not none")
    if complaint is not None and receipt is not None and complaint < receipt:
        raise ValueError("complaint_date must not precede receipt_date")
    if action is not None and trigger_date is None:
        raise ValueError("trigger_date is required when action_date is supplied")
    if action is not None and trigger_date is not None and action < trigger_date:
        raise ValueError("action_date must not precede trigger_date")

    routes = facts["routes"]
    route = routes[regime]
    montreal = regime.startswith("montreal")
    revised_from = date.fromisoformat(facts["revised_limits_effective"])
    generation = "revised" if incident >= revised_from else "pre_revision"
    limits = facts["sdr_limits"][generation]

    flags: list[str] = []
    if not montreal:
        flags.append("warsaw_franc_limits_not_converted")
    if claim == "death_injury" and montreal:
        flags.append("article21_threshold_not_a_cap")
    if claim in ("passenger_delay", "baggage") and montreal:
        flags.append("article22_5_intent_recklessness_not_assessed")
    if claim in ("baggage", "cargo") and montreal:
        flags.append("declared_value_not_assessed")
    flags.append("sdr_hkd_conversion_not_computed")

    limit_sdr: int | None = None
    recoverable: int | None = None
    within_limit: bool | None = None
    strict_tier: str | None = None
    if montreal:
        if claim == "death_injury":
            limit_sdr = limits["death_injury_threshold_sdr"]
            strict_tier = (
                "within_strict_liability_threshold"
                if damages <= limit_sdr
                else "above_threshold_negligence_defence_available"
            )
            recoverable = damages
            within_limit = damages <= limit_sdr
        elif claim == "passenger_delay":
            limit_sdr = limits["passenger_delay_sdr"]
            recoverable = min(damages, limit_sdr)
            within_limit = damages <= limit_sdr
        elif claim == "baggage":
            limit_sdr = limits["baggage_sdr"]
            recoverable = min(damages, limit_sdr)
            within_limit = damages <= limit_sdr
        else:
            limit_sdr = limits["cargo_per_kg_sdr"] * weight
            recoverable = min(damages, limit_sdr)
            within_limit = damages <= limit_sdr

    window_days = facts["complaint_windows_days"].get(complaint_kind)
    complaint_deadline: date | None = None
    complaint_timely: bool | None = None
    complaint_bar: bool | None = None
    if window_days is not None and receipt is not None:
        complaint_deadline = receipt + timedelta(days=window_days)
        complaint_timely = complaint is not None and complaint <= complaint_deadline
        complaint_bar = (not complaint_timely) and (not fraud)
        if fraud and not complaint_timely:
            flags.append("article31_4_fraud_saving_applied")

    bar_date: date | None = None
    suit_timely: bool | None = None
    extinguished: bool | None = None
    if trigger_date is not None:
        bar_date = _add_years(trigger_date, facts["suit_bar_years"])
        if action is not None:
            suit_timely = action <= bar_date
            extinguished = (not suit_timely) and (not contribution)
            if contribution and not suit_timely:
                flags.append("section2d2_contribution_outside_article35")

    result: dict[str, Any] = {
        "ok": True,
        "tool": TOOL,
        "ordinance": "Cap. 500",
        "carriage_regime": regime,
        "route_part": route["part"],
        "route_schedule": route["schedule"],
        "route_label": route["label"],
        "montreal_route": montreal,
        "claim_type": claim,
        "incident_date": incident.isoformat(),
        "limit_generation": generation if montreal else None,
        "revised_limits_effective": facts["revised_limits_effective"],
        "limit_sdr": limit_sdr,
        "cargo_per_kg_sdr": limits["cargo_per_kg_sdr"] if montreal else None,
        "cargo_weight_kg": weight if claim == "cargo" else None,
        "damages_sdr": damages,
        "recoverable_sdr": recoverable,
        "within_limit": within_limit,
        "strict_liability_tier": strict_tier,
        "complaint_kind": complaint_kind,
        "complaint_window_days": window_days,
        "complaint_deadline": (
            complaint_deadline.isoformat() if complaint_deadline else None
        ),
        "complaint_timely": complaint_timely,
        "complaint_bar_applies": complaint_bar,
        "suit_trigger": trigger if trigger_date is not None else None,
        "trigger_date": trigger_date.isoformat() if trigger_date else None,
        "suit_bar_date": bar_date.isoformat() if bar_date else None,
        "action_date": action.isoformat() if action else None,
        "suit_timely": suit_timely,
        "right_extinguished": extinguished,
        "contribution_proceedings": contribution,
        "flags": flags,
        "sources": facts["sources"],
        "verification_tier": "tier3_lean_proved",
        "lean_theorems": list(CAP500_LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }
    return result


HANDLERS = {TOOL: eval_cap500_montreal_convention}
