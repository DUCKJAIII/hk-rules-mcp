/-
  HKRules.Rules.SFC.OtcDerivativesReportingClearing
  Clean-room formalization of Hong Kong OTC derivatives subsidiary legislation under SFO (Cap. 571):
  - Cap. 571AL (Reporting and Record Keeping Obligations Rules):
    Rule 3 US$30M exempt person per product class (permanent loss on breach), T+2 business-day
    reporting deadline, 3-month grace period, Rule 27 5-year post-maturity/termination retention,
    and 2025-09-29 Gazette rewrite (UTI, UPI ISO 4914, CDE & ISO 20022 XML).
  - Cap. 571AN (Clearing and Record Keeping Obligations and Designation of Central Counterparties Rules):
    Rule 6(1) T+1 business-day mandatory clearing with a designated CCP, Rule 6 & Schedule 2
    US$20B clearing threshold over 3-month calculation periods (7-month lag to prescribed day),
    Rule 6(3)-(4) US$14B exit threshold across 12 consecutive month-ends with exit notice,
    Rules 8/9/10 exemptions, and 5-year post-maturity/termination retention (SFO s. 101E).
  - Cap. 571AO (OTC Derivative Transactions Reporting Obligation—Fees Rules):
    HK$4.50 per outstanding reportable transaction per month-end from 2016-05-01;
    HK$1,500,000 annual cap removed from 2017-07-01.

  Pure Lean 4.36.0; zero Mathlib, zero Float, zero sorry/axiom/native_decide.
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json
import HKRules.Rules.Cap117.StampingRollover
import HKRules.Rules.Cap622.AgmDeadline

namespace HKRules.Rules.SFC.OtcDerivativesReportingClearing

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json
open HKRules.Rules.Cap117.StampingRollover (toDayNum)
open HKRules.Rules.Cap622.AgmDeadline (addCalendarMonthsClamped)

def otcRuleId : String :=
  "sfc.cap571.otc_derivatives_reporting_clearing"

def otcVerificationTier : String :=
  "tier3_lean4_proved"

def cap571AoCommencement : YMD := { year := 2016, month := 5, day := 1 }
def cap571AnFirstCalcStart : YMD := { year := 2016, month := 9, day := 1 }
def cap571AoCapRemoved : YMD := { year := 2017, month := 7, day := 1 }
def cap571AlRewriteCutoff : YMD := { year := 2025, month := 9, day := 29 }
def cap571AnFormulaicStart : YMD := { year := 2027, month := 3, day := 1 }

def reportingThresholdUsdCents : Nat := 3000000000
def reportingDeadlineBizDays : Nat := 2
def reportingGraceMonths : Nat := 3
def recordRetentionYears : Nat := 5

def clearingThresholdUsdCents : Nat := 2000000000000
def clearingExitThresholdUsdCents : Nat := 1400000000000
def clearingExitConsecMonths : Nat := 12
def clearingDeadlineBizDays : Nat := 1

def feePerTxnMonthHkCents : Nat := 450
def priorAnnualCapHkCents : Nat := 150000000

def maxAmountBound : Nat := 1000000000000000000
def maxCountBound : Nat := 1000000000000
def maxDaysBound : Nat := 36500
def maxMonthsBelowBound : Nat := 1200

def otcLeanTheorems : List String := [
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.reporting_threshold_exact_boundary",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.exempt_person_permanent_loss",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.reporting_deadline_t2_exact",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.reporting_rewrite_cutoff_routing",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.clearing_threshold_20b_and_sticky",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.clearing_exit_14b_12m_strict",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.clearing_affiliate_exemption_requires_notice",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.clearing_deadline_t1_and_exempt_relief",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.schedule2_prescribed_day_mapping",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.hktr_fee_regimes_and_cap_monotone",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.evalOtc_reporting_exemption_permanent_loss",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.evalOtc_clearing_exit_strict",
  "HKRules.Rules.SFC.OtcDerivativesReportingClearing.evalOtc_tr_fee_capped_before_2017_07_01"
]

inductive Mode where
  | reportingExemption
  | reportingDeadline
  | clearingObligation
  | hktrReportingFee
  deriving Repr, DecidableEq

def Mode.toSlug : Mode → String
  | .reportingExemption => "reporting_exemption"
  | .reportingDeadline => "reporting_deadline"
  | .clearingObligation => "clearing_obligation"
  | .hktrReportingFee => "hktr_reporting_fee"

def parseMode (s : String) : Option Mode :=
  match s with
  | "reporting_exemption" => some .reportingExemption
  | "reporting_deadline" => some .reportingDeadline
  | "clearing_obligation" => some .clearingObligation
  | "hktr_reporting_fee" => some .hktrReportingFee
  | _ => none

inductive CalcWindow where
  | marchMay
  | sepNov
  deriving Repr, DecidableEq

def parseCalcWindow (s : String) : Option CalcWindow :=
  match s with
  | "march_may" => some .marchMay
  | "sep_nov" => some .sepNov
  | _ => none

inductive ClearingExemption where
  | none
  | exemptAffiliateR8
  | designatedJurisdictionR9
  | portfolioCompressionR10
  deriving Repr, DecidableEq

def parseClearingExemption (s : String) : Option ClearingExemption :=
  match s with
  | "none" => some .none
  | "exempt_affiliate_r8" => some .exemptAffiliateR8
  | "designated_jurisdiction_r9" => some .designatedJurisdictionR9
  | "portfolio_compression_r10" => some .portfolioCompressionR10
  | _ => Option.none

/-- Core predicate: Cap. 571AL Rule 3 notional threshold strictly exceeds US$30M. -/
def reportingThresholdExceeded (notionalUsdCents : Nat) : Bool :=
  decide (notionalUsdCents > reportingThresholdUsdCents)

/-- Core predicate: Cap. 571AL Rule 3 exempt person eligibility (permanent loss once breached). -/
def isExemptPersonEligible
    (notionalUsdCents : Nat)
    (everExceeded everReported conductedHkNonExempt : Bool) : Bool :=
  !everExceeded && !reportingThresholdExceeded notionalUsdCents && !everReported && !conductedHkNonExempt

/-- Core predicate: Cap. 571AL T+2 business-day reporting deadline. -/
def reportingDeadlineOk (bizDaysElapsed : Nat) : Bool :=
  decide (bizDaysElapsed ≤ reportingDeadlineBizDays)

def reportingOverdueDays (bizDaysElapsed : Nat) : Nat :=
  if bizDaysElapsed ≤ reportingDeadlineBizDays then 0 else bizDaysElapsed - reportingDeadlineBizDays

/-- Core predicate: Cap. 571AL 2025-09-29 ISO 20022 / UTI / UPI / CDE rewrite cutoff. -/
def rewriteFieldsRequired (govDt : YMD) : Bool :=
  decide (govDt.toKey ≥ cap571AlRewriteCutoff.toKey)

def rewriteFieldsOk (required hasUti hasUpi hasCde isIsoXml : Bool) : Bool :=
  if required then hasUti && hasUpi && hasCde && isIsoXml else true

/-- Core predicate: Cap. 571AN Rule 6 US$20B clearing threshold (inclusive). -/
def clearingThresholdReached (avgPosUsdCents : Nat) : Bool :=
  decide (avgPosUsdCents ≥ clearingThresholdUsdCents)

/-- Core predicate: Cap. 571AN Rule 6(3)-(4) exit eligibility (< US$14B for 12 consecutive month-ends). -/
def clearingExitEligible
    (alreadyTriggered : Bool)
    (avgPosUsdCents : Nat)
    (monthsBelow : Nat)
    (stayedBelow : Bool) : Bool :=
  alreadyTriggered && decide (avgPosUsdCents < clearingExitThresholdUsdCents)
    && decide (monthsBelow ≥ clearingExitConsecMonths) && stayedBelow

/-- Core predicate: Cap. 571AN Rules 8/9/10 exemption satisfaction. -/
def clearingExemptionApplied (ex : ClearingExemption) (noticeFiled : Bool) : Bool :=
  match ex with
  | .none => false
  | .exemptAffiliateR8 => noticeFiled
  | .designatedJurisdictionR9 => true
  | .portfolioCompressionR10 => true

/-- Core predicate: Cap. 571AN Rule 6(1) T+1 CCP clearing deadline. -/
def clearingDeadlineOk (required : Bool) (bizDaysElapsed : Nat) : Bool :=
  if required then decide (bizDaysElapsed ≤ clearingDeadlineBizDays) else true

def clearingOverdueDays (required : Bool) (bizDaysElapsed : Nat) : Nat :=
  if required then
    if bizDaysElapsed ≤ clearingDeadlineBizDays then 0 else bizDaysElapsed - clearingDeadlineBizDays
  else 0

/-- Schedule 2 calculation period -> (start, end, prescribedDay). -/
def schedule2Dates (w : CalcWindow) (y : Nat) : YMD × YMD × YMD :=
  match w with
  | .marchMay =>
    ({ year := y, month := 3, day := 1 },
     { year := y, month := 5, day := 31 },
     { year := y + 1, month := 1, day := 1 })
  | .sepNov =>
    ({ year := y, month := 9, day := 1 },
     { year := y, month := 11, day := 30 },
     { year := y + 1, month := 7, day := 1 })

/-- Cap. 571AO payable fee calculation with 2016-05-01 start and 2017-07-01 cap removal. -/
def calcHktrFee (govDt : YMD) (txns months : Nat) : Nat × Bool × Bool × Nat × Nat :=
  if govDt.toKey < cap571AoCommencement.toKey then
    (0, false, false, 0, 0)
  else
    let gross := txns * months * feePerTxnMonthHkCents
    if govDt.toKey < cap571AoCapRemoved.toKey then
      (gross, true, true, priorAnnualCapHkCents, Nat.min gross priorAnnualCapHkCents)
    else
      (gross, true, false, 0, gross)

structure OtcInput where
  mode : Mode
  governingDate : YMD
  notionalUsdCents : Nat
  everExceeded : Bool
  everReported : Bool
  conductedHkNonExempt : Bool
  startingDate? : Option YMD
  eventDate? : Option YMD
  reportDate? : Option YMD
  reportingBizDays : Nat
  hasUti : Bool
  hasUpi : Bool
  hasCde : Bool
  isIso20022Xml : Bool
  maturityDate? : Option YMD
  calcWindow : CalcWindow
  calcYear : Nat
  avgPosUsdCents : Nat
  clearingAlreadyTriggered : Bool
  monthsBelowExit : Nat
  stayedBelowExit : Bool
  exitNoticeSubmitted : Bool
  clearingExemption : ClearingExemption
  exemptionNoticeFiled : Bool
  clearingBizDays : Nat
  monthEndTxns : Nat
  monthsBilled : Nat
  deriving Repr, DecidableEq

structure OtcOutput where
  regimeApplied : String
  mode : Mode
  governingDate : YMD
  reportingRewriteRegime : String
  reportingThresholdExceeded : Bool
  exemptPersonEligible : Bool
  exemptionPermanentlyLost : Bool
  gracePeriodMonths : Nat
  gracePeriodDeadline? : Option YMD
  reportingDeadlineOk : Bool
  reportingBizDaysOverdue : Nat
  rewriteFieldsRequired : Bool
  rewriteFieldsOk : Bool
  calcPeriodStart? : Option YMD
  calcPeriodEnd? : Option YMD
  prescribedDay? : Option YMD
  clearingThresholdReached : Bool
  exitEligible : Bool
  exitedClearing : Bool
  prescribedPersonSubjectToClearing : Bool
  exemptionApplied : Bool
  clearingRequired : Bool
  clearingDeadlineOk : Bool
  clearingBizDaysOverdue : Nat
  retentionEarliestDestruction? : Option YMD
  trFeeRegimeActive : Bool
  grossFeeHkCents : Nat
  annualCapApplies : Bool
  annualCapHkCents : Nat
  payableFeeHkCents : Nat
  allGatesPassed : Bool
  deriving Repr, DecidableEq

def evalOtc (inp : OtcInput) : OtcOutput :=
  let rwReq := rewriteFieldsRequired inp.governingDate
  let rwRegime := if rwReq then "iso20022_uti_upi_cde" else "legacy_hktr"
  match inp.mode with
  | .reportingExemption =>
    let exceeded := reportingThresholdExceeded inp.notionalUsdCents
    let permLost := inp.everExceeded || exceeded
    let exemptOk := isExemptPersonEligible inp.notionalUsdCents inp.everExceeded inp.everReported inp.conductedHkNonExempt
    let graceM := if exemptOk then 0 else reportingGraceMonths
    let graceDt? := match inp.startingDate? with
      | some d => if !exemptOk then some (addCalendarMonthsClamped d graceM) else Option.none
      | Option.none => Option.none
    { regimeApplied := s!"cap571al_{rwRegime}"
      mode := inp.mode
      governingDate := inp.governingDate
      reportingRewriteRegime := rwRegime
      reportingThresholdExceeded := exceeded
      exemptPersonEligible := exemptOk
      exemptionPermanentlyLost := permLost
      gracePeriodMonths := graceM
      gracePeriodDeadline? := graceDt?
      reportingDeadlineOk := true
      reportingBizDaysOverdue := 0
      rewriteFieldsRequired := false
      rewriteFieldsOk := true
      calcPeriodStart? := Option.none
      calcPeriodEnd? := Option.none
      prescribedDay? := Option.none
      clearingThresholdReached := false
      exitEligible := false
      exitedClearing := false
      prescribedPersonSubjectToClearing := false
      exemptionApplied := false
      clearingRequired := false
      clearingDeadlineOk := true
      clearingBizDaysOverdue := 0
      retentionEarliestDestruction? := Option.none
      trFeeRegimeActive := false
      grossFeeHkCents := 0
      annualCapApplies := false
      annualCapHkCents := 0
      payableFeeHkCents := 0
      allGatesPassed := exemptOk }
  | .reportingDeadline =>
    let dOk := reportingDeadlineOk inp.reportingBizDays
    let overdue := reportingOverdueDays inp.reportingBizDays
    let rwOk := rewriteFieldsOk rwReq inp.hasUti inp.hasUpi inp.hasCde inp.isIso20022Xml
    let retDt? := inp.maturityDate?.map (fun d => addCalendarMonthsClamped d (recordRetentionYears * 12))
    { regimeApplied := s!"cap571al_{rwRegime}"
      mode := inp.mode
      governingDate := inp.governingDate
      reportingRewriteRegime := rwRegime
      reportingThresholdExceeded := false
      exemptPersonEligible := false
      exemptionPermanentlyLost := false
      gracePeriodMonths := 0
      gracePeriodDeadline? := Option.none
      reportingDeadlineOk := dOk
      reportingBizDaysOverdue := overdue
      rewriteFieldsRequired := rwReq
      rewriteFieldsOk := rwOk
      calcPeriodStart? := Option.none
      calcPeriodEnd? := Option.none
      prescribedDay? := Option.none
      clearingThresholdReached := false
      exitEligible := false
      exitedClearing := false
      prescribedPersonSubjectToClearing := false
      exemptionApplied := false
      clearingRequired := false
      clearingDeadlineOk := true
      clearingBizDaysOverdue := 0
      retentionEarliestDestruction? := retDt?
      trFeeRegimeActive := false
      grossFeeHkCents := 0
      annualCapApplies := false
      annualCapHkCents := 0
      payableFeeHkCents := 0
      allGatesPassed := dOk && rwOk }
  | .clearingObligation =>
    let (cpStart, cpEnd, pDay) := schedule2Dates inp.calcWindow inp.calcYear
    let reached := clearingThresholdReached inp.avgPosUsdCents
    let exElig := clearingExitEligible inp.clearingAlreadyTriggered inp.avgPosUsdCents inp.monthsBelowExit inp.stayedBelowExit
    let exited := exElig && inp.exitNoticeSubmitted
    let subject := (reached || inp.clearingAlreadyTriggered) && !exited
    let exApplied := clearingExemptionApplied inp.clearingExemption inp.exemptionNoticeFiled
    let clrReq := subject && !exApplied
    let cOk := clearingDeadlineOk clrReq inp.clearingBizDays
    let cOver := clearingOverdueDays clrReq inp.clearingBizDays
    let retDt? := inp.maturityDate?.map (fun d => addCalendarMonthsClamped d (recordRetentionYears * 12))
    let regime := if cpStart.toKey < cap571AnFormulaicStart.toKey then "cap571an_fixed_schedule_2" else "cap571an_formulaic_recurring"
    { regimeApplied := regime
      mode := inp.mode
      governingDate := inp.governingDate
      reportingRewriteRegime := rwRegime
      reportingThresholdExceeded := false
      exemptPersonEligible := false
      exemptionPermanentlyLost := false
      gracePeriodMonths := 0
      gracePeriodDeadline? := Option.none
      reportingDeadlineOk := true
      reportingBizDaysOverdue := 0
      rewriteFieldsRequired := false
      rewriteFieldsOk := true
      calcPeriodStart? := some cpStart
      calcPeriodEnd? := some cpEnd
      prescribedDay? := some pDay
      clearingThresholdReached := reached
      exitEligible := exElig
      exitedClearing := exited
      prescribedPersonSubjectToClearing := subject
      exemptionApplied := exApplied
      clearingRequired := clrReq
      clearingDeadlineOk := cOk
      clearingBizDaysOverdue := cOver
      retentionEarliestDestruction? := retDt?
      trFeeRegimeActive := false
      grossFeeHkCents := 0
      annualCapApplies := false
      annualCapHkCents := 0
      payableFeeHkCents := 0
      allGatesPassed := cOk }
  | .hktrReportingFee =>
    let (gross, active, capApp, capCents, payable) := calcHktrFee inp.governingDate inp.monthEndTxns inp.monthsBilled
    let regime :=
      if !active then "pre_cap571ao"
      else if capApp then "cap571ao_capped_1_5m"
      else "cap571ao_uncapped"
    { regimeApplied := regime
      mode := inp.mode
      governingDate := inp.governingDate
      reportingRewriteRegime := rwRegime
      reportingThresholdExceeded := false
      exemptPersonEligible := false
      exemptionPermanentlyLost := false
      gracePeriodMonths := 0
      gracePeriodDeadline? := Option.none
      reportingDeadlineOk := true
      reportingBizDaysOverdue := 0
      rewriteFieldsRequired := false
      rewriteFieldsOk := true
      calcPeriodStart? := Option.none
      calcPeriodEnd? := Option.none
      prescribedDay? := Option.none
      clearingThresholdReached := false
      exitEligible := false
      exitedClearing := false
      prescribedPersonSubjectToClearing := false
      exemptionApplied := false
      clearingRequired := false
      clearingDeadlineOk := true
      clearingBizDaysOverdue := 0
      retentionEarliestDestruction? := Option.none
      trFeeRegimeActive := active
      grossFeeHkCents := gross
      annualCapApplies := capApp
      annualCapHkCents := capCents
      payableFeeHkCents := payable
      allGatesPassed := true }

/-! ## Universal Statutory Theorems (Pure Lean 4.36.0) -/

theorem reporting_threshold_exact_boundary (notional : Nat) :
    (reportingThresholdExceeded notional = true ↔ notional > reportingThresholdUsdCents) ∧
    reportingThresholdExceeded reportingThresholdUsdCents = false := by
  constructor
  · simp [reportingThresholdExceeded]
  · decide

theorem exempt_person_permanent_loss
    (notional : Nat) (everExceeded everReported conductedHk : Bool) :
    (everExceeded = true →
      isExemptPersonEligible notional true everReported conductedHk = false) ∧
    (everReported = true →
      isExemptPersonEligible notional everExceeded true conductedHk = false) ∧
    (conductedHk = true →
      isExemptPersonEligible notional everExceeded everReported true = false) ∧
    (notional > reportingThresholdUsdCents →
      isExemptPersonEligible notional everExceeded everReported conductedHk = false) := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro _; simp [isExemptPersonEligible]
  · intro _; simp [isExemptPersonEligible]
  · intro _; simp [isExemptPersonEligible]
  · intro h
    simp [isExemptPersonEligible, reportingThresholdExceeded, h]

theorem reporting_deadline_t2_exact (bizDays : Nat) :
    (reportingDeadlineOk bizDays = true ↔ bizDays ≤ reportingDeadlineBizDays) ∧
    (reportingOverdueDays bizDays = 0 ↔ bizDays ≤ reportingDeadlineBizDays) := by
  constructor
  · simp [reportingDeadlineOk]
  · unfold reportingOverdueDays
    split <;> omega

theorem reporting_rewrite_cutoff_routing
    (govDt : YMD) (hasUti hasUpi hasCde isIsoXml : Bool) :
    (rewriteFieldsRequired govDt = true ↔ govDt.toKey ≥ 20250929) ∧
    (govDt.toKey ≥ 20250929 →
      (rewriteFieldsOk (rewriteFieldsRequired govDt) hasUti hasUpi hasCde isIsoXml = true ↔
        hasUti = true ∧ hasUpi = true ∧ hasCde = true ∧ isIsoXml = true)) ∧
    (govDt.toKey < 20250929 →
      rewriteFieldsOk (rewriteFieldsRequired govDt) hasUti hasUpi hasCde isIsoXml = true) := by
  have hc : cap571AlRewriteCutoff.toKey = 20250929 := rfl
  refine ⟨?_, ?_, ?_⟩
  · simp [rewriteFieldsRequired, hc]
  · intro h
    have hrw : rewriteFieldsRequired govDt = true := by
      simp [rewriteFieldsRequired, hc]
      exact h
    simp [hrw, rewriteFieldsOk, Bool.and_eq_true, and_assoc]
  · intro h
    have hrw : rewriteFieldsRequired govDt = false := by
      simp [rewriteFieldsRequired, hc]
      exact h
    simp [hrw, rewriteFieldsOk]

theorem clearing_threshold_20b_and_sticky (avgPos : Nat) :
    (clearingThresholdReached avgPos = true ↔ avgPos ≥ clearingThresholdUsdCents) ∧
    clearingThresholdReached clearingThresholdUsdCents = true := by
  constructor
  · simp [clearingThresholdReached]
  · decide

theorem clearing_exit_14b_12m_strict
    (alreadyTriggered : Bool) (avgPos monthsBelow : Nat) (stayedBelow : Bool) :
    (clearingExitEligible alreadyTriggered avgPos monthsBelow stayedBelow = true ↔
      alreadyTriggered = true ∧
      avgPos < clearingExitThresholdUsdCents ∧
      monthsBelow ≥ clearingExitConsecMonths ∧
      stayedBelow = true) ∧
    clearingExitEligible alreadyTriggered clearingExitThresholdUsdCents monthsBelow stayedBelow = false := by
  constructor
  · simp [clearingExitEligible, Bool.and_eq_true, and_assoc]
  · simp [clearingExitEligible]

theorem clearing_affiliate_exemption_requires_notice (noticeFiled : Bool) :
    clearingExemptionApplied .exemptAffiliateR8 noticeFiled = noticeFiled ∧
    clearingExemptionApplied .none noticeFiled = false ∧
    clearingExemptionApplied .designatedJurisdictionR9 noticeFiled = true ∧
    clearingExemptionApplied .portfolioCompressionR10 noticeFiled = true := by
  simp [clearingExemptionApplied]

theorem clearing_deadline_t1_and_exempt_relief (required : Bool) (bizDays : Nat) :
    (required = false → clearingDeadlineOk false bizDays = true ∧ clearingOverdueDays false bizDays = 0) ∧
    (required = true → (clearingDeadlineOk true bizDays = true ↔ bizDays ≤ clearingDeadlineBizDays)) := by
  constructor
  · intro _; simp [clearingDeadlineOk, clearingOverdueDays]
  · intro _; simp [clearingDeadlineOk]

theorem schedule2_prescribed_day_mapping (y : Nat) :
    schedule2Dates .marchMay y =
      ({ year := y, month := 3, day := 1 },
       { year := y, month := 5, day := 31 },
       { year := y + 1, month := 1, day := 1 }) ∧
    schedule2Dates .sepNov y =
      ({ year := y, month := 9, day := 1 },
       { year := y, month := 11, day := 30 },
       { year := y + 1, month := 7, day := 1 }) := by
  simp [schedule2Dates]

theorem hktr_fee_regimes_and_cap_monotone
    (govDt : YMD) (t1 t2 m1 m2 : Nat) :
    (govDt.toKey < 20160501 → (calcHktrFee govDt t1 m1).2.2.2.2 = 0) ∧
    (20160501 ≤ govDt.toKey ∧ govDt.toKey < 20170701 →
      (calcHktrFee govDt t1 m1).2.2.2.2 ≤ priorAnnualCapHkCents) ∧
    (20170701 ≤ govDt.toKey →
      (calcHktrFee govDt t1 m1).2.2.2.2 = t1 * m1 * feePerTxnMonthHkCents) ∧
    (t1 ≤ t2 → m1 ≤ m2 →
      (calcHktrFee govDt t1 m1).2.2.2.2 ≤ (calcHktrFee govDt t2 m2).2.2.2.2) := by
  have hc1 : cap571AoCommencement.toKey = 20160501 := rfl
  have hc2 : cap571AoCapRemoved.toKey = 20170701 := rfl
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro h
    have hlt : govDt.toKey < cap571AoCommencement.toKey := by omega
    simp [calcHktrFee, hlt]
  · intro ⟨hlo, hhi⟩
    have hnotlt : ¬ govDt.toKey < cap571AoCommencement.toKey := by omega
    have hcap : govDt.toKey < cap571AoCapRemoved.toKey := by omega
    simp [calcHktrFee, hnotlt, hcap, Nat.min_le_right]
  · intro h
    have hnotlt : ¬ govDt.toKey < cap571AoCommencement.toKey := by omega
    have hnotcap : ¬ govDt.toKey < cap571AoCapRemoved.toKey := by omega
    simp [calcHktrFee, hnotlt, hnotcap]
  · intro ht hm
    have hprod : t1 * m1 * feePerTxnMonthHkCents ≤ t2 * m2 * feePerTxnMonthHkCents :=
      Nat.mul_le_mul_right _ (Nat.mul_le_mul ht hm)
    by_cases h1 : govDt.toKey < cap571AoCommencement.toKey
    · simp [calcHktrFee, h1]
    · by_cases h2 : govDt.toKey < cap571AoCapRemoved.toKey
      · simp [calcHktrFee, h1, h2]
        exact Nat.le_min.mpr ⟨Nat.le_trans (Nat.min_le_left _ _) hprod, Nat.min_le_right _ _⟩
      · simp [calcHktrFee, h1, h2]
        exact hprod

theorem evalOtc_reporting_exemption_permanent_loss
    (inp : OtcInput) (hm : inp.mode = .reportingExemption) (he : inp.everExceeded = true) :
    (evalOtc inp).exemptPersonEligible = false ∧
    (evalOtc inp).exemptionPermanentlyLost = true ∧
    (evalOtc inp).gracePeriodMonths = reportingGraceMonths := by
  simp [evalOtc, hm, he, isExemptPersonEligible]

theorem evalOtc_clearing_exit_strict
    (inp : OtcInput) (hm : inp.mode = .clearingObligation)
    (hge : inp.avgPosUsdCents ≥ clearingExitThresholdUsdCents ∨ inp.exitNoticeSubmitted = false) :
    (evalOtc inp).exitedClearing = false := by
  cases hge with
  | inl hpos =>
    simp [evalOtc, hm, clearingExitEligible]
    intro _ _ hlt
    omega
  | inr hno =>
    simp [evalOtc, hm, hno]

theorem evalOtc_tr_fee_capped_before_2017_07_01
    (inp : OtcInput) (hm : inp.mode = .hktrReportingFee)
    (hlo : 20160501 ≤ inp.governingDate.toKey) (hhi : inp.governingDate.toKey < 20170701) :
    (evalOtc inp).payableFeeHkCents ≤ priorAnnualCapHkCents ∧
    (evalOtc inp).annualCapApplies = true := by
  have hc1 : cap571AoCommencement.toKey = 20160501 := rfl
  have hc2 : cap571AoCapRemoved.toKey = 20170701 := rfl
  have hnotlt : ¬ inp.governingDate.toKey < cap571AoCommencement.toKey := by omega
  have hcap : inp.governingDate.toKey < cap571AoCapRemoved.toKey := by omega
  simp [evalOtc, hm, calcHktrFee, hnotlt, hcap, Nat.min_le_right]

/-! ## Strict CLI Parsing & JSON Rendering -/

private def isAllDigits (s : String) : Bool :=
  !s.isEmpty && s.toList.all (fun c => c ≥ '0' && c ≤ '9')

private def parseStrictNat (s : String) : Option Nat :=
  if !isAllDigits s then Option.none
  else if s.length > 1 && s.startsWith "0" then Option.none
  else s.toNat?

private def parseNatCli (field s : String) : Except String Nat :=
  match parseStrictNat s with
  | some n => .ok n
  | Option.none => .error s!"Invalid strict non-negative integer for {field}: {s}"

private def parseBoolCli (field s : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"Invalid boolean for {field}: {s}"

private def parseISOStrict (s : String) : Option YMD :=
  if s.length != 10 then Option.none
  else
    match s.splitOn "-" with
    | [yStr, mStr, dStr] =>
      if yStr.length == 4 && mStr.length == 2 && dStr.length == 2 &&
          isAllDigits yStr && isAllDigits mStr && isAllDigits dStr then
        match yStr.toNat?, mStr.toNat?, dStr.toNat? with
        | some y, some m, some d =>
          let maxDay := daysInMonth y m
          if y ≥ 1900 && y ≤ 2100 && m ≥ 1 && m ≤ 12 && d ≥ 1 && d ≤ maxDay then
            some { year := y, month := m, day := d }
          else Option.none
        | _, _, _ => Option.none
      else Option.none
    | _ => Option.none

private def parseIsoReq (field s : String) : Except String YMD :=
  match parseISOStrict s with
  | some d => .ok d
  | Option.none => .error s!"Invalid canonical ISO date for {field}: {s}"

private def parseIsoOpt (field s : String) : Except String (Option YMD) :=
  if s == "-" then .ok Option.none
  else
    match parseISOStrict s with
    | some d => .ok (some d)
    | Option.none => .error s!"Invalid canonical ISO date for {field}: {s}"

private def jOptDate : Option YMD → String
  | some d => jStr d.toISO
  | Option.none => "null"

def renderOtcJson (r : OtcOutput) : String :=
  jObj [
    ("ok", jBool true),
    ("rule_id", jStr otcRuleId),
    ("verification_tier", jStr otcVerificationTier),
    ("regime_applied", jStr r.regimeApplied),
    ("mode", jStr r.mode.toSlug),
    ("governing_date", jStr r.governingDate.toISO),
    ("reporting_rewrite_regime", jStr r.reportingRewriteRegime),
    ("reporting_threshold_usd_cents", jNat reportingThresholdUsdCents),
    ("reporting_threshold_exceeded", jBool r.reportingThresholdExceeded),
    ("exempt_person_eligible", jBool r.exemptPersonEligible),
    ("exemption_permanently_lost", jBool r.exemptionPermanentlyLost),
    ("grace_period_months", jNat r.gracePeriodMonths),
    ("grace_period_deadline", jOptDate r.gracePeriodDeadline?),
    ("reporting_deadline_business_days", jNat reportingDeadlineBizDays),
    ("reporting_deadline_ok", jBool r.reportingDeadlineOk),
    ("reporting_business_days_overdue", jNat r.reportingBizDaysOverdue),
    ("rewrite_fields_required", jBool r.rewriteFieldsRequired),
    ("rewrite_fields_ok", jBool r.rewriteFieldsOk),
    ("clearing_threshold_usd_cents", jNat clearingThresholdUsdCents),
    ("clearing_exit_threshold_usd_cents", jNat clearingExitThresholdUsdCents),
    ("calc_period_start_date", jOptDate r.calcPeriodStart?),
    ("calc_period_end_date", jOptDate r.calcPeriodEnd?),
    ("prescribed_day", jOptDate r.prescribedDay?),
    ("clearing_threshold_reached", jBool r.clearingThresholdReached),
    ("exit_eligible", jBool r.exitEligible),
    ("exited_clearing", jBool r.exitedClearing),
    ("prescribed_person_subject_to_clearing", jBool r.prescribedPersonSubjectToClearing),
    ("exemption_applied", jBool r.exemptionApplied),
    ("clearing_required", jBool r.clearingRequired),
    ("clearing_deadline_business_days", jNat clearingDeadlineBizDays),
    ("clearing_deadline_ok", jBool r.clearingDeadlineOk),
    ("clearing_business_days_overdue", jNat r.clearingBizDaysOverdue),
    ("record_retention_years", jNat recordRetentionYears),
    ("record_retention_earliest_destruction_date", jOptDate r.retentionEarliestDestruction?),
    ("tr_fee_regime_active", jBool r.trFeeRegimeActive),
    ("fee_per_txn_month_hk_cents", jNat feePerTxnMonthHkCents),
    ("gross_fee_hk_cents", jNat r.grossFeeHkCents),
    ("annual_cap_applies", jBool r.annualCapApplies),
    ("annual_cap_hk_cents", jNat r.annualCapHkCents),
    ("payable_fee_hk_cents", jNat r.payableFeeHkCents),
    ("all_gates_passed", jBool r.allGatesPassed),
    ("lean_theorems", jArr (otcLeanTheorems.map jStr))
  ]

def runOtcCli (args : List String) : IO UInt32 := do
  match args with
  | [modeStr, govStr, notionalStr, everExcStr, everRepStr, condHkStr, startStr,
     evtDtStr, repDtStr, repBdStr, utiStr, upiStr, cdeStr, isoXmlStr, matStr,
     cpWinStr, cpYearStr, avgPosStr, alreadyTrigStr, monthsBelowStr, stayedStr,
     exitSubStr, exStr, exNotStr, clrBdStr, txnsStr, monthsBillStr] =>
    let res : Except String String := do
      let mode ← match parseMode modeStr with
        | some m => .ok m
        | Option.none => .error s!"Invalid mode: {modeStr}"
      let govDt ← parseIsoReq "governing_date" govStr
      let notional ← parseNatCli "aggregate_outstanding_notional_usd_cents" notionalStr
      if notional > maxAmountBound then .error "aggregate_outstanding_notional_usd_cents out of range"
      let everExc ← parseBoolCli "ever_exceeded_threshold" everExcStr
      let everRep ← parseBoolCli "ever_previously_reported" everRepStr
      let condHk ← parseBoolCli "conducted_in_hk_non_exempt" condHkStr
      let startDt? ← parseIsoOpt "starting_date" startStr
      let evtDt? ← parseIsoOpt "event_date" evtDtStr
      let repDt? ← parseIsoOpt "report_date" repDtStr
      let repBd ← parseNatCli "business_days_elapsed" repBdStr
      if repBd > maxDaysBound then .error "business_days_elapsed out of range"
      let uti ← parseBoolCli "has_uti" utiStr
      let upi ← parseBoolCli "has_upi" upiStr
      let cde ← parseBoolCli "has_cde" cdeStr
      let isoXml ← parseBoolCli "is_iso20022_xml" isoXmlStr
      let matDt? ← parseIsoOpt "maturity_or_termination_date" matStr
      if mode == .reportingDeadline then
        match evtDt?, repDt? with
        | some ed, some rd =>
          let edNum := toDayNum ed
          let rdNum := toDayNum rd
          if rdNum < edNum then .error "report_date must be on or after event_date"
          if repBd > rdNum - edNum then .error "business_days_elapsed exceeds calendar days elapsed"
          match matDt? with
          | some md => if toDayNum md < edNum then .error "maturity_or_termination_date must be on or after event_date"
          | Option.none => pure ()
        | _, _ => .error "event_date and report_date are required for mode='reporting_deadline'"
      let cpWin ← match parseCalcWindow cpWinStr with
        | some w => .ok w
        | Option.none => .error s!"Invalid calc_period_window: {cpWinStr}"
      let cpYear ← parseNatCli "calc_period_year" cpYearStr
      if cpYear < 2016 || cpYear > 2100 then .error "calc_period_year out of range"
      if mode == .clearingObligation then
        let (cpStart, _, _) := schedule2Dates cpWin cpYear
        if cpStart.toKey < cap571AnFirstCalcStart.toKey then
          .error "First Cap. 571AN Schedule 2 calculation period started 2016-09-01"
      let avgPos ← parseNatCli "calc_period_avg_position_usd_cents" avgPosStr
      if avgPos > maxAmountBound then .error "calc_period_avg_position_usd_cents out of range"
      let alreadyTrig ← parseBoolCli "clearing_already_triggered" alreadyTrigStr
      let monthsBelow ← parseNatCli "consecutive_months_below_exit_threshold" monthsBelowStr
      if monthsBelow > maxMonthsBelowBound then .error "consecutive_months_below_exit_threshold out of range"
      let stayed ← parseBoolCli "position_stayed_below_exit_since_period" stayedStr
      let exitSub ← parseBoolCli "exit_notice_submitted" exitSubStr
      let ex ← match parseClearingExemption exStr with
        | some e => .ok e
        | Option.none => .error s!"Invalid clearing_exemption: {exStr}"
      let exNot ← parseBoolCli "exemption_notice_filed" exNotStr
      let clrBd ← parseNatCli "clearing_business_days_elapsed" clrBdStr
      if clrBd > maxDaysBound then .error "clearing_business_days_elapsed out of range"
      let txns ← parseNatCli "month_end_outstanding_transactions" txnsStr
      if txns > maxCountBound then .error "month_end_outstanding_transactions out of range"
      let monthsBill ← parseNatCli "months_billed" monthsBillStr
      if monthsBill < 1 || monthsBill > 12 then .error "months_billed out of range (1..12)"
      .ok (renderOtcJson (evalOtc {
        mode := mode
        governingDate := govDt
        notionalUsdCents := notional
        everExceeded := everExc
        everReported := everRep
        conductedHkNonExempt := condHk
        startingDate? := startDt?
        eventDate? := evtDt?
        reportDate? := repDt?
        reportingBizDays := repBd
        hasUti := uti
        hasUpi := upi
        hasCde := cde
        isIso20022Xml := isoXml
        maturityDate? := matDt?
        calcWindow := cpWin
        calcYear := cpYear
        avgPosUsdCents := avgPos
        clearingAlreadyTriggered := alreadyTrig
        monthsBelowExit := monthsBelow
        stayedBelowExit := stayed
        exitNoticeSubmitted := exitSub
        clearingExemption := ex
        exemptionNoticeFiled := exNot
        clearingBizDays := clrBd
        monthEndTxns := txns
        monthsBilled := monthsBill
      }))
    match res with
    | .ok out =>
      IO.println out
      return 0
    | .error err =>
      IO.println (jObj [("ok", jBool false), ("error", jStr err)])
      return 1
  | _ =>
    IO.eprintln "Usage: hk-rules cap571-otc-derivatives <27 positional args>"
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap571-otc-derivatives", runOtcCli)
]

end HKRules.Rules.SFC.OtcDerivativesReportingClearing
