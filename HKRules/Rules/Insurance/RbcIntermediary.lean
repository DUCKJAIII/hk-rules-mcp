/-
  HKRules.Rules.Insurance.RbcIntermediary
  Clean-room formalization of the Insurance Ordinance (Cap. 41),
  Insurance (Valuation and Capital) Rules (Cap. 41R, effective 2024-07-01),
  Insurance (Marine Insurers and Captive Insurers) Rules (Cap. 41U, effective 2024-07-01),
  and non-statutory IA Guideline GL24 (CPD; 5.0h e-learning cap permanently removed 2025-08-01),
  mirroring `hk_cap41_rbc_intermediary_eval` in `hk_rules_mcp/rules/cap41_rbc_intermediary_gates.py`:
  - Effective-date routing for Cap. 41R/41U commencement (`2024-07-01`)
  - Cap. 41 s. 8 / Cap. 41U paid-up share capital floors (`general`, `long_term`, `composite`, `statutory`, `captive`, `marine`)
  - Cap. 41R r. 5 PCA (>= 100%), MCA (`ceil(PCA * rbcMcaPcaRatioBps / 10000)`), HK$20M absolute floor,
    and Tier 2 cap (`floor(PCA * rbcTier2PcaCapBps / 10000)`)
  - Intermediary gates: s. 64ZY 36-month validity, s. 64ZX 45-day renewal continuation,
    IA GL24 15.0h CPD (5.0h e-learning cap before `2025-08-01`, uncapped eff. `2025-08-01`,
    3.0h ethics/regulations subset) in integer tenths
  - ss. 80-81 pecuniary penalty ceiling (`max(HK$10M, 3x profit gained or loss avoided)`)

  Every exported theorem is stated about `evalRbcIntermediary`, the function the
  `hk-rules cap41-rbc` CLI calls.
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.Insurance.RbcIntermediary

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-! ## Parameters -/

/-- Commencement date of Cap. 41R Risk-Based Capital regime and Cap. 41U. -/
def rbcCommencementDate : YMD := { year := 2024, month := 7, day := 1 }

/-- Effective date of revised IA GL24 permanently removing the 5.0h e-learning cap. -/
def gl24ElearningCapRemovalDate : YMD := { year := 2025, month := 8, day := 1 }

/-- Cap. 41 / Cap. 41U paid-up share capital floors in integer HK cents. -/
def paidUpGeneralCents : Nat := 1000000000
def paidUpLongTermCents : Nat := 1000000000
def paidUpCompositeCents : Nat := 2000000000
def paidUpStatutoryCents : Nat := 2000000000
def paidUpCaptiveCents : Nat := 200000000
def paidUpMarineCents : Nat := 200000000

/-- Cap. 41R r. 5(1) absolute capital-base floor and ratio bps parameters. -/
def rbcR5AbsoluteFloorCents : Nat := 2000000000
def rbcMcaPcaRatioBps : Nat := 5000
def rbcTier2PcaCapBps : Nat := 5000

/-- Intermediary statutory & GL24 CPD thresholds. -/
def intermediaryLicenceMaxMonths : Nat := 36
def intermediaryRenewalAdvanceDays : Nat := 45
def cpdAnnualMinTenths : Nat := 150
def cpdEthicsMinTenths : Nat := 30
def cpdElearningMaxTenthsPre202508 : Nat := 50

/-- Cap. 41 ss. 80-81 disciplinary pecuniary penalty ceiling parameters. -/
def penaltyFlatCapCents : Nat := 1000000000
def penaltyMultiplier : Nat := 3

/-- Input bounds matching the Python tool (`MAX_AMOUNT_CENTS`, `MAX_MONTHS`, `MAX_DAYS`, `MAX_CPD_TENTHS`). -/
def maxAmountCents : Nat := 1000000000000000
def maxMonths : Nat := 1200
def maxDays : Nat := 3650
def maxCpdTenths : Nat := 10000

/-! ## Types -/

inductive InsurerCategory where
  | general
  | longTerm
  | composite
  | statutory
  | captive
  | marine
  deriving Repr, DecidableEq

def InsurerCategory.toSlug : InsurerCategory → String
  | .general => "general"
  | .longTerm => "long_term"
  | .composite => "composite"
  | .statutory => "statutory"
  | .captive => "captive"
  | .marine => "marine"

def InsurerCategory.isCap41u : InsurerCategory → Bool
  | .captive => true
  | .marine => true
  | _ => false

def InsurerCategory.paidUpFloorCents : InsurerCategory → Nat
  | .general => paidUpGeneralCents
  | .longTerm => paidUpLongTermCents
  | .composite => paidUpCompositeCents
  | .statutory => paidUpStatutoryCents
  | .captive => paidUpCaptiveCents
  | .marine => paidUpMarineCents

structure RbcIntermediaryInput where
  assessmentDate : YMD
  insurerCategory : InsurerCategory
  paidUpCapitalCents : Nat := 0
  capitalBaseCents : Nat := 0
  pcaCents : Nat := 0
  tier2CapitalCents : Nat := 0
  licenceDurationMonths : Nat := 36
  renewalDaysBeforeExpiry : Nat := 45
  cpdNonElearningHoursTenths : Nat := 150
  cpdElearningHoursTenths : Nat := 0
  cpdEthicsHoursTenths : Nat := 30
  misconductAlleged : Bool := false
  profitOrLossAvoidedCents : Nat := 0
  deriving Repr, DecidableEq

structure RbcIntermediaryResult where
  assessmentDate : YMD
  insurerCategory : InsurerCategory
  rbcInForce : Bool
  rbcApplicable : Bool
  capitalRegime : String
  requiredPaidUpCapitalCents : Nat
  paidUpCapitalCompliant : Bool
  paidUpCapitalShortfallCents : Nat
  mcaCents : Nat
  rbcAbsoluteFloorCents : Nat
  requiredCapitalBaseCents : Nat
  pcaCompliant : Bool
  mcaCompliant : Bool
  rbcFloorCompliant : Bool
  pcaShortfallCents : Nat
  mcaShortfallCents : Nat
  rbcFloorShortfallCents : Nat
  rbcTier2CapCents : Nat
  rbcTier2Compliant : Bool
  rbcInterventionLevel : String
  insurerCapitalCompliant : Bool
  licenceValidityCompliant : Bool
  renewalContinuationS64zx : Bool
  cpdElearningCapApplies : Bool
  creditableElearningTenths : Nat
  creditableTotalCpdTenths : Nat
  cpdElearningWithinCap : Bool
  cpdTotalCompliant : Bool
  cpdEthicsCompliant : Bool
  cpdTotalShortfallTenths : Nat
  cpdEthicsShortfallTenths : Nat
  cpdCompliant : Bool
  intermediaryCompliant : Bool
  misconductAlleged : Bool
  threeTimesExceedsFlatCap : Bool
  misconductPenaltyCeilingCents : Nat
  overallCompliant : Bool
  deriving Repr, DecidableEq

/-! ## Validation & Evaluator -/

def RbcIntermediaryInput.firstError (inp : RbcIntermediaryInput) : Option String :=
  if maxAmountCents < inp.paidUpCapitalCents then
    some s!"Field 'paid_up_capital_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.capitalBaseCents then
    some s!"Field 'capital_base_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.pcaCents then
    some s!"Field 'pca_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.tier2CapitalCents then
    some s!"Field 'tier2_capital_cents' out of range (0..{maxAmountCents})."
  else if maxMonths < inp.licenceDurationMonths then
    some s!"Field 'licence_duration_months' out of range (0..{maxMonths})."
  else if maxDays < inp.renewalDaysBeforeExpiry then
    some s!"Field 'renewal_days_before_expiry' out of range (0..{maxDays})."
  else if maxCpdTenths < inp.cpdNonElearningHoursTenths then
    some s!"Field 'cpd_non_elearning_hours_tenths' out of range (0..{maxCpdTenths})."
  else if maxCpdTenths < inp.cpdElearningHoursTenths then
    some s!"Field 'cpd_elearning_hours_tenths' out of range (0..{maxCpdTenths})."
  else if maxCpdTenths < inp.cpdEthicsHoursTenths then
    some s!"Field 'cpd_ethics_hours_tenths' out of range (0..{maxCpdTenths})."
  else if inp.cpdNonElearningHoursTenths + inp.cpdElearningHoursTenths < inp.cpdEthicsHoursTenths then
    some "cpd_ethics_hours_tenths cannot exceed total submitted CPD hours (cpd_non_elearning_hours_tenths + cpd_elearning_hours_tenths)."
  else if maxAmountCents < inp.profitOrLossAvoidedCents then
    some s!"Field 'profit_or_loss_avoided_cents' out of range (0..{maxAmountCents})."
  else
    none

def RbcIntermediaryInput.receipt (inp : RbcIntermediaryInput) : RbcIntermediaryResult :=
  let rbcInForce := decide (rbcCommencementDate.toKey ≤ inp.assessmentDate.toKey)
  let isCap41u := inp.insurerCategory.isCap41u
  let rbcApplicable := rbcInForce && !isCap41u
  let capitalRegime :=
    if !rbcInForce then "cap41_pre_rbc_statutory"
    else match inp.insurerCategory with
      | .captive => "cap41u_captive"
      | .marine => "cap41u_marine"
      | _ => "cap41r_rbc_2024"
  let reqPaidUp := inp.insurerCategory.paidUpFloorCents
  let paidUpOk := decide (reqPaidUp ≤ inp.paidUpCapitalCents)
  let paidUpShort := if paidUpOk then 0 else reqPaidUp - inp.paidUpCapitalCents
  let mca := if rbcApplicable then (inp.pcaCents * rbcMcaPcaRatioBps + 9999) / 10000 else 0
  let rbcFloor := if rbcApplicable then rbcR5AbsoluteFloorCents else 0
  let reqBase := if rbcApplicable then max inp.pcaCents (max mca rbcFloor) else reqPaidUp
  let pcaOk := !rbcApplicable || decide (inp.pcaCents ≤ inp.capitalBaseCents)
  let mcaOk := !rbcApplicable || decide (mca ≤ inp.capitalBaseCents)
  let floorOk := !rbcApplicable || decide (rbcFloor ≤ inp.capitalBaseCents)
  let pcaShort := if pcaOk then 0 else inp.pcaCents - inp.capitalBaseCents
  let mcaShort := if mcaOk then 0 else mca - inp.capitalBaseCents
  let floorShort := if floorOk then 0 else rbcFloor - inp.capitalBaseCents
  let t2Cap := if rbcApplicable then (inp.pcaCents * rbcTier2PcaCapBps) / 10000 else 0
  let t2Ok := !rbcApplicable || decide (inp.tier2CapitalCents ≤ t2Cap)
  let intervention :=
    if !rbcApplicable then "not_applicable"
    else if inp.capitalBaseCents < mca then "below_mca_critical"
    else if inp.capitalBaseCents < inp.pcaCents then "below_pca_supervisory"
    else if inp.capitalBaseCents < rbcFloor then "below_r5_floor"
    else "above_all_controls"
  let insurerOk := paidUpOk && pcaOk && mcaOk && floorOk && t2Ok
  let licValid := decide (inp.licenceDurationMonths ≤ intermediaryLicenceMaxMonths)
  let renCont := decide (intermediaryRenewalAdvanceDays ≤ inp.renewalDaysBeforeExpiry)
  let capApplies := decide (inp.assessmentDate.toKey < gl24ElearningCapRemovalDate.toKey)
  let credEl := if capApplies then min inp.cpdElearningHoursTenths cpdElearningMaxTenthsPre202508 else inp.cpdElearningHoursTenths
  let elWithin := if capApplies then decide (inp.cpdElearningHoursTenths ≤ cpdElearningMaxTenthsPre202508) else true
  let credTotal := inp.cpdNonElearningHoursTenths + credEl
  let cpdTotalOk := decide (cpdAnnualMinTenths ≤ credTotal)
  let cpdEthicsOk := decide (cpdEthicsMinTenths ≤ inp.cpdEthicsHoursTenths)
  let cpdOk := cpdTotalOk && cpdEthicsOk
  let cpdTotalShort := if cpdTotalOk then 0 else cpdAnnualMinTenths - credTotal
  let cpdEthicsShort := if cpdEthicsOk then 0 else cpdEthicsMinTenths - inp.cpdEthicsHoursTenths
  let interOk := licValid && cpdOk
  let mult := penaltyMultiplier * inp.profitOrLossAvoidedCents
  let exceeds := decide (penaltyFlatCapCents < mult)
  let penCeil := if inp.misconductAlleged then max penaltyFlatCapCents mult else 0
  let overall := insurerOk && interOk && !inp.misconductAlleged
  {
    assessmentDate := inp.assessmentDate
    insurerCategory := inp.insurerCategory
    rbcInForce := rbcInForce
    rbcApplicable := rbcApplicable
    capitalRegime := capitalRegime
    requiredPaidUpCapitalCents := reqPaidUp
    paidUpCapitalCompliant := paidUpOk
    paidUpCapitalShortfallCents := paidUpShort
    mcaCents := mca
    rbcAbsoluteFloorCents := rbcFloor
    requiredCapitalBaseCents := reqBase
    pcaCompliant := pcaOk
    mcaCompliant := mcaOk
    rbcFloorCompliant := floorOk
    pcaShortfallCents := pcaShort
    mcaShortfallCents := mcaShort
    rbcFloorShortfallCents := floorShort
    rbcTier2CapCents := t2Cap
    rbcTier2Compliant := t2Ok
    rbcInterventionLevel := intervention
    insurerCapitalCompliant := insurerOk
    licenceValidityCompliant := licValid
    renewalContinuationS64zx := renCont
    cpdElearningCapApplies := capApplies
    creditableElearningTenths := credEl
    creditableTotalCpdTenths := credTotal
    cpdElearningWithinCap := elWithin
    cpdTotalCompliant := cpdTotalOk
    cpdEthicsCompliant := cpdEthicsOk
    cpdTotalShortfallTenths := cpdTotalShort
    cpdEthicsShortfallTenths := cpdEthicsShort
    cpdCompliant := cpdOk
    intermediaryCompliant := interOk
    misconductAlleged := inp.misconductAlleged
    threeTimesExceedsFlatCap := exceeds
    misconductPenaltyCeilingCents := penCeil
    overallCompliant := overall
  }

/-- `hk_cap41_rbc_intermediary_eval`: first validation error, or the receipt. Called by the CLI. -/
def evalRbcIntermediary (inp : RbcIntermediaryInput) : Except String RbcIntermediaryResult :=
  match inp.firstError with
  | some msg => .error msg
  | none => .ok inp.receipt

/-! ## Helper Lemmas -/

private theorem eval_ok_iff (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) :
    evalRbcIntermediary inp = .ok r ↔ inp.firstError = none ∧ inp.receipt = r := by
  unfold evalRbcIntermediary
  cases inp.firstError <;> simp

private theorem mca_bps_eq_ceil_half (pca : Nat) :
    (pca * rbcMcaPcaRatioBps + 9999) / 10000 = (pca + 1) / 2 := by
  unfold rbcMcaPcaRatioBps
  omega

private theorem tier2_bps_eq_floor_half (pca : Nat) :
    (pca * rbcTier2PcaCapBps) / 10000 = pca / 2 := by
  unfold rbcTier2PcaCapBps
  omega

/-! ## Exported General-Property Theorems -/

/-- Effective-date routing for Cap. 41R RBC and Cap. 41U (`2024-07-01`): pre-commencement always
    routes to `cap41_pre_rbc_statutory` (including captive and marine insurers). -/
theorem cap41_rbc_commencement_routing
    (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) (h : evalRbcIntermediary inp = .ok r) :
    r.rbcInForce = decide (rbcCommencementDate.toKey ≤ inp.assessmentDate.toKey) ∧
      (r.rbcInForce = false →
        r.rbcApplicable = false ∧ r.capitalRegime = "cap41_pre_rbc_statutory" ∧
          r.pcaCompliant = true ∧ r.mcaCompliant = true ∧ r.rbcFloorCompliant = true ∧
          r.rbcTier2Compliant = true) ∧
      (r.rbcInForce = true → inp.insurerCategory = .captive →
        r.rbcApplicable = false ∧ r.capitalRegime = "cap41u_captive" ∧
          r.rbcInterventionLevel = "not_applicable") ∧
      (r.rbcInForce = true → inp.insurerCategory = .marine →
        r.rbcApplicable = false ∧ r.capitalRegime = "cap41u_marine" ∧
          r.rbcInterventionLevel = "not_applicable") ∧
      (r.rbcInForce = true → inp.insurerCategory.isCap41u = false →
        r.rbcApplicable = true ∧ r.capitalRegime = "cap41r_rbc_2024") := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold RbcIntermediaryInput.receipt
  cases hRbc : decide (rbcCommencementDate.toKey ≤ inp.assessmentDate.toKey) <;>
    cases hCat : inp.insurerCategory <;>
    simp [InsurerCategory.isCap41u]

/-- Cap. 41 s. 8 / Cap. 41U statutory paid-up share capital floors across all 6 insurer categories. -/
theorem cap41_paid_up_capital_floors
    (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) (h : evalRbcIntermediary inp = .ok r) :
    r.requiredPaidUpCapitalCents = inp.insurerCategory.paidUpFloorCents ∧
      (inp.insurerCategory = .general → r.requiredPaidUpCapitalCents = 1000000000) ∧
      (inp.insurerCategory = .longTerm → r.requiredPaidUpCapitalCents = 1000000000) ∧
      (inp.insurerCategory = .composite → r.requiredPaidUpCapitalCents = 2000000000) ∧
      (inp.insurerCategory = .statutory → r.requiredPaidUpCapitalCents = 2000000000) ∧
      (inp.insurerCategory = .captive → r.requiredPaidUpCapitalCents = 200000000) ∧
      (inp.insurerCategory = .marine → r.requiredPaidUpCapitalCents = 200000000) ∧
      (r.paidUpCapitalCompliant = true ↔
        inp.insurerCategory.paidUpFloorCents ≤ inp.paidUpCapitalCents) ∧
      r.paidUpCapitalShortfallCents =
        inp.insurerCategory.paidUpFloorCents - inp.paidUpCapitalCents := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold RbcIntermediaryInput.receipt
  refine ⟨rfl, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · intro hc; simp [hc, InsurerCategory.paidUpFloorCents, paidUpGeneralCents]
  · intro hc; simp [hc, InsurerCategory.paidUpFloorCents, paidUpLongTermCents]
  · intro hc; simp [hc, InsurerCategory.paidUpFloorCents, paidUpCompositeCents]
  · intro hc; simp [hc, InsurerCategory.paidUpFloorCents, paidUpStatutoryCents]
  · intro hc; simp [hc, InsurerCategory.paidUpFloorCents, paidUpCaptiveCents]
  · intro hc; simp [hc, InsurerCategory.paidUpFloorCents, paidUpMarineCents]
  · simp [decide_eq_true_eq]
  · dsimp only
    by_cases hp : inp.insurerCategory.paidUpFloorCents ≤ inp.paidUpCapitalCents
    · simp [decide_eq_true hp]; omega
    · simp [decide_eq_false hp]

/-- Under Cap. 41R RBC, MCA equals exact `ceil(PCA / 2)` (least `m` with `PCA ≤ 2 * m`),
    never exceeds PCA, and `capitalBase >= MCA` iff `2 * capitalBase >= PCA`. -/
theorem cap41r_mca_is_ceil_half_pca
    (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) (h : evalRbcIntermediary inp = .ok r)
    (hApp : r.rbcApplicable = true) :
    r.mcaCents = (inp.pcaCents + 1) / 2 ∧
      inp.pcaCents ≤ 2 * r.mcaCents ∧
      (∀ m : Nat, inp.pcaCents ≤ 2 * m → r.mcaCents ≤ m) ∧
      r.mcaCents ≤ inp.pcaCents ∧
      (r.mcaCompliant = true ↔ inp.pcaCents ≤ 2 * inp.capitalBaseCents) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold RbcIntermediaryInput.receipt at hApp ⊢
  dsimp only at hApp ⊢
  simp only [hApp, ↓reduceIte, Bool.not_true, Bool.false_or, mca_bps_eq_ceil_half]
  refine ⟨trivial, by omega, fun m hm => by omega, by omega, ?_⟩
  exact ⟨fun hm => by have := of_decide_eq_true hm; omega, fun hl => decide_eq_true (by omega)⟩

/-- Under Cap. 41R RBC, PCA compliance implies MCA compliance, and all four intervention levels
    partition the capital-base axis cleanly across MCA, PCA, and the HK$20M r. 5 floor. -/
theorem cap41r_pca_implies_mca_and_intervention_levels
    (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) (h : evalRbcIntermediary inp = .ok r)
    (hApp : r.rbcApplicable = true) :
    (r.pcaCompliant = true → r.mcaCompliant = true) ∧
      (r.rbcInterventionLevel = "below_mca_critical" ↔ inp.capitalBaseCents < r.mcaCents) ∧
      (r.rbcInterventionLevel = "below_pca_supervisory" ↔
        r.mcaCents ≤ inp.capitalBaseCents ∧ inp.capitalBaseCents < inp.pcaCents) ∧
      (r.rbcInterventionLevel = "below_r5_floor" ↔
        inp.pcaCents ≤ inp.capitalBaseCents ∧ inp.capitalBaseCents < rbcR5AbsoluteFloorCents) ∧
      (r.rbcInterventionLevel = "above_all_controls" ↔
        inp.pcaCents ≤ inp.capitalBaseCents ∧ rbcR5AbsoluteFloorCents ≤ inp.capitalBaseCents) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold RbcIntermediaryInput.receipt at hApp ⊢
  dsimp only at hApp ⊢
  simp only [hApp, ↓reduceIte, Bool.not_true, Bool.false_or, mca_bps_eq_ceil_half]
  refine ⟨?_, ?_, ?_, ?_, ?_⟩
  · intro hp
    have := of_decide_eq_true hp
    exact decide_eq_true (by omega)
  · by_cases hm : inp.capitalBaseCents < (inp.pcaCents + 1) / 2
    · simp [hm]
    · by_cases hp : inp.capitalBaseCents < inp.pcaCents
      · simp [hm, hp]
      · by_cases hf : inp.capitalBaseCents < rbcR5AbsoluteFloorCents
        · simp [hm, hp, hf]
        · simp [hm, hp, hf]
  · by_cases hm : inp.capitalBaseCents < (inp.pcaCents + 1) / 2
    · simp [hm]; omega
    · by_cases hp : inp.capitalBaseCents < inp.pcaCents
      · simp [hm, hp]; omega
      · by_cases hf : inp.capitalBaseCents < rbcR5AbsoluteFloorCents
        · simp [hm, hp, hf]
        · simp [hm, hp, hf]
  · by_cases hm : inp.capitalBaseCents < (inp.pcaCents + 1) / 2
    · simp [hm]; omega
    · by_cases hp : inp.capitalBaseCents < inp.pcaCents
      · simp [hm, hp]; omega
      · by_cases hf : inp.capitalBaseCents < rbcR5AbsoluteFloorCents
        · simp [hm, hp, hf]; omega
        · simp [hm, hp, hf]
  · by_cases hm : inp.capitalBaseCents < (inp.pcaCents + 1) / 2
    · simp [hm]; omega
    · by_cases hp : inp.capitalBaseCents < inp.pcaCents
      · simp [hm, hp]; omega
      · by_cases hf : inp.capitalBaseCents < rbcR5AbsoluteFloorCents
        · simp [hm, hp, hf]
        · simp [hm, hp, hf]; exact ⟨by omega, by omega⟩

/-- Under Cap. 41R RBC, Tier 2 capital cap equals exact `floor(PCA / 2)` (greatest `t` with
    `2 * t ≤ PCA`) and is necessary for `insurerCapitalCompliant`. -/
theorem cap41r_tier2_capital_cap
    (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) (h : evalRbcIntermediary inp = .ok r) :
    (r.rbcApplicable = true →
      r.rbcTier2CapCents = inp.pcaCents / 2 ∧
        2 * r.rbcTier2CapCents ≤ inp.pcaCents ∧
        (∀ t : Nat, 2 * t ≤ inp.pcaCents → t ≤ r.rbcTier2CapCents) ∧
        (r.rbcTier2Compliant = true ↔ inp.tier2CapitalCents ≤ inp.pcaCents / 2)) ∧
      (r.insurerCapitalCompliant = true → r.rbcTier2Compliant = true) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold RbcIntermediaryInput.receipt
  dsimp only
  refine ⟨?_, ?_⟩
  · intro hApp
    simp only [hApp, ↓reduceIte, Bool.not_true, Bool.false_or, tier2_bps_eq_floor_half]
    exact ⟨trivial, by omega, fun t ht => by omega, ⟨of_decide_eq_true, decide_eq_true⟩⟩
  · intro hi
    exact (Bool.and_eq_true _ _ |>.mp hi).2

/-- Intermediary licence validity (s. 64ZY: 36 months max) and renewal continuation (s. 64ZX: 45 days). -/
theorem cap41_intermediary_licence_and_renewal_gate
    (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) (h : evalRbcIntermediary inp = .ok r) :
    (r.licenceValidityCompliant = true ↔ inp.licenceDurationMonths ≤ 36) ∧
      (r.renewalContinuationS64zx = true ↔ 45 ≤ inp.renewalDaysBeforeExpiry) ∧
      (r.intermediaryCompliant = true → inp.licenceDurationMonths ≤ 36) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold RbcIntermediaryInput.receipt
  dsimp only
  refine ⟨⟨of_decide_eq_true, decide_eq_true⟩, ⟨of_decide_eq_true, decide_eq_true⟩, ?_⟩
  intro hi
  exact of_decide_eq_true (Bool.and_eq_true _ _ |>.mp hi).1

/-- IA GL24 CPD requirements in integer tenths with `2025-08-01` e-learning cap removal routing:
    5.0h cap applies before `2025-08-01`; all recognized e-learning hours count on/after `2025-08-01`. -/
theorem cap41_gl24_cpd_and_elearning_cap
    (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) (h : evalRbcIntermediary inp = .ok r) :
    r.cpdElearningCapApplies = decide (inp.assessmentDate.toKey < gl24ElearningCapRemovalDate.toKey) ∧
      (r.cpdElearningCapApplies = true →
        r.creditableElearningTenths = min inp.cpdElearningHoursTenths 50 ∧
          r.creditableElearningTenths ≤ 50) ∧
      (r.cpdElearningCapApplies = false →
        r.creditableElearningTenths = inp.cpdElearningHoursTenths ∧
          r.cpdElearningWithinCap = true) ∧
      r.creditableTotalCpdTenths = inp.cpdNonElearningHoursTenths + r.creditableElearningTenths ∧
      (r.cpdCompliant = true ↔
        150 ≤ r.creditableTotalCpdTenths ∧ 30 ≤ inp.cpdEthicsHoursTenths) ∧
      r.cpdTotalShortfallTenths = 150 - r.creditableTotalCpdTenths ∧
      r.cpdEthicsShortfallTenths = 30 - inp.cpdEthicsHoursTenths := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold RbcIntermediaryInput.receipt
  dsimp only
  refine ⟨rfl, ?_, ?_, rfl, ?_, ?_, ?_⟩
  · intro hc
    simp only [hc, ↓reduceIte, cpdElearningMaxTenthsPre202508]
    exact ⟨trivial, by omega⟩
  · intro hc
    simp only [hc, Bool.false_eq_true, ↓reduceIte, and_self]
  · constructor
    · intro hc
      have hBoth := (Bool.and_eq_true _ _).mp hc
      exact ⟨of_decide_eq_true hBoth.1, of_decide_eq_true hBoth.2⟩
    · rintro ⟨ht, he⟩
      exact (Bool.and_eq_true _ _).mpr ⟨decide_eq_true ht, decide_eq_true he⟩
  · cases hCap : decide (inp.assessmentDate.toKey < gl24ElearningCapRemovalDate.toKey) <;>
      simp only [↓reduceIte, Bool.false_eq_true, cpdAnnualMinTenths]
    · split
      · rename_i ht; have := of_decide_eq_true ht; omega
      · rfl
    · split
      · rename_i ht; have := of_decide_eq_true ht; omega
      · rfl
  · split
    · rename_i he
      have hLe : 30 ≤ inp.cpdEthicsHoursTenths := of_decide_eq_true he
      change 0 = 30 - inp.cpdEthicsHoursTenths
      omega
    · rfl

/-- Cap. 41 ss. 80-81 pecuniary penalty ceiling equals `max(HK$10M, 3x profit/loss avoided)` when
    misconduct is alleged and `0` otherwise. -/
theorem cap41_s80_s81_penalty_ceiling_exact
    (inp : RbcIntermediaryInput) (r : RbcIntermediaryResult) (h : evalRbcIntermediary inp = .ok r) :
    (inp.misconductAlleged = false → r.misconductPenaltyCeilingCents = 0) ∧
      (inp.misconductAlleged = true →
        r.misconductPenaltyCeilingCents = max 1000000000 (3 * inp.profitOrLossAvoidedCents) ∧
          r.overallCompliant = false) ∧
      (r.threeTimesExceedsFlatCap = true ↔ 1000000000 < 3 * inp.profitOrLossAvoidedCents) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold RbcIntermediaryInput.receipt
  cases hm : inp.misconductAlleged
  · simp only [Bool.false_eq_true, ↓reduceIte, forall_const, forall_false, true_and]
    exact ⟨of_decide_eq_true, decide_eq_true⟩
  · simp only [Bool.not_true, Bool.and_false, ↓reduceIte, penaltyFlatCapCents, penaltyMultiplier]
    refine ⟨?_, fun _ => ⟨by simp, by simp⟩, ⟨of_decide_eq_true, decide_eq_true⟩⟩
    intro hf; cases hf

/-- Monotonicity of insurer capital compliance and GL24 CPD compliance/shortfalls. -/
theorem cap41_capital_and_cpd_monotonic
    (inp₁ inp₂ : RbcIntermediaryInput) (r₁ r₂ : RbcIntermediaryResult)
    (h₁ : evalRbcIntermediary inp₁ = .ok r₁)
    (h₂ : evalRbcIntermediary inp₂ = .ok r₂)
    (hDate : inp₁.assessmentDate = inp₂.assessmentDate)
    (hCat : inp₁.insurerCategory = inp₂.insurerCategory)
    (hPca : inp₁.pcaCents = inp₂.pcaCents)
    (hPaidLe : inp₁.paidUpCapitalCents ≤ inp₂.paidUpCapitalCents)
    (hBaseLe : inp₁.capitalBaseCents ≤ inp₂.capitalBaseCents)
    (hT2Le : inp₂.tier2CapitalCents ≤ inp₁.tier2CapitalCents)
    (hNonElLe : inp₁.cpdNonElearningHoursTenths ≤ inp₂.cpdNonElearningHoursTenths)
    (hElLe : inp₁.cpdElearningHoursTenths ≤ inp₂.cpdElearningHoursTenths)
    (hEthLe : inp₁.cpdEthicsHoursTenths ≤ inp₂.cpdEthicsHoursTenths) :
    (r₁.insurerCapitalCompliant = true → r₂.insurerCapitalCompliant = true) ∧
      r₂.paidUpCapitalShortfallCents ≤ r₁.paidUpCapitalShortfallCents ∧
      (r₁.cpdCompliant = true → r₂.cpdCompliant = true) ∧
      r₂.cpdTotalShortfallTenths ≤ r₁.cpdTotalShortfallTenths ∧
      r₂.cpdEthicsShortfallTenths ≤ r₁.cpdEthicsShortfallTenths := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp₁ r₁).mp h₁
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp₂ r₂).mp h₂
  unfold RbcIntermediaryInput.receipt
  dsimp only
  rw [← hDate, ← hCat, ← hPca]
  refine ⟨?_, ?_, ?_, ?_, ?_⟩
  · intro hOk
    simp only [Bool.and_eq_true, Bool.or_eq_true, decide_eq_true_eq] at hOk ⊢
    refine ⟨⟨⟨⟨by omega, ?_⟩, ?_⟩, ?_⟩, ?_⟩
    · cases hOk.1.1.1.2 with
      | inl hn => exact Or.inl hn
      | inr hp => exact Or.inr (by omega)
    · cases hOk.1.1.2 with
      | inl hn => exact Or.inl hn
      | inr hm => exact Or.inr (by omega)
    · cases hOk.1.2 with
      | inl hn => exact Or.inl hn
      | inr hf => exact Or.inr (by omega)
    · cases hOk.2 with
      | inl hn => exact Or.inl hn
      | inr ht => exact Or.inr (by omega)
  · by_cases p1 : inp₁.insurerCategory.paidUpFloorCents ≤ inp₁.paidUpCapitalCents
    · have p2 : inp₁.insurerCategory.paidUpFloorCents ≤ inp₂.paidUpCapitalCents := by omega
      simp [decide_eq_true p1, decide_eq_true p2]
    · by_cases p2 : inp₁.insurerCategory.paidUpFloorCents ≤ inp₂.paidUpCapitalCents
      · simp [decide_eq_false p1, decide_eq_true p2]
      · simp [decide_eq_false p1, decide_eq_false p2]; omega
  · cases hCap : decide (inp₁.assessmentDate.toKey < gl24ElearningCapRemovalDate.toKey) <;>
      simp only [↓reduceIte, Bool.false_eq_true, Bool.and_eq_true, decide_eq_true_eq]
    · intro hc; exact ⟨by omega, by omega⟩
    · intro hc; exact ⟨by omega, by omega⟩
  · cases hCap : decide (inp₁.assessmentDate.toKey < gl24ElearningCapRemovalDate.toKey) <;>
      simp only [↓reduceIte, Bool.false_eq_true]
    · by_cases c1 : cpdAnnualMinTenths ≤ inp₁.cpdNonElearningHoursTenths + inp₁.cpdElearningHoursTenths
      · have c2 : cpdAnnualMinTenths ≤ inp₂.cpdNonElearningHoursTenths + inp₂.cpdElearningHoursTenths := by omega
        simp [decide_eq_true c1, decide_eq_true c2]
      · by_cases c2 : cpdAnnualMinTenths ≤ inp₂.cpdNonElearningHoursTenths + inp₂.cpdElearningHoursTenths
        · simp [decide_eq_false c1, decide_eq_true c2]
        · simp [decide_eq_false c1, decide_eq_false c2]; omega
    · by_cases c1 : cpdAnnualMinTenths ≤ inp₁.cpdNonElearningHoursTenths + min inp₁.cpdElearningHoursTenths cpdElearningMaxTenthsPre202508
      · have c2 : cpdAnnualMinTenths ≤ inp₂.cpdNonElearningHoursTenths + min inp₂.cpdElearningHoursTenths cpdElearningMaxTenthsPre202508 := by omega
        simp [decide_eq_true c1, decide_eq_true c2]
      · by_cases c2 : cpdAnnualMinTenths ≤ inp₂.cpdNonElearningHoursTenths + min inp₂.cpdElearningHoursTenths cpdElearningMaxTenthsPre202508
        · simp [decide_eq_false c1, decide_eq_true c2]
        · simp [decide_eq_false c1, decide_eq_false c2]; omega
  · by_cases e1 : cpdEthicsMinTenths ≤ inp₁.cpdEthicsHoursTenths
    · have e2 : cpdEthicsMinTenths ≤ inp₂.cpdEthicsHoursTenths := by omega
      simp [decide_eq_true e1, decide_eq_true e2]
    · by_cases e2 : cpdEthicsMinTenths ≤ inp₂.cpdEthicsHoursTenths
      · simp [decide_eq_false e1, decide_eq_true e2]
      · simp [decide_eq_false e1, decide_eq_false e2]; omega

/-! ## CLI -/

def cap41RbcLeanTheorems : List String := [
  "HKRules.Rules.Insurance.RbcIntermediary.cap41_rbc_commencement_routing",
  "HKRules.Rules.Insurance.RbcIntermediary.cap41_paid_up_capital_floors",
  "HKRules.Rules.Insurance.RbcIntermediary.cap41r_mca_is_ceil_half_pca",
  "HKRules.Rules.Insurance.RbcIntermediary.cap41r_pca_implies_mca_and_intervention_levels",
  "HKRules.Rules.Insurance.RbcIntermediary.cap41r_tier2_capital_cap",
  "HKRules.Rules.Insurance.RbcIntermediary.cap41_intermediary_licence_and_renewal_gate",
  "HKRules.Rules.Insurance.RbcIntermediary.cap41_gl24_cpd_and_elearning_cap",
  "HKRules.Rules.Insurance.RbcIntermediary.cap41_s80_s81_penalty_ceiling_exact",
  "HKRules.Rules.Insurance.RbcIntermediary.cap41_capital_and_cpd_monotonic"
]

private def parseNatStrict (label s : String) : Except String Nat :=
  if s.isEmpty || !(s.all Char.isDigit) then
    .error s!"Invalid non-negative integer for {label}: {s}"
  else
    match s.toNat? with
    | some n => .ok n
    | none => .error s!"Invalid non-negative integer for {label}: {s}"

private def parseBoolStrict (label s : String) : Except String Bool :=
  if s == "true" then .ok true
  else if s == "false" then .ok false
  else .error s!"Invalid boolean for {label}: {s}"

private def parseIsoStrict (label s : String) : Except String YMD :=
  match parseISO s with
  | some d => if d.toISO == s then .ok d else .error s!"{label} must use YYYY-MM-DD."
  | none => .error s!"Invalid YYYY-MM-DD date for {label}: {s}"

private def parseInsurerCategory (s : String) : Except String InsurerCategory :=
  if s == "general" then .ok .general
  else if s == "long_term" then .ok .longTerm
  else if s == "composite" then .ok .composite
  else if s == "statutory" then .ok .statutory
  else if s == "captive" then .ok .captive
  else if s == "marine" then .ok .marine
  else .error s!"Unsupported insurer_category: {s}"

/--
  `hk-rules cap41-rbc <assessment_date> <insurer_category> <paid_up_capital_cents>
  <capital_base_cents> <pca_cents> <tier2_capital_cents> <licence_duration_months>
  <renewal_days_before_expiry> <cpd_non_elearning_hours_tenths> <cpd_elearning_hours_tenths>
  <cpd_ethics_hours_tenths> <misconduct_alleged> <profit_or_loss_avoided_cents>`.
-/
def evalRbcIntermediaryCli (args : List String) : Except String String := do
  match args with
  | [dateStr, catStr, paidStr, baseStr, pcaStr, t2Str, licStr, renStr,
     nonElStr, elStr, ethStr, misStr, profStr] =>
    let inp : RbcIntermediaryInput := {
      assessmentDate := ← parseIsoStrict "assessment_date" dateStr
      insurerCategory := ← parseInsurerCategory catStr
      paidUpCapitalCents := ← parseNatStrict "paid_up_capital_cents" paidStr
      capitalBaseCents := ← parseNatStrict "capital_base_cents" baseStr
      pcaCents := ← parseNatStrict "pca_cents" pcaStr
      tier2CapitalCents := ← parseNatStrict "tier2_capital_cents" t2Str
      licenceDurationMonths := ← parseNatStrict "licence_duration_months" licStr
      renewalDaysBeforeExpiry := ← parseNatStrict "renewal_days_before_expiry" renStr
      cpdNonElearningHoursTenths := ← parseNatStrict "cpd_non_elearning_hours_tenths" nonElStr
      cpdElearningHoursTenths := ← parseNatStrict "cpd_elearning_hours_tenths" elStr
      cpdEthicsHoursTenths := ← parseNatStrict "cpd_ethics_hours_tenths" ethStr
      misconductAlleged := ← parseBoolStrict "misconduct_alleged" misStr
      profitOrLossAvoidedCents := ← parseNatStrict "profit_or_loss_avoided_cents" profStr
    }
    let r ← evalRbcIntermediary inp
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr "ia.cap41.rbc_intermediary_gates"),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("assessment_date", jStr r.assessmentDate.toISO),
      ("insurer_category", jStr r.insurerCategory.toSlug),
      ("rbc_in_force", jBool r.rbcInForce),
      ("rbc_applicable", jBool r.rbcApplicable),
      ("capital_regime", jStr r.capitalRegime),
      ("required_paid_up_capital_cents", jNat r.requiredPaidUpCapitalCents),
      ("paid_up_capital_compliant", jBool r.paidUpCapitalCompliant),
      ("paid_up_capital_shortfall_cents", jNat r.paidUpCapitalShortfallCents),
      ("mca_cents", jNat r.mcaCents),
      ("rbc_absolute_floor_cents", jNat r.rbcAbsoluteFloorCents),
      ("required_capital_base_cents", jNat r.requiredCapitalBaseCents),
      ("pca_compliant", jBool r.pcaCompliant),
      ("mca_compliant", jBool r.mcaCompliant),
      ("rbc_floor_compliant", jBool r.rbcFloorCompliant),
      ("pca_shortfall_cents", jNat r.pcaShortfallCents),
      ("mca_shortfall_cents", jNat r.mcaShortfallCents),
      ("rbc_floor_shortfall_cents", jNat r.rbcFloorShortfallCents),
      ("rbc_tier2_cap_cents", jNat r.rbcTier2CapCents),
      ("rbc_tier2_compliant", jBool r.rbcTier2Compliant),
      ("rbc_intervention_level", jStr r.rbcInterventionLevel),
      ("insurer_capital_compliant", jBool r.insurerCapitalCompliant),
      ("licence_validity_compliant", jBool r.licenceValidityCompliant),
      ("renewal_continuation_s64zx", jBool r.renewalContinuationS64zx),
      ("cpd_elearning_cap_applies", jBool r.cpdElearningCapApplies),
      ("creditable_elearning_tenths", jNat r.creditableElearningTenths),
      ("creditable_total_cpd_tenths", jNat r.creditableTotalCpdTenths),
      ("cpd_elearning_within_cap", jBool r.cpdElearningWithinCap),
      ("cpd_total_compliant", jBool r.cpdTotalCompliant),
      ("cpd_ethics_compliant", jBool r.cpdEthicsCompliant),
      ("cpd_total_shortfall_tenths", jNat r.cpdTotalShortfallTenths),
      ("cpd_ethics_shortfall_tenths", jNat r.cpdEthicsShortfallTenths),
      ("cpd_compliant", jBool r.cpdCompliant),
      ("intermediary_compliant", jBool r.intermediaryCompliant),
      ("misconduct_alleged", jBool r.misconductAlleged),
      ("three_times_exceeds_flat_cap", jBool r.threeTimesExceedsFlatCap),
      ("misconduct_penalty_ceiling_cents", jNat r.misconductPenaltyCeilingCents),
      ("overall_compliant", jBool r.overallCompliant),
      ("lean_theorems", jArr (cap41RbcLeanTheorems.map jStr))
    ]
  | _ => .error "expected 13 arguments"

private def runRbcIntermediaryCli (args : List String) : IO UInt32 := do
  if args.length != 13 then
    IO.eprintln "Usage: hk-rules cap41-rbc <assessment_date> <insurer_category> <paid_up_capital_cents> <capital_base_cents> <pca_cents> <tier2_capital_cents> <licence_duration_months> <renewal_days_before_expiry> <cpd_non_elearning_hours_tenths> <cpd_elearning_hours_tenths> <cpd_ethics_hours_tenths> <misconduct_alleged> <profit_or_loss_avoided_cents>"
    return 1
  match evalRbcIntermediaryCli args with
  | .ok out =>
    IO.println out
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap41-rbc", runRbcIntermediaryCli)
]

end HKRules.Rules.Insurance.RbcIntermediary
