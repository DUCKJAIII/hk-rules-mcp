/-
  HKRules.Rules.Commercial.ElectronicTransactions
  Clean-room formalization of Hong Kong Electronic Transactions Ordinance (Cap. 553)
  ss. 3, 5, 5A, 6(1)-(2), 7, 8, 17 and Schedule 1 (items 1-13), mirroring
  `eval_cap553_eto_esignature` in `hk_rules_mcp/rules/cap553_eto_esignature_exclusions.py`.

  Effective dates:
  - 2000-04-07: ss. 3, 5, 6, 7, 8, 17 and Schedules 1-2 commenced (L.N. 60 of 2000).
  - 2004-06-30: Ord. 14 of 2004 introduced two-tier s. 6(1)/s. 6(1A) and added s. 5A.
  - 2015-04-01: L.N. 141 of 2014 carved out cheques bearing "not negotiable" from Sch. 1 item 13.
  - 2024-01-19: Electronic Transactions (Amendment) Ordinance 2024 expanded s. 5A service.
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.Commercial.ElectronicTransactions

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-! ## Statutory Cutoffs -/

def etoCommencement : YMD := { year := 2000, month := 4, day := 7 }
def amendment2004Cutoff : YMD := { year := 2004, month := 6, day := 30 }
def amendment2015EchequeCutoff : YMD := { year := 2015, month := 4, day := 1 }
def amendment2024S5aCutoff : YMD := { year := 2024, month := 1, day := 19 }

/-! ## Domain Types -/

inductive InstrumentType where
  | generalCommercial
  | willCodicilTestamentary
  | trustExpress
  | trustResultingImpliedConstructive
  | powerOfAttorney
  | stampableInstrument
  | cap117S5aContractNote
  | governmentGrantOrLease
  | landRegistrationInstrument
  | immovablePropertyDisposition
  | floatingChargeCap128S2a
  | oathOrAffidavit
  | statutoryDeclaration
  | courtJudgmentOrOrder
  | courtOrMagistrateWarrant
  | negotiableInstrument
  deriving Repr, DecidableEq

def InstrumentType.toSlug : InstrumentType → String
  | .generalCommercial => "general_commercial"
  | .willCodicilTestamentary => "will_codicil_testamentary"
  | .trustExpress => "trust_express"
  | .trustResultingImpliedConstructive => "trust_resulting_implied_constructive"
  | .powerOfAttorney => "power_of_attorney"
  | .stampableInstrument => "stampable_instrument"
  | .cap117S5aContractNote => "cap117_s5a_contract_note"
  | .governmentGrantOrLease => "government_grant_or_lease"
  | .landRegistrationInstrument => "land_registration_instrument"
  | .immovablePropertyDisposition => "immovable_property_disposition"
  | .floatingChargeCap128S2a => "floating_charge_cap128_s2a"
  | .oathOrAffidavit => "oath_or_affidavit"
  | .statutoryDeclaration => "statutory_declaration"
  | .courtJudgmentOrOrder => "court_judgment_or_order"
  | .courtOrMagistrateWarrant => "court_or_magistrate_warrant"
  | .negotiableInstrument => "negotiable_instrument"

def allInstrumentTypes : List InstrumentType := [
  .generalCommercial,
  .willCodicilTestamentary,
  .trustExpress,
  .trustResultingImpliedConstructive,
  .powerOfAttorney,
  .stampableInstrument,
  .cap117S5aContractNote,
  .governmentGrantOrLease,
  .landRegistrationInstrument,
  .immovablePropertyDisposition,
  .floatingChargeCap128S2a,
  .oathOrAffidavit,
  .statutoryDeclaration,
  .courtJudgmentOrOrder,
  .courtOrMagistrateWarrant,
  .negotiableInstrument
]

def schedule1Item : InstrumentType → Nat
  | .generalCommercial => 0
  | .willCodicilTestamentary => 1
  | .trustExpress => 2
  | .trustResultingImpliedConstructive => 0
  | .powerOfAttorney => 3
  | .stampableInstrument => 4
  | .cap117S5aContractNote => 0
  | .governmentGrantOrLease => 5
  | .landRegistrationInstrument => 6
  | .immovablePropertyDisposition => 7
  | .floatingChargeCap128S2a => 8
  | .oathOrAffidavit => 9
  | .statutoryDeclaration => 10
  | .courtJudgmentOrOrder => 11
  | .courtOrMagistrateWarrant => 12
  | .negotiableInstrument => 13

inductive RequirementKind where
  | writingS5
  | serviceS5a
  | signatureS6
  | originalFormS7
  | retentionS8
  | contractFormationS17
  deriving Repr, DecidableEq

def RequirementKind.toSlug : RequirementKind → String
  | .writingS5 => "writing_s5"
  | .serviceS5a => "service_s5a"
  | .signatureS6 => "signature_s6"
  | .originalFormS7 => "original_form_s7"
  | .retentionS8 => "retention_s8"
  | .contractFormationS17 => "contract_formation_s17"

def allRequirementKinds : List RequirementKind := [
  .writingS5,
  .serviceS5a,
  .signatureS6,
  .originalFormS7,
  .retentionS8,
  .contractFormationS17
]

inductive SignatureKind where
  | none
  | electronicSignature
  | digitalSignatureUnrecognized
  | digitalSignatureRecognizedCert
  deriving Repr, DecidableEq

def SignatureKind.toSlug : SignatureKind → String
  | .none => "none"
  | .electronicSignature => "electronic_signature"
  | .digitalSignatureUnrecognized => "digital_signature_unrecognized"
  | .digitalSignatureRecognizedCert => "digital_signature_recognized_cert"

def allSignatureKinds : List SignatureKind := [
  .none,
  .electronicSignature,
  .digitalSignatureUnrecognized,
  .digitalSignatureRecognizedCert
]

structure EtoInput where
  executionDate : YMD
  instrumentType : InstrumentType
  requirementKind : RequirementKind
  partyIsGovernmentEntity : Bool
  signatureKind : SignatureKind
  identifiesAndApproves : Bool
  methodReliableAppropriate : Bool
  recipientConsents : Bool
  certValidAtSigning : Bool
  usedWithinCertTerms : Bool
  accessibleForReference : Bool
  integrityAssured : Bool
  formatAccurate : Bool
  originDestTimeRetained : Bool
  expressRulePermitsOverride : Bool
  inSchedule2CourtProceeding : Bool
  isNonNegotiableCheque : Bool
  deriving Repr, DecidableEq

structure EtoResult where
  etoInForce : Bool
  twoTierS6InForce : Bool
  echequeCarveoutInForce : Bool
  s5aInForce : Bool
  s5a2024ExpandedInForce : Bool
  schedule1ItemNumber : Nat
  schedule1Excluded : Bool
  schedule2Excluded : Bool
  excludedBySchedule : Bool
  requiresRecognizedDigitalSig : Bool
  requiresSchedule3Listing : Bool
  s5aSingleCopyAllowed : Bool
  satisfied : Bool
  reasonCode : String
  signatureRegime : String
  deriving Repr, DecidableEq

/-! ## Evaluator -/

def evalEto (inp : EtoInput) : EtoResult :=
  let etoInForce := decide (etoCommencement.toKey ≤ inp.executionDate.toKey)
  let twoTierS6 := decide (amendment2004Cutoff.toKey ≤ inp.executionDate.toKey)
  let echequeInForce := decide (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey)
  let s5aInForce := decide (amendment2004Cutoff.toKey ≤ inp.executionDate.toKey)
  let s5a2024 := decide (amendment2024S5aCutoff.toKey ≤ inp.executionDate.toKey)
  let echequeCarveout := echequeInForce && decide (inp.instrumentType = .negotiableInstrument) && inp.isNonNegotiableCheque
  let sch1Item := if echequeCarveout then 0 else schedule1Item inp.instrumentType
  let sch1Excl := decide (sch1Item ≠ 0)
  let sch2Excl := inp.inSchedule2CourtProceeding && decide (inp.requirementKind ≠ .contractFormationS17)
  let excl := (sch1Excl || sch2Excl) && !inp.expressRulePermitsOverride
  let reqRecog := decide (inp.requirementKind = .signatureS6) && (inp.partyIsGovernmentEntity || !twoTierS6)
  let reqSch3 := decide (inp.requirementKind = .serviceS5a)
  let singleCopy := reqSch3 && s5a2024 && !excl && inp.accessibleForReference
  let sigRegime :=
    match inp.requirementKind with
    | .signatureS6 =>
      if !etoInForce then "not_applicable_pre_eto"
      else if excl then "excluded_wet_ink_required"
      else if !twoTierS6 then "s6_pre2004_recognized_digital_sig"
      else if inp.partyIsGovernmentEntity then "s6_1a_government_recognized_digital_sig"
      else "s6_1_private_electronic_sig"
    | _ => "not_applicable"
  let (sat, reason) :=
    if !etoInForce then
      (false, "eto_not_in_force")
    else if excl then
      (false, if sch1Excl then "excluded_schedule1" else "excluded_schedule2")
    else
      match inp.requirementKind with
      | .writingS5 =>
        if inp.accessibleForReference then (true, "ok_s5")
        else (false, "fail_s5_accessibility")
      | .serviceS5a =>
        if !s5aInForce then (false, "fail_s5a_not_in_force")
        else if inp.accessibleForReference then (true, "ok_s5a")
        else (false, "fail_s5a_accessibility")
      | .signatureS6 =>
        if reqRecog then
          if inp.signatureKind != .digitalSignatureRecognizedCert then
            (false, "fail_s6_recognized_cert_required")
          else if !(inp.certValidAtSigning && inp.usedWithinCertTerms) then
            (false, "fail_s6_cert_invalid_or_terms")
          else
            (true, if !twoTierS6 then "ok_s6_pre2004_digital_sig" else "ok_s6_1a_digital_sig")
        else
          if inp.signatureKind == .none then
            (false, "fail_s6_missing_signature")
          else if !inp.identifiesAndApproves then
            (false, "fail_s6_identity_or_approval")
          else if !inp.methodReliableAppropriate then
            (false, "fail_s6_reliability")
          else if !inp.recipientConsents then
            (false, "fail_s6_recipient_consent")
          else
            (true, "ok_s6_1_electronic_sig")
      | .originalFormS7 =>
        if !inp.integrityAssured then (false, "fail_s7_integrity")
        else if !inp.accessibleForReference then (false, "fail_s7_accessibility")
        else (true, "ok_s7")
      | .retentionS8 =>
        if !inp.accessibleForReference then (false, "fail_s8_accessibility")
        else if !inp.formatAccurate then (false, "fail_s8_format_accuracy")
        else if !inp.originDestTimeRetained then (false, "fail_s8_metadata_missing")
        else (true, "ok_s8")
      | .contractFormationS17 =>
        (true, "ok_s17")
  {
    etoInForce := etoInForce
    twoTierS6InForce := twoTierS6
    echequeCarveoutInForce := echequeInForce
    s5aInForce := s5aInForce
    s5a2024ExpandedInForce := s5a2024
    schedule1ItemNumber := sch1Item
    schedule1Excluded := sch1Excl
    schedule2Excluded := sch2Excl
    excludedBySchedule := excl
    requiresRecognizedDigitalSig := reqRecog
    requiresSchedule3Listing := reqSch3
    s5aSingleCopyAllowed := singleCopy
    satisfied := sat
    reasonCode := reason
    signatureRegime := sigRegime
  }

/-! ## General Theorems -/

theorem eto_cutoff_dates_ordered :
    etoCommencement.toKey < amendment2004Cutoff.toKey ∧
      amendment2004Cutoff.toKey < amendment2015EchequeCutoff.toKey ∧
      amendment2015EchequeCutoff.toKey < amendment2024S5aCutoff.toKey := by
  decide

theorem schedule1_zero_iff_non_excluded_or_carveout (t : InstrumentType) :
    schedule1Item t = 0 ↔
      t = .generalCommercial ∨
        t = .trustResultingImpliedConstructive ∨
        t = .cap117S5aContractNote := by
  cases t <;> simp [schedule1Item]

theorem schedule1_excluded_blocks_all_sections (inp : EtoInput)
    (hItem : schedule1Item inp.instrumentType ≠ 0)
    (hNoEcheque : !(decide (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey) &&
      decide (inp.instrumentType = .negotiableInstrument) && inp.isNonNegotiableCheque) = true)
    (hNoOverride : inp.expressRulePermitsOverride = false) :
    (evalEto inp).schedule1Excluded = true ∧
      (evalEto inp).excludedBySchedule = true ∧
      (evalEto inp).satisfied = false := by
  have hFalse : (decide (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey) &&
      decide (inp.instrumentType = .negotiableInstrument) && inp.isNonNegotiableCheque) = false := by
    cases h : (decide (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey) &&
      decide (inp.instrumentType = .negotiableInstrument) && inp.isNonNegotiableCheque) <;> simp [h] at hNoEcheque ⊢
  unfold evalEto
  simp only [hFalse, hItem, hNoOverride, Bool.false_eq_true, ite_false, ne_eq, not_false_eq_true,
    decide_true, Bool.true_or, Bool.not_false, Bool.and_true]
  by_cases hIn : etoCommencement.toKey ≤ inp.executionDate.toKey
  · simp [hIn]
  · simp [hIn]

theorem echeque_carveout_effective_2015_04_01 (inp : EtoInput)
    (hInst : inp.instrumentType = .negotiableInstrument)
    (hCheque : inp.isNonNegotiableCheque = true) :
    (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey →
      (evalEto inp).schedule1ItemNumber = 0 ∧ (evalEto inp).schedule1Excluded = false) ∧
      (inp.executionDate.toKey < amendment2015EchequeCutoff.toKey →
        (evalEto inp).schedule1ItemNumber = 13 ∧ (evalEto inp).schedule1Excluded = true) := by
  constructor
  · intro hGe
    simp [evalEto, hInst, hCheque, hGe]
  · intro hLt
    have hNot : ¬ (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey) := by omega
    simp [evalEto, hInst, hCheque, hNot, schedule1Item]

theorem carveouts_not_excluded_by_schedule1 (inp : EtoInput)
    (hCarve : inp.instrumentType = .trustResultingImpliedConstructive ∨
      inp.instrumentType = .cap117S5aContractNote) :
    (evalEto inp).schedule1ItemNumber = 0 ∧ (evalEto inp).schedule1Excluded = false := by
  rcases hCarve with h | h <;> simp [evalEto, h, schedule1Item]

theorem gov_transaction_requires_recognized_cert (inp : EtoInput)
    (hReq : inp.requirementKind = .signatureS6)
    (hGov : inp.partyIsGovernmentEntity = true)
    (hSat : (evalEto inp).satisfied = true) :
    inp.signatureKind = .digitalSignatureRecognizedCert ∧
      inp.certValidAtSigning = true ∧
      inp.usedWithinCertTerms = true := by
  unfold evalEto at hSat
  simp only [hReq, hGov, decide_true, Bool.true_or, Bool.true_and] at hSat
  by_cases hIn : etoCommencement.toKey ≤ inp.executionDate.toKey
  · simp only [hIn, decide_true, Bool.not_true, Bool.false_eq_true, ite_false] at hSat
    split at hSat
    · split at hSat
      · cases hSat
      · cases hSig : inp.signatureKind <;>
          cases hVal : inp.certValidAtSigning <;>
          cases hTerms : inp.usedWithinCertTerms <;>
          simp [hSig, hVal, hTerms] at hSat ⊢
    · split at hSat
      · cases hSat
      · cases hSig : inp.signatureKind <;>
          cases hVal : inp.certValidAtSigning <;>
          cases hTerms : inp.usedWithinCertTerms <;>
          simp [hSig, hVal, hTerms] at hSat ⊢
  · simp [hIn] at hSat

theorem plain_esignature_fails_for_government (inp : EtoInput)
    (hReq : inp.requirementKind = .signatureS6)
    (hGov : inp.partyIsGovernmentEntity = true)
    (hSig : inp.signatureKind = .electronicSignature) :
    (evalEto inp).satisfied = false := by
  unfold evalEto
  simp only [hReq, hGov, hSig, decide_true, Bool.true_or, Bool.true_and]
  by_cases hIn : etoCommencement.toKey ≤ inp.executionDate.toKey
  · simp only [hIn, decide_true, Bool.not_true, Bool.false_eq_true, ite_false]
    split <;> split <;> simp
  · simp [hIn]

theorem pre2004_s6_requires_recognized_cert (inp : EtoInput)
    (hReq : inp.requirementKind = .signatureS6)
    (hPre : inp.executionDate.toKey < amendment2004Cutoff.toKey)
    (hSat : (evalEto inp).satisfied = true) :
    inp.signatureKind = .digitalSignatureRecognizedCert ∧
      inp.certValidAtSigning = true ∧
      inp.usedWithinCertTerms = true := by
  have hNot2004 : ¬ (amendment2004Cutoff.toKey ≤ inp.executionDate.toKey) := by omega
  have hNotEch : ¬ (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey) := by
    have : amendment2004Cutoff.toKey < amendment2015EchequeCutoff.toKey := by decide
    omega
  unfold evalEto at hSat
  simp only [hReq, hNot2004, hNotEch, decide_false, Bool.false_and, Bool.false_eq_true, ite_false,
    Bool.not_false, Bool.or_true] at hSat
  by_cases hIn : etoCommencement.toKey ≤ inp.executionDate.toKey
  · simp only [hIn, decide_true, Bool.not_true, Bool.false_eq_true, ite_false] at hSat
    split at hSat
    · cases hSat
    · cases hSig : inp.signatureKind <;>
        cases hVal : inp.certValidAtSigning <;>
        cases hTerms : inp.usedWithinCertTerms <;>
        simp [hSig, hVal, hTerms] at hSat ⊢
  · simp [hIn] at hSat

theorem pre2004_never_applies_s6_1a_regime (inp : EtoInput)
    (hPre : inp.executionDate.toKey < amendment2004Cutoff.toKey) :
    (evalEto inp).signatureRegime ≠ "s6_1a_government_recognized_digital_sig" ∧
      (evalEto inp).reasonCode ≠ "ok_s6_1a_digital_sig" := by
  have hNot2004 : ¬ (amendment2004Cutoff.toKey ≤ inp.executionDate.toKey) := by omega
  have hNotEch : ¬ (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey) := by
    have : amendment2004Cutoff.toKey < amendment2015EchequeCutoff.toKey := by decide
    omega
  unfold evalEto
  simp only [hNot2004, hNotEch, decide_false, Bool.false_and, Bool.false_eq_true, ite_false,
    Bool.not_false, Bool.or_true, ite_true]
  constructor
  · cases inp.requirementKind <;>
      by_cases hIn : etoCommencement.toKey ≤ inp.executionDate.toKey <;>
      simp [hIn] <;>
      repeat (first | split | decide)
  · by_cases hIn : etoCommencement.toKey ≤ inp.executionDate.toKey
    · simp only [hIn, decide_true, Bool.not_true, Bool.false_eq_true, ite_false]
      split
      · split <;> decide
      · cases inp.requirementKind <;> simp <;> repeat (first | split | decide)
    · simp [hIn]

theorem s6_gov_satisfied_implies_private_satisfied (inp : EtoInput)
    (hReq : inp.requirementKind = .signatureS6)
    (hGov : inp.partyIsGovernmentEntity = true)
    (hSat : (evalEto inp).satisfied = true)
    (hId : inp.identifiesAndApproves = true)
    (hRel : inp.methodReliableAppropriate = true)
    (hCons : inp.recipientConsents = true) :
    (evalEto { inp with partyIsGovernmentEntity := false }).satisfied = true := by
  have hCert := gov_transaction_requires_recognized_cert inp hReq hGov hSat
  unfold evalEto at hSat ⊢
  simp only [hReq, hGov, decide_true, Bool.true_or, Bool.true_and] at hSat
  simp only [hReq, Bool.false_or, hId, hRel, hCons, hCert.1, hCert.2.1, hCert.2.2,
    decide_true, Bool.true_and, Bool.and_true, Bool.not_true]
  by_cases hIn : etoCommencement.toKey ≤ inp.executionDate.toKey
  · simp only [hIn, decide_true, Bool.not_true, Bool.false_eq_true, ite_false] at hSat ⊢
    cases hEch : (decide (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey) &&
        decide (inp.instrumentType = .negotiableInstrument) && inp.isNonNegotiableCheque) <;>
      simp only [hEch, Bool.false_eq_true, ite_false, ite_true] at hSat ⊢
    · split at hSat
      · simp at hSat
      · by_cases h2004 : amendment2004Cutoff.toKey ≤ inp.executionDate.toKey <;> split <;> simp_all
    · split at hSat
      · simp at hSat
      · by_cases h2004 : amendment2004Cutoff.toKey ≤ inp.executionDate.toKey <;> split <;> simp_all
  · simp [hIn] at hSat

theorem schedule2_excludes_ss5_to_8_but_not_s17 (inp : EtoInput)
    (hSch1 : schedule1Item inp.instrumentType = 0)
    (hSch2 : inp.inSchedule2CourtProceeding = true)
    (hNoOverride : inp.expressRulePermitsOverride = false) :
    (inp.requirementKind = .contractFormationS17 → (evalEto inp).schedule2Excluded = false) ∧
      (inp.requirementKind ≠ .contractFormationS17 →
        (evalEto inp).schedule2Excluded = true ∧
          (evalEto inp).excludedBySchedule = true ∧
          (evalEto inp).satisfied = false) := by
  constructor
  · intro hS17
    simp [evalEto, hS17]
  · intro hNe
    unfold evalEto
    simp only [hSch1, hSch2, hNoOverride, hNe, ite_self, ne_eq, not_true_eq_false, decide_false,
      Bool.true_and, Bool.false_or, Bool.not_false, Bool.and_true]
    by_cases hIn : etoCommencement.toKey ≤ inp.executionDate.toKey
    · simp [hIn]
    · simp [hIn]

theorem before_eto_commencement_never_satisfied (inp : EtoInput)
    (hPre : inp.executionDate.toKey < etoCommencement.toKey) :
    (evalEto inp).etoInForce = false ∧ (evalEto inp).satisfied = false := by
  have hNot : ¬ (etoCommencement.toKey ≤ inp.executionDate.toKey) := by omega
  simp [evalEto, hNot]

theorem s5a_before_2004_never_satisfied (inp : EtoInput)
    (hReq : inp.requirementKind = .serviceS5a)
    (hPre : inp.executionDate.toKey < amendment2004Cutoff.toKey) :
    (evalEto inp).s5aInForce = false ∧ (evalEto inp).satisfied = false := by
  have hNot : ¬ (amendment2004Cutoff.toKey ≤ inp.executionDate.toKey) := by omega
  have hNotEch : ¬ (amendment2015EchequeCutoff.toKey ≤ inp.executionDate.toKey) := by
    have : amendment2004Cutoff.toKey < amendment2015EchequeCutoff.toKey := by decide
    omega
  unfold evalEto
  simp only [hReq, hNot, hNotEch, decide_false, Bool.false_and, Bool.false_eq_true, ite_false,
    Bool.not_false, true_and]
  split
  · rfl
  · split <;> rfl

theorem effective_flags_monotone_in_date (inp : EtoInput) (d : YMD)
    (hLe : inp.executionDate.toKey ≤ d.toKey) :
    ((evalEto inp).etoInForce = true → (evalEto { inp with executionDate := d }).etoInForce = true) ∧
      ((evalEto inp).twoTierS6InForce = true → (evalEto { inp with executionDate := d }).twoTierS6InForce = true) ∧
      ((evalEto inp).echequeCarveoutInForce = true →
        (evalEto { inp with executionDate := d }).echequeCarveoutInForce = true) ∧
      ((evalEto inp).s5aInForce = true → (evalEto { inp with executionDate := d }).s5aInForce = true) ∧
      ((evalEto inp).s5a2024ExpandedInForce = true →
        (evalEto { inp with executionDate := d }).s5a2024ExpandedInForce = true) := by
  refine ⟨?_, ?_, ?_, ?_, ?_⟩ <;> intro h <;> simp only [evalEto, decide_eq_true_eq] at h ⊢ <;> omega

/-! ## CLI -/

def etoLeanTheorems : List String := [
  "HKRules.Rules.Commercial.ElectronicTransactions.eto_cutoff_dates_ordered",
  "HKRules.Rules.Commercial.ElectronicTransactions.schedule1_zero_iff_non_excluded_or_carveout",
  "HKRules.Rules.Commercial.ElectronicTransactions.schedule1_excluded_blocks_all_sections",
  "HKRules.Rules.Commercial.ElectronicTransactions.echeque_carveout_effective_2015_04_01",
  "HKRules.Rules.Commercial.ElectronicTransactions.carveouts_not_excluded_by_schedule1",
  "HKRules.Rules.Commercial.ElectronicTransactions.gov_transaction_requires_recognized_cert",
  "HKRules.Rules.Commercial.ElectronicTransactions.plain_esignature_fails_for_government",
  "HKRules.Rules.Commercial.ElectronicTransactions.pre2004_s6_requires_recognized_cert",
  "HKRules.Rules.Commercial.ElectronicTransactions.pre2004_never_applies_s6_1a_regime",
  "HKRules.Rules.Commercial.ElectronicTransactions.s6_gov_satisfied_implies_private_satisfied",
  "HKRules.Rules.Commercial.ElectronicTransactions.schedule2_excludes_ss5_to_8_but_not_s17",
  "HKRules.Rules.Commercial.ElectronicTransactions.before_eto_commencement_never_satisfied",
  "HKRules.Rules.Commercial.ElectronicTransactions.s5a_before_2004_never_satisfied",
  "HKRules.Rules.Commercial.ElectronicTransactions.effective_flags_monotone_in_date"
]

/-- Strict canonical YYYY-MM-DD parser: rejects ASCII/Unicode whitespace and non-canonical input. -/
def parseIsoStrict (s : String) : Option YMD :=
  match parseISO s with
  | some d => if d.toISO == s then some d else none
  | none => none

private def parseBoolStrict (field s : String) : Except String Bool :=
  if s == "true" then return true
  else if s == "false" then return false
  else throw s!"{field} must be 'true' or 'false': {s}"

private def parseInstrument? (s : String) : Option InstrumentType :=
  allInstrumentTypes.find? (·.toSlug == s)

private def parseRequirement? (s : String) : Option RequirementKind :=
  allRequirementKinds.find? (·.toSlug == s)

private def parseSignature? (s : String) : Option SignatureKind :=
  allSignatureKinds.find? (·.toSlug == s)

/-- `hk-rules cap553-eto <execution_date> <instrument_type> <requirement_kind> <party_is_gov> <signature_kind>
    <identifies> <reliable> <consent> <cert_valid> <cert_terms> <accessible> <integrity> <format_acc> <metadata>
    <override> <in_sch2> <is_non_neg_cheque>`. -/
def evalEtoCli (args : List String) : Except String String := do
  match args with
  | [dateStr, instStr, reqStr, govStr, sigStr,
     idStr, relStr, consStr, certValidStr, certTermsStr,
     accStr, intStr, fmtStr, metaStr, ovrStr, sch2Str, chequeStr] =>
    let some date := parseIsoStrict dateStr
      | throw s!"Invalid YYYY-MM-DD date for execution_date: {dateStr}"
    let some inst := parseInstrument? instStr
      | throw s!"Unsupported instrument_type: {instStr}"
    let some req := parseRequirement? reqStr
      | throw s!"Unsupported requirement_kind: {reqStr}"
    let some sig := parseSignature? sigStr
      | throw s!"Unsupported signature_kind: {sigStr}"
    let gov ← parseBoolStrict "party_is_government_entity" govStr
    let ident ← parseBoolStrict "identifies_and_approves" idStr
    let rel ← parseBoolStrict "method_reliable_appropriate" relStr
    let cons ← parseBoolStrict "recipient_consents" consStr
    let certValid ← parseBoolStrict "cert_valid_at_signing" certValidStr
    let certTerms ← parseBoolStrict "used_within_cert_terms" certTermsStr
    let acc ← parseBoolStrict "accessible_for_reference" accStr
    let integ ← parseBoolStrict "integrity_assured" intStr
    let fmt ← parseBoolStrict "format_accurate" fmtStr
    let metaRet ← parseBoolStrict "origin_dest_time_retained" metaStr
    let ovr ← parseBoolStrict "express_rule_permits_override" ovrStr
    let sch2 ← parseBoolStrict "in_schedule2_court_proceeding" sch2Str
    let cheque ← parseBoolStrict "is_non_negotiable_cheque" chequeStr
    let r := evalEto {
      executionDate := date
      instrumentType := inst
      requirementKind := req
      partyIsGovernmentEntity := gov
      signatureKind := sig
      identifiesAndApproves := ident
      methodReliableAppropriate := rel
      recipientConsents := cons
      certValidAtSigning := certValid
      usedWithinCertTerms := certTerms
      accessibleForReference := acc
      integrityAssured := integ
      formatAccurate := fmt
      originDestTimeRetained := metaRet
      expressRulePermitsOverride := ovr
      inSchedule2CourtProceeding := sch2
      isNonNegotiableCheque := cheque
    }
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr "hksar.cap553.eto_esignature_exclusions"),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("execution_date", jStr date.toISO),
      ("instrument_type", jStr inst.toSlug),
      ("requirement_kind", jStr req.toSlug),
      ("party_is_government_entity", jBool gov),
      ("signature_kind", jStr sig.toSlug),
      ("eto_in_force", jBool r.etoInForce),
      ("two_tier_s6_in_force", jBool r.twoTierS6InForce),
      ("echeque_carveout_in_force", jBool r.echequeCarveoutInForce),
      ("s5a_in_force", jBool r.s5aInForce),
      ("s5a_2024_expanded_in_force", jBool r.s5a2024ExpandedInForce),
      ("schedule1_item_number", jNat r.schedule1ItemNumber),
      ("schedule1_excluded", jBool r.schedule1Excluded),
      ("schedule2_excluded", jBool r.schedule2Excluded),
      ("excluded_by_schedule", jBool r.excludedBySchedule),
      ("requires_recognized_digital_sig", jBool r.requiresRecognizedDigitalSig),
      ("requires_schedule3_listing", jBool r.requiresSchedule3Listing),
      ("s5a_single_copy_allowed", jBool r.s5aSingleCopyAllowed),
      ("satisfied", jBool r.satisfied),
      ("reason_code", jStr r.reasonCode),
      ("signature_regime", jStr r.signatureRegime),
      ("lean_theorems", jArr (etoLeanTheorems.map jStr))
    ]
  | _ =>
    throw "Usage: hk-rules cap553-eto <execution_date> <instrument_type> <requirement_kind> <party_is_gov> <signature_kind> <identifies> <reliable> <consent> <cert_valid> <cert_terms> <accessible> <integrity> <format_acc> <metadata> <override> <in_sch2> <is_non_neg_cheque>"

private def runEtoCli (args : List String) : IO UInt32 := do
  match evalEtoCli args with
  | .ok out =>
    IO.println out
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap553-eto", runEtoCli)
]

end HKRules.Rules.Commercial.ElectronicTransactions
