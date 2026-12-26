/-
  HKRules.Rules.Property.EstateAgentsGates
  Clean-room formalization of Hong Kong Estate Agents Ordinance (Cap. 511)
  and subsidiary legislation Cap. 511A, Cap. 511B, and Cap. 511C:
  - E-licence vs. S-licence vs. Cap. 511B non-local exemption and SPOB rules
    (Cap. 511 ss. 15-17, 19-21, 38-39, 55; Cap. 511A s. 10; Cap. 511B)
  - Prescribed Hong Kong residential Forms 1-6, vendor/landlord 7-working-day
    signing limit, and dual-agency written commission disclosure (Cap. 511C ss. 3, 6 & Sch.)
  - s. 45 commission-action bar and s. 49 / Cap. 511D s. 3 HK$300,000 dispute-determination cap
  - 3-year (36-month) statutory record retention (Cap. 511C ss. 8, 12(4))
  - s. 30 disciplinary fine ceiling (HK$300,000) & 24-month suspension cap
  - s. 31(1) 21-day appeal filing window
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json
import HKRules.Rules.Cap117.StampingRollover

namespace HKRules.Rules.Property.EstateAgentsGates

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json
open HKRules.Rules.Cap117.StampingRollover

/-! ## Statutory Constants -/

def minAllowedDate : YMD := { year := 1997, month := 1, day := 1 }
def maxAllowedDate : YMD := { year := 2099, month := 12, day := 31 }
def maxCents : Nat := 10000000000000
def maxOffices : Nat := 10000
def maxMonths : Nat := 1200
def maxDays : Nat := 3650

def s30MaxFineCents : Nat := 30000000
def s30MaxSuspensionMonths : Nat := 24
def s31AppealWindowDays : Nat := 21
def s49CommissionCapCents : Nat := 30000000
def s55MaxCriminalFineCents : Nat := 50000000
def s55MaxCriminalImprisonmentMonths : Nat := 24
def cap511cVendorLandlordMaxWD : Nat := 7
def cap511cMinRetentionYears : Nat := 3
def cap511cMinRetentionMonths : Nat := 36

def ruleId : String := "cap511.estate_agents_gates"
def regimeApplied : String := "cap511_cap511abc_structural"

def cap511LeanTheorems : List String := [
  "HKRules.Rules.Property.EstateAgentsGates.cap511b_exemption_iff_non_local_and_disclaimer",
  "HKRules.Rules.Property.EstateAgentsGates.cap511_s_licence_cannot_act_as_independent_principal",
  "HKRules.Rules.Property.EstateAgentsGates.cap511_e_licence_satisfies_licence_sufficiency",
  "HKRules.Rules.Property.EstateAgentsGates.cap511_s55_exposure_iff_unlicensed_or_independent_s",
  "HKRules.Rules.Property.EstateAgentsGates.cap511a_spob_compliant_requires_all_offices_displayed_and_managed",
  "HKRules.Rules.Property.EstateAgentsGates.cap511c_prescribed_forms_hk_residential_bijective",
  "HKRules.Rules.Property.EstateAgentsGates.cap511c_vendor_landlord_7wd_boundary",
  "HKRules.Rules.Property.EstateAgentsGates.cap511c_dual_agency_requires_both_disclosures",
  "HKRules.Rules.Property.EstateAgentsGates.cap511_s45_bar_without_licence_or_signed_res_form",
  "HKRules.Rules.Property.EstateAgentsGates.cap511_s49_dispute_cap_300k_and_consent",
  "HKRules.Rules.Property.EstateAgentsGates.cap511c_retention_36_months_exact_boundary",
  "HKRules.Rules.Property.EstateAgentsGates.cap511_s30_fine_and_suspension_caps_exact",
  "HKRules.Rules.Property.EstateAgentsGates.cap511_s31_appeal_window_21_days_exact",
  "HKRules.Rules.Property.EstateAgentsGates.cap511_all_gates_implies_every_subgate"
]

/-! ## Domain Types -/

inductive ActivityScope where
  | localHk
  | nonLocalOnly
  deriving Repr, DecidableEq

def ActivityScope.toSlug : ActivityScope → String
  | .localHk => "local_hk"
  | .nonLocalOnly => "non_local_only"

inductive LicenceType where
  | none
  | salespersonS
  | estateAgentIndividualE
  | estateAgentCompanyE
  deriving Repr, DecidableEq

def LicenceType.toSlug : LicenceType → String
  | .none => "none"
  | .salespersonS => "salesperson_s"
  | .estateAgentIndividualE => "estate_agent_individual_e"
  | .estateAgentCompanyE => "estate_agent_company_e"

inductive PropertyType where
  | hkResidential
  | hkNonResidential
  | outsideHk
  deriving Repr, DecidableEq

def PropertyType.toSlug : PropertyType → String
  | .hkResidential => "hk_residential"
  | .hkNonResidential => "hk_non_residential"
  | .outsideHk => "outside_hk"

inductive ClientRole where
  | vendor
  | purchaser
  | landlord
  | tenant
  deriving Repr, DecidableEq

def ClientRole.toSlug : ClientRole → String
  | .vendor => "vendor"
  | .purchaser => "purchaser"
  | .landlord => "landlord"
  | .tenant => "tenant"

structure Cap511Input where
  activityScope : ActivityScope
  licenceType : LicenceType
  isIndependentPrincipal : Bool
  hasLicensedSupervisor : Bool
  nonLocalDisclaimerStated : Bool
  placesOfBusinessCount : Nat
  validSpobCount : Nat
  spobDisplayedAtAllOffices : Bool
  hasOfficeManagerPerPlace : Bool
  isUndischargedBankrupt : Bool
  hasCorporateBankruptDirector : Bool
  propertyType : PropertyType
  role : ClientRole
  isDualAgency : Bool
  infoFormProvided : Bool
  agencyAgreementSigned : Bool
  daysToVendorLandlordSigning : Option Nat
  dualAgencyWrittenDisclosureSigned : Bool
  dualAgencyOtherPartyCommissionDisclosed : Bool
  commissionClaimCents : Nat
  bothPartiesConsentEaaDispute : Bool
  retainedMonths : Nat
  proposedDisciplinaryFineCents : Nat
  proposedSuspensionMonths : Nat
  noticeDate : Option YMD
  appealFiledDate : Option YMD
  deriving Repr, DecidableEq

/-! ## Pure Gate Evaluators -/

def isELicence : LicenceType → Bool
  | .estateAgentIndividualE | .estateAgentCompanyE => true
  | _ => false

def isSLicence : LicenceType → Bool
  | .salespersonS => true
  | _ => false

def cap511bExemptionApplies (scope : ActivityScope) (disclaimer : Bool) : Bool :=
  (scope == .nonLocalOnly) && disclaimer

def evalLicenceSufficient
    (scope : ActivityScope) (lic : LicenceType) (independent supervisor disclaimer : Bool) : Bool :=
  if cap511bExemptionApplies scope disclaimer || isELicence lic then
    true
  else if isSLicence lic then
    (!independent) && supervisor
  else
    false

def evalSpobRequired (scope : ActivityScope) (lic : LicenceType) (disclaimer : Bool) (offices : Nat) : Bool :=
  (!cap511bExemptionApplies scope disclaimer) && isELicence lic && decide (offices > 0)

def evalSpobCompliant
    (spobReq : Bool) (offices validSpob : Nat) (displayed managed : Bool) : Bool :=
  if spobReq then
    decide (validSpob = offices) && displayed && managed
  else
    true

def evalUnlicensedExposure
    (scope : ActivityScope) (lic : LicenceType) (independent supervisor disclaimer : Bool) : Bool :=
  (!cap511bExemptionApplies scope disclaimer) &&
    ((lic == .none) || (isSLicence lic && (independent || !supervisor)))

def evalFitAndProperAdverse (lic : LicenceType) (bankrupt corpBankruptDir : Bool) : Bool :=
  match lic with
  | .estateAgentCompanyE => corpBankruptDir
  | .estateAgentIndividualE | .salespersonS => bankrupt
  | .none => bankrupt || corpBankruptDir

def evalRequiredInfoForm (pt : PropertyType) (role : ClientRole) : String :=
  if pt != .hkResidential then "none"
  else match role with
    | .vendor | .purchaser => "form_1"
    | .landlord | .tenant => "form_2"

def evalRequiredAgencyForm (pt : PropertyType) (role : ClientRole) : String :=
  if pt != .hkResidential then "none"
  else match role with
    | .vendor => "form_3"
    | .purchaser => "form_4"
    | .landlord => "form_5"
    | .tenant => "form_6"

def evalVendorLandlordTimingOk (pt : PropertyType) (role : ClientRole) (daysOpt : Option Nat) : Bool :=
  if pt == .hkResidential && (role == .vendor || role == .landlord) then
    match daysOpt with
    | some d => decide (d ≤ cap511cVendorLandlordMaxWD)
    | none => true
  else
    true

def evalDualAgencyCompliant (pt : PropertyType) (isDual written commDisclosed : Bool) : Bool :=
  if pt == .hkResidential && isDual then
    written && commDisclosed
  else
    true

def evalCanSueS45 (licOk : Bool) (pt : PropertyType) (signed : Bool) : Bool :=
  licOk && ((pt != .hkResidential) || signed)

def evalRetentionCompliant (months : Nat) : Bool :=
  decide (months ≥ cap511cMinRetentionMonths)

def evalFineWithinS30 (fineCents : Nat) : Bool :=
  decide (fineCents ≤ s30MaxFineCents)

def evalSuspensionWithinS30 (suspMonths : Nat) : Bool :=
  decide (suspMonths ≤ s30MaxSuspensionMonths)

def evalS49WithinCap (claimCents : Nat) : Bool :=
  decide (claimCents ≤ s49CommissionCapCents)

def evalAppealTimely (daysElapsed : Nat) : Bool :=
  decide (daysElapsed ≤ s31AppealWindowDays)

def evalAllGates
    (licOk spobOk infoOk agencyOk dualOk retOk fineOk suspOk : Bool)
    (appealTimely : Option Bool) : Bool :=
  licOk && spobOk && infoOk && agencyOk && dualOk && retOk && fineOk && suspOk &&
    (appealTimely != some false)

/-! ## General Property Theorems (14 Theorems) -/

theorem cap511b_exemption_iff_non_local_and_disclaimer
    (scope : ActivityScope) (disclaimer : Bool) :
    cap511bExemptionApplies scope disclaimer = true ↔
      scope = .nonLocalOnly ∧ disclaimer = true := by
  cases scope <;> cases disclaimer <;> simp [cap511bExemptionApplies]

theorem cap511_s_licence_cannot_act_as_independent_principal
    (scope : ActivityScope) (supervisor disclaimer : Bool)
    (hNoExempt : cap511bExemptionApplies scope disclaimer = false) :
    evalLicenceSufficient scope .salespersonS true supervisor disclaimer = false := by
  simp [evalLicenceSufficient, hNoExempt, isELicence, isSLicence]

theorem cap511_e_licence_satisfies_licence_sufficiency
    (scope : ActivityScope) (lic : LicenceType) (independent supervisor disclaimer : Bool)
    (hE : isELicence lic = true) :
    evalLicenceSufficient scope lic independent supervisor disclaimer = true := by
  simp [evalLicenceSufficient, hE]

theorem cap511_s55_exposure_iff_unlicensed_or_independent_s
    (scope : ActivityScope) (lic : LicenceType) (independent supervisor disclaimer : Bool) :
    evalUnlicensedExposure scope lic independent supervisor disclaimer = true ↔
      cap511bExemptionApplies scope disclaimer = false ∧
        (lic = .none ∨ (lic = .salespersonS ∧ (independent = true ∨ supervisor = false))) := by
  cases scope <;> cases lic <;> cases independent <;> cases supervisor <;> cases disclaimer <;>
    simp [evalUnlicensedExposure, cap511bExemptionApplies, isSLicence]

theorem cap511a_spob_compliant_requires_all_offices_displayed_and_managed
    (offices validSpob : Nat) (displayed managed : Bool) :
    evalSpobCompliant true offices validSpob displayed managed = true ↔
      validSpob = offices ∧ displayed = true ∧ managed = true := by
  cases displayed <;> cases managed <;> simp [evalSpobCompliant]

theorem cap511c_prescribed_forms_hk_residential_bijective
    (r1 r2 : ClientRole) :
    evalRequiredAgencyForm .hkResidential r1 = evalRequiredAgencyForm .hkResidential r2 →
      r1 = r2 := by
  cases r1 <;> cases r2 <;> simp [evalRequiredAgencyForm]

theorem cap511c_vendor_landlord_7wd_boundary
    (role : ClientRole) (d : Nat)
    (hVL : role = .vendor ∨ role = .landlord) :
    evalVendorLandlordTimingOk .hkResidential role (some d) = true ↔ d ≤ 7 := by
  rcases hVL with rfl | rfl <;>
    simp [evalVendorLandlordTimingOk, cap511cVendorLandlordMaxWD] <;>
    exact ⟨of_decide_eq_true, decide_eq_true⟩

theorem cap511c_dual_agency_requires_both_disclosures
    (written commDisclosed : Bool) :
    evalDualAgencyCompliant .hkResidential true written commDisclosed = true ↔
      written = true ∧ commDisclosed = true := by
  cases written <;> cases commDisclosed <;> simp [evalDualAgencyCompliant]

theorem cap511_s45_bar_without_licence_or_signed_res_form
    (licOk signed : Bool) :
    evalCanSueS45 licOk .hkResidential signed = true ↔
      licOk = true ∧ signed = true := by
  cases licOk <;> cases signed <;> simp [evalCanSueS45]

theorem cap511_s49_dispute_cap_300k_and_consent
    (lic : LicenceType) (canSue consent : Bool) (claimCents : Nat) :
    (isELicence lic && canSue && evalS49WithinCap claimCents && consent) = true ↔
      isELicence lic = true ∧ canSue = true ∧ claimCents ≤ 30000000 ∧ consent = true := by
  cases lic <;> cases canSue <;> cases consent <;>
    simp [isELicence, evalS49WithinCap, s49CommissionCapCents]
  all_goals exact ⟨of_decide_eq_true, decide_eq_true⟩

theorem cap511c_retention_36_months_exact_boundary (months : Nat) :
    evalRetentionCompliant months = true ↔ months ≥ 36 := by
  simp [evalRetentionCompliant, cap511cMinRetentionMonths]

theorem cap511_s30_fine_and_suspension_caps_exact (fineCents suspMonths : Nat) :
    (evalFineWithinS30 fineCents && evalSuspensionWithinS30 suspMonths) = true ↔
      fineCents ≤ 30000000 ∧ suspMonths ≤ 24 := by
  simp [evalFineWithinS30, evalSuspensionWithinS30, s30MaxFineCents, s30MaxSuspensionMonths]
  exact ⟨fun ⟨h1, h2⟩ => ⟨of_decide_eq_true h1, of_decide_eq_true h2⟩,
    fun ⟨h1, h2⟩ => ⟨decide_eq_true h1, decide_eq_true h2⟩⟩

theorem cap511_s31_appeal_window_21_days_exact (daysElapsed : Nat) :
    evalAppealTimely daysElapsed = true ↔ daysElapsed ≤ 21 := by
  simp [evalAppealTimely, s31AppealWindowDays]
  exact ⟨of_decide_eq_true, decide_eq_true⟩

theorem cap511_all_gates_implies_every_subgate
    (licOk spobOk infoOk agencyOk dualOk retOk fineOk suspOk : Bool)
    (appealTimely : Option Bool)
    (h : evalAllGates licOk spobOk infoOk agencyOk dualOk retOk fineOk suspOk appealTimely = true) :
    licOk = true ∧ spobOk = true ∧ infoOk = true ∧ agencyOk = true ∧
      dualOk = true ∧ retOk = true ∧ fineOk = true ∧ suspOk = true ∧
      appealTimely ≠ some false := by
  simp [evalAllGates] at h
  rcases h with ⟨⟨⟨⟨⟨⟨⟨⟨h1, h2⟩, h3⟩, h4⟩, h5⟩, h6⟩, h7⟩, h8⟩, h9⟩
  exact ⟨h1, h2, h3, h4, h5, h6, h7, h8, h9⟩

/-! ## Strict CLI Parsers & JSON Output -/

private def parseBoolStrict (label s : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"Field '{label}' must be 'true' or 'false'."

private def parseNatStrict (label s : String) (maxVal : Nat) : Except String Nat :=
  if s.isEmpty || !s.all Char.isDigit then
    .error s!"Field '{label}' must be a non-negative integer."
  else
    match String.toNat? s with
    | some n =>
      if n ≤ maxVal then .ok n
      else .error s!"Field '{label}' exceeds maximum {maxVal}."
    | none => .error s!"Field '{label}' must be a valid integer."

private def parseOptNat (label s : String) (maxVal : Nat) : Except String (Option Nat) :=
  if s == "-" then .ok none else (parseNatStrict label s maxVal).map some

private def parseIsoStrict (label s : String) : Except String YMD :=
  match parseISO s with
  | some d =>
    if d.toISO == s && minAllowedDate.toKey ≤ d.toKey && d.toKey ≤ maxAllowedDate.toKey then
      .ok d
    else
      .error s!"Field '{label}' must use YYYY-MM-DD between {minAllowedDate.toISO} and {maxAllowedDate.toISO}."
  | none =>
    .error s!"Field '{label}' must be a valid calendar YYYY-MM-DD date."

private def parseOptIso (label s : String) : Except String (Option YMD) :=
  if s == "-" then .ok none else (parseIsoStrict label s).map some

private def parseScope (s : String) : Except String ActivityScope :=
  match s with
  | "local_hk" => .ok .localHk
  | "non_local_only" => .ok .nonLocalOnly
  | _ => .error s!"Unsupported activity_scope: {s}"

private def parseLicence (s : String) : Except String LicenceType :=
  match s with
  | "none" => .ok .none
  | "salesperson_s" => .ok .salespersonS
  | "estate_agent_individual_e" => .ok .estateAgentIndividualE
  | "estate_agent_company_e" => .ok .estateAgentCompanyE
  | _ => .error s!"Unsupported licence_type: {s}"

private def parsePropertyType (s : String) : Except String PropertyType :=
  match s with
  | "hk_residential" => .ok .hkResidential
  | "hk_non_residential" => .ok .hkNonResidential
  | "outside_hk" => .ok .outsideHk
  | _ => .error s!"Unsupported property_type: {s}"

private def parseRole (s : String) : Except String ClientRole :=
  match s with
  | "vendor" => .ok .vendor
  | "purchaser" => .ok .purchaser
  | "landlord" => .ok .landlord
  | "tenant" => .ok .tenant
  | _ => .error s!"Unsupported role: {s}"

private def jOptStr : Option String → String
  | some s => jStr s
  | none => "null"

private def jOptNat : Option Nat → String
  | some n => jNat n
  | none => "null"

private def jOptBool : Option Bool → String
  | some b => jBool b
  | none => "null"

def evalCap511 (inp : Cap511Input) : Except String String := do
  if inp.validSpobCount > inp.placesOfBusinessCount then
    throw "valid_spob_count cannot exceed places_of_business_count."
  if inp.activityScope == .nonLocalOnly && inp.propertyType != .outsideHk then
    throw "activity_scope='non_local_only' is incompatible with Hong Kong property_type."
  let (deadlineOpt, elapsedOpt, timelyOpt) ←
    match inp.noticeDate, inp.appealFiledDate with
    | none, some _ =>
      throw "appeal_filed_date requires notice_date."
    | none, none =>
      pure (none, none, none)
    | some nd, none =>
      pure (some (addDays nd s31AppealWindowDays).toISO, none, none)
    | some nd, some af =>
      let ndNum := toDayNum nd
      let afNum := toDayNum af
      if afNum < ndNum then
        throw "appeal_filed_date cannot precede notice_date."
      let elapsed := afNum - ndNum
      pure (some (addDays nd s31AppealWindowDays).toISO, some elapsed, some (evalAppealTimely elapsed))

  let exempt := cap511bExemptionApplies inp.activityScope inp.nonLocalDisclaimerStated
  let licOk := evalLicenceSufficient inp.activityScope inp.licenceType
    inp.isIndependentPrincipal inp.hasLicensedSupervisor inp.nonLocalDisclaimerStated
  let spobReq := evalSpobRequired inp.activityScope inp.licenceType
    inp.nonLocalDisclaimerStated inp.placesOfBusinessCount
  let spobOk := evalSpobCompliant spobReq inp.placesOfBusinessCount inp.validSpobCount
    inp.spobDisplayedAtAllOffices inp.hasOfficeManagerPerPlace
  let exposure := evalUnlicensedExposure inp.activityScope inp.licenceType
    inp.isIndependentPrincipal inp.hasLicensedSupervisor inp.nonLocalDisclaimerStated
  let maxCrimFine := if exposure then s55MaxCriminalFineCents else 0
  let maxCrimImpr := if exposure then s55MaxCriminalImprisonmentMonths else 0
  let fitAdverse := evalFitAndProperAdverse inp.licenceType
    inp.isUndischargedBankrupt inp.hasCorporateBankruptDirector
  let licensingOk := licOk && spobOk

  let isHkRes := inp.propertyType == .hkResidential
  let reqInfoForm := evalRequiredInfoForm inp.propertyType inp.role
  let reqAgencyForm := evalRequiredAgencyForm inp.propertyType inp.role
  let vlOk := evalVendorLandlordTimingOk inp.propertyType inp.role inp.daysToVendorLandlordSigning
  let infoOk := (!isHkRes) || inp.infoFormProvided
  let agencyOk := (!isHkRes) || (inp.agencyAgreementSigned && vlOk)
  let dualOk := evalDualAgencyCompliant inp.propertyType inp.isDualAgency
    inp.dualAgencyWrittenDisclosureSigned inp.dualAgencyOtherPartyCommissionDisclosed
  let canSue := evalCanSueS45 licOk inp.propertyType inp.agencyAgreementSigned
  let s49Within := evalS49WithinCap inp.commissionClaimCents
  let s49Eligible := isELicence inp.licenceType && canSue && s49Within && inp.bothPartiesConsentEaaDispute

  let retOk := evalRetentionCompliant inp.retainedMonths
  let fineOk := evalFineWithinS30 inp.proposedDisciplinaryFineCents
  let suspOk := evalSuspensionWithinS30 inp.proposedSuspensionMonths
  let allOk := evalAllGates licensingOk spobOk infoOk agencyOk dualOk retOk fineOk suspOk timelyOpt

  return jObj [
    ("ok", jBool true),
    ("rule_id", jStr ruleId),
    ("regime_applied", jStr regimeApplied),
    ("verification_tier", jStr "tier3_lean4_proved"),
    ("activity_scope", jStr inp.activityScope.toSlug),
    ("licence_type", jStr inp.licenceType.toSlug),
    ("property_type", jStr inp.propertyType.toSlug),
    ("role", jStr inp.role.toSlug),
    ("cap511b_exemption_applies", jBool exempt),
    ("licence_sufficient", jBool licOk),
    ("spob_required", jBool spobReq),
    ("spob_compliant", jBool spobOk),
    ("unlicensed_criminal_exposure_s55", jBool exposure),
    ("max_criminal_fine_s55_cents", jNat maxCrimFine),
    ("max_criminal_imprisonment_s55_months", jNat maxCrimImpr),
    ("fit_and_proper_adverse_flag", jBool fitAdverse),
    ("licensing_compliant", jBool licensingOk),
    ("required_info_form", jStr reqInfoForm),
    ("required_agency_form", jStr reqAgencyForm),
    ("info_form_compliant", jBool infoOk),
    ("vendor_landlord_timing_ok", jBool vlOk),
    ("agency_form_compliant", jBool agencyOk),
    ("dual_agency_disclosure_compliant", jBool dualOk),
    ("can_sue_for_commission_s45", jBool canSue),
    ("commission_within_s49_cap", jBool s49Within),
    ("eaa_dispute_determination_eligible_s49", jBool s49Eligible),
    ("min_retention_years", jNat cap511cMinRetentionYears),
    ("min_retention_months", jNat cap511cMinRetentionMonths),
    ("retention_compliant", jBool retOk),
    ("s30_max_fine_cents", jNat s30MaxFineCents),
    ("fine_within_s30_cap", jBool fineOk),
    ("s30_max_suspension_months", jNat s30MaxSuspensionMonths),
    ("suspension_within_s30_cap", jBool suspOk),
    ("s31_appeal_window_days", jNat s31AppealWindowDays),
    ("appeal_deadline_date", jOptStr deadlineOpt),
    ("appeal_days_elapsed", jOptNat elapsedOpt),
    ("appeal_timely", jOptBool timelyOpt),
    ("all_gates_compliant", jBool allOk),
    ("lean_theorems", jArr (cap511LeanTheorems.map jStr))
  ]

private def runCap511Cli (args : List String) : IO UInt32 := do
  match args with
  | [scopeS, licS, indepS, supS, discS, officesS, validSpobS, dispS, mgrS,
     bankruptS, corpBankS, ptS, roleS, isDualS, infoProvS, agSignedS, daysVlS,
     dualWrittenS, dualCommS, claimS, consentS, retMonthsS, fineS, suspS,
     noticeS, appealS] =>
    let res : Except String String := do
      let inp : Cap511Input := {
        activityScope := ← parseScope scopeS
        licenceType := ← parseLicence licS
        isIndependentPrincipal := ← parseBoolStrict "is_independent_principal" indepS
        hasLicensedSupervisor := ← parseBoolStrict "has_licensed_supervisor" supS
        nonLocalDisclaimerStated := ← parseBoolStrict "non_local_disclaimer_stated" discS
        placesOfBusinessCount := ← parseNatStrict "places_of_business_count" officesS maxOffices
        validSpobCount := ← parseNatStrict "valid_spob_count" validSpobS maxOffices
        spobDisplayedAtAllOffices := ← parseBoolStrict "spob_displayed_at_all_offices" dispS
        hasOfficeManagerPerPlace := ← parseBoolStrict "has_office_manager_per_place" mgrS
        isUndischargedBankrupt := ← parseBoolStrict "is_undischarged_bankrupt" bankruptS
        hasCorporateBankruptDirector := ← parseBoolStrict "has_corporate_bankrupt_director" corpBankS
        propertyType := ← parsePropertyType ptS
        role := ← parseRole roleS
        isDualAgency := ← parseBoolStrict "is_dual_agency" isDualS
        infoFormProvided := ← parseBoolStrict "info_form_provided" infoProvS
        agencyAgreementSigned := ← parseBoolStrict "agency_agreement_signed" agSignedS
        daysToVendorLandlordSigning := ← parseOptNat "days_to_vendor_landlord_signing" daysVlS maxDays
        dualAgencyWrittenDisclosureSigned := ← parseBoolStrict "dual_agency_written_disclosure_signed" dualWrittenS
        dualAgencyOtherPartyCommissionDisclosed := ← parseBoolStrict "dual_agency_other_party_commission_disclosed" dualCommS
        commissionClaimCents := ← parseNatStrict "commission_claim_cents" claimS maxCents
        bothPartiesConsentEaaDispute := ← parseBoolStrict "both_parties_consent_eaa_dispute" consentS
        retainedMonths := ← parseNatStrict "retained_months" retMonthsS maxMonths
        proposedDisciplinaryFineCents := ← parseNatStrict "proposed_disciplinary_fine_cents" fineS maxCents
        proposedSuspensionMonths := ← parseNatStrict "proposed_suspension_months" suspS maxMonths
        noticeDate := ← parseOptIso "notice_date" noticeS
        appealFiledDate := ← parseOptIso "appeal_filed_date" appealS
      }
      evalCap511 inp
    match res with
    | .ok out =>
      IO.println out
      return 0
    | .error err =>
      IO.println (jObj [("ok", jBool false), ("error", jStr err)])
      return 1
  | _ =>
    IO.eprintln "Usage: hk-rules cap511-eaa <26 args>"
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap511-eaa", runCap511Cli)
]

end HKRules.Rules.Property.EstateAgentsGates
