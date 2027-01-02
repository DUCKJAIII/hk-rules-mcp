/-
  HKRules.Rules.IRD.AircraftShipLeasing
  Clean-room formalization of Hong Kong Inland Revenue Ordinance (Cap. 112) aircraft & ship
  leasing tax concessions, mirroring `hk_rules_mcp/rules/cap112_aircraft_ship_leasing_concessions.py`:
  - Aircraft lessor & manager (ss. 14G-14N, 14IA-14IF, Sch. 17F; Ord. No. 9 of 2017 & Ord. No. 5 of 2024)
  - Ship lessor & manager (ss. 14O-14ZB, 14PA, 14RA-14RH, Sch. 17FA; Ord. No. 5 of 2020 & Ord. No. 15 of 2026)
  - Manager safe harbour 1-, 2-, and 3-year 75% tests (ss. 14K & 14U) using exact integer cross-multiplication.
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.IRD.AircraftShipLeasing

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-! ## Statutory Constants -/

def bpsDenominator : Nat := 10000
def standardCorpRateBps : Nat := 1650
def halfRateBps : Nat := 825
def zeroRateBps : Nat := 0
def elective15RateBps : Nat := 1500
def taxBasePct : Nat := 20
def safeHarbourPct : Nat := 75
def safeHarbourNum : Nat := 3
def safeHarbourDen : Nat := 4

def aircraftFirstYear : Nat := 2017
def aircraft2024ReformYear : Nat := 2023
def aircraftPre2024MinLeaseMonths : Nat := 12
def aircraftLessorMinFte : Nat := 1
def aircraftLessorMinOpexCents : Nat := 200000000
def aircraftManagerMinFte : Nat := 2
def aircraftManagerMinOpexCents : Nat := 100000000

def shipFirstYear : Nat := 2020
def ship2026ReformYear : Nat := 2025
def shipNotionalAnnualAllowancePct : Nat := 10
def shipLessorZeroMinFte : Nat := 2
def shipLessorZeroMinOpexCents : Nat := 780000000
def shipLessor15MinFte : Nat := 1
def shipLessor15MinOpexCents : Nat := 390000000
def shipManagerStdMinFte : Nat := 1
def shipManagerStdMinOpexCents : Nat := 100000000
def shipManager15MinFte : Nat := 1
def shipManager15MinOpexCents : Nat := 50000000

def maxCentsBound : Nat := 1000000000000000

/-! ## Types -/

inductive AircraftLeaseType where
  | operatingDryLease
  | wetLease
  | fundingLease
  deriving Repr, DecidableEq

def AircraftLeaseType.toSlug : AircraftLeaseType → String
  | .operatingDryLease => "operating_dry_lease"
  | .wetLease => "wet_lease"
  | .fundingLease => "funding_lease"

def parseAircraftLeaseType? : String → Option AircraftLeaseType
  | "operating_dry_lease" => some .operatingDryLease
  | "wet_lease" => some .wetLease
  | "funding_lease" => some .fundingLease
  | _ => none

inductive ShipLeaseType where
  | operatingLease
  | fundingLease
  deriving Repr, DecidableEq

def ShipLeaseType.toSlug : ShipLeaseType → String
  | .operatingLease => "operating_lease"
  | .fundingLease => "funding_lease"

def parseShipLeaseType? : String → Option ShipLeaseType
  | "operating_lease" => some .operatingLease
  | "funding_lease" => some .fundingLease
  | _ => none

inductive AssetClass where
  | aircraft
  | ship
  deriving Repr, DecidableEq

def AssetClass.toSlug : AssetClass → String
  | .aircraft => "aircraft"
  | .ship => "ship"

def parseAssetClass? : String → Option AssetClass
  | "aircraft" => some .aircraft
  | "ship" => some .ship
  | _ => none

/-! ## Pure Evaluators -/

def reducingBalanceWdv (costCents : Nat) : Nat → Nat
  | 0 => costCents
  | n + 1 =>
    let prev := reducingBalanceWdv costCents n
    prev - (prev * shipNotionalAnnualAllowancePct) / 100

def aircraftLessorMinFteReq (yaStart : Nat) : Nat :=
  if yaStart >= aircraft2024ReformYear then aircraftLessorMinFte else 0

def aircraftLessorMinOpexReq (yaStart : Nat) : Nat :=
  if yaStart >= aircraft2024ReformYear then aircraftLessorMinOpexCents else 0

def shipLessorMinFteReq (yaStart : Nat) (elect15 : Bool) : Nat :=
  if yaStart < shipFirstYear then 0
  else if elect15 && yaStart >= ship2026ReformYear then shipLessor15MinFte
  else shipLessorZeroMinFte

def shipLessorMinOpexReq (yaStart : Nat) (elect15 : Bool) : Nat :=
  if yaStart < shipFirstYear then 0
  else if elect15 && yaStart >= ship2026ReformYear then shipLessor15MinOpexCents
  else shipLessorZeroMinOpexCents

def substanceMet (fte opex minFte minOpex : Nat) : Bool :=
  decide (fte ≥ minFte) && decide (opex ≥ minOpex)

structure AircraftLessorInput where
  yaStart : Nat
  leaseType : AircraftLeaseType
  netLeasePaymentsCents : Nat
  acquisitionCostCents : Nat
  hkFteCount : Nat
  hkOpexCents : Nat
  electionMade : Bool
  acquiredBeforeYa2023_24 : Bool
  usedBeforeYa2023_24 : Bool
  electedActualBasis : Bool
  leaseTermMonths : Nat
  connectedForeignAllowance : Bool
  priorNotionalAllowanceCents : Nat
  deriving Repr, DecidableEq

structure AircraftLessorResult where
  regimeInForce : Bool
  reform2024Active : Bool
  minLeaseTermMonths : Nat
  leaseTypeEligible : Bool
  substanceFloorApplies : Bool
  minFteRequired : Nat
  minOpexRequired : Nat
  substanceMet : Bool
  concessionEligible : Bool
  taxBase20PctApplies : Bool
  taxBasisMode : String
  appliedRateBps : Nat
  headlineEffectiveRateBps : Nat
  capexDeductionCents : Nat
  assessableProfitsCents : Nat
  taxPayableCents : Nat
  standardBaselineTaxCents : Nat
  taxSavingCents : Nat
  deriving Repr, DecidableEq

def evalAircraftLessor (inp : AircraftLessorInput) : AircraftLessorResult :=
  let regimeInForce := decide (inp.yaStart ≥ aircraftFirstYear)
  let reformActive := decide (inp.yaStart ≥ aircraft2024ReformYear)
  let minFte := aircraftLessorMinFteReq inp.yaStart
  let minOpex := aircraftLessorMinOpexReq inp.yaStart
  let subMet := substanceMet inp.hkFteCount inp.hkOpexCents minFte minOpex
  let minTerm := if reformActive then 0 else aircraftPre2024MinLeaseMonths
  let leaseEligible :=
    if reformActive then true
    else inp.leaseType == .operatingDryLease && decide (inp.leaseTermMonths ≥ minTerm)
  let eligible := regimeInForce && inp.electionMade && subMet && leaseEligible
  let appliedRate := if eligible then halfRateBps else standardCorpRateBps
  let grandfathered :=
    !reformActive || (inp.acquiredBeforeYa2023_24 && inp.usedBeforeYa2023_24)
  let base20 :=
    eligible && inp.leaseType == .operatingDryLease && grandfathered &&
      !inp.electedActualBasis && !inp.connectedForeignAllowance
  let capex :=
    if eligible && reformActive && inp.leaseType != .fundingLease && !base20 then
      inp.acquisitionCostCents - Nat.min inp.acquisitionCostCents inp.priorNotionalAllowanceCents
    else 0
  let basisMode :=
    if !eligible then "standard_16_5pct"
    else if base20 then "legacy_20pct_tax_base"
    else if inp.leaseType == .fundingLease then "actual_funding_lease_net_finance"
    else if reformActive then "actual_100pct_capex_deduction"
    else "actual_no_capex_deduction"
  let assessable :=
    if base20 then (inp.netLeasePaymentsCents * taxBasePct) / 100
    else inp.netLeasePaymentsCents - Nat.min inp.netLeasePaymentsCents capex
  let headlineRate :=
    if base20 then (appliedRate * taxBasePct) / 100
    else appliedRate
  let taxPayable := (assessable * appliedRate) / bpsDenominator
  let stdAssessable := inp.netLeasePaymentsCents - Nat.min inp.netLeasePaymentsCents capex
  let stdTax := (stdAssessable * standardCorpRateBps) / bpsDenominator
  {
    regimeInForce := regimeInForce
    reform2024Active := reformActive
    minLeaseTermMonths := minTerm
    leaseTypeEligible := leaseEligible
    substanceFloorApplies := reformActive
    minFteRequired := minFte
    minOpexRequired := minOpex
    substanceMet := subMet
    concessionEligible := eligible
    taxBase20PctApplies := base20
    taxBasisMode := basisMode
    appliedRateBps := appliedRate
    headlineEffectiveRateBps := headlineRate
    capexDeductionCents := capex
    assessableProfitsCents := assessable
    taxPayableCents := taxPayable
    standardBaselineTaxCents := stdTax
    taxSavingCents := stdTax - taxPayable
  }

structure ShipLessorInput where
  yaStart : Nat
  leaseType : ShipLeaseType
  netLeasePaymentsCents : Nat
  acquisitionCostCents : Nat
  hkFteCount : Nat
  hkOpexCents : Nat
  electionMade : Bool
  elect15PctRate : Bool
  priorS14r2Years : Nat
  disposalConsiderationCents : Nat
  s14r2CompletedMonths : Nat
  s14raCompletedMonths : Nat
  priorDaGrantedCents : Nat
  deriving Repr, DecidableEq

structure ShipLessorResult where
  regimeInForce : Bool
  reform2026Active : Bool
  elect15PctApplied : Bool
  substanceFloorApplies : Bool
  minFteRequired : Nat
  minOpexRequired : Nat
  substanceMet : Bool
  concessionEligible : Bool
  taxBase20PctApplies : Bool
  appliedRateBps : Nat
  capexDeductionCents : Nat
  clawbackCapCents : Nat
  clawbackRawCents : Nat
  clawbackCents : Nat
  clawbackCapped : Bool
  assessableProfitsCents : Nat
  taxPayableCents : Nat
  standardBaselineTaxCents : Nat
  taxSavingCents : Nat
  deriving Repr, DecidableEq

def evalShipLessor (inp : ShipLessorInput) : ShipLessorResult :=
  let regimeInForce := decide (inp.yaStart ≥ shipFirstYear)
  let reformActive := decide (inp.yaStart ≥ ship2026ReformYear)
  let elect15Applied := reformActive && inp.elect15PctRate
  let minFte := shipLessorMinFteReq inp.yaStart inp.elect15PctRate
  let minOpex := shipLessorMinOpexReq inp.yaStart inp.elect15PctRate
  let subMet := substanceMet inp.hkFteCount inp.hkOpexCents minFte minOpex
  let eligible := regimeInForce && inp.electionMade && subMet
  let appliedRate :=
    if !eligible then standardCorpRateBps
    else if elect15Applied then elective15RateBps
    else zeroRateBps
  let base20 := eligible && inp.leaseType == .operatingLease && !reformActive
  let capex :=
    if eligible && reformActive && inp.leaseType == .operatingLease then
      reducingBalanceWdv inp.acquisitionCostCents inp.priorS14r2Years
    else 0
  let clawCap := capex + inp.priorDaGrantedCents
  let totalMonths := inp.s14r2CompletedMonths + inp.s14raCompletedMonths
  let clawRaw :=
    if reformActive && inp.disposalConsiderationCents > 0 && totalMonths > 0 then
      (inp.disposalConsiderationCents * inp.s14raCompletedMonths) / totalMonths
    else 0
  let claw := Nat.min clawRaw clawCap
  let grossWithClaw := inp.netLeasePaymentsCents + claw
  let assessable :=
    if base20 then (inp.netLeasePaymentsCents * taxBasePct) / 100
    else grossWithClaw - Nat.min grossWithClaw capex
  let taxPayable := (assessable * appliedRate) / bpsDenominator
  let stdAssessable := grossWithClaw - Nat.min grossWithClaw capex
  let stdTax := (stdAssessable * standardCorpRateBps) / bpsDenominator
  {
    regimeInForce := regimeInForce
    reform2026Active := reformActive
    elect15PctApplied := elect15Applied
    substanceFloorApplies := regimeInForce
    minFteRequired := minFte
    minOpexRequired := minOpex
    substanceMet := subMet
    concessionEligible := eligible
    taxBase20PctApplies := base20
    appliedRateBps := appliedRate
    capexDeductionCents := capex
    clawbackCapCents := clawCap
    clawbackRawCents := clawRaw
    clawbackCents := claw
    clawbackCapped := decide (clawRaw > clawCap)
    assessableProfitsCents := assessable
    taxPayableCents := taxPayable
    standardBaselineTaxCents := stdTax
    taxSavingCents := stdTax - taxPayable
  }

structure LeasingManagerInput where
  yaStart : Nat
  assetClass : AssetClass
  managementProfitsCents : Nat
  hkFteCount : Nat
  hkOpexCents : Nat
  electionMade : Bool
  isAssociatedLessor : Bool
  elect15PctRate : Bool
  safeHarbourPassed : Bool
  deriving Repr, DecidableEq

structure LeasingManagerResult where
  regimeInForce : Bool
  elect15PctApplied : Bool
  substanceFloorApplies : Bool
  minFteRequired : Nat
  minOpexRequired : Nat
  substanceMet : Bool
  concessionEligible : Bool
  concessionaryRateBps : Nat
  appliedRateBps : Nat
  taxPayableCents : Nat
  standardBaselineTaxCents : Nat
  taxSavingCents : Nat
  deriving Repr, DecidableEq

def evalLeasingManager (inp : LeasingManagerInput) : LeasingManagerResult :=
  let (regimeInForce, elect15Applied, floorApplies, minFte, minOpex, concRate) :=
    match inp.assetClass with
    | .aircraft =>
      let inForce := decide (inp.yaStart ≥ aircraftFirstYear)
      let reform := decide (inp.yaStart ≥ aircraft2024ReformYear)
      let fte := if reform then aircraftManagerMinFte else 0
      let opex := if reform then aircraftManagerMinOpexCents else 0
      (inForce, false, reform, fte, opex, halfRateBps)
    | .ship =>
      let inForce := decide (inp.yaStart ≥ shipFirstYear)
      let reform := decide (inp.yaStart ≥ ship2026ReformYear)
      let e15 := reform && inp.elect15PctRate
      let stdShipRate := if inp.isAssociatedLessor then zeroRateBps else halfRateBps
      if !inForce then (false, false, false, 0, 0, stdShipRate)
      else if e15 then (true, true, true, shipManager15MinFte, shipManager15MinOpexCents, elective15RateBps)
      else (true, false, true, shipManagerStdMinFte, shipManagerStdMinOpexCents, stdShipRate)
  let subMet := substanceMet inp.hkFteCount inp.hkOpexCents minFte minOpex
  let eligible := regimeInForce && inp.electionMade && subMet && inp.safeHarbourPassed
  let appliedRate := if eligible then concRate else standardCorpRateBps
  let taxPayable := (inp.managementProfitsCents * appliedRate) / bpsDenominator
  let stdTax := (inp.managementProfitsCents * standardCorpRateBps) / bpsDenominator
  {
    regimeInForce := regimeInForce
    elect15PctApplied := elect15Applied
    substanceFloorApplies := floorApplies
    minFteRequired := minFte
    minOpexRequired := minOpex
    substanceMet := subMet
    concessionEligible := eligible
    concessionaryRateBps := concRate
    appliedRateBps := appliedRate
    taxPayableCents := taxPayable
    standardBaselineTaxCents := stdTax
    taxSavingCents := stdTax - taxPayable
  }

def ratioGe75 (q t : Nat) : Bool :=
  decide (0 < t) && decide (safeHarbourDen * q ≥ safeHarbourNum * t)

def avg2Ge75 (q0 t0 q1 t1 : Nat) : Bool :=
  decide (0 < t0) && decide (0 < t1) &&
    decide (safeHarbourDen * (q0 * t1 + q1 * t0) ≥ 2 * safeHarbourNum * t0 * t1)

def avg3Ge75 (q0 t0 q1 t1 q2 t2 : Nat) : Bool :=
  decide (0 < t0) && decide (0 < t1) && decide (0 < t2) &&
    decide (safeHarbourDen * (q0 * t1 * t2 + q1 * t0 * t2 + q2 * t0 * t1) ≥
      3 * safeHarbourNum * t0 * t1 * t2)

def ratioBpsFloor (q t : Nat) : Nat :=
  if t == 0 then 0 else (q * bpsDenominator) / t

structure SafeHarbourInput where
  assetClass : AssetClass
  yearsInHkBusiness : Nat
  qp0 : Nat
  tp0 : Nat
  qa0 : Nat
  ta0 : Nat
  qp1 : Nat
  tp1 : Nat
  qa1 : Nat
  ta1 : Nat
  qp2 : Nat
  tp2 : Nat
  qa2 : Nat
  ta2 : Nat
  deriving Repr, DecidableEq

structure SafeHarbourResult where
  y0ProfitsBpsFloor : Nat
  y0AssetsBpsFloor : Nat
  oneYearProfitsMet : Bool
  oneYearAssetsMet : Bool
  oneYearPassed : Bool
  multiYearProfitsMet : Bool
  multiYearAssetsMet : Bool
  multiYearPassed : Bool
  overallPassed : Bool
  qualifyingTrack : String
  deriving Repr, DecidableEq

def evalSafeHarbour (inp : SafeHarbourInput) : SafeHarbourResult :=
  let y0p := ratioGe75 inp.qp0 inp.tp0
  let y0a := ratioGe75 inp.qa0 inp.ta0
  let oneYr := y0p && y0a
  let (mp, ma) :=
    if inp.yearsInHkBusiness == 1 then (false, false)
    else if inp.yearsInHkBusiness == 2 then
      (avg2Ge75 inp.qp0 inp.tp0 inp.qp1 inp.tp1, avg2Ge75 inp.qa0 inp.ta0 inp.qa1 inp.ta1)
    else
      (avg3Ge75 inp.qp0 inp.tp0 inp.qp1 inp.tp1 inp.qp2 inp.tp2,
       avg3Ge75 inp.qa0 inp.ta0 inp.qa1 inp.ta1 inp.qa2 inp.ta2)
  let multiYr := mp && ma
  let overall := oneYr || multiYr
  let track :=
    if oneYr then "one_year_safe_harbour"
    else if multiYr && inp.yearsInHkBusiness == 2 then "two_year_average_safe_harbour"
    else if multiYr && inp.yearsInHkBusiness == 3 then "three_year_average_safe_harbour"
    else "failed_safe_harbour_needs_cir_determination"
  {
    y0ProfitsBpsFloor := ratioBpsFloor inp.qp0 inp.tp0
    y0AssetsBpsFloor := ratioBpsFloor inp.qa0 inp.ta0
    oneYearProfitsMet := y0p
    oneYearAssetsMet := y0a
    oneYearPassed := oneYr
    multiYearProfitsMet := mp
    multiYearAssetsMet := ma
    multiYearPassed := multiYr
    overallPassed := overall
    qualifyingTrack := track
  }

/-! ## Universal Kernel-Checked Theorems -/

private theorem nat_div_le_of_le_mul {a b k : Nat} (h : a ≤ b * k) : a / k ≤ b := by
  by_cases hk : k = 0
  · subst hk
    simp at h ⊢
  · exact Nat.div_le_of_le_mul (by rwa [Nat.mul_comm])

theorem aircraft_lessor_concession_le_standard (inp : AircraftLessorInput) :
    (evalAircraftLessor inp).taxPayableCents ≤ (evalAircraftLessor inp).standardBaselineTaxCents := by
  unfold evalAircraftLessor
  dsimp only
  apply Nat.div_le_div_right
  cases hE : (decide (inp.yaStart ≥ aircraftFirstYear) && inp.electionMade &&
      substanceMet inp.hkFteCount inp.hkOpexCents (aircraftLessorMinFteReq inp.yaStart)
        (aircraftLessorMinOpexReq inp.yaStart) &&
      (if decide (inp.yaStart ≥ aircraft2024ReformYear) then true
       else inp.leaseType == .operatingDryLease &&
         decide (inp.leaseTermMonths ≥
           if decide (inp.yaStart ≥ aircraft2024ReformYear) then 0
           else aircraftPre2024MinLeaseMonths))) <;>
    simp only [Bool.false_and, Bool.true_and, Bool.false_eq_true, ↓reduceIte,
      Nat.min_zero, Nat.sub_zero]
  · exact Nat.le_refl _
  · cases hB : (inp.leaseType == .operatingDryLease &&
        (!decide (inp.yaStart ≥ aircraft2024ReformYear) ||
          (inp.acquiredBeforeYa2023_24 && inp.usedBeforeYa2023_24)) &&
        !inp.electedActualBasis && !inp.connectedForeignAllowance) <;>
      simp only [Bool.false_eq_true, ↓reduceIte, Bool.not_true, Bool.not_false,
        Bool.and_false, Bool.and_true, Nat.min_zero, Nat.sub_zero]
    · exact Nat.mul_le_mul_left _ (by decide)
    · have h1 : (inp.netLeasePaymentsCents * taxBasePct) / 100 ≤ inp.netLeasePaymentsCents :=
        nat_div_le_of_le_mul (by unfold taxBasePct; omega)
      exact Nat.le_trans (Nat.mul_le_mul_right halfRateBps h1)
        (Nat.mul_le_mul_left inp.netLeasePaymentsCents (by decide))

theorem aircraft_20pct_base_effective_rate_165 (inp : AircraftLessorInput)
    (h : (evalAircraftLessor inp).taxBase20PctApplies = true) :
    (evalAircraftLessor inp).appliedRateBps = halfRateBps ∧
    (evalAircraftLessor inp).assessableProfitsCents = (inp.netLeasePaymentsCents * taxBasePct) / 100 ∧
    (evalAircraftLessor inp).headlineEffectiveRateBps = 165 ∧
    (evalAircraftLessor inp).taxPayableCents ≤ (inp.netLeasePaymentsCents * 165) / bpsDenominator := by
  unfold evalAircraftLessor at h ⊢
  dsimp only at h ⊢
  have h_elig :
      ((decide (inp.yaStart ≥ aircraftFirstYear) && inp.electionMade &&
        substanceMet inp.hkFteCount inp.hkOpexCents (aircraftLessorMinFteReq inp.yaStart)
          (aircraftLessorMinOpexReq inp.yaStart)) &&
        (if decide (inp.yaStart ≥ aircraft2024ReformYear) = true then true
         else inp.leaseType == .operatingDryLease &&
           decide (inp.leaseTermMonths ≥
             if decide (inp.yaStart ≥ aircraft2024ReformYear) = true then 0
             else aircraftPre2024MinLeaseMonths))) = true := by
    simp only [Bool.and_eq_true] at h
    exact by simpa [Bool.and_eq_true] using h.1.1.1.1
  refine ⟨by rw [h_elig]; rfl, by rw [h]; rfl, ?_, ?_⟩
  · rw [h, h_elig]; decide
  · rw [h, h_elig]
    apply Nat.div_le_div_right
    simp only [↓reduceIte, Bool.true_and, Bool.not_true, Bool.and_false,
      Bool.false_eq_true, Nat.min_zero, Nat.sub_zero]
    unfold taxBasePct halfRateBps
    omega

theorem aircraft_substance_gate_monotone (fte1 fte2 opex1 opex2 minFte minOpex : Nat)
    (hf : fte1 ≤ fte2) (ho : opex1 ≤ opex2)
    (h : substanceMet fte1 opex1 minFte minOpex = true) :
    substanceMet fte2 opex2 minFte minOpex = true := by
  unfold substanceMet at h ⊢
  simp only [Bool.and_eq_true, decide_eq_true_eq] at h ⊢
  omega

theorem ship_lessor_funding_never_20pct_base (inp : ShipLessorInput)
    (h : inp.leaseType = .fundingLease) :
    (evalShipLessor inp).taxBase20PctApplies = false ∧
    (evalShipLessor inp).capexDeductionCents = 0 := by
  unfold evalShipLessor
  simp [h]

theorem ship_lessor_zero_rate_tax_zero (inp : ShipLessorInput)
    (hElig : (evalShipLessor inp).concessionEligible = true)
    (hNo15 : (evalShipLessor inp).elect15PctApplied = false) :
    (evalShipLessor inp).appliedRateBps = 0 ∧
    (evalShipLessor inp).taxPayableCents = 0 := by
  unfold evalShipLessor at hElig hNo15 ⊢
  dsimp only at hElig hNo15 ⊢
  simp [hElig, hNo15, zeroRateBps]

theorem ship_lessor_clawback_bounded (inp : ShipLessorInput) :
    (evalShipLessor inp).clawbackCents ≤
      (evalShipLessor inp).capexDeductionCents + inp.priorDaGrantedCents := by
  unfold evalShipLessor
  dsimp only
  exact Nat.min_le_right _ _

theorem ship_lessor_15pct_halves_opex_floor (yaStart : Nat) (h : yaStart ≥ ship2026ReformYear) :
    shipLessorMinOpexReq yaStart true * 2 = shipLessorMinOpexReq yaStart false ∧
    shipLessorMinFteReq yaStart true ≤ shipLessorMinFteReq yaStart false := by
  unfold ship2026ReformYear at h
  unfold shipLessorMinOpexReq shipLessorMinFteReq ship2026ReformYear shipFirstYear
    shipLessor15MinOpexCents shipLessorZeroMinOpexCents
    shipLessor15MinFte shipLessorZeroMinFte
  have hge : ¬ (yaStart < 2020) := by omega
  simp [hge, h]

theorem leasing_manager_rate_le_standard (inp : LeasingManagerInput) :
    (evalLeasingManager inp).appliedRateBps ≤ standardCorpRateBps ∧
    (evalLeasingManager inp).taxPayableCents ≤ (evalLeasingManager inp).standardBaselineTaxCents := by
  have hr : (evalLeasingManager inp).appliedRateBps ≤ standardCorpRateBps := by
    unfold evalLeasingManager
    cases inp.assetClass
    · dsimp only
      by_cases h23 : decide (inp.yaStart ≥ aircraft2024ReformYear) = true
      · simp only [h23, ↓reduceIte]
        split <;> decide
      · have h23f : decide (inp.yaStart ≥ aircraft2024ReformYear) = false :=
          Bool.eq_false_iff.mpr h23
        simp only [h23f, Bool.false_eq_true, ↓reduceIte]
        split <;> decide
    · dsimp only
      split
      · dsimp only
        split <;> (cases inp.isAssociatedLessor <;> decide)
      · split
        · dsimp only
          split <;> decide
        · dsimp only
          split <;> (cases inp.isAssociatedLessor <;> decide)
  refine ⟨hr, ?_⟩
  unfold evalLeasingManager at hr ⊢
  exact Nat.div_le_div_right (Nat.mul_le_mul_left inp.managementProfitsCents hr)

theorem leasing_manager_ship_assoc_zero_nonassoc_825 (inp : LeasingManagerInput)
    (hClass : inp.assetClass = .ship)
    (hElig : (evalLeasingManager inp).concessionEligible = true)
    (hNo15 : (evalLeasingManager inp).elect15PctApplied = false) :
    (evalLeasingManager inp).appliedRateBps =
      if inp.isAssociatedLessor then zeroRateBps else halfRateBps := by
  unfold evalLeasingManager at hElig hNo15 ⊢
  simp only [hClass] at hElig hNo15 ⊢
  by_cases hIn : decide (inp.yaStart ≥ shipFirstYear) = true
  · by_cases hE15 : (decide (inp.yaStart ≥ ship2026ReformYear) && inp.elect15PctRate) = true
    · simp [hIn, hE15] at hNo15
    · have hE15F : (decide (inp.yaStart ≥ ship2026ReformYear) && inp.elect15PctRate) = false :=
        Bool.eq_false_iff.mpr hE15
      simp only [hIn, hE15F, Bool.not_true, Bool.false_eq_true, ↓reduceIte] at hElig ⊢
      rw [hElig]
      rfl
  · have hInF : decide (inp.yaStart ≥ shipFirstYear) = false :=
      Bool.eq_false_iff.mpr hIn
    simp [hInF] at hElig

theorem safe_harbour_ratio_ge_75_monotone (q1 q2 t : Nat) (hq : q1 ≤ q2)
    (h : ratioGe75 q1 t = true) : ratioGe75 q2 t = true := by
  unfold ratioGe75 at h ⊢
  simp only [Bool.and_eq_true, decide_eq_true_eq] at h ⊢
  exact ⟨h.1, Nat.le_trans h.2 (Nat.mul_le_mul_left safeHarbourDen hq)⟩

theorem safe_harbour_one_year_implies_overall (inp : SafeHarbourInput)
    (h : (evalSafeHarbour inp).oneYearPassed = true) :
    (evalSafeHarbour inp).overallPassed = true ∧
    (evalSafeHarbour inp).qualifyingTrack = "one_year_safe_harbour" := by
  unfold evalSafeHarbour at h ⊢
  dsimp only at h ⊢
  simp [h]

theorem safe_harbour_75pct_threshold_iff (q t : Nat) :
    ratioGe75 q t = true ↔ 0 < t ∧ safeHarbourDen * q ≥ safeHarbourNum * t := by
  unfold ratioGe75
  simp only [Bool.and_eq_true, decide_eq_true_eq]

/-! ## Strict Canonical CLI Parser & JSON Output -/

def leasingLeanTheorems (mode : String) : List String :=
  match mode with
  | "aircraft_lessor" => [
      "HKRules.Rules.IRD.AircraftShipLeasing.aircraft_lessor_concession_le_standard",
      "HKRules.Rules.IRD.AircraftShipLeasing.aircraft_20pct_base_effective_rate_165",
      "HKRules.Rules.IRD.AircraftShipLeasing.aircraft_substance_gate_monotone"
    ]
  | "ship_lessor" => [
      "HKRules.Rules.IRD.AircraftShipLeasing.ship_lessor_funding_never_20pct_base",
      "HKRules.Rules.IRD.AircraftShipLeasing.ship_lessor_zero_rate_tax_zero",
      "HKRules.Rules.IRD.AircraftShipLeasing.ship_lessor_clawback_bounded",
      "HKRules.Rules.IRD.AircraftShipLeasing.ship_lessor_15pct_halves_opex_floor"
    ]
  | "leasing_manager" => [
      "HKRules.Rules.IRD.AircraftShipLeasing.leasing_manager_rate_le_standard",
      "HKRules.Rules.IRD.AircraftShipLeasing.leasing_manager_ship_assoc_zero_nonassoc_825",
      "HKRules.Rules.IRD.AircraftShipLeasing.aircraft_substance_gate_monotone"
    ]
  | _ => [
      "HKRules.Rules.IRD.AircraftShipLeasing.safe_harbour_ratio_ge_75_monotone",
      "HKRules.Rules.IRD.AircraftShipLeasing.safe_harbour_one_year_implies_overall",
      "HKRules.Rules.IRD.AircraftShipLeasing.safe_harbour_75pct_threshold_iff"
    ]

private def isAsciiDigit (c : Char) : Bool :=
  c.val.toNat ≥ 48 && c.val.toNat ≤ 57

private def parseStrictNat (label s : String) (lo hi : Nat) : Except String Nat :=
  if s.isEmpty || !(s.all isAsciiDigit) then
    .error s!"Invalid non-negative integer for {label}: {s}"
  else
    match s.toNat? with
    | none => .error s!"Invalid integer for {label}: {s}"
    | some n =>
      if n < lo || n > hi then
        .error s!"{label} must be between {lo} and {hi}"
      else
        .ok n

private def parseStrictBool (label s : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"Invalid boolean for {label}: {s}"

private def parseCanonicalIso (label s : String) : Except String YMD :=
  if s.length != 10 then
    .error s!"{label} must be canonical ISO YYYY-MM-DD"
  else
    match s.splitOn "-" with
    | [yStr, mStr, dStr] =>
      if yStr.length == 4 && mStr.length == 2 && dStr.length == 2 &&
          yStr.all isAsciiDigit && mStr.all isAsciiDigit && dStr.all isAsciiDigit then
        match parseISO s with
        | some d =>
          if d.toISO == s then .ok d
          else .error s!"{label} must be canonical ISO YYYY-MM-DD"
        | none => .error s!"Invalid calendar date for {label}: {s}"
      else
        .error s!"{label} must be canonical ISO YYYY-MM-DD"
    | _ => .error s!"{label} must be canonical ISO YYYY-MM-DD"

def evalLeasingCli (args : List String) : Except String String :=
  match args with
  | "aircraft_lessor" :: govS :: yaS :: leaseS :: netS :: acqS :: fteS :: opexS ::
      elecS :: acqPreS :: usedPreS :: elecActS :: termS :: connS :: notAllowS :: [] => do
    let gov ← parseCanonicalIso "governing_date" govS
    let ya ← parseStrictNat "year_of_assessment_start" yaS 2016 2100
    let leaseType ← match parseAircraftLeaseType? leaseS with
      | some lt => .ok lt
      | none => .error s!"Invalid aircraft lease_type: {leaseS}"
    let inp : AircraftLessorInput := {
      yaStart := ya
      leaseType := leaseType
      netLeasePaymentsCents := ← parseStrictNat "net_lease_payments_cents" netS 0 maxCentsBound
      acquisitionCostCents := ← parseStrictNat "acquisition_cost_cents" acqS 0 maxCentsBound
      hkFteCount := ← parseStrictNat "hk_fte_count" fteS 0 100000
      hkOpexCents := ← parseStrictNat "hk_opex_cents" opexS 0 maxCentsBound
      electionMade := ← parseStrictBool "election_made" elecS
      acquiredBeforeYa2023_24 := ← parseStrictBool "acquired_before_ya_2023_24" acqPreS
      usedBeforeYa2023_24 := ← parseStrictBool "used_in_qualifying_before_ya_2023_24" usedPreS
      electedActualBasis := ← parseStrictBool "elected_actual_basis" elecActS
      leaseTermMonths := ← parseStrictNat "lease_term_months" termS 0 1200
      connectedForeignAllowance := ← parseStrictBool "connected_foreign_allowance" connS
      priorNotionalAllowanceCents := ← parseStrictNat "prior_notional_allowance_cents" notAllowS 0 maxCentsBound
    }
    let r := evalAircraftLessor inp
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr "ird.cap112.aircraft_ship_leasing_concessions"),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("mode", jStr "aircraft_lessor"),
      ("governing_date", jStr gov.toISO),
      ("year_of_assessment_start", jNat ya),
      ("statutory_basis", jStr "Cap. 112 ss. 14G-14I, 14IA-14IF & Sch. 17F"),
      ("enacting_ordinances", jArr [
        jStr "Ord. No. 9 of 2017 (gazetted 2017-07-07)",
        jStr "Ord. No. 5 of 2024 (gazetted 2024-03-01)"
      ]),
      ("regime_in_force", jBool r.regimeInForce),
      ("reform_2024_active", jBool r.reform2024Active),
      ("lease_type", jStr leaseType.toSlug),
      ("min_lease_term_months_required", jNat r.minLeaseTermMonths),
      ("lease_type_eligible", jBool r.leaseTypeEligible),
      ("substance_floor_applies", jBool r.substanceFloorApplies),
      ("min_fte_required", jNat r.minFteRequired),
      ("min_opex_cents_required", jNat r.minOpexRequired),
      ("substance_met", jBool r.substanceMet),
      ("concession_eligible", jBool r.concessionEligible),
      ("tax_base_20pct_applies", jBool r.taxBase20PctApplies),
      ("tax_basis_mode", jStr r.taxBasisMode),
      ("applied_rate_bps", jNat r.appliedRateBps),
      ("headline_effective_rate_bps", jNat r.headlineEffectiveRateBps),
      ("capex_deduction_cents", jNat r.capexDeductionCents),
      ("assessable_profits_cents", jNat r.assessableProfitsCents),
      ("tax_payable_cents", jNat r.taxPayableCents),
      ("standard_baseline_tax_cents", jNat r.standardBaselineTaxCents),
      ("tax_saving_cents", jNat r.taxSavingCents),
      ("lean_theorems", jArr ((leasingLeanTheorems "aircraft_lessor").map jStr))
    ]
  | "ship_lessor" :: govS :: yaS :: leaseS :: netS :: acqS :: fteS :: opexS ::
      elecS :: e15S :: priorYrsS :: dispS :: mR2S :: mRAS :: priorDaS :: [] => do
    let gov ← parseCanonicalIso "governing_date" govS
    let ya ← parseStrictNat "year_of_assessment_start" yaS 2016 2100
    let leaseType ← match parseShipLeaseType? leaseS with
      | some lt => .ok lt
      | none => .error s!"Invalid ship lease_type: {leaseS}"
    let inp : ShipLessorInput := {
      yaStart := ya
      leaseType := leaseType
      netLeasePaymentsCents := ← parseStrictNat "net_lease_payments_cents" netS 0 maxCentsBound
      acquisitionCostCents := ← parseStrictNat "acquisition_cost_cents" acqS 0 maxCentsBound
      hkFteCount := ← parseStrictNat "hk_fte_count" fteS 0 100000
      hkOpexCents := ← parseStrictNat "hk_opex_cents" opexS 0 maxCentsBound
      electionMade := ← parseStrictBool "election_made" elecS
      elect15PctRate := ← parseStrictBool "elect_15pct_rate" e15S
      priorS14r2Years := ← parseStrictNat "prior_s14r2_years" priorYrsS 0 50
      disposalConsiderationCents := ← parseStrictNat "disposal_consideration_cents" dispS 0 maxCentsBound
      s14r2CompletedMonths := ← parseStrictNat "s14r2_completed_months" mR2S 0 1200
      s14raCompletedMonths := ← parseStrictNat "s14ra_completed_months" mRAS 0 1200
      priorDaGrantedCents := ← parseStrictNat "prior_da_granted_cents" priorDaS 0 maxCentsBound
    }
    let r := evalShipLessor inp
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr "ird.cap112.aircraft_ship_leasing_concessions"),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("mode", jStr "ship_lessor"),
      ("governing_date", jStr gov.toISO),
      ("year_of_assessment_start", jNat ya),
      ("statutory_basis", jStr "Cap. 112 ss. 14O-14S, 14PA & 14RA-14RH & Sch. 17FA"),
      ("enacting_ordinances", jArr [
        jStr "Ord. No. 5 of 2020 (effective 2020-04-01)",
        jStr "Ord. No. 15 of 2026 (gazetted 2026-12-04)"
      ]),
      ("regime_in_force", jBool r.regimeInForce),
      ("reform_2026_active", jBool r.reform2026Active),
      ("elect_15pct_applied", jBool r.elect15PctApplied),
      ("lease_type", jStr leaseType.toSlug),
      ("substance_floor_applies", jBool r.substanceFloorApplies),
      ("min_fte_required", jNat r.minFteRequired),
      ("min_opex_cents_required", jNat r.minOpexRequired),
      ("substance_met", jBool r.substanceMet),
      ("concession_eligible", jBool r.concessionEligible),
      ("tax_base_20pct_applies", jBool r.taxBase20PctApplies),
      ("applied_rate_bps", jNat r.appliedRateBps),
      ("capex_deduction_cents", jNat r.capexDeductionCents),
      ("disposal_clawback_cap_cents", jNat r.clawbackCapCents),
      ("disposal_clawback_raw_cents", jNat r.clawbackRawCents),
      ("disposal_clawback_cents", jNat r.clawbackCents),
      ("disposal_clawback_capped", jBool r.clawbackCapped),
      ("assessable_profits_cents", jNat r.assessableProfitsCents),
      ("tax_payable_cents", jNat r.taxPayableCents),
      ("standard_baseline_tax_cents", jNat r.standardBaselineTaxCents),
      ("tax_saving_cents", jNat r.taxSavingCents),
      ("lean_theorems", jArr ((leasingLeanTheorems "ship_lessor").map jStr))
    ]
  | "leasing_manager" :: govS :: yaS :: assetS :: profS :: fteS :: opexS ::
      elecS :: assocS :: e15S :: shS :: [] => do
    let gov ← parseCanonicalIso "governing_date" govS
    let ya ← parseStrictNat "year_of_assessment_start" yaS 2016 2100
    let assetClass ← match parseAssetClass? assetS with
      | some ac => .ok ac
      | none => .error s!"Invalid asset_class: {assetS}"
    let inp : LeasingManagerInput := {
      yaStart := ya
      assetClass := assetClass
      managementProfitsCents := ← parseStrictNat "management_profits_cents" profS 0 maxCentsBound
      hkFteCount := ← parseStrictNat "hk_fte_count" fteS 0 100000
      hkOpexCents := ← parseStrictNat "hk_opex_cents" opexS 0 maxCentsBound
      electionMade := ← parseStrictBool "election_made" elecS
      isAssociatedLessor := ← parseStrictBool "is_associated_lessor" assocS
      elect15PctRate := ← parseStrictBool "elect_15pct_rate" e15S
      safeHarbourPassed := ← parseStrictBool "safe_harbour_passed" shS
    }
    let r := evalLeasingManager inp
    let basis := match assetClass with
      | .aircraft => "Cap. 112 s. 14J & Sch. 17F"
      | .ship => "Cap. 112 s. 14T & Sch. 17FA"
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr "ird.cap112.aircraft_ship_leasing_concessions"),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("mode", jStr "leasing_manager"),
      ("governing_date", jStr gov.toISO),
      ("year_of_assessment_start", jNat ya),
      ("asset_class", jStr assetClass.toSlug),
      ("statutory_basis", jStr basis),
      ("regime_in_force", jBool r.regimeInForce),
      ("elect_15pct_applied", jBool r.elect15PctApplied),
      ("is_associated_lessor", jBool inp.isAssociatedLessor),
      ("substance_floor_applies", jBool r.substanceFloorApplies),
      ("min_fte_required", jNat r.minFteRequired),
      ("min_opex_cents_required", jNat r.minOpexRequired),
      ("substance_met", jBool r.substanceMet),
      ("safe_harbour_passed", jBool inp.safeHarbourPassed),
      ("concession_eligible", jBool r.concessionEligible),
      ("concessionary_rate_bps", jNat r.concessionaryRateBps),
      ("applied_rate_bps", jNat r.appliedRateBps),
      ("tax_payable_cents", jNat r.taxPayableCents),
      ("standard_baseline_tax_cents", jNat r.standardBaselineTaxCents),
      ("tax_saving_cents", jNat r.taxSavingCents),
      ("lean_theorems", jArr ((leasingLeanTheorems "leasing_manager").map jStr))
    ]
  | "manager_safe_harbour" :: govS :: assetS :: yrsS ::
      qp0S :: tp0S :: qa0S :: ta0S ::
      qp1S :: tp1S :: qa1S :: ta1S ::
      qp2S :: tp2S :: qa2S :: ta2S :: [] => do
    let gov ← parseCanonicalIso "governing_date" govS
    let assetClass ← match parseAssetClass? assetS with
      | some ac => .ok ac
      | none => .error s!"Invalid asset_class: {assetS}"
    let yrs ← parseStrictNat "years_in_hk_business" yrsS 1 3
    let inp : SafeHarbourInput := {
      assetClass := assetClass
      yearsInHkBusiness := yrs
      qp0 := ← parseStrictNat "qualifying_profits_y0_cents" qp0S 0 maxCentsBound
      tp0 := ← parseStrictNat "total_profits_y0_cents" tp0S 0 maxCentsBound
      qa0 := ← parseStrictNat "qualifying_assets_y0_cents" qa0S 0 maxCentsBound
      ta0 := ← parseStrictNat "total_assets_y0_cents" ta0S 0 maxCentsBound
      qp1 := ← parseStrictNat "qualifying_profits_y1_cents" qp1S 0 maxCentsBound
      tp1 := ← parseStrictNat "total_profits_y1_cents" tp1S 0 maxCentsBound
      qa1 := ← parseStrictNat "qualifying_assets_y1_cents" qa1S 0 maxCentsBound
      ta1 := ← parseStrictNat "total_assets_y1_cents" ta1S 0 maxCentsBound
      qp2 := ← parseStrictNat "qualifying_profits_y2_cents" qp2S 0 maxCentsBound
      tp2 := ← parseStrictNat "total_profits_y2_cents" tp2S 0 maxCentsBound
      qa2 := ← parseStrictNat "qualifying_assets_y2_cents" qa2S 0 maxCentsBound
      ta2 := ← parseStrictNat "total_assets_y2_cents" ta2S 0 maxCentsBound
    }
    let r := evalSafeHarbour inp
    let (basis, cirSec) := match assetClass with
      | .aircraft => ("Cap. 112 s. 14K & Sch. 17F", "s. 14L")
      | .ship => ("Cap. 112 s. 14U & Sch. 17FA", "s. 14V")
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr "ird.cap112.aircraft_ship_leasing_concessions"),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("mode", jStr "manager_safe_harbour"),
      ("governing_date", jStr gov.toISO),
      ("asset_class", jStr assetClass.toSlug),
      ("statutory_basis", jStr basis),
      ("cir_determination_section", jStr cirSec),
      ("safe_harbour_threshold_pct", jNat safeHarbourPct),
      ("years_in_hk_business", jNat yrs),
      ("y0_profits_bps_floor", jNat r.y0ProfitsBpsFloor),
      ("y0_assets_bps_floor", jNat r.y0AssetsBpsFloor),
      ("one_year_profits_met", jBool r.oneYearProfitsMet),
      ("one_year_assets_met", jBool r.oneYearAssetsMet),
      ("one_year_safe_harbour_passed", jBool r.oneYearPassed),
      ("multi_year_profits_met", jBool r.multiYearProfitsMet),
      ("multi_year_assets_met", jBool r.multiYearAssetsMet),
      ("multi_year_safe_harbour_passed", jBool r.multiYearPassed),
      ("safe_harbour_passed", jBool r.overallPassed),
      ("qualifying_track", jStr r.qualifyingTrack),
      ("lean_theorems", jArr ((leasingLeanTheorems "manager_safe_harbour").map jStr))
    ]
  | _ => .error "Usage: hk-rules cap112-aircraft-ship-leasing <mode> <args...>"

private def runLeasingCli (args : List String) : IO UInt32 := do
  match evalLeasingCli args with
  | .ok out =>
    IO.println out
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap112-aircraft-ship-leasing", runLeasingCli)
]

end HKRules.Rules.IRD.AircraftShipLeasing
