/-
  HKRules.Rules.Funds.LpfOfcGates
  Clean-room formalization of Hong Kong fund vehicle governance and filing-deadline gates:
  - Limited Partnership Fund Ordinance (Cap. 637, commenced 2020-08-31):
      no separate legal personality (s.15), >= 2 partners (1 GP + 1 LP, s.7),
      HK registered office (s.18), investment manager (s.20), AML/CFT responsible person (s.33),
      independent HK CPA auditor (s.21), s.29(1) record-keeping location/scope,
      >= 6-year post-dissolution record retention by former GP/IM (s.72),
      15-day Form LPF4A (ss.25/31) / LPF4B (ss.23(6)/25) change notice, 42-day Form LPF5 annual return (s.24),
      15-day Form LPF8 dissolution notice (s.70(6); court dissolution s.71),
      and 60-day foreign deregistration after inward re-domiciliation (s.82E).
      Advisory note (separate statutes): Cap. 112 s.51C (7y tax) & Cap. 615 (5y AML).
  - Securities and Futures Ordinance (Cap. 571) Part IVA & Cap. 571AQ Open-ended Fund Company
      (commenced 2018-07-30): SFC one-stop incorporation & separate legal personality (s.112C),
      >= 2 individual directors (s.112U; min age 18 s.112W), corporate director ban (s.112V),
      SFC Type 9 investment manager (s.112Z), qualified custodian (s.112ZA), and inward
      re-domiciliation (s.112ZJB registration; s.112ZJE 60d foreign deregistration; commenced 2021-11-01).
  - Non-statutory SFC Code on Open-ended Fund Companies:
      independent-director rule (independent of custodian), functionally independent custodian,
      4-month audited annual report, and 2-month interim report (optional for private OFCs).
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.Funds.LpfOfcGates

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-- Canonical rule identifier matching `hk_rules_mcp/rules/cap637_lpf_ofc_gates.py`. -/
def lpfOfcRuleId : String := "funds.cap637_lpf_and_cap571_ofc"

/-- Cap. 637 Limited Partnership Fund commencement date: 31 August 2020. -/
def lpfCommencementDate : YMD := { year := 2020, month := 8, day := 31 }

/-- Cap. 571 Part IVA Open-ended Fund Company commencement date: 30 July 2018. -/
def ofcCommencementDate : YMD := { year := 2018, month := 7, day := 30 }

/-- Inward re-domiciliation commencement date for LPF and OFC regimes: 1 November 2021. -/
def redomiciliationCutoff : YMD := { year := 2021, month := 11, day := 1 }

/-- Foreign deregistration window after HK inward re-domiciliation (calendar days; Cap. 637 s.82E). -/
def redomiciliationDeregMaxDays : Nat := 60

def lpfMinGp : Nat := 1
def lpfMinLp : Nat := 1
def lpfMinTotalPartners : Nat := 2
def lpfChangeNoticeMaxDays : Nat := 15
def lpfAnnualReturnMaxDays : Nat := 42
def lpfDissolutionNoticeMaxDays : Nat := 15
/-- Cap. 637 s.72: 6-year post-dissolution retention of s.29(1) records by former GP/IM. -/
def lpfMinRecordRetentionYears : Nat := 6

def ofcMinIndividualDirectors : Nat := 2
def ofcMinIndependentDirectors : Nat := 1
def ofcAnnualReportMaxMonths : Nat := 4
def ofcInterimReportMaxMonths : Nat := 2

def lpfPrimaryFormRefs : List String := ["LPF4A", "LPF4B", "LPF5", "LPF8"]
def ofcPrimaryFormRefs : List String := ["OFCNC1", "OFCR1", "Cap. 571AQ", "SFC OFC Code"]

def lpfRetentionAdvisory : String :=
  "Cap. 637 s.72 mandates 6y post-dissolution retention (former GP/IM) of s.29(1) records; Cap. 112 s.51C (7y tax) and Cap. 615 (5y AML) apply separately."

def ofcCodeAuthorityNote : String :=
  "Non-statutory SFC OFC Code sets the independent-director rule (independent of custodian), independent custodian rule, 4m annual report, and 2m interim report (optional for private OFCs)."

/-- Hong Kong fund vehicle type. -/
inductive VehicleType where
  | lpf
  | ofc
  deriving Repr, DecidableEq

def VehicleType.toSlug : VehicleType → String
  | .lpf => "lpf"
  | .ofc => "ofc"

def parseVehicleType (s : String) : Option VehicleType :=
  match s with
  | "lpf" => some .lpf
  | "ofc" => some .ofc
  | _ => none

/-- Input record for Cap. 637 LPF and Cap. 571 Part IVA OFC gate evaluation. -/
structure LpfOfcInput where
  vehicleType : VehicleType
  assessmentDate : YMD
  isRedomiciliation : Bool := false
  foreignDeregistrationDays? : Option Nat := none
  generalPartnerCount : Nat := 0
  limitedPartnerCount : Nat := 0
  hasHkRegisteredOffice : Bool := false
  hasInvestmentManager : Bool := false
  hasAmlResponsiblePerson : Bool := false
  hasHkAuditor : Bool := false
  recordRetentionYears : Nat := 0
  changeNoticeDays? : Option Nat := none
  annualReturnDays? : Option Nat := none
  dissolutionNoticeDays? : Option Nat := none
  individualDirectorCount : Nat := 0
  independentDirectorCount : Nat := 0
  hasCorporateDirector : Bool := false
  hasSfcType9Manager : Bool := false
  hasQualifiedCustodian : Bool := false
  custodianIndependentFromManager : Bool := false
  isPublicOfc : Bool := false
  annualReportMonths? : Option Nat := none
  interimReportMonths? : Option Nat := none
  deriving Repr, DecidableEq

/-- Deterministic output receipt for Cap. 637 LPF and Cap. 571 Part IVA OFC evaluation. -/
structure LpfOfcResult where
  vehicleType : VehicleType
  assessmentDate : YMD
  regimeCommencementDate : YMD
  separateLegalPersonality : Bool
  isPublicOfc : Bool
  isRedomiciliation : Bool
  redomiciliationRegimeActive : Bool
  redomiciliationDeregDeadlineDays : Nat
  totalPartnerCount : Nat
  applicableChangeNoticeDays : Option Nat
  applicableAnnualReturnDays : Option Nat
  applicableDissolutionNoticeDays : Option Nat
  applicableRecordRetentionYears : Option Nat
  applicableAnnualReportMonths : Option Nat
  applicableInterimReportMonths : Option Nat
  structureGatesOk : Bool
  filingDeadlinesOk : Bool
  redomiciliationOk : Bool
  allGatesPassed : Bool
  primaryFormRefs : List String
  authorityNote : String
  deficiencies : List String
  deriving Repr, DecidableEq

/-- Validate domain invariants matching `eval_cap637_lpf_ofc` in Python. -/
def validateLpfOfcInput (inp : LpfOfcInput) : Except String Unit :=
  match inp.vehicleType with
  | .lpf =>
    if decide (inp.assessmentDate.toKey < lpfCommencementDate.toKey) then
      .error "assessment_date must be >= 2020-08-31 (Cap. 637 LPF commencement)."
    else if inp.independentDirectorCount > inp.individualDirectorCount then
      .error "independent_director_count cannot exceed individual_director_count."
    else
      .ok ()
  | .ofc =>
    if decide (inp.assessmentDate.toKey < ofcCommencementDate.toKey) then
      .error "assessment_date must be >= 2018-07-30 (Cap. 571 Pt. IVA OFC commencement)."
    else if inp.independentDirectorCount > inp.individualDirectorCount then
      .error "independent_director_count cannot exceed individual_director_count."
    else
      .ok ()

/-- Re-domiciliation deficiencies (2021-11-01 commencement & required 60-day foreign deregistration clock). -/
def evalRedomDeficiencies (inp : LpfOfcInput) : List String :=
  if !inp.isRedomiciliation then
    []
  else
    let d1 :=
      if decide (redomiciliationCutoff.toKey ≤ inp.assessmentDate.toKey) then
        []
      else
        ["redomiciliation_before_2021_11_01"]
    let d2 :=
      match inp.foreignDeregistrationDays? with
      | some d => if d > redomiciliationDeregMaxDays then ["redomiciliation_deregistration_late"] else []
      | none => ["redomiciliation_deregistration_days_missing"]
    d1 ++ d2

/-- LPF structural governance and s.72 6-year post-dissolution record-retention deficiencies (Cap. 637). -/
def evalLpfStructureDeficiencies (inp : LpfOfcInput) : List String :=
  (if inp.generalPartnerCount < lpfMinGp then ["lpf_missing_general_partner"] else []) ++
  (if inp.limitedPartnerCount < lpfMinLp then ["lpf_missing_limited_partner"] else []) ++
  (if inp.generalPartnerCount + inp.limitedPartnerCount < lpfMinTotalPartners then ["lpf_below_min_two_partners"] else []) ++
  (if !inp.hasHkRegisteredOffice then ["lpf_missing_hk_registered_office"] else []) ++
  (if !inp.hasInvestmentManager then ["lpf_missing_investment_manager"] else []) ++
  (if !inp.hasAmlResponsiblePerson then ["lpf_missing_aml_responsible_person"] else []) ++
  (if !inp.hasHkAuditor then ["lpf_missing_hk_auditor"] else []) ++
  (if inp.recordRetentionYears < lpfMinRecordRetentionYears then ["lpf_record_retention_below_6y"] else [])

/-- LPF filing-deadline deficiencies (Form LPF4A/4B 15d, LPF5 42d, LPF8 15d). -/
def evalLpfFilingDeficiencies (inp : LpfOfcInput) : List String :=
  let d1 :=
    match inp.changeNoticeDays? with
    | some d => if d > lpfChangeNoticeMaxDays then ["lpf_change_notice_late"] else []
    | none => []
  let d2 :=
    match inp.annualReturnDays? with
    | some d => if d > lpfAnnualReturnMaxDays then ["lpf_annual_return_late"] else []
    | none => []
  let d3 :=
    match inp.dissolutionNoticeDays? with
    | some d => if d > lpfDissolutionNoticeMaxDays then ["lpf_dissolution_notice_late"] else []
    | none => []
  d1 ++ d2 ++ d3

/-- OFC structural governance deficiencies (Cap. 571 ss.112U, 112V, 112Z, 112ZA & SFC OFC Code). -/
def evalOfcStructureDeficiencies (inp : LpfOfcInput) : List String :=
  (if inp.individualDirectorCount < ofcMinIndividualDirectors then ["ofc_below_min_two_directors"] else []) ++
  (if inp.independentDirectorCount < ofcMinIndependentDirectors then ["ofc_missing_independent_director"] else []) ++
  (if inp.hasCorporateDirector then ["ofc_corporate_director_prohibited"] else []) ++
  (if !inp.hasSfcType9Manager then ["ofc_missing_sfc_type9_manager"] else []) ++
  (if !inp.hasQualifiedCustodian then ["ofc_missing_qualified_custodian"] else []) ++
  (if !inp.custodianIndependentFromManager then ["ofc_custodian_not_independent"] else [])

/-- OFC financial reporting deadline deficiencies (SFC OFC Code: 4m audited annual, 2m interim). -/
def evalOfcFilingDeficiencies (inp : LpfOfcInput) : List String :=
  let d1 :=
    match inp.annualReportMonths? with
    | some m => if m > ofcAnnualReportMaxMonths then ["ofc_annual_report_late"] else []
    | none => []
  let d2 :=
    match inp.interimReportMonths? with
    | some m => if m > ofcInterimReportMaxMonths then ["ofc_interim_report_late"] else []
    | none => []
  d1 ++ d2

/-- Deterministic evaluator for Cap. 637 LPF and Cap. 571 Part IVA OFC gates. -/
def evalLpfOfc (inp : LpfOfcInput) : LpfOfcResult :=
  let redomActive := decide (redomiciliationCutoff.toKey ≤ inp.assessmentDate.toKey)
  let redomDefs := evalRedomDeficiencies inp
  let redomOk := redomDefs.isEmpty
  match inp.vehicleType with
  | .lpf =>
    let structDefs := evalLpfStructureDeficiencies inp
    let fileDefs := evalLpfFilingDeficiencies inp
    let structOk := structDefs.isEmpty
    let fileOk := fileDefs.isEmpty
    {
      vehicleType := .lpf
      assessmentDate := inp.assessmentDate
      regimeCommencementDate := lpfCommencementDate
      separateLegalPersonality := false
      isPublicOfc := false
      isRedomiciliation := inp.isRedomiciliation
      redomiciliationRegimeActive := redomActive
      redomiciliationDeregDeadlineDays := redomiciliationDeregMaxDays
      totalPartnerCount := inp.generalPartnerCount + inp.limitedPartnerCount
      applicableChangeNoticeDays := some lpfChangeNoticeMaxDays
      applicableAnnualReturnDays := some lpfAnnualReturnMaxDays
      applicableDissolutionNoticeDays := some lpfDissolutionNoticeMaxDays
      applicableRecordRetentionYears := some lpfMinRecordRetentionYears
      applicableAnnualReportMonths := none
      applicableInterimReportMonths := none
      structureGatesOk := structOk
      filingDeadlinesOk := fileOk
      redomiciliationOk := redomOk
      allGatesPassed := structOk && fileOk && redomOk
      primaryFormRefs := lpfPrimaryFormRefs
      authorityNote := lpfRetentionAdvisory
      deficiencies := structDefs ++ fileDefs ++ redomDefs
    }
  | .ofc =>
    let structDefs := evalOfcStructureDeficiencies inp
    let fileDefs := evalOfcFilingDeficiencies inp
    let structOk := structDefs.isEmpty
    let fileOk := fileDefs.isEmpty
    {
      vehicleType := .ofc
      assessmentDate := inp.assessmentDate
      regimeCommencementDate := ofcCommencementDate
      separateLegalPersonality := true
      isPublicOfc := inp.isPublicOfc
      isRedomiciliation := inp.isRedomiciliation
      redomiciliationRegimeActive := redomActive
      redomiciliationDeregDeadlineDays := redomiciliationDeregMaxDays
      totalPartnerCount := 0
      applicableChangeNoticeDays := none
      applicableAnnualReturnDays := none
      applicableDissolutionNoticeDays := none
      applicableRecordRetentionYears := none
      applicableAnnualReportMonths := some ofcAnnualReportMaxMonths
      applicableInterimReportMonths := some ofcInterimReportMaxMonths
      structureGatesOk := structOk
      filingDeadlinesOk := fileOk
      redomiciliationOk := redomOk
      allGatesPassed := structOk && fileOk && redomOk
      primaryFormRefs := ofcPrimaryFormRefs
      authorityNote := ofcCodeAuthorityNote
      deficiencies := structDefs ++ fileDefs ++ redomDefs
    }

/-! ## General Statutory Theorems -/

private theorem append_isEmpty_eq {α : Type} (xs ys : List α) :
    (xs ++ ys).isEmpty = (xs.isEmpty && ys.isEmpty) := by
  cases xs <;> simp

/-- Theorem 1: An LPF has no separate legal personality (Cap. 637 s.15) whereas an OFC does (Cap. 571 s.112C). -/
theorem lpf_no_separate_legal_personality_and_ofc_has_personality (inp : LpfOfcInput) :
    (evalLpfOfc inp).separateLegalPersonality = (inp.vehicleType == .ofc) := by
  cases h : inp.vehicleType <;> simp [evalLpfOfc, h]

/-- Theorem 2: Any passing LPF has at least 1 general partner, 1 limited partner, and 2 total partners. -/
theorem lpf_requires_gp_and_lp_at_least_two_partners
    (inp : LpfOfcInput)
    (hVeh : inp.vehicleType = .lpf)
    (hPass : (evalLpfOfc inp).allGatesPassed = true) :
    inp.generalPartnerCount ≥ 1 ∧
      inp.limitedPartnerCount ≥ 1 ∧
      inp.generalPartnerCount + inp.limitedPartnerCount ≥ 2 := by
  simp only [evalLpfOfc, hVeh, Bool.and_eq_true] at hPass
  have hStruct : (evalLpfStructureDeficiencies inp).isEmpty = true := hPass.1.1
  unfold evalLpfStructureDeficiencies lpfMinGp lpfMinLp lpfMinTotalPartners at hStruct
  simp only [append_isEmpty_eq, Bool.and_eq_true] at hStruct
  have hGp : ¬(inp.generalPartnerCount < 1) := by
    intro hlt
    have := hStruct.1.1.1.1.1.1.1
    simp [hlt] at this
  have hLp : ¬(inp.limitedPartnerCount < 1) := by
    intro hlt
    have := hStruct.1.1.1.1.1.1.2
    simp [hlt] at this
  omega

/-- Theorem 3: Any passing LPF satisfies all 4 core statutory appointments and >= 6-year post-dissolution retention (s.72). -/
theorem lpf_all_core_roles_and_6yr_retention_required
    (inp : LpfOfcInput)
    (hVeh : inp.vehicleType = .lpf)
    (hPass : (evalLpfOfc inp).allGatesPassed = true) :
    inp.hasHkRegisteredOffice = true ∧
      inp.hasInvestmentManager = true ∧
      inp.hasAmlResponsiblePerson = true ∧
      inp.hasHkAuditor = true ∧
      inp.recordRetentionYears ≥ 6 := by
  simp only [evalLpfOfc, hVeh, Bool.and_eq_true] at hPass
  have hStruct : (evalLpfStructureDeficiencies inp).isEmpty = true := hPass.1.1
  unfold evalLpfStructureDeficiencies lpfMinRecordRetentionYears at hStruct
  simp only [append_isEmpty_eq, Bool.and_eq_true] at hStruct
  have hOff : inp.hasHkRegisteredOffice = true := by
    have := hStruct.1.1.1.1.2
    cases hb : inp.hasHkRegisteredOffice <;> simp [hb] at this ⊢
  have hIm : inp.hasInvestmentManager = true := by
    have := hStruct.1.1.1.2
    cases hb : inp.hasInvestmentManager <;> simp [hb] at this ⊢
  have hAml : inp.hasAmlResponsiblePerson = true := by
    have := hStruct.1.1.2
    cases hb : inp.hasAmlResponsiblePerson <;> simp [hb] at this ⊢
  have hAud : inp.hasHkAuditor = true := by
    have := hStruct.1.2
    cases hb : inp.hasHkAuditor <;> simp [hb] at this ⊢
  have hRet : inp.recordRetentionYears ≥ 6 := by
    have := hStruct.2
    by_cases hlt : inp.recordRetentionYears < 6
    · simp [hlt] at this
    · omega
  exact ⟨hOff, hIm, hAml, hAud, hRet⟩

/-- Theorem 4: LPF filing checks pass iff lags satisfy exact 15d LPF4, 42d LPF5, and 15d LPF8 ceilings. -/
theorem lpf_filing_deadlines_exact_15_42_15
    (inp : LpfOfcInput)
    (hVeh : inp.vehicleType = .lpf) :
    (evalLpfOfc inp).filingDeadlinesOk = true ↔
      ((∀ d, inp.changeNoticeDays? = some d → d ≤ 15) ∧
        (∀ d, inp.annualReturnDays? = some d → d ≤ 42) ∧
        (∀ d, inp.dissolutionNoticeDays? = some d → d ≤ 15)) := by
  simp only [evalLpfOfc, hVeh]
  unfold evalLpfFilingDeficiencies lpfChangeNoticeMaxDays lpfAnnualReturnMaxDays lpfDissolutionNoticeMaxDays
  simp only [append_isEmpty_eq, Bool.and_eq_true]
  constructor
  · intro hOk
    refine ⟨?_, ?_, ?_⟩
    · intro d hd
      have h1 := hOk.1.1
      simp only [hd] at h1
      by_cases hgt : d > 15
      · simp [hgt] at h1
      · omega
    · intro d hd
      have h2 := hOk.1.2
      simp only [hd] at h2
      by_cases hgt : d > 42
      · simp [hgt] at h2
      · omega
    · intro d hd
      have h3 := hOk.2
      simp only [hd] at h3
      by_cases hgt : d > 15
      · simp [hgt] at h3
      · omega
  · rintro ⟨h1, h2, h3⟩
    refine ⟨⟨?_, ?_⟩, ?_⟩
    · cases hc : inp.changeNoticeDays? with
      | none => simp
      | some d =>
        have hle := h1 d hc
        have hng : ¬(d > 15) := by omega
        simp [hng]
    · cases ha : inp.annualReturnDays? with
      | none => simp
      | some d =>
        have hle := h2 d ha
        have hng : ¬(d > 42) := by omega
        simp [hng]
    · cases hd : inp.dissolutionNoticeDays? with
      | none => simp
      | some d =>
        have hle := h3 d hd
        have hng : ¬(d > 15) := by omega
        simp [hng]

/-- Theorem 5: Any passing OFC has >= 2 individual directors (s.112U), >= 1 independent (SFC OFC Code), and no corporate director (s.112V). -/
theorem ofc_requires_two_individual_one_independent_no_corporate
    (inp : LpfOfcInput)
    (hVeh : inp.vehicleType = .ofc)
    (hPass : (evalLpfOfc inp).allGatesPassed = true) :
    inp.individualDirectorCount ≥ 2 ∧
      inp.independentDirectorCount ≥ 1 ∧
      inp.hasCorporateDirector = false := by
  simp only [evalLpfOfc, hVeh, Bool.and_eq_true] at hPass
  have hStruct : (evalOfcStructureDeficiencies inp).isEmpty = true := hPass.1.1
  unfold evalOfcStructureDeficiencies ofcMinIndividualDirectors ofcMinIndependentDirectors at hStruct
  simp only [append_isEmpty_eq, Bool.and_eq_true] at hStruct
  have hDir : inp.individualDirectorCount ≥ 2 := by
    have := hStruct.1.1.1.1.1
    by_cases hlt : inp.individualDirectorCount < 2
    · simp [hlt] at this
    · omega
  have hIndep : inp.independentDirectorCount ≥ 1 := by
    have := hStruct.1.1.1.1.2
    by_cases hlt : inp.independentDirectorCount < 1
    · simp [hlt] at this
    · omega
  have hNoCorp : inp.hasCorporateDirector = false := by
    have := hStruct.1.1.1.2
    cases hb : inp.hasCorporateDirector <;> simp [hb] at this ⊢
  exact ⟨hDir, hIndep, hNoCorp⟩

/-- Theorem 6: Any passing OFC has an SFC Type 9 manager (s.112Z) and an independent qualified custodian (s.112ZA / SFC OFC Code). -/
theorem ofc_requires_type9_and_independent_qualified_custodian
    (inp : LpfOfcInput)
    (hVeh : inp.vehicleType = .ofc)
    (hPass : (evalLpfOfc inp).allGatesPassed = true) :
    inp.hasSfcType9Manager = true ∧
      inp.hasQualifiedCustodian = true ∧
      inp.custodianIndependentFromManager = true := by
  simp only [evalLpfOfc, hVeh, Bool.and_eq_true] at hPass
  have hStruct : (evalOfcStructureDeficiencies inp).isEmpty = true := hPass.1.1
  unfold evalOfcStructureDeficiencies at hStruct
  simp only [append_isEmpty_eq, Bool.and_eq_true] at hStruct
  have hT9 : inp.hasSfcType9Manager = true := by
    have := hStruct.1.1.2
    cases hb : inp.hasSfcType9Manager <;> simp [hb] at this ⊢
  have hCust : inp.hasQualifiedCustodian = true := by
    have := hStruct.1.2
    cases hb : inp.hasQualifiedCustodian <;> simp [hb] at this ⊢
  have hInd : inp.custodianIndependentFromManager = true := by
    have := hStruct.2
    cases hb : inp.custodianIndependentFromManager <;> simp [hb] at this ⊢
  exact ⟨hT9, hCust, hInd⟩

/-- Theorem 7: OFC report checks pass iff lags satisfy exact 4-month annual and 2-month interim ceilings (SFC OFC Code). -/
theorem ofc_report_deadlines_exact_4m_and_2m
    (inp : LpfOfcInput)
    (hVeh : inp.vehicleType = .ofc) :
    (evalLpfOfc inp).filingDeadlinesOk = true ↔
      ((∀ m, inp.annualReportMonths? = some m → m ≤ 4) ∧
        (∀ m, inp.interimReportMonths? = some m → m ≤ 2)) := by
  simp only [evalLpfOfc, hVeh]
  unfold evalOfcFilingDeficiencies ofcAnnualReportMaxMonths ofcInterimReportMaxMonths
  simp only [append_isEmpty_eq, Bool.and_eq_true]
  constructor
  · intro hOk
    refine ⟨?_, ?_⟩
    · intro m hm
      have h1 := hOk.1
      simp only [hm] at h1
      by_cases hgt : m > 4
      · simp [hgt] at h1
      · omega
    · intro m hm
      have h2 := hOk.2
      simp only [hm] at h2
      by_cases hgt : m > 2
      · simp [hgt] at h2
      · omega
  · rintro ⟨h1, h2⟩
    refine ⟨?_, ?_⟩
    · cases ha : inp.annualReportMonths? with
      | none => simp
      | some m =>
        have hle := h1 m ha
        have hng : ¬(m > 4) := by omega
        simp [hng]
    · cases hi : inp.interimReportMonths? with
      | none => simp
      | some m =>
        have hle := h2 m hi
        have hng : ¬(m > 2) := by omega
        simp [hng]

/-- Theorem 8: Any passing inward re-domiciliation is on/after 2021-11-01 and provides foreign deregistration <= 60 days. -/
theorem redomiciliation_requires_2021_11_01_and_60d_dereg
    (inp : LpfOfcInput)
    (hRedom : inp.isRedomiciliation = true)
    (hPass : (evalLpfOfc inp).allGatesPassed = true) :
    redomiciliationCutoff.toKey ≤ inp.assessmentDate.toKey ∧
      (∃ d, inp.foreignDeregistrationDays? = some d ∧ d ≤ 60) := by
  have hRedomOk : (evalRedomDeficiencies inp).isEmpty = true := by
    cases hVeh : inp.vehicleType <;> simp only [evalLpfOfc, hVeh, Bool.and_eq_true] at hPass
    · exact hPass.2
    · exact hPass.2
  unfold evalRedomDeficiencies redomiciliationDeregMaxDays at hRedomOk
  simp only [hRedom, Bool.not_true, Bool.false_eq_true, ↓reduceIte, append_isEmpty_eq, Bool.and_eq_true] at hRedomOk
  refine ⟨?_, ?_⟩
  · have h1 := hRedomOk.1
    by_cases hle : redomiciliationCutoff.toKey ≤ inp.assessmentDate.toKey
    · exact hle
    · simp [hle] at h1
  · have h2 := hRedomOk.2
    cases hd : inp.foreignDeregistrationDays? with
    | none => simp [hd] at h2
    | some d =>
      simp only [hd] at h2
      by_cases hgt : d > 60
      · simp [hgt] at h2
      · exact ⟨d, rfl, by omega⟩

/-- Theorem 9: `allGatesPassed` holds iff the deficiencies list is empty across all inputs. -/
theorem all_gates_passed_iff_empty_deficiencies (inp : LpfOfcInput) :
    (evalLpfOfc inp).allGatesPassed = (evalLpfOfc inp).deficiencies.isEmpty := by
  cases hVeh : inp.vehicleType <;> simp [evalLpfOfc, hVeh, append_isEmpty_eq, Bool.and_assoc]

/-- Theorem 10: Increasing LPF partner counts and s.72 record-retention years preserves a passing `structureGatesOk`. -/
theorem lpf_role_and_retention_monotonicity
    (inp : LpfOfcInput)
    (gp' lp' ret' : Nat)
    (hVeh : inp.vehicleType = .lpf)
    (hGp : inp.generalPartnerCount ≤ gp')
    (hLp : inp.limitedPartnerCount ≤ lp')
    (hRet : inp.recordRetentionYears ≤ ret')
    (hOk : (evalLpfOfc inp).structureGatesOk = true) :
    (evalLpfOfc { inp with
      generalPartnerCount := gp'
      limitedPartnerCount := lp'
      recordRetentionYears := ret'
    }).structureGatesOk = true := by
  simp only [evalLpfOfc, hVeh] at hOk ⊢
  unfold evalLpfStructureDeficiencies lpfMinGp lpfMinLp lpfMinTotalPartners lpfMinRecordRetentionYears at hOk ⊢
  simp only [append_isEmpty_eq, Bool.and_eq_true] at hOk ⊢
  refine ⟨⟨⟨⟨⟨⟨⟨?_, ?_⟩, ?_⟩, hOk.1.1.1.1.2⟩, hOk.1.1.1.2⟩, hOk.1.1.2⟩, hOk.1.2⟩, ?_⟩
  · have h := hOk.1.1.1.1.1.1.1
    by_cases h1 : gp' < 1
    · have : inp.generalPartnerCount < 1 := by omega
      simp [this] at h
    · simp [h1]
  · have h := hOk.1.1.1.1.1.1.2
    by_cases h1 : lp' < 1
    · have : inp.limitedPartnerCount < 1 := by omega
      simp [this] at h
    · simp [h1]
  · have h := hOk.1.1.1.1.1.2
    by_cases h1 : gp' + lp' < 2
    · have : inp.generalPartnerCount + inp.limitedPartnerCount < 2 := by omega
      simp [this] at h
    · simp [h1]
  · have h := hOk.2
    by_cases h1 : ret' < 6
    · have : inp.recordRetentionYears < 6 := by omega
      simp [this] at h
    · simp [h1]

/-! ## Strict CLI Parser, JSON Renderer & Auto-Registered Command -/

def lpfOfcLeanTheorems : List String := [
  "HKRules.Rules.Funds.LpfOfcGates.lpf_no_separate_legal_personality_and_ofc_has_personality",
  "HKRules.Rules.Funds.LpfOfcGates.lpf_requires_gp_and_lp_at_least_two_partners",
  "HKRules.Rules.Funds.LpfOfcGates.lpf_all_core_roles_and_6yr_retention_required",
  "HKRules.Rules.Funds.LpfOfcGates.lpf_filing_deadlines_exact_15_42_15",
  "HKRules.Rules.Funds.LpfOfcGates.ofc_requires_two_individual_one_independent_no_corporate",
  "HKRules.Rules.Funds.LpfOfcGates.ofc_requires_type9_and_independent_qualified_custodian",
  "HKRules.Rules.Funds.LpfOfcGates.ofc_report_deadlines_exact_4m_and_2m",
  "HKRules.Rules.Funds.LpfOfcGates.redomiciliation_requires_2021_11_01_and_60d_dereg",
  "HKRules.Rules.Funds.LpfOfcGates.all_gates_passed_iff_empty_deficiencies",
  "HKRules.Rules.Funds.LpfOfcGates.lpf_role_and_retention_monotonicity"
]

private def hasWhitespace (s : String) : Bool :=
  s.toList.any Char.isWhitespace

private def parseNatStrict (label s : String) : Except String Nat :=
  if hasWhitespace s || s.isEmpty then
    .error s!"Invalid non-negative integer for {label}: {s}"
  else
    match String.toNat? s with
    | some n => .ok n
    | none => .error s!"Invalid non-negative integer for {label}: {s}"

private def parseOptNatStrict (label s : String) : Except String (Option Nat) :=
  if hasWhitespace s || s.isEmpty then
    .error s!"Invalid optional non-negative integer for {label}: {s}"
  else if s == "-" then
    .ok none
  else
    match String.toNat? s with
    | some n => .ok (some n)
    | none => .error s!"Invalid optional non-negative integer for {label}: {s}"

private def parseBoolStrict (label s : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"Invalid boolean for {label}: {s}"

private def parseIsoStrict (label s : String) : Except String YMD :=
  if hasWhitespace s || s.length != 10 then
    .error s!"Invalid YYYY-MM-DD date for {label}: {s}"
  else
    match parseISO s with
    | some d => .ok d
    | none => .error s!"Invalid YYYY-MM-DD date for {label}: {s}"

private def jOptNat : Option Nat → String
  | some n => jNat n
  | none => "null"

def renderLpfOfcJson (r : LpfOfcResult) : String :=
  jObj [
    ("ok", jBool true),
    ("rule_id", jStr lpfOfcRuleId),
    ("verification_tier", jStr "tier3_lean4_proved"),
    ("lean_theorems", jArr (lpfOfcLeanTheorems.map jStr)),
    ("vehicle_type", jStr r.vehicleType.toSlug),
    ("assessment_date", jStr r.assessmentDate.toISO),
    ("regime_commencement_date", jStr r.regimeCommencementDate.toISO),
    ("separate_legal_personality", jBool r.separateLegalPersonality),
    ("is_public_ofc", jBool r.isPublicOfc),
    ("is_redomiciliation", jBool r.isRedomiciliation),
    ("redomiciliation_regime_active", jBool r.redomiciliationRegimeActive),
    ("redomiciliation_dereg_deadline_days", jNat r.redomiciliationDeregDeadlineDays),
    ("total_partner_count", jNat r.totalPartnerCount),
    ("applicable_change_notice_days", jOptNat r.applicableChangeNoticeDays),
    ("applicable_annual_return_days", jOptNat r.applicableAnnualReturnDays),
    ("applicable_dissolution_notice_days", jOptNat r.applicableDissolutionNoticeDays),
    ("applicable_record_retention_years", jOptNat r.applicableRecordRetentionYears),
    ("applicable_annual_report_months", jOptNat r.applicableAnnualReportMonths),
    ("applicable_interim_report_months", jOptNat r.applicableInterimReportMonths),
    ("structure_gates_ok", jBool r.structureGatesOk),
    ("filing_deadlines_ok", jBool r.filingDeadlinesOk),
    ("redomiciliation_ok", jBool r.redomiciliationOk),
    ("all_gates_passed", jBool r.allGatesPassed),
    ("primary_form_refs", jArr (r.primaryFormRefs.map jStr)),
    ("authority_note", jStr r.authorityNote),
    ("deficiencies", jArr (r.deficiencies.map jStr))
  ]

/--
  CLI handler for `hk-rules cap637-lpf-ofc <23 positional args>`:
  `vehicle_type assessment_date is_redom foreign_dereg_days? gp lp reg_off im aml aud ret_y chg? ann? dis? ind_dir indep_dir corp_dir type9 cust cust_indep is_pub ann_m? int_m?`
-/
def runLpfOfcCli (args : List String) : IO UInt32 := do
  match args with
  | [vehStr, dateStr, isRedomStr, deregStr, gpStr, lpStr, regOffStr, imStr, amlStr, audStr,
     retStr, chgStr, annStr, disStr, indDirStr, indepDirStr, corpDirStr, type9Str, custStr,
     custIndepStr, isPubStr, annMStr, intMStr] =>
    let res : Except String String := do
      let veh ←
        match parseVehicleType vehStr with
        | some v => .ok v
        | none => .error s!"Unsupported vehicle_type: {vehStr}"
      let dt ← parseIsoStrict "assessment_date" dateStr
      let isRedom ← parseBoolStrict "is_redomiciliation" isRedomStr
      let dereg? ← parseOptNatStrict "foreign_deregistration_days_after_reg" deregStr
      let gp ← parseNatStrict "general_partner_count" gpStr
      let lp ← parseNatStrict "limited_partner_count" lpStr
      let regOff ← parseBoolStrict "has_hk_registered_office" regOffStr
      let im ← parseBoolStrict "has_investment_manager" imStr
      let aml ← parseBoolStrict "has_aml_responsible_person" amlStr
      let aud ← parseBoolStrict "has_hk_auditor" audStr
      let retY ← parseNatStrict "record_retention_years" retStr
      let chg? ← parseOptNatStrict "change_notice_days" chgStr
      let ann? ← parseOptNatStrict "annual_return_days" annStr
      let dis? ← parseOptNatStrict "dissolution_notice_days" disStr
      let indDir ← parseNatStrict "individual_director_count" indDirStr
      let indepDir ← parseNatStrict "independent_director_count" indepDirStr
      let corpDir ← parseBoolStrict "has_corporate_director" corpDirStr
      let type9 ← parseBoolStrict "has_sfc_type9_manager" type9Str
      let cust ← parseBoolStrict "has_qualified_custodian" custStr
      let custIndep ← parseBoolStrict "custodian_independent_from_manager" custIndepStr
      let isPub ← parseBoolStrict "is_public_ofc" isPubStr
      let annM? ← parseOptNatStrict "annual_report_months" annMStr
      let intM? ← parseOptNatStrict "interim_report_months" intMStr
      let inp : LpfOfcInput := {
        vehicleType := veh
        assessmentDate := dt
        isRedomiciliation := isRedom
        foreignDeregistrationDays? := dereg?
        generalPartnerCount := gp
        limitedPartnerCount := lp
        hasHkRegisteredOffice := regOff
        hasInvestmentManager := im
        hasAmlResponsiblePerson := aml
        hasHkAuditor := aud
        recordRetentionYears := retY
        changeNoticeDays? := chg?
        annualReturnDays? := ann?
        dissolutionNoticeDays? := dis?
        individualDirectorCount := indDir
        independentDirectorCount := indepDir
        hasCorporateDirector := corpDir
        hasSfcType9Manager := type9
        hasQualifiedCustodian := cust
        custodianIndependentFromManager := custIndep
        isPublicOfc := isPub
        annualReportMonths? := annM?
        interimReportMonths? := intM?
      }
      validateLpfOfcInput inp
      .ok (renderLpfOfcJson (evalLpfOfc inp))
    match res with
    | .ok out =>
      IO.println out
      return 0
    | .error err =>
      IO.println (jObj [("ok", jBool false), ("error", jStr err)])
      return 1
  | _ =>
    IO.eprintln "Usage: hk-rules cap637-lpf-ofc <23 positional args>"
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap637-lpf-ofc", runLpfOfcCli)
]

end HKRules.Rules.Funds.LpfOfcGates
