/-
  HKRules.Rules.IRD.ObjectionAppealS64S66
  Clean-room formalization of Hong Kong Inland Revenue Ordinance (Cap. 112):
  - s. 64(1): 1-month assessment objection window with Cap. 1 s. 71(1)(b) rollover
  - s. 66(1)-(2), 67, 68(9), 69 & Sch. 5 Pt. 1: 1-month Board of Review appeal,
    21-day CFI transfer notice, 2016-04-01 HK$5,000 -> HK$25,000 costs cap and
    leave-to-appeal reform
  - s. 70A(1)-(2): error-or-omission / arithmetical error claim (later of 6 years
    after YoA end or 6 months after notice served), prevailing-practice proviso
  - s. 71(1), (2), (5), (5A): 5% and further 10% late-tax surcharges after 6 months
    with formal holdover deduction and exact cent conservation
  - s. 82A(1)-(7) & s. 82B(1)-(3): treble-tax (3x) vs 1x additional-tax ceiling,
    commencement dates, minimum 21-day representation notice, and 1-month direct
    Board of Review appeal

  Pure Lean 4.36.0 using exact integer arithmetic only.
-/

import HKRules.Kernel.ClaimAudit
import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json
import HKRules.Kernel.Money
import HKRules.Rules.Cap117.StampingRollover

namespace HKRules.Rules.IRD.ObjectionAppealS64S66

open HKRules.Kernel.ClaimAudit
open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json
open HKRules.Kernel.Money
open HKRules.Rules.Cap117.StampingRollover (toDayNum fromDayNum isBlockedDay rolloverDayNum rollover_some_iff_next_eligible_within_fuel)

/-! ## Statutory Constants -/

def borReformCutoff : YMD := { year := 2016, month := 4, day := 1 }
def surchargeFromDate : YMD := { year := 2012, month := 2, day := 9 }
def s82aBaselineDate : YMD := { year := 2010, month := 3, day := 12 }
def s82aTpDate : YMD := { year := 2018, month := 7, day := 13 }
def s82aFsieDate : YMD := { year := 2023, month := 1, day := 1 }
def s82aTopUpDate : YMD := { year := 2025, month := 6, day := 6 }
def lastAllowedDate : YMD := { year := 2099, month := 12, day := 31 }

def s64WindowMonths : Nat := 1
def s66WindowMonths : Nat := 1
def s67TransferNoticeDays : Nat := 21
def costsCapPre2016Cents : Cents := 500000
def costsCapPost2016Cents : Cents := 2500000
def s69CaRefusalWindowDays : Nat := 14
def s70aAfterYoaYears : Nat := 6
def s70aAfterNoticeMonths : Nat := 6
def s70aRefusalObjMonths : Nat := 1
def s71FirstMaxPercent : Nat := 5
def s71FurtherMaxPercent : Nat := 10
def s71FurtherAfterMonths : Nat := 6
def s82aMinRepDays : Nat := 21
def s82bAppealMonths : Nat := 1
def maxCents : Cents := 1000000000000000
def maxWeatherDates : Nat := 60
def rolloverFuel : Nat := 366

/-! ## Exported Theorem Lists -/

def s64LeanTheorems : List String := [
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s64_rollover_ge_raw_and_unblocked",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s64_valid_without_extension_iff",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s64_estimated_without_return_never_valid",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s64_holiday_coverage_stepdown_honesty"
]

def s66LeanTheorems : List String := [
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s66_costs_cap_cutoff_exact",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s66_valid_in_time_iff",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s66_missing_enclosure_or_service_invalid",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s66_holiday_coverage_stepdown_honesty"
]

def s70aLeanTheorems : List String := [
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s70a_raw_deadline_is_max_of_limbs",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s70a_eligible_iff_all_gates",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s70a_prevailing_practice_bars_correction",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s70a_holiday_coverage_stepdown_honesty"
]

def s71LeanTheorems : List String := [
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s71_first_surcharge_cap_exact",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s71_further_surcharge_cap_exact",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s71_balance_overpaid_conservation",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s71_full_holdover_eliminates_surcharge"
]

def s82aLeanTheorems : List String := [
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_multiple_is_zero_one_or_three",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_ceiling_bounds_and_bar_zero",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_under_21d_representation_defective",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_costs_cap_cutoff_exact",
  "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_holiday_coverage_stepdown_honesty"
]

/-! ## Shared Calendar & Coverage Helpers -/

def addMonths (d : YMD) (months : Nat) : YMD :=
  let idx := d.year * 12 + (d.month - 1) + months
  let y := idx / 12
  let m := idx % 12 + 1
  { year := y, month := m, day := min d.day (daysInMonth y m) }

def tierForHolidayCoverage (complete : Bool) : VerificationTier :=
  if complete then .tier3Lean4Proved else .tier1OfficialVectors

def spanYears (lo hi : Nat) : List Nat :=
  if hi < lo then [] else (List.range (hi - lo + 1)).map (fun k => lo + k)

private def distinctSortedNats (xs : List Nat) : List Nat :=
  let dedup := xs.foldl (fun acc x => if acc.contains x then acc else x :: acc) []
  dedup.mergeSort (fun a b => decide (a ≤ b))

def nextOpenDay (holDays weatherDays : List Nat) (d : YMD) : Except String (YMD × Nat) :=
  let raw := toDayNum d
  match rolloverDayNum holDays weatherDays rolloverFuel raw with
  | some (eff, steps) => .ok (fromDayNum eff, steps)
  | none => .error "Rollover fuel exhausted."

def borCostsCapCents (postReform : Bool) : Cents :=
  if postReform then costsCapPost2016Cents else costsCapPre2016Cents

/-! ## Mode 1: Cap. 112 s. 64(1) Objection -/

def s64Outcome (grounds estOk inTime reason : Bool) : String :=
  if !grounds then "invalid_missing_precise_grounds"
  else if !estOk then "invalid_missing_return_s59_3"
  else if inTime then "valid_in_time"
  else if reason then "late_extension_discretionary"
  else "out_of_time_final_s70"

def s64EstOk (isEst retEnc : Bool) : Bool :=
  (!isEst) || retEnc

def s64ValidWithoutExt (grounds isEst retEnc inTime : Bool) : Bool :=
  grounds && s64EstOk isEst retEnc && inTime

structure S64Result where
  noticeDate : YMD
  filingDate : YMD
  rawDeadline : YMD
  effectiveDeadline : YMD
  rolloverDays : Nat
  inTime : Bool
  estimatedReturnOk : Bool
  validWithoutExtension : Bool
  outcome : String
  s70Final : Bool
  holidayCoverageYears : List Nat
  holidayCoverageComplete : Bool
  verificationTier : VerificationTier
  deriving Repr, DecidableEq

def evalS64Core
    (notice filing : YMD)
    (isEst retEnc grounds reason : Bool)
    (holDays weatherDays covYears : List Nat) : Except String S64Result := do
  let rawDue := addMonths notice s64WindowMonths
  let (effDue, steps) ← nextOpenDay holDays weatherDays rawDue
  let inTime := decide (toDayNum filing ≤ toDayNum effDue)
  let estOk := s64EstOk isEst retEnc
  let out := s64Outcome grounds estOk inTime reason
  let checked := spanYears rawDue.year effDue.year
  let covSorted := distinctSortedNats covYears
  let complete := checked.all (fun y => covSorted.contains y)
  .ok {
    noticeDate := notice
    filingDate := filing
    rawDeadline := rawDue
    effectiveDeadline := effDue
    rolloverDays := steps
    inTime := inTime
    estimatedReturnOk := estOk
    validWithoutExtension := s64ValidWithoutExt grounds isEst retEnc inTime
    outcome := out
    s70Final := out == "out_of_time_final_s70"
    holidayCoverageYears := covSorted
    holidayCoverageComplete := complete
    verificationTier := tierForHolidayCoverage complete
  }

/-! ## Mode 2: Cap. 112 s. 66 Board of Review Appeal -/

def s66Outcome (enclosuresOk served inTime reason : Bool) : String :=
  if !enclosuresOk then "invalid_missing_enclosures_s66_1"
  else if !served then "invalid_not_served_s66_2"
  else if inTime then "valid_in_time"
  else if reason then "late_extension_discretionary_s66_1a"
  else "out_of_time_barred"

structure S66Result where
  determinationDate : YMD
  appealDate : YMD
  rawDeadline : YMD
  effectiveDeadline : YMD
  rolloverDays : Nat
  inTime : Bool
  enclosuresComplete : Bool
  outcome : String
  post2016Reform : Bool
  borCostsCapCentsVal : Cents
  holidayCoverageYears : List Nat
  holidayCoverageComplete : Bool
  verificationTier : VerificationTier
  deriving Repr, DecidableEq

def evalS66Core
    (det app : YMD)
    (hasDet hasRf hasGr served reason : Bool)
    (holDays weatherDays covYears : List Nat) : Except String S66Result := do
  let rawDue := addMonths det s66WindowMonths
  let (effDue, steps) ← nextOpenDay holDays weatherDays rawDue
  let inTime := decide (toDayNum app ≤ toDayNum effDue)
  let encl := hasDet && hasRf && hasGr
  let out := s66Outcome encl served inTime reason
  let post := decide (borReformCutoff.toKey ≤ det.toKey)
  let checked := spanYears rawDue.year effDue.year
  let covSorted := distinctSortedNats covYears
  let complete := checked.all (fun y => covSorted.contains y)
  .ok {
    determinationDate := det
    appealDate := app
    rawDeadline := rawDue
    effectiveDeadline := effDue
    rolloverDays := steps
    inTime := inTime
    enclosuresComplete := encl
    outcome := out
    post2016Reform := post
    borCostsCapCentsVal := borCostsCapCents post
    holidayCoverageYears := covSorted
    holidayCoverageComplete := complete
    verificationTier := tierForHolidayCoverage complete
  }

/-! ## Mode 3: Cap. 112 s. 70A Error-or-Omission Claim -/

inductive ErrorKind where
  | returnErrorOrOmission
  | arithmeticalError
  | legalInterpretationOnly
  deriving Repr, DecidableEq

def ErrorKind.toSlug : ErrorKind → String
  | .returnErrorOrOmission => "return_error_or_omission"
  | .arithmeticalError => "arithmetical_error"
  | .legalInterpretationOnly => "legal_interpretation_only"

def parseErrorKind : String → Option ErrorKind
  | "return_error_or_omission" => some .returnErrorOrOmission
  | "arithmetical_error" => some .arithmeticalError
  | "legal_interpretation_only" => some .legalInterpretationOnly
  | _ => none

def s70aRawDeadline (sixYearRaw sixMonthRaw : YMD) : YMD × String :=
  if sixMonthRaw.toKey ≤ sixYearRaw.toKey then
    (sixYearRaw, "six_years_after_yoa_end")
  else
    (sixMonthRaw, "six_months_after_notice_served")

def s70aOutcome (inTime eligibleKind prevailing : Bool) : String :=
  if !inTime then "out_of_time_s70a_barred"
  else if !eligibleKind then "ineligible_not_error_or_omission"
  else if prevailing then "barred_prevailing_practice_proviso"
  else "eligible_s70a_correction"

structure S70aResult where
  yoa : String
  yoaEndDate : YMD
  sixYearRaw : YMD
  sixMonthRaw : YMD
  governingLimb : String
  rawDeadline : YMD
  effectiveDeadline : YMD
  rolloverDays : Nat
  inTime : Bool
  errorKind : ErrorKind
  eligibleErrorKind : Bool
  outcome : String
  holidayCoverageYears : List Nat
  holidayCoverageComplete : Bool
  verificationTier : VerificationTier
  deriving Repr, DecidableEq

def evalS70aCore
    (startYear : Nat) (yoa : String) (served claim : YMD)
    (errKind : ErrorKind) (prevailing : Bool)
    (holDays weatherDays covYears : List Nat) : Except String S70aResult := do
  let yoaEnd : YMD := { year := startYear + 1, month := 3, day := 31 }
  let sixYearRaw : YMD := { year := startYear + 1 + s70aAfterYoaYears, month := 3, day := 31 }
  let sixMonthRaw := addMonths served s70aAfterNoticeMonths
  let (rawDue, limb) := s70aRawDeadline sixYearRaw sixMonthRaw
  let (effDue, steps) ← nextOpenDay holDays weatherDays rawDue
  let inTime := decide (toDayNum claim ≤ toDayNum effDue)
  let elig := errKind != .legalInterpretationOnly
  let out := s70aOutcome inTime elig prevailing
  let checked := spanYears rawDue.year effDue.year
  let covSorted := distinctSortedNats covYears
  let complete := checked.all (fun y => covSorted.contains y)
  .ok {
    yoa := yoa
    yoaEndDate := yoaEnd
    sixYearRaw := sixYearRaw
    sixMonthRaw := sixMonthRaw
    governingLimb := limb
    rawDeadline := rawDue
    effectiveDeadline := effDue
    rolloverDays := steps
    inTime := inTime
    errorKind := errKind
    eligibleErrorKind := elig
    outcome := out
    holidayCoverageYears := covSorted
    holidayCoverageComplete := complete
    verificationTier := tierForHolidayCoverage complete
  }

/-! ## Mode 4: Cap. 112 s. 71(5)/(5A) Late-Tax Surcharges -/

structure S71Input where
  dueDate : YMD
  asOfDate : YMD
  taxDueCents : Cents
  heldOverCents : Cents
  paidOnTimeCents : Cents
  paidAfter6mCents : Cents
  deriving Repr, DecidableEq

structure S71Result where
  dueDate : YMD
  asOfDate : YMD
  sixMonthsEnd : YMD
  netPayableCents : Cents
  inDefault : Bool
  over6Months : Bool
  taxInDefaultCents : Cents
  firstSurchargeMaxCents : Cents
  unpaidAfter6mCents : Cents
  furtherSurchargeMaxCents : Cents
  totalSurchargeMaxCents : Cents
  totalPaidCents : Cents
  balanceMaxCents : Cents
  overpaidCents : Cents
  status : String
  deriving Repr, DecidableEq

def evalS71Core (inp : S71Input) : S71Result :=
  let netPayable := inp.taxDueCents - inp.heldOverCents
  let inDef := decide (toDayNum inp.dueDate < toDayNum inp.asOfDate) && decide (inp.paidOnTimeCents < netPayable)
  let taxInDef := if inDef then netPayable - inp.paidOnTimeCents else 0
  let first := (taxInDef * s71FirstMaxPercent) / 100
  let sixEnd := addMonths inp.dueDate s71FurtherAfterMonths
  let over6 := inDef && decide (toDayNum sixEnd < toDayNum inp.asOfDate)
  let unpaid6 := if over6 then (taxInDef + first) - inp.paidAfter6mCents else 0
  let further := (unpaid6 * s71FurtherMaxPercent) / 100
  let totalSur := first + further
  let totalPaid := inp.paidOnTimeCents + inp.paidAfter6mCents
  let owed := netPayable + totalSur
  let balance := owed - totalPaid
  let overpaid := totalPaid - owed
  let st :=
    if over6 then "in_default_over_6m_10pct"
    else if inDef then "in_default_5pct"
    else if decide (toDayNum inp.asOfDate ≤ toDayNum inp.dueDate) && decide (0 < balance) then "up_to_date"
    else "paid_in_time"
  {
    dueDate := inp.dueDate
    asOfDate := inp.asOfDate
    sixMonthsEnd := sixEnd
    netPayableCents := netPayable
    inDefault := inDef
    over6Months := over6
    taxInDefaultCents := taxInDef
    firstSurchargeMaxCents := first
    unpaidAfter6mCents := unpaid6
    furtherSurchargeMaxCents := further
    totalSurchargeMaxCents := totalSur
    totalPaidCents := totalPaid
    balanceMaxCents := balance
    overpaidCents := overpaid
    status := st
  }

/-! ## Mode 5: Cap. 112 s. 82A & s. 82B Additional Tax & Direct BoR Appeal -/

inductive BreachKind where
  | incorrectReturnOrOmission
  | lateReturnOrNonNotification
  | foreignTaxOrTpAdjustment
  | fsieOrPatentBoxS15j
  | topUpTaxReturnS82a1l
  deriving Repr, DecidableEq

def BreachKind.toSlug : BreachKind → String
  | .incorrectReturnOrOmission => "incorrect_return_or_omission"
  | .lateReturnOrNonNotification => "late_return_or_non_notification"
  | .foreignTaxOrTpAdjustment => "foreign_tax_or_tp_adjustment"
  | .fsieOrPatentBoxS15j => "fsie_or_patent_box_s15j"
  | .topUpTaxReturnS82a1l => "top_up_tax_return_s82a_1l"

def BreachKind.sectionStr : BreachKind → String
  | .incorrectReturnOrOmission => "82A(1)(a)-(c)"
  | .lateReturnOrNonNotification => "82A(1)(d)-(e)"
  | .foreignTaxOrTpAdjustment => "82A(1A), (1D), (1F) and (1H)"
  | .fsieOrPatentBoxS15j => "82A(1I)-(1K)"
  | .topUpTaxReturnS82a1l => "82A(1L)"

def BreachKind.inForceFrom : BreachKind → YMD
  | .incorrectReturnOrOmission => s82aBaselineDate
  | .lateReturnOrNonNotification => s82aBaselineDate
  | .foreignTaxOrTpAdjustment => s82aTpDate
  | .fsieOrPatentBoxS15j => s82aFsieDate
  | .topUpTaxReturnS82a1l => s82aTopUpDate

def BreachKind.baseMultiple : BreachKind → Nat
  | .foreignTaxOrTpAdjustment => 1
  | _ => 3

def parseBreachKind : String → Option BreachKind
  | "incorrect_return_or_omission" => some .incorrectReturnOrOmission
  | "late_return_or_non_notification" => some .lateReturnOrNonNotification
  | "foreign_tax_or_tp_adjustment" => some .foreignTaxOrTpAdjustment
  | "fsie_or_patent_box_s15j" => some .fsieOrPatentBoxS15j
  | "top_up_tax_return_s82a_1l" => some .topUpTaxReturnS82a1l
  | _ => none

def s82aMaxMultiple (b : BreachKind) (inForce excuse prosecuted : Bool) : Nat :=
  if (!inForce) || excuse || prosecuted then 0 else b.baseMultiple

def s82aOutcome (inForce prosecuted excuse repValid enclosuresOk served appInTime : Bool) : String :=
  if !inForce then "penalty_not_in_force_at_breach_date"
  else if prosecuted then "penalty_barred_s82a_7_prosecuted"
  else if excuse then "penalty_barred_reasonable_excuse"
  else if !repValid then "procedural_defect_s82a_4_under_21d"
  else if !enclosuresOk then "appeal_invalid_missing_enclosures_s82b_1"
  else if !served then "appeal_invalid_not_served_s82b_2"
  else if appInTime then "appeal_valid_direct_bor_s82b"
  else "appeal_out_of_time_s82b_1a_extension_needed"

structure S82aResult where
  breachKind : BreachKind
  breachDate : YMD
  breachInForce : Bool
  underchargedTaxCents : Cents
  maxMultiple : Nat
  additionalTaxMaxCents : Cents
  taxAndPenaltyMaxCents : Cents
  minRepRawDate : YMD
  minRepEffDate : YMD
  repWindowDays : Nat
  repNoticeValid : Bool
  appealRawDeadline : YMD
  appealEffDeadline : YMD
  appealRolloverDays : Nat
  appealInTime : Bool
  enclosuresComplete : Bool
  borCostsCapCentsVal : Cents
  post2016Reform : Bool
  outcome : String
  holidayCoverageYears : List Nat
  holidayCoverageComplete : Bool
  verificationTier : VerificationTier
  deriving Repr, DecidableEq

def evalS82aCore
    (b : BreachKind) (breachDt : YMD) (undercharged : Cents)
    (excuse prosecuted : Bool)
    (noiDt repDue atDt appDt : YMD)
    (hasNoiReps hasGrounds served : Bool)
    (holDays weatherDays covYears : List Nat) : Except String S82aResult := do
  let inForce := decide (b.inForceFrom.toKey ≤ breachDt.toKey)
  let mult := s82aMaxMultiple b inForce excuse prosecuted
  let ceiling := undercharged * mult
  let repRaw := fromDayNum (toDayNum noiDt + s82aMinRepDays)
  let (repEff, _) ← nextOpenDay holDays weatherDays repRaw
  let repWindowDays := toDayNum repDue - toDayNum noiDt
  let repValid := decide (toDayNum repEff ≤ toDayNum repDue)
  let appRaw := addMonths atDt s82bAppealMonths
  let (appEff, appSteps) ← nextOpenDay holDays weatherDays appRaw
  let appInTime := decide (toDayNum appDt ≤ toDayNum appEff)
  let encl := hasNoiReps && hasGrounds
  let out := s82aOutcome inForce prosecuted excuse repValid encl served appInTime
  let post := decide (borReformCutoff.toKey ≤ atDt.toKey)
  let checked := spanYears repRaw.year repEff.year ++ spanYears appRaw.year appEff.year
  let covSorted := distinctSortedNats covYears
  let complete := checked.all (fun y => covSorted.contains y)
  .ok {
    breachKind := b
    breachDate := breachDt
    breachInForce := inForce
    underchargedTaxCents := undercharged
    maxMultiple := mult
    additionalTaxMaxCents := ceiling
    taxAndPenaltyMaxCents := undercharged + ceiling
    minRepRawDate := repRaw
    minRepEffDate := repEff
    repWindowDays := repWindowDays
    repNoticeValid := repValid
    appealRawDeadline := appRaw
    appealEffDeadline := appEff
    appealRolloverDays := appSteps
    appealInTime := appInTime
    enclosuresComplete := encl
    borCostsCapCentsVal := borCostsCapCents post
    post2016Reform := post
    outcome := out
    holidayCoverageYears := covSorted
    holidayCoverageComplete := complete
    verificationTier := tierForHolidayCoverage complete
  }

/-! ## Universal Kernel-Proved Theorems -/

/-- Whenever Cap. 1 s. 71(1)(b) rollover succeeds, the rolled day is at least the raw day and unblocked. -/
theorem s64_rollover_ge_raw_and_unblocked
    (hols weath : List Nat) (fuel raw eff steps : Nat)
    (h : rolloverDayNum hols weath fuel raw = some (eff, steps)) :
    raw ≤ eff ∧ eff = raw + steps ∧ isBlockedDay hols weath eff = false := by
  have hProp := (rollover_some_iff_next_eligible_within_fuel hols weath fuel raw eff steps).mp h
  have hEq : eff = raw + steps := hProp.1
  exact ⟨by omega, hEq, hProp.2.2.1⟩

theorem s64_valid_without_extension_iff (grounds isEst retEnc inTime : Bool) :
    s64ValidWithoutExt grounds isEst retEnc inTime = true ↔
      grounds = true ∧ (isEst = false ∨ retEnc = true) ∧ inTime = true := by
  cases grounds <;> cases isEst <;> cases retEnc <;> cases inTime <;> simp [s64ValidWithoutExt, s64EstOk]

theorem s64_estimated_without_return_never_valid (grounds inTime : Bool) :
    s64ValidWithoutExt grounds true false inTime = false := by
  cases grounds <;> cases inTime <;> simp [s64ValidWithoutExt, s64EstOk]

theorem s64_holiday_coverage_stepdown_honesty (complete : Bool) :
    (tierForHolidayCoverage complete = .tier1OfficialVectors ↔ complete = false) ∧
      (tierForHolidayCoverage complete = .tier3Lean4Proved ↔ complete = true) := by
  cases complete <;> simp [tierForHolidayCoverage]

theorem s66_costs_cap_cutoff_exact (d : YMD) :
    (d.toKey < borReformCutoff.toKey → borCostsCapCents (decide (borReformCutoff.toKey ≤ d.toKey)) = 500000) ∧
      (borReformCutoff.toKey ≤ d.toKey → borCostsCapCents (decide (borReformCutoff.toKey ≤ d.toKey)) = 2500000) := by
  constructor
  · intro hLt
    have hF : decide (borReformCutoff.toKey ≤ d.toKey) = false := by
      exact decide_eq_false (by omega)
    simp [hF, borCostsCapCents, costsCapPre2016Cents]
  · intro hGe
    have hT : decide (borReformCutoff.toKey ≤ d.toKey) = true := by
      exact decide_eq_true hGe
    simp [hT, borCostsCapCents, costsCapPost2016Cents]

theorem s66_valid_in_time_iff (enclosuresOk served inTime reason : Bool) :
    s66Outcome enclosuresOk served inTime reason = "valid_in_time" ↔
      enclosuresOk = true ∧ served = true ∧ inTime = true := by
  cases enclosuresOk <;> cases served <;> cases inTime <;> cases reason <;> simp [s66Outcome]

theorem s66_missing_enclosure_or_service_invalid (inTime reason : Bool) :
    s66Outcome false true inTime reason = "invalid_missing_enclosures_s66_1" ∧
      s66Outcome true false inTime reason = "invalid_not_served_s66_2" := by
  cases inTime <;> cases reason <;> simp [s66Outcome]

theorem s66_holiday_coverage_stepdown_honesty (complete : Bool) :
    (tierForHolidayCoverage complete = .tier1OfficialVectors ↔ complete = false) ∧
      (tierForHolidayCoverage complete = .tier3Lean4Proved ↔ complete = true) := by
  cases complete <;> simp [tierForHolidayCoverage]

theorem s70a_raw_deadline_is_max_of_limbs (sixYearRaw sixMonthRaw : YMD) :
    let res := s70aRawDeadline sixYearRaw sixMonthRaw
    sixYearRaw.toKey ≤ res.1.toKey ∧ sixMonthRaw.toKey ≤ res.1.toKey ∧
      (res.1 = sixYearRaw ∨ res.1 = sixMonthRaw) := by
  unfold s70aRawDeadline
  by_cases h : sixMonthRaw.toKey ≤ sixYearRaw.toKey
  · simp [h]
  · simp [h]; omega

theorem s70a_eligible_iff_all_gates (inTime eligibleKind prevailing : Bool) :
    s70aOutcome inTime eligibleKind prevailing = "eligible_s70a_correction" ↔
      inTime = true ∧ eligibleKind = true ∧ prevailing = false := by
  cases inTime <;> cases eligibleKind <;> cases prevailing <;> simp [s70aOutcome]

theorem s70a_prevailing_practice_bars_correction (inTime eligibleKind : Bool) :
    s70aOutcome inTime eligibleKind true ≠ "eligible_s70a_correction" := by
  cases inTime <;> cases eligibleKind <;> simp [s70aOutcome]

theorem s70a_holiday_coverage_stepdown_honesty (complete : Bool) :
    (tierForHolidayCoverage complete = .tier1OfficialVectors ↔ complete = false) ∧
      (tierForHolidayCoverage complete = .tier3Lean4Proved ↔ complete = true) := by
  cases complete <;> simp [tierForHolidayCoverage]

theorem s71_first_surcharge_cap_exact (inp : S71Input) :
    let r := evalS71Core inp
    r.firstSurchargeMaxCents = (r.taxInDefaultCents * s71FirstMaxPercent) / 100 ∧
      r.firstSurchargeMaxCents * 100 ≤ r.taxInDefaultCents * s71FirstMaxPercent := by
  dsimp [evalS71Core]
  refine ⟨rfl, ?_⟩
  exact Nat.div_mul_le_self _ 100

theorem s71_further_surcharge_cap_exact (inp : S71Input) :
    let r := evalS71Core inp
    r.furtherSurchargeMaxCents = (r.unpaidAfter6mCents * s71FurtherMaxPercent) / 100 ∧
      r.furtherSurchargeMaxCents * 100 ≤ r.unpaidAfter6mCents * s71FurtherMaxPercent := by
  dsimp [evalS71Core]
  refine ⟨rfl, ?_⟩
  exact Nat.div_mul_le_self _ 100

private theorem nat_sub_conservation (a b : Nat) : (a - b) + b = a + (b - a) := by
  omega

theorem s71_balance_overpaid_conservation (inp : S71Input) :
    let r := evalS71Core inp
    r.balanceMaxCents + r.totalPaidCents = r.netPayableCents + r.totalSurchargeMaxCents + r.overpaidCents := by
  dsimp [evalS71Core]
  exact nat_sub_conservation _ _

theorem s71_full_holdover_eliminates_surcharge (inp : S71Input) (hFull : inp.heldOverCents = inp.taxDueCents) :
    let r := evalS71Core inp
    r.netPayableCents = 0 ∧ r.inDefault = false ∧ r.firstSurchargeMaxCents = 0 ∧ r.furtherSurchargeMaxCents = 0 := by
  dsimp [evalS71Core]
  simp [hFull]

theorem s82a_multiple_is_zero_one_or_three (b : BreachKind) (inForce excuse prosecuted : Bool) :
    let m := s82aMaxMultiple b inForce excuse prosecuted
    m = 0 ∨ m = 1 ∨ m = 3 := by
  cases b <;> cases inForce <;> cases excuse <;> cases prosecuted <;> simp [s82aMaxMultiple, BreachKind.baseMultiple]

theorem s82a_ceiling_bounds_and_bar_zero (b : BreachKind) (tax : Cents) (inForce excuse prosecuted : Bool) :
    let m := s82aMaxMultiple b inForce excuse prosecuted
    tax * m ≤ tax * 3 ∧ ((inForce = false ∨ excuse = true ∨ prosecuted = true) → tax * m = 0) := by
  constructor
  · have hLe : s82aMaxMultiple b inForce excuse prosecuted ≤ 3 := by
      cases b <;> cases inForce <;> cases excuse <;> cases prosecuted <;> simp [s82aMaxMultiple, BreachKind.baseMultiple]
    exact Nat.mul_le_mul_left tax hLe
  · intro hBar
    rcases hBar with hF | hE | hP
    · simp [s82aMaxMultiple, hF]
    · simp [s82aMaxMultiple, hE]
    · simp [s82aMaxMultiple, hP]

theorem s82a_under_21d_representation_defective (enclosuresOk served appInTime : Bool) :
    s82aOutcome true false false false enclosuresOk served appInTime = "procedural_defect_s82a_4_under_21d" := by
  rfl

theorem s82a_costs_cap_cutoff_exact (d : YMD) :
    (d.toKey < borReformCutoff.toKey → borCostsCapCents (decide (borReformCutoff.toKey ≤ d.toKey)) = 500000) ∧
      (borReformCutoff.toKey ≤ d.toKey → borCostsCapCents (decide (borReformCutoff.toKey ≤ d.toKey)) = 2500000) := by
  exact s66_costs_cap_cutoff_exact d

theorem s82a_holiday_coverage_stepdown_honesty (complete : Bool) :
    (tierForHolidayCoverage complete = .tier1OfficialVectors ↔ complete = false) ∧
      (tierForHolidayCoverage complete = .tier3Lean4Proved ↔ complete = true) := by
  cases complete <;> simp [tierForHolidayCoverage]

/-! ## Strict CLI Parsers & JSON Encoders -/

private def jNull : String := "null"

private def jOpt (f : α → String) : Option α → String
  | some v => f v
  | none => jNull

private def parseNatBounded (field s : String) (lo hi : Nat) : Except String Nat :=
  if s.isEmpty || !s.all Char.isDigit || (s.length > 1 && s.startsWith "0") then
    .error s!"Invalid integer for {field}: {s}"
  else
    match s.toNat? with
    | some n =>
      if n ≥ lo && n ≤ hi then .ok n
      else .error s!"{field} out of range [{lo}, {hi}]: {n}"
    | none => .error s!"Invalid integer for {field}: {s}"

private def parseBoolStrict (field s : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"Invalid boolean for {field}: {s}"

private def parseIsoStrict (field s : String) (earliest? : Option YMD := none) : Except String YMD :=
  if s.isEmpty || !s.all (fun c => c.isDigit || c == '-') then
    .error s!"Invalid ISO date for {field}: {s}"
  else
    match parseISO s with
    | none => .error s!"Invalid ISO date for {field}: {s}"
    | some d =>
      if d.toISO != s then
        .error s!"{field} must use canonical YYYY-MM-DD: {s}"
      else if d.toKey > lastAllowedDate.toKey then
        .error s!"{field} must be no later than {lastAllowedDate.toISO}."
      else
        match earliest? with
        | some lo =>
          if d.toKey < lo.toKey then
            .error s!"{field} must be on or after {lo.toISO}."
          else .ok d
        | none => .ok d

private def parseYoaStrict (s : String) : Except String (Nat × String) :=
  if s.length != 7 then
    .error "year_of_assessment must use exact 'YYYY/YY' format."
  else
    match s.splitOn "/" with
    | [p1, p2] =>
      if p1.length != 4 || p2.length != 2 || !p1.all Char.isDigit || !p2.all Char.isDigit then
        .error "year_of_assessment must use ASCII digits in 'YYYY/YY' format."
      else
        match p1.toNat?, p2.toNat? with
        | some sy, some ey =>
          if sy < 1990 || sy > 2090 || ey != (sy + 1) % 100 then
            .error "year_of_assessment must span 1990/91..2090/91 with consistent YY suffix."
          else .ok (sy, s)
        | _, _ => .error "year_of_assessment invalid digits."
    | _ => .error "year_of_assessment must use exact 'YYYY/YY' format."

private def parseDateCsvStrict (field s : String) : Except String (List YMD) :=
  if s == "-" || s.isEmpty then .ok []
  else (s.splitOn ",").mapM (fun item => parseIsoStrict field item)

private def parseYearCsvStrict (field s : String) : Except String (List Nat) :=
  if s == "-" || s.isEmpty then .ok []
  else (s.splitOn ",").mapM (fun item => parseNatBounded field item 1900 2100)

private def parseWeatherArgs (countStr : String) (rest : List String) : Except String (List YMD) := do
  let cnt ← parseNatBounded "severe_weather_dates_count" countStr 0 maxWeatherDates
  if rest.length != cnt then
    throw s!"Expected {cnt} severe_weather_dates, got {rest.length}."
  rest.mapM (fun d => parseIsoStrict "severe_weather_dates" d)

private def encodeS64 (r : S64Result) : String :=
  let thms := if r.verificationTier == .tier3Lean4Proved then s64LeanTheorems else []
  jObj [
    ("ok", jBool true),
    ("mode", jStr "s64_objection"),
    ("verification_tier", jStr r.verificationTier.toSlug),
    ("lean_theorems", jArr (thms.map jStr)),
    ("rule_id", jStr "cap112.s64_objection"),
    ("section", jStr "Cap. 112 s. 64(1)"),
    ("notice_date", jStr r.noticeDate.toISO),
    ("filing_date", jStr r.filingDate.toISO),
    ("raw_deadline", jStr r.rawDeadline.toISO),
    ("effective_deadline", jStr r.effectiveDeadline.toISO),
    ("rollover_days", jNat r.rolloverDays),
    ("in_time", jBool r.inTime),
    ("estimated_return_ok", jBool r.estimatedReturnOk),
    ("valid_without_extension", jBool r.validWithoutExtension),
    ("outcome", jStr r.outcome),
    ("tax_payable_despite_objection", jBool true),
    ("s70_final_if_unaccepted", jBool r.s70Final),
    ("holiday_coverage_years", jArr (r.holidayCoverageYears.map jNat)),
    ("holiday_coverage_complete", jBool r.holidayCoverageComplete)
  ]

private def encodeS66 (r : S66Result) : String :=
  let thms := if r.verificationTier == .tier3Lean4Proved then s66LeanTheorems else []
  let regime := if r.post2016Reform then "leave_to_appeal_cfi_1m_ca_14d" else "case_stated_pre_2016"
  let caWin := if r.post2016Reform then jNat s69CaRefusalWindowDays else jNull
  jObj [
    ("ok", jBool true),
    ("mode", jStr "s66_bor_appeal"),
    ("verification_tier", jStr r.verificationTier.toSlug),
    ("lean_theorems", jArr (thms.map jStr)),
    ("rule_id", jStr "cap112.s66_bor_appeal"),
    ("section", jStr "Cap. 112 ss. 66(1)-(2), 67, 68(9), 69 & Sch. 5 Pt. 1"),
    ("determination_date", jStr r.determinationDate.toISO),
    ("appeal_date", jStr r.appealDate.toISO),
    ("raw_deadline", jStr r.rawDeadline.toISO),
    ("effective_deadline", jStr r.effectiveDeadline.toISO),
    ("rollover_days", jNat r.rolloverDays),
    ("in_time", jBool r.inTime),
    ("enclosures_complete", jBool r.enclosuresComplete),
    ("outcome", jStr r.outcome),
    ("s67_transfer_notice_days", jNat s67TransferNoticeDays),
    ("post_2016_bor_reform", jBool r.post2016Reform),
    ("bor_costs_cap_cents", jNat r.borCostsCapCentsVal),
    ("s69_appeal_regime", jStr regime),
    ("s69_ca_refusal_window_days", caWin),
    ("holiday_coverage_years", jArr (r.holidayCoverageYears.map jNat)),
    ("holiday_coverage_complete", jBool r.holidayCoverageComplete)
  ]

private def encodeS70a (r : S70aResult) : String :=
  let thms := if r.verificationTier == .tier3Lean4Proved then s70aLeanTheorems else []
  jObj [
    ("ok", jBool true),
    ("mode", jStr "s70a_error_claim"),
    ("verification_tier", jStr r.verificationTier.toSlug),
    ("lean_theorems", jArr (thms.map jStr)),
    ("rule_id", jStr "cap112.s70a_error_claim"),
    ("section", jStr "Cap. 112 s. 70A(1)-(2)"),
    ("year_of_assessment", jStr r.yoa),
    ("yoa_end_date", jStr r.yoaEndDate.toISO),
    ("six_year_raw_deadline", jStr r.sixYearRaw.toISO),
    ("six_month_raw_deadline", jStr r.sixMonthRaw.toISO),
    ("governing_limb", jStr r.governingLimb),
    ("raw_deadline", jStr r.rawDeadline.toISO),
    ("effective_deadline", jStr r.effectiveDeadline.toISO),
    ("rollover_days", jNat r.rolloverDays),
    ("in_time", jBool r.inTime),
    ("error_kind", jStr r.errorKind.toSlug),
    ("eligible_error_kind", jBool r.eligibleErrorKind),
    ("outcome", jStr r.outcome),
    ("refusal_objection_window_months", jNat s70aRefusalObjMonths),
    ("holiday_coverage_years", jArr (r.holidayCoverageYears.map jNat)),
    ("holiday_coverage_complete", jBool r.holidayCoverageComplete)
  ]

private def encodeS71 (r : S71Result) : String :=
  jObj [
    ("ok", jBool true),
    ("mode", jStr "s71_surcharge"),
    ("verification_tier", jStr VerificationTier.tier3Lean4Proved.toSlug),
    ("lean_theorems", jArr (s71LeanTheorems.map jStr)),
    ("rule_id", jStr "cap112.s71_surcharge"),
    ("section", jStr "Cap. 112 s. 71(1), (2), (5) and (5A)"),
    ("due_date", jStr r.dueDate.toISO),
    ("as_of_date", jStr r.asOfDate.toISO),
    ("six_months_end", jStr r.sixMonthsEnd.toISO),
    ("net_payable_cents", jNat r.netPayableCents),
    ("in_default", jBool r.inDefault),
    ("over_6_months", jBool r.over6Months),
    ("tax_in_default_cents", jNat r.taxInDefaultCents),
    ("first_surcharge_max_cents", jNat r.firstSurchargeMaxCents),
    ("unpaid_after_6m_cents", jNat r.unpaidAfter6mCents),
    ("further_surcharge_max_cents", jNat r.furtherSurchargeMaxCents),
    ("total_surcharge_max_cents", jNat r.totalSurchargeMaxCents),
    ("total_paid_cents", jNat r.totalPaidCents),
    ("balance_max_cents", jNat r.balanceMaxCents),
    ("overpaid_cents", jNat r.overpaidCents),
    ("status", jStr r.status)
  ]

private def encodeS82a (r : S82aResult) : String :=
  let thms := if r.verificationTier == .tier3Lean4Proved then s82aLeanTheorems else []
  let sec := s!"Cap. 112 ss. {r.breachKind.sectionStr}, 82A(4), 82A(7), 82B(1)-(3) & 68(9)"
  jObj [
    ("ok", jBool true),
    ("mode", jStr "s82a_penalty_appeal"),
    ("verification_tier", jStr r.verificationTier.toSlug),
    ("lean_theorems", jArr (thms.map jStr)),
    ("rule_id", jStr "cap112.s82a_penalty_appeal"),
    ("section", jStr sec),
    ("breach_kind", jStr r.breachKind.toSlug),
    ("breach_date", jStr r.breachDate.toISO),
    ("breach_in_force", jBool r.breachInForce),
    ("undercharged_tax_cents", jNat r.underchargedTaxCents),
    ("max_multiple", jNat r.maxMultiple),
    ("additional_tax_max_cents", jNat r.additionalTaxMaxCents),
    ("tax_and_penalty_max_cents", jNat r.taxAndPenaltyMaxCents),
    ("min_representation_raw_date", jStr r.minRepRawDate.toISO),
    ("min_representation_effective_date", jStr r.minRepEffDate.toISO),
    ("representation_window_days", jNat r.repWindowDays),
    ("representation_notice_valid", jBool r.repNoticeValid),
    ("appeal_raw_deadline", jStr r.appealRawDeadline.toISO),
    ("appeal_effective_deadline", jStr r.appealEffDeadline.toISO),
    ("appeal_rollover_days", jNat r.appealRolloverDays),
    ("appeal_in_time", jBool r.appealInTime),
    ("enclosures_complete", jBool r.enclosuresComplete),
    ("bor_costs_cap_cents", jNat r.borCostsCapCentsVal),
    ("post_2016_bor_reform", jBool r.post2016Reform),
    ("outcome", jStr r.outcome),
    ("holiday_coverage_years", jArr (r.holidayCoverageYears.map jNat)),
    ("holiday_coverage_complete", jBool r.holidayCoverageComplete)
  ]

private def evalS64Cli : List String → Except String String
  | noticeStr :: filingStr :: isEstStr :: retEncStr :: groundsStr :: reasonStr ::
    holsStr :: covStr :: wCountStr :: wRest => do
    let notice ← parseIsoStrict "notice_date" noticeStr
    let filing ← parseIsoStrict "filing_date" filingStr
    if filing.toKey < notice.toKey then throw "filing_date must be on or after notice_date."
    let isEst ← parseBoolStrict "is_estimated_s59_3" isEstStr
    let retEnc ← parseBoolStrict "return_enclosed" retEncStr
    let grounds ← parseBoolStrict "grounds_stated_precisely" groundsStr
    let reason ← parseBoolStrict "reasonable_cause" reasonStr
    let holDates ← parseDateCsvStrict "holidays" holsStr
    let covYears ← parseYearCsvStrict "holiday_coverage_years" covStr
    let weather ← parseWeatherArgs wCountStr wRest
    let res ← evalS64Core notice filing isEst retEnc grounds reason (holDates.map toDayNum) (weather.map toDayNum) covYears
    .ok (encodeS64 res)
  | _ => .error "Invalid s64_objection argument count."

private def evalS66Cli : List String → Except String String
  | detStr :: appStr :: hasDetStr :: hasRfStr :: hasGrStr :: servedStr :: reasonStr ::
    holsStr :: covStr :: wCountStr :: wRest => do
    let det ← parseIsoStrict "determination_date" detStr
    let app ← parseIsoStrict "appeal_date" appStr
    if app.toKey < det.toKey then throw "appeal_date must be on or after determination_date."
    let hasDet ← parseBoolStrict "has_determination_copy" hasDetStr
    let hasRf ← parseBoolStrict "has_reasons_and_facts" hasRfStr
    let hasGr ← parseBoolStrict "has_grounds_statement" hasGrStr
    let served ← parseBoolStrict "served_on_commissioner" servedStr
    let reason ← parseBoolStrict "reasonable_cause" reasonStr
    let holDates ← parseDateCsvStrict "holidays" holsStr
    let covYears ← parseYearCsvStrict "holiday_coverage_years" covStr
    let weather ← parseWeatherArgs wCountStr wRest
    let res ← evalS66Core det app hasDet hasRf hasGr served reason (holDates.map toDayNum) (weather.map toDayNum) covYears
    .ok (encodeS66 res)
  | _ => .error "Invalid s66_bor_appeal argument count."

private def evalS70aCli : List String → Except String String
  | yoaStr :: servedStr :: claimStr :: errStr :: prevStr ::
    holsStr :: covStr :: wCountStr :: wRest => do
    let (sy, yoa) ← parseYoaStrict yoaStr
    let served ← parseIsoStrict "notice_served_date" servedStr
    let claim ← parseIsoStrict "claim_date" claimStr
    if claim.toKey < served.toKey then throw "claim_date must be on or after notice_served_date."
    let errKind ← match parseErrorKind errStr with
      | some k => .ok k
      | none => .error s!"Invalid error_kind: {errStr}"
    let prev ← parseBoolStrict "matches_prevailing_practice" prevStr
    let holDates ← parseDateCsvStrict "holidays" holsStr
    let covYears ← parseYearCsvStrict "holiday_coverage_years" covStr
    let weather ← parseWeatherArgs wCountStr wRest
    let res ← evalS70aCore sy yoa served claim errKind prev (holDates.map toDayNum) (weather.map toDayNum) covYears
    .ok (encodeS70a res)
  | _ => .error "Invalid s70a_error_claim argument count."

private def evalS71Cli : List String → Except String String
  | [dueStr, asOfStr, taxStr, heldStr, paidOnStr, paid6mStr] => do
    let due ← parseIsoStrict "due_date" dueStr (some surchargeFromDate)
    let asOf ← parseIsoStrict "as_of_date" asOfStr
    let tax ← parseNatBounded "tax_due_cents" taxStr 1 maxCents
    let held ← parseNatBounded "held_over_cents" heldStr 0 maxCents
    if held > tax then throw "held_over_cents must not exceed tax_due_cents."
    let paidOn ← parseNatBounded "paid_on_time_cents" paidOnStr 0 maxCents
    let paid6m ← parseNatBounded "paid_after_due_within_6m_cents" paid6mStr 0 maxCents
    if asOf.toKey ≤ due.toKey && paid6m > 0 then
      throw "paid_after_due_within_6m_cents must be 0 on or before due_date."
    .ok (encodeS71 (evalS71Core {
      dueDate := due
      asOfDate := asOf
      taxDueCents := tax
      heldOverCents := held
      paidOnTimeCents := paidOn
      paidAfter6mCents := paid6m
    }))
  | _ => .error "Invalid s71_surcharge argument count."

private def evalS82aCli : List String → Except String String
  | breachStr :: breachDtStr :: taxStr :: excuseStr :: prosStr ::
    noiStr :: repDueStr :: atStr :: appStr :: hasNoiStr :: hasGrStr :: servedStr ::
    holsStr :: covStr :: wCountStr :: wRest => do
    let b ← match parseBreachKind breachStr with
      | some k => .ok k
      | none => .error s!"Invalid breach_kind: {breachStr}"
    let breachDt ← parseIsoStrict "breach_date" breachDtStr (some s82aBaselineDate)
    let tax ← parseNatBounded "undercharged_tax_cents" taxStr 0 maxCents
    let excuse ← parseBoolStrict "reasonable_excuse" excuseStr
    let pros ← parseBoolStrict "prosecuted_same_facts" prosStr
    let noiDt ← parseIsoStrict "notice_of_intention_date" noiStr
    let repDue ← parseIsoStrict "representation_due_date" repDueStr
    if repDue.toKey < noiDt.toKey then
      throw "representation_due_date must be on or after notice_of_intention_date."
    let atDt ← parseIsoStrict "additional_tax_notice_date" atStr
    if atDt.toKey < noiDt.toKey then
      throw "additional_tax_notice_date must be on or after notice_of_intention_date."
    let appDt ← parseIsoStrict "appeal_date" appStr
    if appDt.toKey < atDt.toKey then
      throw "appeal_date must be on or after additional_tax_notice_date."
    let hasNoi ← parseBoolStrict "has_intention_and_reps_copy" hasNoiStr
    let hasGr ← parseBoolStrict "has_grounds_statement" hasGrStr
    let served ← parseBoolStrict "served_on_commissioner" servedStr
    let holDates ← parseDateCsvStrict "holidays" holsStr
    let covYears ← parseYearCsvStrict "holiday_coverage_years" covStr
    let weather ← parseWeatherArgs wCountStr wRest
    let res ← evalS82aCore b breachDt tax excuse pros noiDt repDue atDt appDt hasNoi hasGr served
      (holDates.map toDayNum) (weather.map toDayNum) covYears
    .ok (encodeS82a res)
  | _ => .error "Invalid s82a_penalty_appeal argument count."

def evalObjectionAppealCli : List String → Except String String
  | "s64_objection" :: rest => evalS64Cli rest
  | "s66_bor_appeal" :: rest => evalS66Cli rest
  | "s70a_error_claim" :: rest => evalS70aCli rest
  | "s71_surcharge" :: rest => evalS71Cli rest
  | "s82a_penalty_appeal" :: rest => evalS82aCli rest
  | _ => .error "Usage: hk-rules cap112-objection-appeal <s64_objection|s66_bor_appeal|s70a_error_claim|s71_surcharge|s82a_penalty_appeal> ..."

private def runCli (res : Except String String) : IO UInt32 := do
  match res with
  | .ok body =>
    IO.println body
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap112-objection-appeal", fun args => runCli (evalObjectionAppealCli args))
]

end HKRules.Rules.IRD.ObjectionAppealS64S66
