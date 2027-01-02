"""Clean-room Cap. 112 Aircraft & Ship Leasing Tax Concessions evaluator (`?packs=accounting`).

Covers Hong Kong Inland Revenue Ordinance (Cap. 112):
- Part 4 Div. 2 Subdiv. 4 (ss. 14G-14N, incl. ss. 14IA-14IF added by Ord. No. 5 of 2024) & Sch. 17F:
  - Qualifying aircraft lessor (s. 14H): 8.25% half-rate; Ord. No. 9 of 2017 (gazetted 2017-07-07,
    from YA 2017/18) 20% deemed net-lease tax base (1.65% effective rate) for >=12m dry operating leases;
    Ord. No. 5 of 2024 (gazetted 2024-03-01, retrospective from YA 2023/24) adds wet/funding/short-term
    leases, 100% upfront acquisition-cost deduction (less prior notional allowance), grandfathering of
    pre-YA 2023/24 dry operating leases on 20% base, and Sch. 17F floors (1 FTE / HK$2M OPEX).
  - Qualifying aircraft leasing manager (s. 14J): 8.25% half-rate, Sch. 17F floors (2 FTE / HK$1M OPEX).
  - Aircraft leasing manager safe harbour (s. 14K & Sch. 17F): 75% 1-year and 2-/3-year average
    ALMP/ALMA percentages using exact integer cross-multiplication (DIPN 54 guidance).
- Part 4 Div. 2 Subdiv. 5 (ss. 14O-14ZB, incl. ss. 14PA, 14RA-14RH added by Ord. No. 15 of 2026) & Sch. 17FA:
  - Qualifying ship lessor (ss. 14P, 14Q, 14R, 14S): Ord. No. 5 of 2020 (commenced 2020-04-01, YA 2020/21)
    0% rate with 2 FTE / HK$7.8M OPEX; operating lease 20% tax base pre-YA 2025/26 vs funding lease
    (s. 14S) 100% net finance charges/interest (no 20% reduction); Ord. No. 15 of 2026 (gazetted 2026-12-04,
    retrospective from YA 2025/26) adds s. 14RA cost deduction (10% reducing-balance WDV), s. 14RH(2)
    completed-months disposal clawback capped at total deductions granted, and elective 15% annual rate
    with halved OPEX floor (1 FTE / HK$3.9M).
  - Qualifying ship leasing manager (s. 14T): 0% associated lessor / 8.25% non-associated lessor
    (1 FTE / HK$1M OPEX); elective 15% from YA 2025/26 (1 FTE / HK$500k OPEX).
  - Ship leasing manager safe harbour (s. 14U & Sch. 17FA): 75% 1-year and 2-/3-year average
    SLMP/SLMA percentages using exact integer cross-multiplication (DIPN 62 guidance).
"""

from __future__ import annotations

import re
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "accounting"
FACT_FILE = "facts/cap112_aircraft_ship_leasing_concessions.json"
RULE_ID = "ird.cap112.aircraft_ship_leasing_concessions"
VERIFICATION_TIER = "tier3_lean4_proved"

MODES: tuple[str, ...] = (
    "aircraft_lessor",
    "ship_lessor",
    "leasing_manager",
    "manager_safe_harbour",
)
AIRCRAFT_LEASE_TYPES: tuple[str, ...] = ("operating_dry_lease", "wet_lease", "funding_lease")
SHIP_LEASE_TYPES: tuple[str, ...] = ("operating_lease", "funding_lease")
ASSET_CLASSES: tuple[str, ...] = ("aircraft", "ship")

MIN_YOA_START = 2016
MAX_YOA_START = 2100
MAX_CENTS_BOUND = 10**15
MAX_FTE_COUNT = 100000
MAX_LEASE_MONTHS = 1200
MAX_PRIOR_YEARS = 50
MAX_MONTHS = 1200
MIN_YEAR_ISO = 1900
MAX_YEAR_ISO = 2100

_CANONICAL_ISO_RE = re.compile(r"\A[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")

STATUTORY_CUTOFFS: dict[str, str] = {
    "cap112_aircraft_leasing_ord9_2017_gazette": "2017-07-07",
    "cap112_aircraft_leasing_ord5_2024_gazette": "2024-03-01",
    "cap112_ship_leasing_ord5_2020_commencement": "2020-04-01",
    "cap112_ship_leasing_ord15_2026_gazette": "2026-12-04",
}

_THEOREMS_AIRCRAFT_LESSOR: tuple[str, ...] = (
    "HKRules.Rules.IRD.AircraftShipLeasing.aircraft_lessor_concession_le_standard",
    "HKRules.Rules.IRD.AircraftShipLeasing.aircraft_20pct_base_effective_rate_165",
    "HKRules.Rules.IRD.AircraftShipLeasing.aircraft_substance_gate_monotone",
)

_THEOREMS_SHIP_LESSOR: tuple[str, ...] = (
    "HKRules.Rules.IRD.AircraftShipLeasing.ship_lessor_funding_never_20pct_base",
    "HKRules.Rules.IRD.AircraftShipLeasing.ship_lessor_zero_rate_tax_zero",
    "HKRules.Rules.IRD.AircraftShipLeasing.ship_lessor_clawback_bounded",
    "HKRules.Rules.IRD.AircraftShipLeasing.ship_lessor_15pct_halves_opex_floor",
)

_THEOREMS_LEASING_MANAGER: tuple[str, ...] = (
    "HKRules.Rules.IRD.AircraftShipLeasing.leasing_manager_rate_le_standard",
    "HKRules.Rules.IRD.AircraftShipLeasing.leasing_manager_ship_assoc_zero_nonassoc_825",
    "HKRules.Rules.IRD.AircraftShipLeasing.aircraft_substance_gate_monotone",
)

_THEOREMS_MANAGER_SAFE_HARBOUR: tuple[str, ...] = (
    "HKRules.Rules.IRD.AircraftShipLeasing.safe_harbour_ratio_ge_75_monotone",
    "HKRules.Rules.IRD.AircraftShipLeasing.safe_harbour_one_year_implies_overall",
    "HKRules.Rules.IRD.AircraftShipLeasing.safe_harbour_75pct_threshold_iff",
)

_THEOREMS_BY_MODE: dict[str, tuple[str, ...]] = {
    "aircraft_lessor": _THEOREMS_AIRCRAFT_LESSOR,
    "ship_lessor": _THEOREMS_SHIP_LESSOR,
    "leasing_manager": _THEOREMS_LEASING_MANAGER,
    "manager_safe_harbour": _THEOREMS_MANAGER_SAFE_HARBOUR,
}

_ALLOWED_BY_MODE: dict[str, frozenset[str]] = {
    "aircraft_lessor": frozenset(
        {
            "mode",
            "governing_date",
            "year_of_assessment_start",
            "lease_type",
            "net_lease_payments_cents",
            "acquisition_cost_cents",
            "hk_fte_count",
            "hk_opex_cents",
            "election_made",
            "acquired_before_ya_2023_24",
            "used_in_qualifying_before_ya_2023_24",
            "elected_actual_basis",
            "lease_term_months",
            "connected_foreign_allowance",
            "prior_notional_allowance_cents",
        }
    ),
    "ship_lessor": frozenset(
        {
            "mode",
            "governing_date",
            "year_of_assessment_start",
            "lease_type",
            "net_lease_payments_cents",
            "acquisition_cost_cents",
            "hk_fte_count",
            "hk_opex_cents",
            "election_made",
            "elect_15pct_rate",
            "prior_s14r2_years",
            "disposal_consideration_cents",
            "s14r2_completed_months",
            "s14ra_completed_months",
            "prior_da_granted_cents",
        }
    ),
    "leasing_manager": frozenset(
        {
            "mode",
            "governing_date",
            "year_of_assessment_start",
            "asset_class",
            "management_profits_cents",
            "hk_fte_count",
            "hk_opex_cents",
            "election_made",
            "is_associated_lessor",
            "elect_15pct_rate",
            "safe_harbour_passed",
        }
    ),
    "manager_safe_harbour": frozenset(
        {
            "mode",
            "governing_date",
            "asset_class",
            "years_in_hk_business",
            "qualifying_profits_y0_cents",
            "total_profits_y0_cents",
            "qualifying_assets_y0_cents",
            "total_assets_y0_cents",
            "qualifying_profits_y1_cents",
            "total_profits_y1_cents",
            "qualifying_assets_y1_cents",
            "total_assets_y1_cents",
            "qualifying_profits_y2_cents",
            "total_profits_y2_cents",
            "qualifying_assets_y2_cents",
            "total_assets_y2_cents",
        }
    ),
}

_ALL_KEYS: frozenset[str] = frozenset().union(*_ALLOWED_BY_MODE.values())

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap112_leasing_concessions_eval",
        "description": (
            "Evaluates Hong Kong IRO (Cap. 112) aircraft leasing (ss. 14G-14N, 14IA-14IF, Sch. 17F; "
            "Ord. No. 9 of 2017 & Ord. No. 5 of 2024) and ship leasing (ss. 14O-14ZB, 14PA, 14RA-14RH, "
            "Sch. 17FA; Ord. No. 5 of 2020 & Ord. No. 15 of 2026) concessions, including 8.25%/0%/15% "
            "rates, 20% tax-base vs 100% acquisition deduction, s. 14S funding lease rule, s. 14RH(2) "
            "disposal clawback, substance floors, and ss. 14K/14U 75% 1-/2-/3-year safe harbours."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": list(MODES),
                    "description": "Evaluation mode: aircraft_lessor, ship_lessor, leasing_manager, or manager_safe_harbour.",
                },
                "governing_date": {
                    "type": "string",
                    "description": "Canonical ISO YYYY-MM-DD valuation or enactment-reference date (1900-2100).",
                },
                "year_of_assessment_start": {
                    "type": "integer",
                    "minimum": MIN_YOA_START,
                    "maximum": MAX_YOA_START,
                    "description": "Start year of the year of assessment (e.g. 2023 for YA 2023/24, 2025 for YA 2025/26).",
                },
                "lease_type": {
                    "type": "string",
                    "enum": ["operating_dry_lease", "operating_lease", "wet_lease", "funding_lease"],
                    "description": "Lease classification (aircraft: operating_dry_lease/wet_lease/funding_lease; ship: operating_lease/funding_lease).",
                },
                "net_lease_payments_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Gross lease payments minus deductible expenses (excl. depreciation/capex), in HK cents.",
                },
                "acquisition_cost_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Qualifying aircraft or ship capital acquisition cost in HK cents.",
                },
                "hk_fte_count": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_FTE_COUNT,
                    "description": "Qualified full-time employees carrying out core income-generating activities in HK.",
                },
                "hk_opex_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Annual operating expenditure incurred in HK for qualifying activities, in HK cents.",
                },
                "election_made": {
                    "type": "boolean",
                    "default": True,
                    "description": "Whether the required irrevocable written concession election was made.",
                },
                "acquired_before_ya_2023_24": {
                    "type": "boolean",
                    "default": False,
                    "description": "Aircraft lessor: true if aircraft was acquired before YA 2023/24.",
                },
                "used_in_qualifying_before_ya_2023_24": {
                    "type": "boolean",
                    "default": False,
                    "description": "Aircraft lessor: true if aircraft was used in qualifying leasing before YA 2023/24.",
                },
                "elected_actual_basis": {
                    "type": "boolean",
                    "default": False,
                    "description": "Aircraft lessor: true if electing actual basis over grandfathered 20% tax base.",
                },
                "lease_term_months": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_LEASE_MONTHS,
                    "default": 12,
                    "description": "Aircraft lessor: lease term in months (pre-YA 2023/24 required >= 12 months).",
                },
                "connected_foreign_allowance": {
                    "type": "boolean",
                    "default": False,
                    "description": "Aircraft lessor: true if a connected person claimed unclawedback non-HK capital allowance.",
                },
                "prior_notional_allowance_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Aircraft lessor: prior notional allowances reducing pre-YA 2023/24 aircraft cost, in HK cents.",
                },
                "elect_15pct_rate": {
                    "type": "boolean",
                    "default": False,
                    "description": "Ship lessor/manager: annual 15% concessionary rate election from YA 2025/26 (Ord. No. 15 of 2026).",
                },
                "prior_s14r2_years": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_PRIOR_YEARS,
                    "default": 0,
                    "description": "Ship lessor: prior years under s. 14R(2) 20% base (10% reducing-balance notional allowance per year).",
                },
                "disposal_consideration_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Ship lessor: disposal consideration for s. 14RH(2) clawback, in HK cents.",
                },
                "s14r2_completed_months": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_MONTHS,
                    "default": 0,
                    "description": "Ship lessor: completed months under s. 14R(2) in the specified period.",
                },
                "s14ra_completed_months": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_MONTHS,
                    "default": 0,
                    "description": "Ship lessor: completed months under s. 14RA in the specified period.",
                },
                "prior_da_granted_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Ship lessor: prior depreciation or s. 14RA deductions already granted, in HK cents.",
                },
                "asset_class": {
                    "type": "string",
                    "enum": list(ASSET_CLASSES),
                    "description": "Leasing manager or safe harbour asset class: aircraft or ship.",
                },
                "management_profits_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Qualifying aircraft or ship leasing management profits in HK cents.",
                },
                "is_associated_lessor": {
                    "type": "boolean",
                    "default": True,
                    "description": "Ship leasing manager (s. 14T): true for associated lessor (0%), false for non-associated (8.25%).",
                },
                "safe_harbour_passed": {
                    "type": "boolean",
                    "default": True,
                    "description": "Leasing manager: true if s. 14K/14U safe harbour (or s. 14L/14V determination) is satisfied.",
                },
                "years_in_hk_business": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 3,
                    "description": "Safe harbour track-record years in HK (1=current yr only, 2=2-yr avg, 3=3-yr avg).",
                },
                "qualifying_profits_y0_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Subject-year qualifying leasing management profits in HK cents.",
                },
                "total_profits_y0_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Subject-year total profits in HK cents.",
                },
                "qualifying_assets_y0_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Subject-year qualifying leasing management assets in HK cents.",
                },
                "total_assets_y0_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Subject-year total assets in HK cents.",
                },
                "qualifying_profits_y1_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Preceding year-1 qualifying management profits in HK cents.",
                },
                "total_profits_y1_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Preceding year-1 total profits in HK cents.",
                },
                "qualifying_assets_y1_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Preceding year-1 qualifying management assets in HK cents.",
                },
                "total_assets_y1_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Preceding year-1 total assets in HK cents.",
                },
                "qualifying_profits_y2_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Preceding year-2 qualifying management profits in HK cents.",
                },
                "total_profits_y2_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Preceding year-2 total profits in HK cents.",
                },
                "qualifying_assets_y2_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Preceding year-2 qualifying management assets in HK cents.",
                },
                "total_assets_y2_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Preceding year-2 total assets in HK cents.",
                },
            },
            "required": ["mode", "governing_date"],
            "additionalProperties": False,
        },
    }
]


def _check_non_null_and_mode_keys(arguments: dict[str, Any]) -> str:
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be a JSON object")
    for k, v in arguments.items():
        if v is None:
            raise ValueError(f"Parameter {k!r} must not be null")
    unknown = sorted(set(arguments.keys()) - _ALL_KEYS)
    if unknown:
        raise ValueError(f"Unknown parameter(s): {', '.join(unknown)}")
    mode = req_enum(arguments, "mode", MODES)
    disallowed = sorted(set(arguments.keys()) - _ALLOWED_BY_MODE[mode])
    if disallowed:
        raise ValueError(f"Parameter(s) not allowed for mode {mode!r}: {', '.join(disallowed)}")
    return mode


def _req_canonical_iso_date(arguments: dict[str, Any], key: str) -> str:
    raw = arguments.get(key)
    if not isinstance(raw, str) or not _CANONICAL_ISO_RE.match(raw):
        raise ValueError(f"{key!r} must be a canonical ISO YYYY-MM-DD date string with no surrounding whitespace")
    d = req_iso_date(raw, key)
    if d.year < MIN_YEAR_ISO or d.year > MAX_YEAR_ISO:
        raise ValueError(f"{key!r} year must be between {MIN_YEAR_ISO} and {MAX_YEAR_ISO}")
    return d.isoformat()


def _reducing_balance_wdv(cost_cents: int, years: int, rate_pct: int) -> int:
    wdv = cost_cents
    for _ in range(years):
        wdv -= (wdv * rate_pct) // 100
    return wdv


def _ratio_ge_75(q: int, t: int, num: int, den: int) -> bool:
    return t > 0 and q * den >= t * num


def _avg2_ge_75(q0: int, t0: int, q1: int, t1: int, num: int, den: int) -> bool:
    return t0 > 0 and t1 > 0 and den * (q0 * t1 + q1 * t0) >= 2 * num * t0 * t1


def _avg3_ge_75(q0: int, t0: int, q1: int, t1: int, q2: int, t2: int, num: int, den: int) -> bool:
    return (
        t0 > 0
        and t1 > 0
        and t2 > 0
        and den * (q0 * t1 * t2 + q1 * t0 * t2 + q2 * t0 * t1) >= 3 * num * t0 * t1 * t2
    )


def _ratio_bps_floor(q: int, t: int, bps_denom: int) -> int:
    if t == 0:
        return 0
    return (q * bps_denom) // t


def _eval_aircraft_lessor(arguments: dict[str, Any], governing_date: str, facts: dict[str, Any]) -> dict[str, Any]:
    ya_start = req_int(arguments, "year_of_assessment_start", min_val=MIN_YOA_START, max_val=MAX_YOA_START)
    lease_type = req_enum(arguments, "lease_type", AIRCRAFT_LEASE_TYPES)
    net_lease_payments_cents = req_int(arguments, "net_lease_payments_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    acquisition_cost_cents = req_int(arguments, "acquisition_cost_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    hk_fte_count = req_int(arguments, "hk_fte_count", min_val=0, max_val=MAX_FTE_COUNT)
    hk_opex_cents = req_int(arguments, "hk_opex_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    election_made = req_bool(arguments, "election_made", default=True)
    acquired_before_ya_2023_24 = req_bool(arguments, "acquired_before_ya_2023_24", default=False)
    used_in_qualifying_before_ya_2023_24 = req_bool(arguments, "used_in_qualifying_before_ya_2023_24", default=False)
    elected_actual_basis = req_bool(arguments, "elected_actual_basis", default=False)
    lease_term_months = req_int(
        arguments,
        "lease_term_months",
        default=int(facts["aircraft_pre_2024_min_lease_months"]),
        min_val=0,
        max_val=MAX_LEASE_MONTHS,
    )
    connected_foreign_allowance = req_bool(arguments, "connected_foreign_allowance", default=False)
    prior_notional_allowance_cents = req_int(
        arguments, "prior_notional_allowance_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND
    )

    bps_den = int(facts["bps_denominator"])
    std_rate = int(facts["standard_corp_rate_bps"])
    half_rate = int(facts["half_rate_bps"])
    tax_base_pct = int(facts["tax_base_pct"])

    regime_in_force = ya_start >= int(facts["aircraft_effective_from_yoa_start"])
    reform_2024_active = ya_start >= int(facts["aircraft_2024_reform_from_yoa_start"])
    substance_floor_applies = reform_2024_active
    min_fte = int(facts["aircraft_lessor_min_fte"]) if reform_2024_active else 0
    min_opex = int(facts["aircraft_lessor_min_opex_cents"]) if reform_2024_active else 0
    substance_met = hk_fte_count >= min_fte and hk_opex_cents >= min_opex

    min_term_months = 0 if reform_2024_active else int(facts["aircraft_pre_2024_min_lease_months"])
    if reform_2024_active:
        lease_type_eligible = True
    else:
        lease_type_eligible = lease_type == "operating_dry_lease" and lease_term_months >= min_term_months

    concession_eligible = regime_in_force and election_made and substance_met and lease_type_eligible
    applied_rate_bps = half_rate if concession_eligible else std_rate

    pre_reform_or_grandfathered = (not reform_2024_active) or (
        acquired_before_ya_2023_24 and used_in_qualifying_before_ya_2023_24
    )
    tax_base_20pct_applies = (
        concession_eligible
        and lease_type == "operating_dry_lease"
        and pre_reform_or_grandfathered
        and (not elected_actual_basis)
        and (not connected_foreign_allowance)
    )

    if concession_eligible and reform_2024_active and lease_type != "funding_lease" and not tax_base_20pct_applies:
        capex_deduction_cents = acquisition_cost_cents - min(acquisition_cost_cents, prior_notional_allowance_cents)
    else:
        capex_deduction_cents = 0

    if not concession_eligible:
        tax_basis_mode = "standard_16_5pct"
    elif tax_base_20pct_applies:
        tax_basis_mode = "legacy_20pct_tax_base"
    elif lease_type == "funding_lease":
        tax_basis_mode = "actual_funding_lease_net_finance"
    elif reform_2024_active:
        tax_basis_mode = "actual_100pct_capex_deduction"
    else:
        tax_basis_mode = "actual_no_capex_deduction"

    if tax_base_20pct_applies:
        assessable_profits_cents = (net_lease_payments_cents * tax_base_pct) // 100
        headline_effective_rate_bps = (applied_rate_bps * tax_base_pct) // 100
    else:
        assessable_profits_cents = net_lease_payments_cents - min(net_lease_payments_cents, capex_deduction_cents)
        headline_effective_rate_bps = applied_rate_bps

    tax_payable_cents = (assessable_profits_cents * applied_rate_bps) // bps_den
    std_baseline_assessable = net_lease_payments_cents - min(net_lease_payments_cents, capex_deduction_cents)
    standard_baseline_tax_cents = (std_baseline_assessable * std_rate) // bps_den
    tax_saving_cents = standard_baseline_tax_cents - tax_payable_cents

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "mode": "aircraft_lessor",
        "governing_date": governing_date,
        "year_of_assessment_start": ya_start,
        "statutory_basis": "Cap. 112 ss. 14G-14I, 14IA-14IF & Sch. 17F",
        "enacting_ordinances": [
            f"Ord. No. 9 of 2017 (gazetted {facts['aircraft_ord9_2017_gazette']})",
            f"Ord. No. 5 of 2024 (gazetted {facts['aircraft_ord5_2024_gazette']})",
        ],
        "regime_in_force": regime_in_force,
        "reform_2024_active": reform_2024_active,
        "lease_type": lease_type,
        "min_lease_term_months_required": min_term_months,
        "lease_type_eligible": lease_type_eligible,
        "substance_floor_applies": substance_floor_applies,
        "min_fte_required": min_fte,
        "min_opex_cents_required": min_opex,
        "substance_met": substance_met,
        "concession_eligible": concession_eligible,
        "tax_base_20pct_applies": tax_base_20pct_applies,
        "tax_basis_mode": tax_basis_mode,
        "applied_rate_bps": applied_rate_bps,
        "headline_effective_rate_bps": headline_effective_rate_bps,
        "capex_deduction_cents": capex_deduction_cents,
        "assessable_profits_cents": assessable_profits_cents,
        "tax_payable_cents": tax_payable_cents,
        "standard_baseline_tax_cents": standard_baseline_tax_cents,
        "tax_saving_cents": tax_saving_cents,
        "lean_theorems": list(_THEOREMS_BY_MODE["aircraft_lessor"]),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


def _eval_ship_lessor(arguments: dict[str, Any], governing_date: str, facts: dict[str, Any]) -> dict[str, Any]:
    ya_start = req_int(arguments, "year_of_assessment_start", min_val=MIN_YOA_START, max_val=MAX_YOA_START)
    lease_type = req_enum(arguments, "lease_type", SHIP_LEASE_TYPES)
    net_lease_payments_cents = req_int(arguments, "net_lease_payments_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    acquisition_cost_cents = req_int(arguments, "acquisition_cost_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    hk_fte_count = req_int(arguments, "hk_fte_count", min_val=0, max_val=MAX_FTE_COUNT)
    hk_opex_cents = req_int(arguments, "hk_opex_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    election_made = req_bool(arguments, "election_made", default=True)
    elect_15pct_rate = req_bool(arguments, "elect_15pct_rate", default=False)
    prior_s14r2_years = req_int(arguments, "prior_s14r2_years", default=0, min_val=0, max_val=MAX_PRIOR_YEARS)
    disposal_consideration_cents = req_int(
        arguments, "disposal_consideration_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND
    )
    s14r2_completed_months = req_int(arguments, "s14r2_completed_months", default=0, min_val=0, max_val=MAX_MONTHS)
    s14ra_completed_months = req_int(arguments, "s14ra_completed_months", default=0, min_val=0, max_val=MAX_MONTHS)
    prior_da_granted_cents = req_int(arguments, "prior_da_granted_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)

    bps_den = int(facts["bps_denominator"])
    std_rate = int(facts["standard_corp_rate_bps"])
    zero_rate = int(facts["zero_rate_bps"])
    rate_15 = int(facts["elective_15_rate_bps"])
    tax_base_pct = int(facts["tax_base_pct"])

    regime_in_force = ya_start >= int(facts["ship_effective_from_yoa_start"])
    reform_2026_active = ya_start >= int(facts["ship_2026_reform_from_yoa_start"])
    elect_15pct_applied = reform_2026_active and elect_15pct_rate
    substance_floor_applies = regime_in_force
    if not regime_in_force:
        min_fte = 0
        min_opex = 0
    elif elect_15pct_applied:
        min_fte = int(facts["ship_lessor_15_min_fte"])
        min_opex = int(facts["ship_lessor_15_min_opex_cents"])
    else:
        min_fte = int(facts["ship_lessor_zero_min_fte"])
        min_opex = int(facts["ship_lessor_zero_min_opex_cents"])

    substance_met = hk_fte_count >= min_fte and hk_opex_cents >= min_opex
    concession_eligible = regime_in_force and election_made and substance_met
    if not concession_eligible:
        applied_rate_bps = std_rate
    elif elect_15pct_applied:
        applied_rate_bps = rate_15
    else:
        applied_rate_bps = zero_rate

    # Funding leases under s. 14S never receive the 20% tax-base reduction.
    tax_base_20pct_applies = concession_eligible and lease_type == "operating_lease" and (not reform_2026_active)

    if concession_eligible and reform_2026_active and lease_type == "operating_lease":
        capex_deduction_cents = _reducing_balance_wdv(
            acquisition_cost_cents, prior_s14r2_years, int(facts["ship_notional_annual_allowance_pct"])
        )
    else:
        capex_deduction_cents = 0

    clawback_cap_cents = capex_deduction_cents + prior_da_granted_cents
    total_months = s14r2_completed_months + s14ra_completed_months
    if reform_2026_active and disposal_consideration_cents > 0 and total_months > 0:
        raw_clawback_cents = (disposal_consideration_cents * s14ra_completed_months) // total_months
    else:
        raw_clawback_cents = 0
    disposal_clawback_cents = min(raw_clawback_cents, clawback_cap_cents)

    gross_with_clawback = net_lease_payments_cents + disposal_clawback_cents
    if tax_base_20pct_applies:
        assessable_profits_cents = (net_lease_payments_cents * tax_base_pct) // 100
    else:
        assessable_profits_cents = gross_with_clawback - min(gross_with_clawback, capex_deduction_cents)

    tax_payable_cents = (assessable_profits_cents * applied_rate_bps) // bps_den
    std_baseline_assessable = gross_with_clawback - min(gross_with_clawback, capex_deduction_cents)
    standard_baseline_tax_cents = (std_baseline_assessable * std_rate) // bps_den
    tax_saving_cents = standard_baseline_tax_cents - tax_payable_cents

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "mode": "ship_lessor",
        "governing_date": governing_date,
        "year_of_assessment_start": ya_start,
        "statutory_basis": "Cap. 112 ss. 14O-14S, 14PA & 14RA-14RH & Sch. 17FA",
        "enacting_ordinances": [
            f"Ord. No. 5 of 2020 (effective {facts['ship_ord5_2020_commencement']})",
            f"Ord. No. 15 of 2026 (gazetted {facts['ship_ord15_2026_gazette']})",
        ],
        "regime_in_force": regime_in_force,
        "reform_2026_active": reform_2026_active,
        "elect_15pct_applied": elect_15pct_applied,
        "lease_type": lease_type,
        "substance_floor_applies": substance_floor_applies,
        "min_fte_required": min_fte,
        "min_opex_cents_required": min_opex,
        "substance_met": substance_met,
        "concession_eligible": concession_eligible,
        "tax_base_20pct_applies": tax_base_20pct_applies,
        "applied_rate_bps": applied_rate_bps,
        "capex_deduction_cents": capex_deduction_cents,
        "disposal_clawback_cap_cents": clawback_cap_cents,
        "disposal_clawback_raw_cents": raw_clawback_cents,
        "disposal_clawback_cents": disposal_clawback_cents,
        "disposal_clawback_capped": raw_clawback_cents > clawback_cap_cents,
        "assessable_profits_cents": assessable_profits_cents,
        "tax_payable_cents": tax_payable_cents,
        "standard_baseline_tax_cents": standard_baseline_tax_cents,
        "tax_saving_cents": tax_saving_cents,
        "lean_theorems": list(_THEOREMS_BY_MODE["ship_lessor"]),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


def _eval_leasing_manager(arguments: dict[str, Any], governing_date: str, facts: dict[str, Any]) -> dict[str, Any]:
    ya_start = req_int(arguments, "year_of_assessment_start", min_val=MIN_YOA_START, max_val=MAX_YOA_START)
    asset_class = req_enum(arguments, "asset_class", ASSET_CLASSES)
    management_profits_cents = req_int(arguments, "management_profits_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    hk_fte_count = req_int(arguments, "hk_fte_count", min_val=0, max_val=MAX_FTE_COUNT)
    hk_opex_cents = req_int(arguments, "hk_opex_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    election_made = req_bool(arguments, "election_made", default=True)
    is_associated_lessor = req_bool(arguments, "is_associated_lessor", default=True)
    elect_15pct_rate = req_bool(arguments, "elect_15pct_rate", default=False)
    safe_harbour_passed = req_bool(arguments, "safe_harbour_passed", default=True)

    bps_den = int(facts["bps_denominator"])
    std_rate = int(facts["standard_corp_rate_bps"])
    half_rate = int(facts["half_rate_bps"])
    zero_rate = int(facts["zero_rate_bps"])
    rate_15 = int(facts["elective_15_rate_bps"])

    if asset_class == "aircraft":
        regime_in_force = ya_start >= int(facts["aircraft_effective_from_yoa_start"])
        reform_active = ya_start >= int(facts["aircraft_2024_reform_from_yoa_start"])
        elect_15pct_applied = False
        substance_floor_applies = reform_active
        min_fte = int(facts["aircraft_manager_min_fte"]) if reform_active else 0
        min_opex = int(facts["aircraft_manager_min_opex_cents"]) if reform_active else 0
        concessionary_rate_bps = half_rate
        statutory_basis = "Cap. 112 s. 14J & Sch. 17F"
    else:
        regime_in_force = ya_start >= int(facts["ship_effective_from_yoa_start"])
        reform_active = ya_start >= int(facts["ship_2026_reform_from_yoa_start"])
        elect_15pct_applied = reform_active and elect_15pct_rate
        substance_floor_applies = regime_in_force
        if not regime_in_force:
            min_fte = 0
            min_opex = 0
            concessionary_rate_bps = zero_rate if is_associated_lessor else half_rate
        elif elect_15pct_applied:
            min_fte = int(facts["ship_manager_15_min_fte"])
            min_opex = int(facts["ship_manager_15_min_opex_cents"])
            concessionary_rate_bps = rate_15
        else:
            min_fte = int(facts["ship_manager_std_min_fte"])
            min_opex = int(facts["ship_manager_std_min_opex_cents"])
            concessionary_rate_bps = zero_rate if is_associated_lessor else half_rate
        statutory_basis = "Cap. 112 s. 14T & Sch. 17FA"

    substance_met = hk_fte_count >= min_fte and hk_opex_cents >= min_opex
    concession_eligible = regime_in_force and election_made and substance_met and safe_harbour_passed
    applied_rate_bps = concessionary_rate_bps if concession_eligible else std_rate
    tax_payable_cents = (management_profits_cents * applied_rate_bps) // bps_den
    standard_baseline_tax_cents = (management_profits_cents * std_rate) // bps_den
    tax_saving_cents = standard_baseline_tax_cents - tax_payable_cents

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "mode": "leasing_manager",
        "governing_date": governing_date,
        "year_of_assessment_start": ya_start,
        "asset_class": asset_class,
        "statutory_basis": statutory_basis,
        "regime_in_force": regime_in_force,
        "elect_15pct_applied": elect_15pct_applied,
        "is_associated_lessor": is_associated_lessor,
        "substance_floor_applies": substance_floor_applies,
        "min_fte_required": min_fte,
        "min_opex_cents_required": min_opex,
        "substance_met": substance_met,
        "safe_harbour_passed": safe_harbour_passed,
        "concession_eligible": concession_eligible,
        "concessionary_rate_bps": concessionary_rate_bps,
        "applied_rate_bps": applied_rate_bps,
        "tax_payable_cents": tax_payable_cents,
        "standard_baseline_tax_cents": standard_baseline_tax_cents,
        "tax_saving_cents": tax_saving_cents,
        "lean_theorems": list(_THEOREMS_BY_MODE["leasing_manager"]),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


def _eval_manager_safe_harbour(arguments: dict[str, Any], governing_date: str, facts: dict[str, Any]) -> dict[str, Any]:
    asset_class = req_enum(arguments, "asset_class", ASSET_CLASSES)
    years_in_hk = req_int(arguments, "years_in_hk_business", min_val=1, max_val=3)

    qp0 = req_int(arguments, "qualifying_profits_y0_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    tp0 = req_int(arguments, "total_profits_y0_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    qa0 = req_int(arguments, "qualifying_assets_y0_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    ta0 = req_int(arguments, "total_assets_y0_cents", min_val=0, max_val=MAX_CENTS_BOUND)

    qp1 = req_int(arguments, "qualifying_profits_y1_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)
    tp1 = req_int(arguments, "total_profits_y1_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)
    qa1 = req_int(arguments, "qualifying_assets_y1_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)
    ta1 = req_int(arguments, "total_assets_y1_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)

    qp2 = req_int(arguments, "qualifying_profits_y2_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)
    tp2 = req_int(arguments, "total_profits_y2_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)
    qa2 = req_int(arguments, "qualifying_assets_y2_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)
    ta2 = req_int(arguments, "total_assets_y2_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)

    bps_den = int(facts["bps_denominator"])
    num = int(facts["safe_harbour_num"])
    den = int(facts["safe_harbour_den"])
    threshold_pct = int(facts["safe_harbour_pct"])

    one_yr_profits_met = _ratio_ge_75(qp0, tp0, num, den)
    one_yr_assets_met = _ratio_ge_75(qa0, ta0, num, den)
    one_year_passed = one_yr_profits_met and one_yr_assets_met

    if years_in_hk == 1:
        multi_profits_met = False
        multi_assets_met = False
    elif years_in_hk == 2:
        multi_profits_met = _avg2_ge_75(qp0, tp0, qp1, tp1, num, den)
        multi_assets_met = _avg2_ge_75(qa0, ta0, qa1, ta1, num, den)
    else:
        multi_profits_met = _avg3_ge_75(qp0, tp0, qp1, tp1, qp2, tp2, num, den)
        multi_assets_met = _avg3_ge_75(qa0, ta0, qa1, ta1, qa2, ta2, num, den)

    multi_year_passed = multi_profits_met and multi_assets_met
    overall_passed = one_year_passed or multi_year_passed

    if one_year_passed:
        qualifying_track = "one_year_safe_harbour"
    elif multi_year_passed and years_in_hk == 2:
        qualifying_track = "two_year_average_safe_harbour"
    elif multi_year_passed and years_in_hk == 3:
        qualifying_track = "three_year_average_safe_harbour"
    else:
        qualifying_track = "failed_safe_harbour_needs_cir_determination"

    if asset_class == "aircraft":
        statutory_basis = "Cap. 112 s. 14K & Sch. 17F"
        cir_determination_section = "s. 14L"
    else:
        statutory_basis = "Cap. 112 s. 14U & Sch. 17FA"
        cir_determination_section = "s. 14V"

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "mode": "manager_safe_harbour",
        "governing_date": governing_date,
        "asset_class": asset_class,
        "statutory_basis": statutory_basis,
        "cir_determination_section": cir_determination_section,
        "safe_harbour_threshold_pct": threshold_pct,
        "years_in_hk_business": years_in_hk,
        "y0_profits_bps_floor": _ratio_bps_floor(qp0, tp0, bps_den),
        "y0_assets_bps_floor": _ratio_bps_floor(qa0, ta0, bps_den),
        "one_year_profits_met": one_yr_profits_met,
        "one_year_assets_met": one_yr_assets_met,
        "one_year_safe_harbour_passed": one_year_passed,
        "multi_year_profits_met": multi_profits_met,
        "multi_year_assets_met": multi_assets_met,
        "multi_year_safe_harbour_passed": multi_year_passed,
        "safe_harbour_passed": overall_passed,
        "qualifying_track": qualifying_track,
        "lean_theorems": list(_THEOREMS_BY_MODE["manager_safe_harbour"]),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


def eval_leasing_concessions(arguments: dict[str, Any]) -> dict[str, Any]:
    mode = _check_non_null_and_mode_keys(arguments)
    governing_date = _req_canonical_iso_date(arguments, "governing_date")
    facts = load_fact_json(FACT_FILE)
    if mode == "aircraft_lessor":
        return _eval_aircraft_lessor(arguments, governing_date, facts)
    if mode == "ship_lessor":
        return _eval_ship_lessor(arguments, governing_date, facts)
    if mode == "leasing_manager":
        return _eval_leasing_manager(arguments, governing_date, facts)
    return _eval_manager_safe_harbour(arguments, governing_date, facts)


HANDLERS = {
    "hk_cap112_leasing_concessions_eval": eval_leasing_concessions,
}
