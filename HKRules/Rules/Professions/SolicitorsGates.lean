/-
  HKRules.Rules.Professions.SolicitorsGates
  Clean-room formalization of the Legal Practitioners Ordinance (Cap. 159) and subsidiary
  rules (`Cap. 159A`, `Cap. 159F`, `Cap. 159H`, `Cap. 159J`, `Cap. 159W`):
  - `Cap. 159A r. 8` / `Cap. 159 s. 8`: >=12-month accounting period (unless initial/changed/ceased)
    and <=6-month Accountant's Report delivery deadline
  - `Cap. 159F r. 10(6)-(6A)`: 6-year (72-month) client account record retention in Hong Kong
  - `Cap. 159J rr. 9(3), 9A`: 24-month trainee solicitor contract, max 6-month discretionary reduction
    (defaults to 0 without approval; steps down if override exceeds formula), max 12-month secondment,
    and honest Tier 1 step-down when excess leave working days require extension
  - `Cap. 159 ss. 6(6), 6(6A), 6(6B)`: 24-month post-admission HK employment + mandatory PMC
    effective 2023-07-03 (Consents Committee guidelines: 30d gap, >5y substantial experience)
  - `Cap. 159H r. 4A(b)`: office supervision by unconditional PC solicitor admitted >=24 months
  - `Cap. 159 s. 20(1)`: >=60 months continuous HK practice (or special leave) to act as principal
  - `Cap. 159W r. 5`: 15 CPD points per 1 Nov - 31 Oct practice year (30 across 2-year trainee term)
    with honest Tier 1 step-down for part-year pro-rata estimates.

  Pure Lean 4.36.0 using exact integer arithmetic only (no Mathlib, integer-only).
-/

import HKRules.Kernel.ClaimAudit
import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json
import HKRules.Rules.Cap128.LandRegistration
import HKRules.Rules.Cap117.StampingRollover

namespace HKRules.Rules.Professions.SolicitorsGates

open HKRules.Kernel.ClaimAudit
open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json
open HKRules.Rules.Cap128.LandRegistration (addMonths)
open HKRules.Rules.Cap117.StampingRollover (toDayNum)

/-! ## Statutory Constants -/

def firstAllowedDate : YMD := { year := 1997, month := 7, day := 1 }
def lastAllowedDate : YMD := { year := 2099, month := 12, day := 31 }
def s6_6bPmcEffectiveCutoff : YMD := { year := 2023, month := 7, day := 3 }

def minAccountingPeriodMonths : Nat := 12
def maxReportDeliveryMonths : Nat := 6
def recordRetentionYears : Nat := 6
def recordRetentionMonths : Nat := 72

def traineeContractMonths : Nat := 24
def traineeMaxReductionMonths : Nat := 6
def traineeReductionMinPriorYears : Nat := 3
def traineePriorWindowYears : Nat := 10
def traineeMaxSecondmentMonths : Nat := 12
def traineeLeaveAllowanceWorkingDays : Nat := 44

def s6_6EmploymentMonths : Nat := 24
def s6_6MaxContinuityGapDays : Nat := 30
def sprR4aMinAdmissionMonths : Nat := 24
def s20PrincipalMinMonths : Nat := 60

def annualCpdPoints : Nat := 15
def traineeTwoYearCpdPoints : Nat := 30

def ruleIdReport : String := "cap159.accountants_report"
def ruleIdAdmission : String := "cap159.admission_and_practice"
def ruleIdCpd : String := "cap159.cpd"

def accountantsReportLeanTheorems : List String := [
  "HKRules.Rules.Professions.SolicitorsGates.cap159_statutory_constants_exact",
  "HKRules.Rules.Professions.SolicitorsGates.cap159a_delivery_deadline_monotone",
  "HKRules.Rules.Professions.SolicitorsGates.cap159a_delivered_on_time_iff",
  "HKRules.Rules.Professions.SolicitorsGates.cap159a_days_overdue_eq_zero_iff",
  "HKRules.Rules.Professions.SolicitorsGates.cap159a_period_meets_12_months_iff",
  "HKRules.Rules.Professions.SolicitorsGates.cap159a_period_duration_exception_holds",
  "HKRules.Rules.Professions.SolicitorsGates.cap159f_record_retention_eq_72_months"
]

def admissionLeanTheorems : List String := [
  "HKRules.Rules.Professions.SolicitorsGates.cap159_statutory_constants_exact",
  "HKRules.Rules.Professions.SolicitorsGates.cap159j_reduction_capped_at_6_months",
  "HKRules.Rules.Professions.SolicitorsGates.cap159j_required_contract_months_bounds",
  "HKRules.Rules.Professions.SolicitorsGates.cap159j_secondment_limit_iff",
  "HKRules.Rules.Professions.SolicitorsGates.cap159j_excess_leave_steps_down_and_blocks_compliance",
  "HKRules.Rules.Professions.SolicitorsGates.cap159_s6_6_unconditional_pc_requires_pmc",
  "HKRules.Rules.Professions.SolicitorsGates.cap159_s6_6_gap_over_30_blocks_without_full_waiver",
  "HKRules.Rules.Professions.SolicitorsGates.cap159_s6_6b_pmc_cutoff_routing",
  "HKRules.Rules.Professions.SolicitorsGates.cap159_s6_6_waiver_reduces_threshold_monotone",
  "HKRules.Rules.Professions.SolicitorsGates.cap159h_r4a_office_supervision_iff",
  "HKRules.Rules.Professions.SolicitorsGates.cap159_s20_principal_5yr_or_leave_iff"
]

def cpdLeanTheorems : List String := [
  "HKRules.Rules.Professions.SolicitorsGates.cap159_statutory_constants_exact",
  "HKRules.Rules.Professions.SolicitorsGates.cap159w_cpd_full_year_and_pro_rata_monotone",
  "HKRules.Rules.Professions.SolicitorsGates.cap159w_cpd_tier_stepdown_honesty"
]

/-! ## Core Statutory Evaluators -/

def reportDeliveryDeadline (basis : YMD) (windowMonths : Nat) : YMD :=
  addMonths basis windowMonths

def deliveredOnTime (delivery deadline : YMD) : Bool :=
  decide (delivery.toKey ≤ deadline.toKey)

def daysOverdue (delivery deadline : YMD) : Nat :=
  toDayNum delivery - toDayNum deadline

def periodMeets12Months (periodStart periodEnd : YMD) : Bool :=
  decide (toDayNum (addMonths periodStart minAccountingPeriodMonths) ≤ toDayNum periodEnd + 1)

def periodDurationCompliant (meets12m ceased firstOrChanged : Bool) : Bool :=
  meets12m || ceased || firstOrChanged

def recordRetentionUntil (lastEntry : YMD) : YMD :=
  addMonths lastEntry recordRetentionMonths

def eligibleTraineeReduction (priorYears : Nat) (within10y : Bool) : Nat :=
  if within10y && priorYears ≥ traineeReductionMinPriorYears then
    min traineeMaxReductionMonths (priorYears - (traineeReductionMinPriorYears - 1))
  else
    0

def requiredContractMonths (appliedReduction : Nat) : Nat :=
  traineeContractMonths - min appliedReduction traineeMaxReductionMonths

def secondmentWithinLimit (secondmentMonths : Nat) : Bool :=
  decide (secondmentMonths ≤ traineeMaxSecondmentMonths)

def traineeCompliant (completed reqMonths : Nat) (secondmentOk : Bool) (excessLeave : Nat) : Bool :=
  decide (completed ≥ reqMonths) && secondmentOk && decide (excessLeave = 0)

def traineeVerificationTier (excessLeave appliedReduction eligibleReduction : Nat) : VerificationTier :=
  if excessLeave > 0 || appliedReduction > eligibleReduction then
    .tier1OfficialVectors
  else
    .tier3Lean4Proved

def pmcRequiredForDate (appDate? : Option YMD) : Bool :=
  match appDate? with
  | none => true
  | some d => decide (s6_6bPmcEffectiveCutoff.toKey ≤ d.toKey)

def effectiveS6_6RequiredMonths (waiverMonths : Nat) : Nat :=
  s6_6EmploymentMonths - min waiverMonths s6_6EmploymentMonths

def unconditionalPcEligible
    (employedMonths waiverMonths : Nat)
    (gapOver30 pmcRequired pmcDone : Bool) : Bool :=
  let effReq := effectiveS6_6RequiredMonths waiverMonths
  let continuityOk := (!gapOver30) || decide (waiverMonths ≥ s6_6EmploymentMonths)
  let pmcOk := (!pmcRequired) || pmcDone
  decide (employedMonths ≥ effReq) && continuityOk && pmcOk

def officeSupervisionEligible
    (holdsUncondPc : Bool)
    (monthsSinceAdmission : Nat)
    (principalOrEmployed inNormalAttendance : Bool) : Bool :=
  holdsUncondPc && decide (monthsSinceAdmission ≥ sprR4aMinAdmissionMonths) &&
    principalOrEmployed && inNormalAttendance

def traineePrincipalEligible (continuousMonths : Nat) (specialLeave : Bool) : Bool :=
  decide (continuousMonths ≥ s20PrincipalMinMonths) || specialLeave

def requiredCpdPoints (monthsActive : Nat) : Nat :=
  if monthsActive < 12 then
    (annualCpdPoints * monthsActive + 11) / 12
  else
    annualCpdPoints

def cpdCompliant (earned monthsActive : Nat) : Bool :=
  decide (earned ≥ requiredCpdPoints monthsActive)

def cpdVerificationTier (monthsActive : Nat) : VerificationTier :=
  if monthsActive < 12 then .tier1OfficialVectors else .tier3Lean4Proved

/-! ## Formal Proofs (17 general_property + 1 kernel_checked_example) -/

theorem cap159_statutory_constants_exact :
    minAccountingPeriodMonths = 12 ∧
    maxReportDeliveryMonths = 6 ∧
    recordRetentionYears = 6 ∧
    recordRetentionMonths = 72 ∧
    traineeContractMonths = 24 ∧
    traineeMaxReductionMonths = 6 ∧
    traineePriorWindowYears = 10 ∧
    traineeMaxSecondmentMonths = 12 ∧
    s6_6EmploymentMonths = 24 ∧
    s6_6MaxContinuityGapDays = 30 ∧
    s6_6bPmcEffectiveCutoff.toKey = 20230703 ∧
    sprR4aMinAdmissionMonths = 24 ∧
    s20PrincipalMinMonths = 60 ∧
    annualCpdPoints = 15 ∧
    traineeTwoYearCpdPoints = 30 := by
  decide

theorem cap159a_delivery_deadline_monotone
    (basis : YMD) (w1 w2 : Nat)
    (_hm : 1 ≤ basis.month ∧ basis.month ≤ 12)
    (_hd : 1 ≤ basis.day ∧ basis.day ≤ 31)
    (hw : w1 ≤ w2) :
    (reportDeliveryDeadline basis w1).toKey ≤ (reportDeliveryDeadline basis w2).toKey :=
  HKRules.Rules.Cap128.LandRegistration.cap128_add_months_monotone basis w1 w2 hw

theorem cap159a_delivered_on_time_iff (delivery deadline : YMD) :
    deliveredOnTime delivery deadline = true ↔ delivery.toKey ≤ deadline.toKey := by
  unfold deliveredOnTime
  simp

theorem cap159a_days_overdue_eq_zero_iff (delivery deadline : YMD) :
    daysOverdue delivery deadline = 0 ↔ toDayNum delivery ≤ toDayNum deadline := by
  unfold daysOverdue
  omega

theorem cap159a_period_meets_12_months_iff (periodStart periodEnd : YMD) :
    periodMeets12Months periodStart periodEnd = true ↔
      toDayNum (addMonths periodStart 12) ≤ toDayNum periodEnd + 1 := by
  unfold periodMeets12Months minAccountingPeriodMonths
  simp

theorem cap159a_period_duration_exception_holds (meets12m ceased firstOrChanged : Bool) :
    ceased = true ∨ firstOrChanged = true →
      periodDurationCompliant meets12m ceased firstOrChanged = true := by
  intro h
  unfold periodDurationCompliant
  cases h with
  | inl hc => simp [hc]
  | inr hf => simp [hf]

theorem cap159f_record_retention_eq_72_months (lastEntry : YMD) :
    recordRetentionYears * 12 = recordRetentionMonths ∧
    recordRetentionUntil lastEntry = addMonths lastEntry recordRetentionMonths := by
  exact ⟨by decide, rfl⟩

theorem cap159j_reduction_capped_at_6_months (priorYears : Nat) (within10y : Bool) :
    eligibleTraineeReduction priorYears within10y ≤ 6 ∧
    ((within10y = false ∨ priorYears < 3) → eligibleTraineeReduction priorYears within10y = 0) := by
  unfold eligibleTraineeReduction traineeMaxReductionMonths traineeReductionMinPriorYears
  constructor
  · split <;> omega
  · intro h
    cases within10y
    · simp
    · cases h with
      | inl hf => cases hf
      | inr hlt =>
        have : ¬(priorYears ≥ 3) := by omega
        simp [this]

theorem cap159j_required_contract_months_bounds (appliedReduction : Nat) :
    18 ≤ requiredContractMonths appliedReduction ∧
    requiredContractMonths appliedReduction ≤ 24 ∧
    (appliedReduction ≤ 6 → requiredContractMonths appliedReduction + appliedReduction = 24) := by
  unfold requiredContractMonths traineeContractMonths traineeMaxReductionMonths
  omega

theorem cap159j_secondment_limit_iff (secondmentMonths : Nat) :
    secondmentWithinLimit secondmentMonths = true ↔ secondmentMonths ≤ 12 := by
  unfold secondmentWithinLimit traineeMaxSecondmentMonths
  simp

theorem cap159j_excess_leave_steps_down_and_blocks_compliance
    (completed reqMonths : Nat) (secondmentOk : Bool)
    (excessLeave appliedReduction eligibleReduction : Nat)
    (hLeave : excessLeave > 0) :
    traineeCompliant completed reqMonths secondmentOk excessLeave = false ∧
    traineeVerificationTier excessLeave appliedReduction eligibleReduction = .tier1OfficialVectors := by
  unfold traineeCompliant traineeVerificationTier
  constructor
  · have hne : ¬(excessLeave = 0) := by omega
    simp [hne]
  · simp [hLeave]

theorem cap159_s6_6_unconditional_pc_requires_pmc
    (employedMonths waiverMonths : Nat) (gapOver30 : Bool) :
    unconditionalPcEligible employedMonths waiverMonths gapOver30 true false = false := by
  unfold unconditionalPcEligible
  simp

theorem cap159_s6_6_gap_over_30_blocks_without_full_waiver
    (employedMonths waiverMonths : Nat) (pmcRequired pmcDone : Bool)
    (hWaiver : waiverMonths < 24) :
    unconditionalPcEligible employedMonths waiverMonths true pmcRequired pmcDone = false := by
  unfold unconditionalPcEligible s6_6EmploymentMonths
  have hNot : ¬(waiverMonths ≥ 24) := by omega
  simp [hNot]

theorem cap159_s6_6b_pmc_cutoff_routing (appDate? : Option YMD) :
    (appDate? = none → pmcRequiredForDate appDate? = true) ∧
    (∀ d, appDate? = some d → (pmcRequiredForDate appDate? = true ↔ 20230703 ≤ d.toKey)) := by
  constructor
  · intro h; subst h; rfl
  · intro d h; subst h
    unfold pmcRequiredForDate s6_6bPmcEffectiveCutoff
    change decide (20230703 ≤ d.toKey) = true ↔ 20230703 ≤ d.toKey
    simp

theorem cap159_s6_6_waiver_reduces_threshold_monotone (w1 w2 : Nat) (hw : w1 ≤ w2) :
    effectiveS6_6RequiredMonths w2 ≤ effectiveS6_6RequiredMonths w1 ∧
    (w1 ≤ 24 → effectiveS6_6RequiredMonths w1 + w1 = 24) := by
  unfold effectiveS6_6RequiredMonths s6_6EmploymentMonths
  omega

theorem cap159h_r4a_office_supervision_iff
    (holdsUncondPc : Bool)
    (monthsSinceAdmission : Nat)
    (principalOrEmployed inNormalAttendance : Bool) :
    officeSupervisionEligible holdsUncondPc monthsSinceAdmission principalOrEmployed inNormalAttendance = true ↔
      (holdsUncondPc = true ∧ 24 ≤ monthsSinceAdmission ∧
        principalOrEmployed = true ∧ inNormalAttendance = true) := by
  unfold officeSupervisionEligible sprR4aMinAdmissionMonths
  simp [and_assoc]

theorem cap159_s20_principal_5yr_or_leave_iff (continuousMonths : Nat) (specialLeave : Bool) :
    traineePrincipalEligible continuousMonths specialLeave = true ↔
      (60 ≤ continuousMonths ∨ specialLeave = true) := by
  unfold traineePrincipalEligible s20PrincipalMinMonths
  simp

theorem cap159w_cpd_full_year_and_pro_rata_monotone
    (m1 m2 earned : Nat) (hm : m1 ≤ m2) (h12 : m2 ≤ 12) :
    requiredCpdPoints 12 = 15 ∧
    requiredCpdPoints m1 ≤ requiredCpdPoints m2 ∧
    (cpdCompliant earned m1 = true ↔ requiredCpdPoints m1 ≤ earned) := by
  refine ⟨by decide, ?_, ?_⟩
  · unfold requiredCpdPoints annualCpdPoints
    by_cases hm2 : m2 < 12
    · have hm1 : m1 < 12 := by omega
      simp [hm1, hm2]
      exact Nat.div_le_div_right (by omega)
    · have heq : m2 = 12 := by omega
      subst heq
      by_cases hm1 : m1 < 12
      · simp [hm1]; omega
      · have heq1 : m1 = 12 := by omega
        subst heq1
        simp
  · unfold cpdCompliant
    simp

theorem cap159w_cpd_tier_stepdown_honesty (monthsActive : Nat) (hb : 1 ≤ monthsActive ∧ monthsActive ≤ 12) :
    cpdVerificationTier monthsActive = .tier3Lean4Proved ↔ monthsActive = 12 := by
  unfold cpdVerificationTier
  by_cases hlt : monthsActive < 12
  · simp [hlt]
    omega
  · have heq : monthsActive = 12 := by omega
    subst heq
    simp

/-! ## Strict CLI Parsers & JSON Renderer -/

private def parseIsoStrict (label raw : String) : Except String YMD :=
  match parseISO raw with
  | some d =>
    if d.toISO != raw then
      .error s!"{label} must use canonical YYYY-MM-DD"
    else if firstAllowedDate.toKey ≤ d.toKey && d.toKey ≤ lastAllowedDate.toKey then
      .ok d
    else
      .error s!"{label} must be between 1997-07-01 and 2099-12-31"
  | none => .error s!"{label} must be a valid YYYY-MM-DD date"

private def parseOptIsoStrict (label raw : String) : Except String (Option YMD) :=
  if raw == "-" then .ok none else (· |> some) <$> parseIsoStrict label raw

private def parseBoolStrict (label raw : String) : Except String Bool :=
  match raw with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"{label} must be true or false"

private def parseNatBounded (label raw : String) (lo hi : Nat) : Except String Nat :=
  if raw.isEmpty || !raw.all Char.isDigit || (raw.length > 1 && raw.startsWith "0") then
    .error s!"{label} must be a canonical non-negative integer"
  else
    match raw.toNat? with
    | some n =>
      if lo ≤ n && n ≤ hi then .ok n
      else .error s!"{label} must be in [{lo}, {hi}]"
    | none => .error s!"{label} must be a non-negative integer"

private def parseOptNatBounded (label raw : String) (lo hi : Nat) : Except String (Option Nat) :=
  if raw == "-" then .ok none else (· |> some) <$> parseNatBounded label raw lo hi

private def jOptStr (s : Option String) : String :=
  match s with
  | some v => jStr v
  | none => "null"

private def jOptNat (n : Option Nat) : String :=
  match n with
  | some v => jNat v
  | none => "null"

private def jThms (ts : List String) : String :=
  jArr (ts.map jStr)

def evalAccountantsReportCli (args : List String) : Except String String :=
  match args with
  | [startStr, endStr, delivStr, ceasedStr, cessDateStr, lastEntryStr, winStr, firstStr] => do
    let pStart ← parseIsoStrict "accounting_period_start" startStr
    let pEnd ← parseIsoStrict "accounting_period_end" endStr
    let deliv ← parseIsoStrict "delivery_date" delivStr
    if pEnd.toKey < pStart.toKey then
      throw "accounting_period_end cannot precede accounting_period_start"
    if deliv.toKey < pEnd.toKey then
      throw "delivery_date cannot precede accounting_period_end"
    let ceased ← parseBoolStrict "ceased_practice" ceasedStr
    let cessDate? ← parseOptIsoStrict "cessation_date" cessDateStr
    if ceased && cessDate?.isNone then
      throw "cessation_date is required when ceased_practice is true"
    if !ceased && cessDate?.isSome then
      throw "cessation_date applies only when ceased_practice is true"
    if let some cd := cessDate? then
      if cd.toKey < pStart.toKey then
        throw "cessation_date cannot precede accounting_period_start"
      if deliv.toKey < cd.toKey then
        throw "delivery_date cannot precede cessation_date"
    let lastEntry? ← parseOptIsoStrict "last_book_entry_date" lastEntryStr
    let winMonths ← parseNatBounded "council_shorter_deadline_months" winStr 1 maxReportDeliveryMonths
    let firstOrChanged ← parseBoolStrict "is_first_report_or_changed_period" firstStr
    let basis := match ceased, cessDate? with | true, some cd => cd | _, _ => pEnd
    let deadline := reportDeliveryDeadline basis winMonths
    let onTime := deliveredOnTime deliv deadline
    let overdue := daysOverdue deliv deadline
    let meets12m := periodMeets12Months pStart pEnd
    let durOk := periodDurationCompliant meets12m ceased firstOrChanged
    let retUntil? := lastEntry?.map (fun d => (recordRetentionUntil d).toISO)
    let compliant := onTime && durOk
    return jObj [
      ("ok", jBool true),
      ("mode", jStr "accountants_report"),
      ("rule_id", jStr ruleIdReport),
      ("regime_applied", jStr "cap159a_accountants_report_and_cap159f_retention"),
      ("accounting_period_start", jStr pStart.toISO),
      ("accounting_period_end", jStr pEnd.toISO),
      ("delivery_date", jStr deliv.toISO),
      ("ceased_practice", jBool ceased),
      ("cessation_date", jOptStr (cessDate?.map YMD.toISO)),
      ("delivery_deadline_basis_date", jStr basis.toISO),
      ("delivery_window_months", jNat winMonths),
      ("report_delivery_deadline", jStr deadline.toISO),
      ("delivered_on_time", jBool onTime),
      ("days_overdue", jNat overdue),
      ("period_meets_12_month_minimum", jBool meets12m),
      ("is_first_report_or_changed_period", jBool firstOrChanged),
      ("period_duration_compliant", jBool durOk),
      ("record_retention_years", jNat recordRetentionYears),
      ("record_retention_until", jOptStr retUntil?),
      ("records_kept_in_hk_required", jBool true),
      ("compliant", jBool compliant),
      ("verification_tier", jStr VerificationTier.tier3Lean4Proved.toSlug),
      ("lean_theorems", jThms accountantsReportLeanTheorems)
    ]
  | _ => .error "Expected 8 args for accountants_report"

def evalAdmissionCli (args : List String) : Except String String :=
  match args with
  | "trainee_contract" :: [priorStr, withinStr, compStr, secStr, appRedStr, leaveStr] => do
    let priorYears ← parseNatBounded "prior_relevant_years" priorStr 0 50
    let within10y ← parseBoolStrict "prior_experience_within_10_years" withinStr
    let completed ← parseNatBounded "completed_contract_months" compStr 0 120
    let secondment ← parseNatBounded "secondment_months" secStr 0 120
    let appRed? ← parseOptNatBounded "approved_reduction_months" appRedStr 0 traineeMaxReductionMonths
    let excessLeave ← parseNatBounded "excess_leave_working_days" leaveStr 0 500
    let eligRed := eligibleTraineeReduction priorYears within10y
    let appRed := appRed?.getD 0
    let exceedsFormula := decide (appRed > eligRed)
    let reqMonths := requiredContractMonths appRed
    let secOk := secondmentWithinLimit secondment
    let excessExtReq := decide (excessLeave > 0)
    let compliant := traineeCompliant completed reqMonths secOk excessLeave
    let tier := traineeVerificationTier excessLeave appRed eligRed
    let thms := if tier == .tier3Lean4Proved then admissionLeanTheorems else []
    return jObj [
      ("ok", jBool true),
      ("mode", jStr "admission_and_practice"),
      ("rule_id", jStr ruleIdAdmission),
      ("regime_applied", jStr "cap159_trainee_contract"),
      ("stage", jStr "trainee_contract"),
      ("standard_contract_months", jNat traineeContractMonths),
      ("max_reduction_months", jNat traineeMaxReductionMonths),
      ("prior_experience_window_years", jNat traineePriorWindowYears),
      ("prior_relevant_years", jNat priorYears),
      ("prior_experience_within_10_years", jBool within10y),
      ("eligible_reduction_months", jNat eligRed),
      ("applied_reduction_months", jNat appRed),
      ("reduction_exceeds_guideline_formula", jBool exceedsFormula),
      ("required_contract_months", jNat reqMonths),
      ("completed_contract_months", jNat completed),
      ("secondment_months", jNat secondment),
      ("max_secondment_months", jNat traineeMaxSecondmentMonths),
      ("secondment_within_limit", jBool secOk),
      ("excess_leave_extension_working_days", jNat excessLeave),
      ("excess_leave_extension_required", jBool excessExtReq),
      ("leave_allowance_working_days", jNat traineeLeaveAllowanceWorkingDays),
      ("compliant", jBool compliant),
      ("verification_tier", jStr tier.toSlug),
      ("lean_theorems", jThms thms)
    ]
  | "unconditional_pc" :: [appDateStr, empStr, gapStr, pmcStr, waiverStr, expStr] => do
    let appDate? ← parseOptIsoStrict "application_date" appDateStr
    let pmcReq := pmcRequiredForDate appDate?
    let employed ← parseNatBounded "post_admission_hk_employment_months" empStr 0 600
    let gapOver30 ← parseBoolStrict "qualifying_gap_over_30_days" gapStr
    let pmcDone ← parseBoolStrict "practice_management_course_done" pmcStr
    let waiver ← parseNatBounded "substantial_experience_waiver_months" waiverStr 0 s6_6EmploymentMonths
    let expYears ← parseNatBounded "total_legal_experience_years" expStr 0 60
    let effReq := effectiveS6_6RequiredMonths waiver
    let contOk := (!gapOver30) || decide (waiver ≥ s6_6EmploymentMonths)
    let empSat := decide (employed ≥ effReq) && contOk
    let guide := decide (expYears > 5)
    let eligible := unconditionalPcEligible employed waiver gapOver30 pmcReq pmcDone
    let effRegime := if pmcReq then "post_2023_07_03_pmc_required" else "pre_2023_07_03_no_pmc"
    return jObj [
      ("ok", jBool true),
      ("mode", jStr "admission_and_practice"),
      ("rule_id", jStr ruleIdAdmission),
      ("regime_applied", jStr "cap159_unconditional_pc"),
      ("stage", jStr "unconditional_pc"),
      ("application_date", jOptStr (appDate?.map YMD.toISO)),
      ("pmc_effective_date", jStr s6_6bPmcEffectiveCutoff.toISO),
      ("pmc_required", jBool pmcReq),
      ("effective_regime", jStr effRegime),
      ("standard_required_months", jNat s6_6EmploymentMonths),
      ("max_continuity_gap_days", jNat s6_6MaxContinuityGapDays),
      ("substantial_experience_waiver_months", jNat waiver),
      ("effective_required_months", jNat effReq),
      ("post_admission_hk_employment_months", jNat employed),
      ("qualifying_gap_over_30_days", jBool gapOver30),
      ("employment_satisfied", jBool empSat),
      ("practice_management_course_done", jBool pmcDone),
      ("total_legal_experience_years", jNat expYears),
      ("qualifies_substantial_exp_guideline", jBool guide),
      ("unconditional_pc_eligible", jBool eligible),
      ("may_practise_as_sole_proprietor_or_partner", jBool eligible),
      ("compliant", jBool eligible),
      ("verification_tier", jStr VerificationTier.tier3Lean4Proved.toSlug),
      ("lean_theorems", jThms admissionLeanTheorems)
    ]
  | "supervise_office" :: [uncondStr, monthsStr, roleStr, attStr] => do
    let uncond ← parseBoolStrict "holds_unconditional_pc" uncondStr
    let months ← parseNatBounded "months_since_admission" monthsStr 0 600
    let roleOk ← parseBoolStrict "is_principal_or_employed_solicitor" roleStr
    let attOk ← parseBoolStrict "in_normal_attendance_open_days" attStr
    let eligible := officeSupervisionEligible uncond months roleOk attOk
    return jObj [
      ("ok", jBool true),
      ("mode", jStr "admission_and_practice"),
      ("rule_id", jStr ruleIdAdmission),
      ("regime_applied", jStr "cap159_supervise_office"),
      ("stage", jStr "supervise_office"),
      ("min_months_since_admission", jNat sprR4aMinAdmissionMonths),
      ("holds_unconditional_pc", jBool uncond),
      ("months_since_admission", jNat months),
      ("is_principal_or_employed_solicitor", jBool roleOk),
      ("in_normal_attendance_open_days", jBool attOk),
      ("eligible_to_supervise_office", jBool eligible),
      ("compliant", jBool eligible),
      ("verification_tier", jStr VerificationTier.tier3Lean4Proved.toSlug),
      ("lean_theorems", jThms admissionLeanTheorems)
    ]
  | "trainee_principal" :: [contStr, leaveStr] => do
    let contMonths ← parseNatBounded "continuous_hk_practice_months" contStr 0 600
    let specialLeave ← parseBoolStrict "has_society_special_leave" leaveStr
    let reqLeave := decide (contMonths < s20PrincipalMinMonths)
    let eligible := traineePrincipalEligible contMonths specialLeave
    return jObj [
      ("ok", jBool true),
      ("mode", jStr "admission_and_practice"),
      ("rule_id", jStr ruleIdAdmission),
      ("regime_applied", jStr "cap159_trainee_principal"),
      ("stage", jStr "trainee_principal"),
      ("min_continuous_practice_months", jNat s20PrincipalMinMonths),
      ("continuous_hk_practice_months", jNat contMonths),
      ("has_society_special_leave", jBool specialLeave),
      ("requires_special_leave", jBool reqLeave),
      ("eligible_as_trainee_principal", jBool eligible),
      ("compliant", jBool eligible),
      ("verification_tier", jStr VerificationTier.tier3Lean4Proved.toSlug),
      ("lean_theorems", jThms admissionLeanTheorems)
    ]
  | _ => .error "Unsupported stage or wrong argument count for admission_and_practice"

def evalCpdCli (args : List String) : Except String String :=
  match args with
  | [roleStr, monthsStr, earnedStr, startYearStr] => do
    let isTrainee ← match roleStr with
      | "solicitor" => .ok false
      | "trainee_solicitor" => .ok true
      | _ => .error "practitioner_role must be solicitor or trainee_solicitor"
    let monthsActive ← parseNatBounded "practice_year_months_active" monthsStr 1 12
    let earned ← parseNatBounded "cpd_points_earned" earnedStr 0 500
    let startYear? ← parseOptNatBounded "cpd_practice_year_start_year" startYearStr 1998 2099
    let proRata := decide (monthsActive < 12)
    let reqPts := requiredCpdPoints monthsActive
    let shortfall := reqPts - earned
    let compliant := cpdCompliant earned monthsActive
    let tier := cpdVerificationTier monthsActive
    let yearStart? := startYear?.map (fun y => s!"{y}-11-01")
    let yearEnd? := startYear?.map (fun y => s!"{y + 1}-10-31")
    let thms := if proRata then [] else cpdLeanTheorems
    return jObj [
      ("ok", jBool true),
      ("mode", jStr "cpd"),
      ("rule_id", jStr ruleIdCpd),
      ("regime_applied", jStr (if proRata then "cap159w_cpd_pro_rata_ceiling" else "cap159w_cpd_full_year")),
      ("practitioner_role", jStr roleStr),
      ("practice_year_months_active", jNat monthsActive),
      ("cpd_practice_year_start", jOptStr yearStart?),
      ("cpd_practice_year_end", jOptStr yearEnd?),
      ("annual_statutory_points", jNat annualCpdPoints),
      ("pro_rata_applied", jBool proRata),
      ("required_cpd_points", jNat reqPts),
      ("cpd_points_earned", jNat earned),
      ("points_shortfall", jNat shortfall),
      ("trainee_two_year_points_required", jOptNat (if isTrainee then some traineeTwoYearCpdPoints else none)),
      ("compliant", jBool compliant),
      ("verification_tier", jStr tier.toSlug),
      ("lean_theorems", jThms thms)
    ]
  | _ => .error "Expected 4 args for cpd"

private def evalSolicitorsCli (args : List String) : Except String String :=
  match args with
  | "accountants_report" :: rest => evalAccountantsReportCli rest
  | "admission_and_practice" :: rest => evalAdmissionCli rest
  | "cpd" :: rest => evalCpdCli rest
  | _ => .error "Usage: hk-rules cap159-solicitors <accountants_report|admission_and_practice|cpd> ..."

private def runSolicitorsCli (args : List String) : IO UInt32 := do
  match evalSolicitorsCli args with
  | .ok body =>
    IO.println body
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap159-solicitors", runSolicitorsCli)
]

end HKRules.Rules.Professions.SolicitorsGates
