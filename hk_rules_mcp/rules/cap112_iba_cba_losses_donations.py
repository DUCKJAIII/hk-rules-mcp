"""Cap. 112 ss. 33A-36 IBA/CBA (2024/25 Limit Removal), ss. 16D/26C Charitable Donations & ss. 19C/61B Tax Losses (?packs=accounting)."""

from __future__ import annotations

import datetime as dt
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "accounting"
FACT_FILE = "facts/cap112_iba_cba_losses_donations.json"
RULE_ID = "ird.cap112.iba_cba_losses_donations"
VERIFICATION_TIER = "tier3_lean4_proved"

LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.IRD.IbaCbaLossesDonations.time_limit_removed_from_2024_04_01",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.pre_2024_time_limit_blocks_annual_allowance",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.cba_has_zero_initial_allowance",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.building_allowances_conserve_residue",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.balancing_charge_capped_at_total_allowances",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.donation_floor_and_cap_invariants",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.donation_cap_rate_routes_by_cutoff",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.donation_never_creates_loss",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.loss_set_off_conserves_and_respects_s61b",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.loss_set_off_monotone_in_brought_forward",
    "HKRules.Rules.IRD.IbaCbaLossesDonations.iba_pre1965_uses_legacy_rate_and_50y_limit",
)

STATUTORY_CUTOFFS: dict[str, str] = {
    "cap112_s33a_s34_limit_abolition_2024_25": "2024-04-01",
    "cap112_s16d_s26c_donation_cap_25pct": "2003-04-01",
    "cap112_s16d_s26c_donation_cap_35pct": "2008-04-01",
}

MIN_YEAR = 1900
MAX_YEAR = 2100
MAX_CENTS_BOUND = 10**15
MAX_YEARS_SINCE_FIRST_USE = 200
BUILDING_TYPES: tuple[str, ...] = ("iba", "cba")

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap112_iba_cba_losses_eval",
        "description": (
            "Evaluates Hong Kong Inland Revenue Ordinance (Cap. 112) Industrial/Commercial Building "
            "Allowances (ss. 33A-36), approved charitable donations (ss. 16D/26C), and tax loss "
            "carry-forward / anti-avoidance (ss. 19C/61B). Routes the YA 2024/25 (2024-04-01) "
            "abolition of the 25-year (post-1965/66) and 50-year (pre-1965/66) claiming time limit "
            "for annual allowances, s. 34 IBA (20% initial on new construction, 4% annual or 2% legacy "
            "pre-1965/66), s. 33A CBA (0% initial, 4% annual), s. 35 balancing allowance/charge capped "
            "at total allowances granted, ss. 16D/26C charitable donations (HK$100 aggregate floor, "
            "10%/25%/35% historical cap routing with no carry-forward), and s. 19C indefinite loss "
            "carry-forward (no group loss relief) with s. 61B change-in-shareholding block flag."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "basis_period_start_date": {
                    "type": "string",
                    "description": "Basis period start date in strict YYYY-MM-DD format (1900..2100).",
                },
                "building_type": {
                    "type": "string",
                    "enum": list(BUILDING_TYPES),
                    "default": "cba",
                    "description": "Qualifying building type: 'iba' (s. 34 industrial) or 'cba' (s. 33A commercial).",
                },
                "is_new_construction": {
                    "type": "boolean",
                    "default": False,
                    "description": "True only when claiming initial allowance on newly constructed IBA.",
                },
                "first_used_before_1965_66": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if an industrial building was first used before YA 1965/66 (legacy 2% / 50y rule).",
                },
                "years_since_first_use": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_YEARS_SINCE_FIRST_USE,
                    "default": 0,
                    "description": "Completed statutory years elapsed since year of first use (checked against legacy 25y/50y cap pre-2024-04-01).",
                },
                "qualifying_cost_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Qualifying capital expenditure base in integer HK cents.",
                },
                "residue_before_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Residue of expenditure before current-year allowances in integer HK cents.",
                },
                "prior_allowances_granted_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Aggregate IBA/CBA allowances granted in prior years in integer HK cents (caps s. 35 balancing charge).",
                },
                "is_disposed": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if the relevant interest is sold/disposed during the basis period (triggers s. 35 balancing adjustment, no annual allowance).",
                },
                "disposal_proceeds_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Sale/disposal proceeds in integer HK cents (used when is_disposed=True).",
                },
                "assessable_profits_before_donations_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Assessable profits/income before charitable donations and brought-forward losses in integer HK cents.",
                },
                "charitable_donations_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Aggregate approved charitable donations in money in integer HK cents (HK$100 = 10_000 cents floor).",
                },
                "brought_forward_loss_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Unutilized s. 19C tax loss brought forward from prior years in integer HK cents.",
                },
                "current_year_loss_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Current basis period tax loss arising (if any) in integer HK cents.",
                },
                "shareholding_change_dominant_tax_purpose": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if a change in shareholding had the sole or dominant purpose of utilizing tax losses (s. 61B anti-avoidance flag).",
                },
            },
            "required": ["basis_period_start_date"],
        },
    }
]


def _parse_strict_iso_date(raw: Any, field: str) -> dt.date:
    if not isinstance(raw, str) or raw != raw.strip():
        raise ValueError(f"Field {field!r} must be a strict YYYY-MM-DD date string without leading or trailing whitespace.")
    parsed = req_iso_date(raw, field)
    if raw != parsed.isoformat():
        raise ValueError(f"Field {field!r} must match canonical YYYY-MM-DD format.")
    if not (MIN_YEAR <= parsed.year <= MAX_YEAR):
        raise ValueError(f"Field {field!r} year must be in {MIN_YEAR}..{MAX_YEAR}.")
    return parsed


def _require_nonneg_int(val: Any, name: str, upper: int) -> int:
    if isinstance(val, bool) or not isinstance(val, int) or val < 0 or val > upper:
        raise ValueError(f"Field {name!r} must be an integer in 0..{upper}.")
    return val


def eval_cap112_iba_cba_losses(
    *,
    basis_period_start_date: str,
    building_type: str = "cba",
    is_new_construction: bool = False,
    first_used_before_1965_66: bool = False,
    years_since_first_use: int = 0,
    qualifying_cost_cents: int = 0,
    residue_before_cents: int = 0,
    prior_allowances_granted_cents: int = 0,
    is_disposed: bool = False,
    disposal_proceeds_cents: int = 0,
    assessable_profits_before_donations_cents: int = 0,
    charitable_donations_cents: int = 0,
    brought_forward_loss_cents: int = 0,
    current_year_loss_cents: int = 0,
    shareholding_change_dominant_tax_purpose: bool = False,
) -> dict[str, Any]:
    """Evaluate Cap. 112 ss. 33A-36 IBA/CBA, ss. 16D/26C donations, and ss. 19C/61B tax losses."""
    start_dt = _parse_strict_iso_date(basis_period_start_date, "basis_period_start_date")
    if building_type not in BUILDING_TYPES:
        raise ValueError(f"Field 'building_type' must be one of {BUILDING_TYPES}.")
    for bname, bval in (
        ("is_new_construction", is_new_construction),
        ("first_used_before_1965_66", first_used_before_1965_66),
        ("is_disposed", is_disposed),
        ("shareholding_change_dominant_tax_purpose", shareholding_change_dominant_tax_purpose),
    ):
        if not isinstance(bval, bool):
            raise ValueError(f"Field {bname!r} must be a boolean.")

    years_elapsed = _require_nonneg_int(years_since_first_use, "years_since_first_use", MAX_YEARS_SINCE_FIRST_USE)
    cost_cents = _require_nonneg_int(qualifying_cost_cents, "qualifying_cost_cents", MAX_CENTS_BOUND)
    res_before = _require_nonneg_int(residue_before_cents, "residue_before_cents", MAX_CENTS_BOUND)
    prior_allowances = _require_nonneg_int(prior_allowances_granted_cents, "prior_allowances_granted_cents", MAX_CENTS_BOUND)
    proceeds = _require_nonneg_int(disposal_proceeds_cents, "disposal_proceeds_cents", MAX_CENTS_BOUND)
    profits_before = _require_nonneg_int(
        assessable_profits_before_donations_cents, "assessable_profits_before_donations_cents", MAX_CENTS_BOUND
    )
    donations = _require_nonneg_int(charitable_donations_cents, "charitable_donations_cents", MAX_CENTS_BOUND)
    bf_loss = _require_nonneg_int(brought_forward_loss_cents, "brought_forward_loss_cents", MAX_CENTS_BOUND)
    cy_loss = _require_nonneg_int(current_year_loss_cents, "current_year_loss_cents", MAX_CENTS_BOUND)

    params = load_fact_json(FACT_FILE)
    denom_bps = int(params["rates_denominator_bps"])
    cutoffs = params["commencement_dates"]
    limit_abolition_dt = _parse_strict_iso_date(
        cutoffs["building_allowance_limit_abolition"], "commencement_dates.building_allowance_limit_abolition"
    )
    don_25_dt = _parse_strict_iso_date(cutoffs["donation_cap_25pct"], "commencement_dates.donation_cap_25pct")
    don_35_dt = _parse_strict_iso_date(cutoffs["donation_cap_35pct"], "commencement_dates.donation_cap_35pct")

    bcfg = params["building_allowances"]
    iba_ia_bps = int(bcfg["iba_initial_rate_bps"])
    iba_aa_bps = int(bcfg["iba_annual_rate_bps"])
    iba_pre65_aa_bps = int(bcfg["iba_pre1965_annual_rate_bps"])
    iba_legacy_limit = int(bcfg["iba_legacy_time_limit_years"])
    iba_pre65_legacy_limit = int(bcfg["iba_pre1965_legacy_time_limit_years"])
    cba_ia_bps = int(bcfg["cba_initial_rate_bps"])
    cba_aa_bps = int(bcfg["cba_annual_rate_bps"])
    cba_legacy_limit = int(bcfg["cba_legacy_time_limit_years"])

    dcfg = params["charitable_donations"]
    don_floor_cents = int(dcfg["min_aggregate_cents"])
    don_cap_pre03_bps = int(dcfg["cap_pre_2003_bps"])
    don_cap_03_07_bps = int(dcfg["cap_2003_to_2007_bps"])
    don_cap_from08_bps = int(dcfg["cap_from_2008_bps"])

    # Building allowances (ss. 33A-36)
    limit_abolished = start_dt >= limit_abolition_dt
    if building_type == "iba":
        initial_rate_bps = iba_ia_bps if is_new_construction else 0
        if first_used_before_1965_66:
            annual_rate_bps = iba_pre65_aa_bps
            legacy_time_limit_years = iba_pre65_legacy_limit
        else:
            annual_rate_bps = iba_aa_bps
            legacy_time_limit_years = iba_legacy_limit
    else:
        initial_rate_bps = cba_ia_bps
        annual_rate_bps = cba_aa_bps
        legacy_time_limit_years = cba_legacy_limit

    raw_initial_allowance = (cost_cents * initial_rate_bps) // denom_bps
    initial_allowance_cents = min(raw_initial_allowance, res_before)
    residue_after_ia = res_before - initial_allowance_cents

    time_limit_blocked = (not limit_abolished) and (years_elapsed >= legacy_time_limit_years)
    if is_disposed:
        annual_allowance_cents = 0
        if proceeds < residue_after_ia:
            balancing_allowance_cents = residue_after_ia - proceeds
            balancing_charge_cents = 0
        elif proceeds > residue_after_ia:
            balancing_allowance_cents = 0
            balancing_charge_cents = min(proceeds - residue_after_ia, prior_allowances + initial_allowance_cents)
        else:
            balancing_allowance_cents = 0
            balancing_charge_cents = 0
        residue_after_cents = 0
    else:
        if time_limit_blocked:
            annual_allowance_cents = 0
        else:
            annual_allowance_cents = min((cost_cents * annual_rate_bps) // denom_bps, residue_after_ia)
        balancing_allowance_cents = 0
        balancing_charge_cents = 0
        residue_after_cents = residue_after_ia - annual_allowance_cents

    # Charitable donations (ss. 16D / 26C)
    if start_dt >= don_35_dt:
        donation_cap_bps = don_cap_from08_bps
    elif start_dt >= don_25_dt:
        donation_cap_bps = don_cap_03_07_bps
    else:
        donation_cap_bps = don_cap_pre03_bps

    donation_floor_met = donations >= don_floor_cents
    donation_cap_cents = (profits_before * donation_cap_bps) // denom_bps
    deductible_donation_cents = min(donations, donation_cap_cents) if donation_floor_met else 0
    excess_donation_non_deductible_cents = donations - deductible_donation_cents
    net_profits_after_donations_cents = profits_before - deductible_donation_cents

    # Tax losses (s. 19C) & change-in-shareholding anti-avoidance (s. 61B)
    s61b_flagged = shareholding_change_dominant_tax_purpose
    if s61b_flagged:
        loss_set_off_cents = 0
        loss_carried_forward_cents = cy_loss
    else:
        loss_set_off_cents = min(bf_loss, net_profits_after_donations_cents)
        loss_carried_forward_cents = (bf_loss - loss_set_off_cents) + cy_loss
    net_chargeable_profits_cents = net_profits_after_donations_cents - loss_set_off_cents

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "basis_period_start_date": start_dt.isoformat(),
        "building_type": building_type,
        "is_new_construction": is_new_construction,
        "first_used_before_1965_66": first_used_before_1965_66,
        "building_limit_abolished": limit_abolished,
        "legacy_time_limit_years": legacy_time_limit_years,
        "time_limit_blocked": time_limit_blocked,
        "initial_rate_bps": initial_rate_bps,
        "annual_rate_bps": annual_rate_bps,
        "initial_allowance_cents": initial_allowance_cents,
        "annual_allowance_cents": annual_allowance_cents,
        "total_building_allowance_cents": initial_allowance_cents + annual_allowance_cents,
        "balancing_allowance_cents": balancing_allowance_cents,
        "balancing_charge_cents": balancing_charge_cents,
        "residue_after_cents": residue_after_cents,
        "donation_cap_bps": donation_cap_bps,
        "donation_floor_met": donation_floor_met,
        "donation_cap_cents": donation_cap_cents,
        "deductible_donation_cents": deductible_donation_cents,
        "excess_donation_non_deductible_cents": excess_donation_non_deductible_cents,
        "donation_carry_forward_allowed": False,
        "net_profits_after_donations_cents": net_profits_after_donations_cents,
        "s61b_anti_avoidance_flagged": s61b_flagged,
        "loss_set_off_cents": loss_set_off_cents,
        "net_chargeable_profits_cents": net_chargeable_profits_cents,
        "loss_carried_forward_cents": loss_carried_forward_cents,
        "loss_carry_forward_indefinite": True,
        "group_loss_relief_allowed": False,
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


def _handle_cap112_iba_cba_losses(arguments: dict[str, Any]) -> dict[str, Any]:
    raw_date = arguments.get("basis_period_start_date")
    start_dt = _parse_strict_iso_date(raw_date, "basis_period_start_date")
    return eval_cap112_iba_cba_losses(
        basis_period_start_date=start_dt.isoformat(),
        building_type=req_enum(arguments, "building_type", BUILDING_TYPES, default="cba"),
        is_new_construction=req_bool(arguments, "is_new_construction", default=False),
        first_used_before_1965_66=req_bool(arguments, "first_used_before_1965_66", default=False),
        years_since_first_use=req_int(
            arguments, "years_since_first_use", default=0, min_val=0, max_val=MAX_YEARS_SINCE_FIRST_USE
        ),
        qualifying_cost_cents=req_int(arguments, "qualifying_cost_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND),
        residue_before_cents=req_int(arguments, "residue_before_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND),
        prior_allowances_granted_cents=req_int(
            arguments, "prior_allowances_granted_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND
        ),
        is_disposed=req_bool(arguments, "is_disposed", default=False),
        disposal_proceeds_cents=req_int(
            arguments, "disposal_proceeds_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND
        ),
        assessable_profits_before_donations_cents=req_int(
            arguments, "assessable_profits_before_donations_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND
        ),
        charitable_donations_cents=req_int(
            arguments, "charitable_donations_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND
        ),
        brought_forward_loss_cents=req_int(
            arguments, "brought_forward_loss_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND
        ),
        current_year_loss_cents=req_int(
            arguments, "current_year_loss_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND
        ),
        shareholding_change_dominant_tax_purpose=req_bool(
            arguments, "shareholding_change_dominant_tax_purpose", default=False
        ),
    )


HANDLERS = {
    "hk_cap112_iba_cba_losses_eval": _handle_cap112_iba_cba_losses,
}
