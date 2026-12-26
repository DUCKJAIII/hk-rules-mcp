/-
  HKRules.Rules.Accounting.AfrcPieGates
  Clean-room formalization of the Accounting and Financial Reporting Council Ordinance
  (Cap. 588):
  - Effective-date routing: 2019-10-01 PIE auditor regime, 2022-01-01 Schedule 7 levies,
    2022-10-01 expanded CPA / practice-unit regime.
  - Part 3B disciplinary pecuniary penalty ceilings:
      s. 37D(3)(b)(iv) / s. 37E (PIE auditor / RRP): max(HK$10,000,000, 3x profit/loss avoided)
      s. 37CA(2)(b) (CPA / practice unit, non-PIE): HK$500,000
  - Part 3C Review Tribunal window (ss. 37M, 37Q, 37R):
      21 days beginning the day after notice issued; extension requires good cause.
  - Schedule 7 levies (commenced 2022-01-01):
      s. 1 securities transaction levy: 0.00015% per side (half-up to nearest cent)
      s. 2 PIE annual listing-fee levy: 4.2% (half-up to nearest cent)
      s. 3 PIE auditor annual levy: HK$2,000 flat if N = 0; else HK$6,155 * N + 0.147% * TR
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json
import HKRules.Kernel.Money

namespace HKRules.Rules.Accounting.AfrcPieGates

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json
open HKRules.Kernel.Money

def pieRegimeCutoff : YMD := { year := 2019, month := 10, day := 1 }
def sch7LeviesCutoff : YMD := { year := 2022, month := 1, day := 1 }
def expandedCpaRegimeCutoff : YMD := { year := 2022, month := 10, day := 1 }

def pieAuditorBaseCeilingCents : Cents := hkd 10000000
def pieAuditorProfitMultiplier : Nat := 3
def cpaNonPieCeilingCents : Cents := hkd 500000
def reviewSpecifiedPeriodDays : Nat := 21

def securitiesTxLevyNum : Nat := 15
def securitiesTxLevyDen : Nat := 10000000
def pieListingLevyNum : Nat := 42
def pieListingLevyDen : Nat := 1000
def pieAuditorFlatZeroCents : Cents := hkd 2000
def pieAuditorPerEngagementCents : Cents := hkd 6155
def pieAuditorRemunerationNum : Nat := 147
def pieAuditorRemunerationDen : Nat := 100000

def maxAmountCents : Nat := 1000000000000000
def maxEngagements : Nat := 100000

inductive SubjectCategory where
  | pieAuditor
  | registeredResponsiblePerson
  | cpaOrPracticeUnit
  deriving Repr, DecidableEq

def SubjectCategory.toSlug : SubjectCategory → String
  | .pieAuditor => "pie_auditor"
  | .registeredResponsiblePerson => "registered_responsible_person"
  | .cpaOrPracticeUnit => "cpa_or_practice_unit"

def roundHalfUpRatio (amount num den : Nat) : Nat :=
  (amount * num + den / 2) / den

/-- Proleptic Gregorian civil date to day count (exact bijection in `Nat` for year >= 1). -/
def daysFromCivil (d : YMD) : Nat :=
  let yAdj := if d.month ≤ 2 then d.year - 1 else d.year
  let era := yAdj / 400
  let yoe := yAdj % 400
  let mp := if d.month > 2 then d.month - 3 else d.month + 9
  let doy := (153 * mp + 2) / 5 + d.day - 1
  let doe := yoe * 365 + yoe / 4 - yoe / 100 + doy
  era * 146097 + doe

/-- Day count back to proleptic Gregorian `YMD` (inverse of `daysFromCivil`). -/
def civilFromDays (z : Nat) : YMD :=
  let era := z / 146097
  let doe := z % 146097
  let yoe := (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365
  let yBase := yoe + era * 400
  let doy := doe - (365 * yoe + yoe / 4 - yoe / 100)
  let mp := (5 * doy + 2) / 153
  let d := doy - (153 * mp + 2) / 5 + 1
  let m := if mp < 10 then mp + 3 else mp - 9
  let y := if m ≤ 2 then yBase + 1 else yBase
  { year := y, month := m, day := d }

def addDays (d : YMD) (n : Nat) : YMD :=
  civilFromDays (daysFromCivil d + n)

def daysBetween (startDate endDate : YMD) : Nat :=
  daysFromCivil endDate - daysFromCivil startDate

structure AfrcPieInput where
  misconductDate : YMD
  subjectCategory : SubjectCategory
  profitGainedOrLossAvoidedCents : Cents := 0
  proposedPenaltyCents : Cents := 0
  noticeIssuedDate : Option YMD := none
  reviewFilingDate : Option YMD := none
  extensionGrantedGoodCause : Bool := false
  levyYearDate : YMD
  securitiesConsiderationCents : Cents := 0
  pieAnnualListingFeeCents : Cents := 0
  pieEngagementsN : Nat := 0
  pieTotalRemunerationCents : Cents := 0
  computeAuditorLevy : Bool := false
  deriving Repr, DecidableEq

structure AfrcPieResult where
  regimeApplied : String
  subjectCategory : String
  afrcDisciplinaryJurisdiction : Bool
  penaltyProvision : String
  statutoryPenaltyCeilingCents : Cents
  ceilingMultiplierBinding : Bool
  withinStatutoryCeiling : Bool
  penaltyExcessCents : Cents
  reviewSpecifiedPeriodDays : Nat
  reviewNoticeIssued : Bool
  reviewDeadlineDate : String
  reviewDaysElapsed : Nat
  reviewWithinSpecifiedPeriod : Bool
  reviewFilingStatus : String
  sch7LeviesActive : Bool
  securitiesTxLevyPerSideCents : Cents
  securitiesTxLevyBothSidesCents : Cents
  pieListingLevyCents : Cents
  pieAuditorLevyFixedCents : Cents
  pieAuditorLevyVariableCents : Cents
  pieAuditorLevyTotalCents : Cents
  deriving Repr, DecidableEq

def evalCap588AfrcPie (inp : AfrcPieInput) : AfrcPieResult :=
  let regime :=
    if inp.misconductDate.toKey < pieRegimeCutoff.toKey then "pre_2019_hkicpa_legacy"
    else if inp.misconductDate.toKey < expandedCpaRegimeCutoff.toKey then "frc_2019_pie_regime"
    else "afrc_2022_expanded_regime"
  let (jurisdiction, provision, ceiling, multBinding) :=
    match inp.subjectCategory with
    | .pieAuditor =>
      if inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey then
        let multAmt := pieAuditorProfitMultiplier * inp.profitGainedOrLossAvoidedCents
        let bind := decide (multAmt > pieAuditorBaseCeilingCents)
        let cap := if bind then multAmt else pieAuditorBaseCeilingCents
        (true, "cap588_s37d_3_b_iv", cap, bind)
      else
        (false, "none_legacy_hkicpa", 0, false)
    | .registeredResponsiblePerson =>
      if inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey then
        let multAmt := pieAuditorProfitMultiplier * inp.profitGainedOrLossAvoidedCents
        let bind := decide (multAmt > pieAuditorBaseCeilingCents)
        let cap := if bind then multAmt else pieAuditorBaseCeilingCents
        (true, "cap588_s37e", cap, bind)
      else
        (false, "none_legacy_hkicpa", 0, false)
    | .cpaOrPracticeUnit =>
      if inp.misconductDate.toKey ≥ expandedCpaRegimeCutoff.toKey then
        (true, "cap588_s37ca_2_b", cpaNonPieCeilingCents, false)
      else
        (false, "none_legacy_hkicpa", 0, false)
  let withinCap := jurisdiction && decide (inp.proposedPenaltyCents ≤ ceiling)
  let excess := if jurisdiction && decide (inp.proposedPenaltyCents > ceiling) then inp.proposedPenaltyCents - ceiling else 0
  let (noticeIssued, deadlineStr, elapsed, within21, revStatus) :=
    match inp.noticeIssuedDate with
    | none => (false, "", 0, false, "not_applicable")
    | some nDate =>
      let dl := (addDays nDate reviewSpecifiedPeriodDays).toISO
      match inp.reviewFilingDate with
      | none => (true, dl, 0, false, "awaiting_filing")
      | some fDate =>
        let el := daysBetween nDate fDate
        if el ≤ reviewSpecifiedPeriodDays then
          (true, dl, el, true, "timely_within_21_days")
        else if inp.extensionGrantedGoodCause then
          (true, dl, el, false, "late_extended_good_cause")
        else
          (true, dl, el, false, "late_time_barred")
  let sch7Active := decide (inp.levyYearDate.toKey ≥ sch7LeviesCutoff.toKey)
  let txPerSide := if sch7Active then roundHalfUpRatio inp.securitiesConsiderationCents securitiesTxLevyNum securitiesTxLevyDen else 0
  let txBothSides := txPerSide * 2
  let pieListing := if sch7Active then roundHalfUpRatio inp.pieAnnualListingFeeCents pieListingLevyNum pieListingLevyDen else 0
  let auditorFixed :=
    if !sch7Active then 0
    else if inp.pieEngagementsN > 0 then pieAuditorPerEngagementCents * inp.pieEngagementsN
    else if inp.computeAuditorLevy then pieAuditorFlatZeroCents
    else 0
  let auditorVar :=
    if sch7Active && decide (inp.pieEngagementsN > 0) then
      roundHalfUpRatio inp.pieTotalRemunerationCents pieAuditorRemunerationNum pieAuditorRemunerationDen
    else 0
  let auditorTotal := auditorFixed + auditorVar
  {
    regimeApplied := regime
    subjectCategory := inp.subjectCategory.toSlug
    afrcDisciplinaryJurisdiction := jurisdiction
    penaltyProvision := provision
    statutoryPenaltyCeilingCents := ceiling
    ceilingMultiplierBinding := multBinding
    withinStatutoryCeiling := withinCap
    penaltyExcessCents := excess
    reviewSpecifiedPeriodDays := reviewSpecifiedPeriodDays
    reviewNoticeIssued := noticeIssued
    reviewDeadlineDate := deadlineStr
    reviewDaysElapsed := elapsed
    reviewWithinSpecifiedPeriod := within21
    reviewFilingStatus := revStatus
    sch7LeviesActive := sch7Active
    securitiesTxLevyPerSideCents := txPerSide
    securitiesTxLevyBothSidesCents := txBothSides
    pieListingLevyCents := pieListing
    pieAuditorLevyFixedCents := auditorFixed
    pieAuditorLevyVariableCents := auditorVar
    pieAuditorLevyTotalCents := auditorTotal
  }

/-! ## General-Property Theorems -/

theorem cap588_cutoff_order :
    pieRegimeCutoff.toKey < sch7LeviesCutoff.toKey ∧
      sch7LeviesCutoff.toKey < expandedCpaRegimeCutoff.toKey := by
  decide

theorem pie_regime_active_iff_on_or_after_2019 (inp : AfrcPieInput)
    (hSubj : inp.subjectCategory = .pieAuditor ∨ inp.subjectCategory = .registeredResponsiblePerson) :
    (evalCap588AfrcPie inp).afrcDisciplinaryJurisdiction = true ↔
      inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey := by
  rcases hSubj with h | h <;>
  · by_cases hA : pieRegimeCutoff.toKey ≤ inp.misconductDate.toKey <;>
      simp [evalCap588AfrcPie, h, hA]

theorem cpa_regime_active_iff_on_or_after_2022 (inp : AfrcPieInput)
    (hSubj : inp.subjectCategory = .cpaOrPracticeUnit) :
    (evalCap588AfrcPie inp).afrcDisciplinaryJurisdiction = true ↔
      inp.misconductDate.toKey ≥ expandedCpaRegimeCutoff.toKey := by
  by_cases hA : expandedCpaRegimeCutoff.toKey ≤ inp.misconductDate.toKey <;>
    simp [evalCap588AfrcPie, hSubj, hA]

theorem pre_2019_no_afrc_jurisdiction (inp : AfrcPieInput)
    (hPre : inp.misconductDate.toKey < pieRegimeCutoff.toKey) :
    let r := evalCap588AfrcPie inp
    r.afrcDisciplinaryJurisdiction = false ∧ r.statutoryPenaltyCeilingCents = 0 ∧
      r.regimeApplied = "pre_2019_hkicpa_legacy" := by
  have hCut : pieRegimeCutoff.toKey < expandedCpaRegimeCutoff.toKey := by decide
  have hNotPie : ¬ (inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey) := by omega
  have hNotCpa : ¬ (inp.misconductDate.toKey ≥ expandedCpaRegimeCutoff.toKey) := by omega
  cases hS : inp.subjectCategory <;> simp [evalCap588AfrcPie, hS, hPre, hNotPie, hNotCpa]

theorem pie_ceiling_ge_10m_and_ge_3x_benefit (inp : AfrcPieInput)
    (hSubj : inp.subjectCategory = .pieAuditor ∨ inp.subjectCategory = .registeredResponsiblePerson)
    (hActive : inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey) :
    let cap := (evalCap588AfrcPie inp).statutoryPenaltyCeilingCents
    cap ≥ pieAuditorBaseCeilingCents ∧ cap ≥ pieAuditorProfitMultiplier * inp.profitGainedOrLossAvoidedCents := by
  rcases hSubj with h | h <;>
  · dsimp only
    by_cases hBind : pieAuditorProfitMultiplier * inp.profitGainedOrLossAvoidedCents > pieAuditorBaseCeilingCents
    · simp only [evalCap588AfrcPie, h, hActive, hBind, ↓reduceIte, ge_iff_le, decide_true,
        Nat.le_refl, and_true]
      exact Nat.le_of_lt hBind
    · simp only [evalCap588AfrcPie, h, hActive, hBind, ↓reduceIte, ge_iff_le, decide_false,
        Bool.false_eq_true, Nat.le_refl, true_and]
      exact Nat.le_of_not_lt hBind

theorem pie_ceiling_multiplier_binding_iff (inp : AfrcPieInput)
    (hSubj : inp.subjectCategory = .pieAuditor ∨ inp.subjectCategory = .registeredResponsiblePerson)
    (hActive : inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey) :
    (evalCap588AfrcPie inp).ceilingMultiplierBinding = true ↔
      pieAuditorProfitMultiplier * inp.profitGainedOrLossAvoidedCents > pieAuditorBaseCeilingCents := by
  rcases hSubj with h | h <;> simp [evalCap588AfrcPie, h, hActive]

theorem pie_ceiling_monotone_in_benefit (inp : AfrcPieInput) (b2 : Cents)
    (hSubj : inp.subjectCategory = .pieAuditor ∨ inp.subjectCategory = .registeredResponsiblePerson)
    (hLe : inp.profitGainedOrLossAvoidedCents ≤ b2) :
    (evalCap588AfrcPie inp).statutoryPenaltyCeilingCents ≤
      (evalCap588AfrcPie { inp with profitGainedOrLossAvoidedCents := b2 }).statutoryPenaltyCeilingCents := by
  have hMul : pieAuditorProfitMultiplier * inp.profitGainedOrLossAvoidedCents ≤ pieAuditorProfitMultiplier * b2 :=
    Nat.mul_le_mul_left pieAuditorProfitMultiplier hLe
  rcases hSubj with h | h <;>
  · by_cases hActive : inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey
    · by_cases h1 : pieAuditorBaseCeilingCents < pieAuditorProfitMultiplier * inp.profitGainedOrLossAvoidedCents
      · have h2 : pieAuditorBaseCeilingCents < pieAuditorProfitMultiplier * b2 := Nat.lt_of_lt_of_le h1 hMul
        simp [evalCap588AfrcPie, h, hActive, h1, h2]
        exact hMul
      · by_cases h2 : pieAuditorBaseCeilingCents < pieAuditorProfitMultiplier * b2
        · simp [evalCap588AfrcPie, h, hActive, h1, h2]
          exact Nat.le_of_lt h2
        · simp [evalCap588AfrcPie, h, hActive, h1, h2]
    · simp [evalCap588AfrcPie, h, hActive]

theorem cpa_ceiling_strictly_below_pie_floor (inp : AfrcPieInput)
    (hCpa : inp.subjectCategory = .cpaOrPracticeUnit)
    (hActive : inp.misconductDate.toKey ≥ expandedCpaRegimeCutoff.toKey) :
    (evalCap588AfrcPie inp).statutoryPenaltyCeilingCents < pieAuditorBaseCeilingCents := by
  simp [evalCap588AfrcPie, hCpa, hActive, cpaNonPieCeilingCents, pieAuditorBaseCeilingCents, hkd]

theorem penalty_excess_zero_iff_within_ceiling (inp : AfrcPieInput)
    (hJur : (evalCap588AfrcPie inp).afrcDisciplinaryJurisdiction = true) :
    (evalCap588AfrcPie inp).withinStatutoryCeiling = true ↔
      (evalCap588AfrcPie inp).penaltyExcessCents = 0 := by
  have hHelper : ∀ (prop cap : Nat), (decide (prop ≤ cap) = true) ↔
      ((if decide (prop > cap) then prop - cap else 0) = 0) := by
    intro prop cap
    by_cases hgt : prop > cap
    · have hnotle : ¬ (prop ≤ cap) := Nat.not_le_of_gt hgt
      have hpos : prop - cap ≠ 0 := by omega
      simp [hgt, hnotle, hpos]
    · have hle : prop ≤ cap := Nat.le_of_not_gt hgt
      simp [hgt, hle]
  cases hS : inp.subjectCategory
  · by_cases hA : inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey
    · simp only [evalCap588AfrcPie, hS, hA, ↓reduceIte, Bool.true_and]
      exact hHelper _ _
    · simp [evalCap588AfrcPie, hS, hA] at hJur
  · by_cases hA : inp.misconductDate.toKey ≥ pieRegimeCutoff.toKey
    · simp only [evalCap588AfrcPie, hS, hA, ↓reduceIte, Bool.true_and]
      exact hHelper _ _
    · simp [evalCap588AfrcPie, hS, hA] at hJur
  · by_cases hA : inp.misconductDate.toKey ≥ expandedCpaRegimeCutoff.toKey
    · simp only [evalCap588AfrcPie, hS, hA, ↓reduceIte, Bool.true_and]
      exact hHelper _ _
    · simp [evalCap588AfrcPie, hS, hA] at hJur

theorem review_21_day_exact_window (inp : AfrcPieInput) (nDate fDate : YMD)
    (hN : inp.noticeIssuedDate = some nDate)
    (hF : inp.reviewFilingDate = some fDate) :
    let r := evalCap588AfrcPie inp
    if daysBetween nDate fDate ≤ reviewSpecifiedPeriodDays then
      r.reviewWithinSpecifiedPeriod = true ∧ r.reviewFilingStatus = "timely_within_21_days"
    else if inp.extensionGrantedGoodCause then
      r.reviewWithinSpecifiedPeriod = false ∧ r.reviewFilingStatus = "late_extended_good_cause"
    else
      r.reviewWithinSpecifiedPeriod = false ∧ r.reviewFilingStatus = "late_time_barred" := by
  by_cases hEl : daysBetween nDate fDate ≤ reviewSpecifiedPeriodDays
  · simp [evalCap588AfrcPie, hN, hF, hEl]
  · cases hExt : inp.extensionGrantedGoodCause <;> simp [evalCap588AfrcPie, hN, hF, hEl, hExt]

theorem sch7_levies_inactive_before_2022 (inp : AfrcPieInput)
    (hPre : inp.levyYearDate.toKey < sch7LeviesCutoff.toKey) :
    let r := evalCap588AfrcPie inp
    r.sch7LeviesActive = false ∧ r.securitiesTxLevyPerSideCents = 0 ∧
      r.securitiesTxLevyBothSidesCents = 0 ∧ r.pieListingLevyCents = 0 ∧
      r.pieAuditorLevyTotalCents = 0 := by
  have hNot : ¬ (inp.levyYearDate.toKey ≥ sch7LeviesCutoff.toKey) := by omega
  simp [evalCap588AfrcPie, hNot]

theorem pie_auditor_levy_zero_engagements_flat_2000 (inp : AfrcPieInput)
    (hActive : inp.levyYearDate.toKey ≥ sch7LeviesCutoff.toKey)
    (hZero : inp.pieEngagementsN = 0)
    (hReq : inp.computeAuditorLevy = true) :
    (evalCap588AfrcPie inp).pieAuditorLevyTotalCents = pieAuditorFlatZeroCents := by
  simp [evalCap588AfrcPie, hActive, hZero, hReq]

theorem pie_auditor_levy_positive_exceeds_flat_min (inp : AfrcPieInput)
    (hActive : inp.levyYearDate.toKey ≥ sch7LeviesCutoff.toKey)
    (hPos : inp.pieEngagementsN ≥ 1) :
    (evalCap588AfrcPie inp).pieAuditorLevyTotalCents > pieAuditorFlatZeroCents := by
  have hGt : inp.pieEngagementsN > 0 := Nat.lt_of_lt_of_le (Nat.zero_lt_succ 0) hPos
  have hFee : 615500 ≤ 615500 * inp.pieEngagementsN := by
    calc 615500 = 615500 * 1 := (Nat.mul_one _).symm
      _ ≤ 615500 * inp.pieEngagementsN := Nat.mul_le_mul_left _ hPos
  have hMain : 200000 < 615500 * inp.pieEngagementsN +
      roundHalfUpRatio inp.pieTotalRemunerationCents pieAuditorRemunerationNum pieAuditorRemunerationDen := by
    omega
  simp only [evalCap588AfrcPie, hActive, hGt, decide_true, Bool.not_true, Bool.false_eq_true,
    ↓reduceIte, Bool.and_true, gt_iff_lt, pieAuditorPerEngagementCents,
    pieAuditorFlatZeroCents, hkd]
  exact hMain

theorem securities_tx_levy_both_sides_double_per_side (inp : AfrcPieInput) :
    (evalCap588AfrcPie inp).securitiesTxLevyBothSidesCents =
      (evalCap588AfrcPie inp).securitiesTxLevyPerSideCents * 2 := by
  simp [evalCap588AfrcPie]

/-! ## JSON Serialization & Strict CLI Entrypoint -/

def theoremNames : List String := [
  "HKRules.Rules.Accounting.AfrcPieGates.cap588_cutoff_order",
  "HKRules.Rules.Accounting.AfrcPieGates.pie_regime_active_iff_on_or_after_2019",
  "HKRules.Rules.Accounting.AfrcPieGates.cpa_regime_active_iff_on_or_after_2022",
  "HKRules.Rules.Accounting.AfrcPieGates.pre_2019_no_afrc_jurisdiction",
  "HKRules.Rules.Accounting.AfrcPieGates.pie_ceiling_ge_10m_and_ge_3x_benefit",
  "HKRules.Rules.Accounting.AfrcPieGates.pie_ceiling_multiplier_binding_iff",
  "HKRules.Rules.Accounting.AfrcPieGates.pie_ceiling_monotone_in_benefit",
  "HKRules.Rules.Accounting.AfrcPieGates.cpa_ceiling_strictly_below_pie_floor",
  "HKRules.Rules.Accounting.AfrcPieGates.penalty_excess_zero_iff_within_ceiling",
  "HKRules.Rules.Accounting.AfrcPieGates.review_21_day_exact_window",
  "HKRules.Rules.Accounting.AfrcPieGates.sch7_levies_inactive_before_2022",
  "HKRules.Rules.Accounting.AfrcPieGates.pie_auditor_levy_zero_engagements_flat_2000",
  "HKRules.Rules.Accounting.AfrcPieGates.pie_auditor_levy_positive_exceeds_flat_min",
  "HKRules.Rules.Accounting.AfrcPieGates.securities_tx_levy_both_sides_double_per_side"
]

def resultToJson (r : AfrcPieResult) : String :=
  jObj [
    ("ok", jBool true),
    ("rule_id", jStr "cap588.afrc.pie_gates"),
    ("verification_tier", jStr "tier3_lean4_proved"),
    ("lean_theorems", jArr (theoremNames.map jStr)),
    ("regime_applied", jStr r.regimeApplied),
    ("subject_category", jStr r.subjectCategory),
    ("afrc_disciplinary_jurisdiction", jBool r.afrcDisciplinaryJurisdiction),
    ("penalty_provision", jStr r.penaltyProvision),
    ("statutory_penalty_ceiling_cents", jNat r.statutoryPenaltyCeilingCents),
    ("ceiling_multiplier_binding", jBool r.ceilingMultiplierBinding),
    ("within_statutory_ceiling", jBool r.withinStatutoryCeiling),
    ("penalty_excess_cents", jNat r.penaltyExcessCents),
    ("review_specified_period_days", jNat r.reviewSpecifiedPeriodDays),
    ("review_notice_issued", jBool r.reviewNoticeIssued),
    ("review_deadline_date", jStr r.reviewDeadlineDate),
    ("review_days_elapsed", jNat r.reviewDaysElapsed),
    ("review_within_specified_period", jBool r.reviewWithinSpecifiedPeriod),
    ("review_filing_status", jStr r.reviewFilingStatus),
    ("sch7_levies_active", jBool r.sch7LeviesActive),
    ("securities_tx_levy_per_side_cents", jNat r.securitiesTxLevyPerSideCents),
    ("securities_tx_levy_both_sides_cents", jNat r.securitiesTxLevyBothSidesCents),
    ("pie_listing_levy_cents", jNat r.pieListingLevyCents),
    ("pie_auditor_levy_fixed_cents", jNat r.pieAuditorLevyFixedCents),
    ("pie_auditor_levy_variable_cents", jNat r.pieAuditorLevyVariableCents),
    ("pie_auditor_levy_total_cents", jNat r.pieAuditorLevyTotalCents)
  ]

private def parseBoolStrict (s : String) : Option Bool :=
  if s == "true" then some true
  else if s == "false" then some false
  else none

private def parseNatBounded (s : String) (maxVal : Nat) : Option Nat :=
  match String.toNat? s with
  | some n => if n ≤ maxVal then some n else none
  | none => none

private def parseSubject (s : String) : Option SubjectCategory :=
  match s with
  | "pie_auditor" => some .pieAuditor
  | "registered_responsible_person" => some .registeredResponsiblePerson
  | "cpa_or_practice_unit" => some .cpaOrPracticeUnit
  | _ => none

private def parseOptDate (s : String) : Option (Option YMD) :=
  if s == "none" then some none
  else (parseISO s).map some

def runAfrcPieCli (args : List String) : IO UInt32 := do
  match args with
  | [mDateS, subjS, benefitS, propS, nDateS, fDateS, extS, lDateS, txS, listFeeS, nEngS, trS, compAudS] =>
    match parseISO mDateS,
          parseSubject subjS,
          parseNatBounded benefitS maxAmountCents,
          parseNatBounded propS maxAmountCents,
          parseOptDate nDateS,
          parseOptDate fDateS,
          parseBoolStrict extS,
          parseOptDate lDateS,
          parseNatBounded txS maxAmountCents,
          parseNatBounded listFeeS maxAmountCents,
          parseNatBounded nEngS maxEngagements,
          parseNatBounded trS maxAmountCents,
          parseBoolStrict compAudS with
    | some mDate, some subj, some benefit, some propPen,
      some nDateOpt, some fDateOpt, some extGood, some lDateOpt,
      some txCents, some listFee, some nEng, some trCents, some compAud =>
      if fDateOpt.isSome && nDateOpt.isNone then
        IO.println (jObj [("ok", jBool false), ("error", jStr "notice_issued_date required when review_filing_date is provided")])
        return 1
      match nDateOpt, fDateOpt with
      | some nD, some fD =>
        if fD.toKey < nD.toKey then
          IO.println (jObj [("ok", jBool false), ("error", jStr "review_filing_date cannot precede notice_issued_date")])
          return 1
      | _, _ => pure ()
      let levyDate := lDateOpt.getD mDate
      let res := evalCap588AfrcPie {
        misconductDate := mDate
        subjectCategory := subj
        profitGainedOrLossAvoidedCents := benefit
        proposedPenaltyCents := propPen
        noticeIssuedDate := nDateOpt
        reviewFilingDate := fDateOpt
        extensionGrantedGoodCause := extGood
        levyYearDate := levyDate
        securitiesConsiderationCents := txCents
        pieAnnualListingFeeCents := listFee
        pieEngagementsN := nEng
        pieTotalRemunerationCents := trCents
        computeAuditorLevy := compAud
      }
      IO.println (resultToJson res)
      return 0
    | _, _, _, _, _, _, _, _, _, _, _, _, _ =>
      IO.println (jObj [("ok", jBool false), ("error", jStr "invalid cap588-afrc arguments")])
      return 1
  | _ =>
    IO.println (jObj [("ok", jBool false), ("error", jStr "expected 13 arguments for cap588-afrc")])
    return 1

def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap588-afrc", runAfrcPieCli)
]

end HKRules.Rules.Accounting.AfrcPieGates
