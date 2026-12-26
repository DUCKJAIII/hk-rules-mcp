/-
  HKRules.Rules.Cap71.CecoSaleOfGoods
  Clean-room formalization of Hong Kong Control of Exemption Clauses Ordinance (Cap. 71,
  commenced 1990-12-01) and Sale of Goods Ordinance (Cap. 26) implied terms and acceptance rules,
  mirroring `hk_cap26_cap71_ceco_sale_of_goods_eval` in
  `hk_rules_mcp/rules/cap26_cap71_ceco_sale_of_goods.py`:
  - Cap. 71 commencement cutoff (`1990-12-01`)
  - s. 7(1) absolute bar on excluding business negligence death/personal injury
  - s. 7(2)/8/9 reasonableness controls (consumer vs B2B standard terms)
  - s. 10 consumer goods guarantee bar
  - s. 11(1) absolute bar on excluding Cap. 26 s. 14 title; s. 11(2)-(3) consumer vs B2B
    controls for Cap. 26 ss. 15-17 (description, quality/fitness, sample)
  - s. 15 consumer pre-dispute arbitration gate (unaffected by s. 17(1), s. 16, and Sch. 1)
  - s. 16 international supply contract scope exemption (contract terms only, excluding
    s. 7(1) death/personal injury and s. 15 consumer arbitration)
  - s. 17(1) HK-law-by-choice carve-out (ss. 7-12 only) and s. 17(2) foreign-law anti-evasion
  - Schedule 1 scope (excludes ss. 7-9 only; marine salvage/charterparty preserves consumers
    and s. 7(1) death/personal injury)
  - Cap. 26 s. 16 merchantable quality/fitness proviso, coherent `no_sogo_implied_term`
    outcome when no implied term arises, and s. 37(1)-(2) acceptance rules / examination gate
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.Cap71.CecoSaleOfGoods

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-! ## Parameters -/

/-- Commencement date of Cap. 71 Control of Exemption Clauses Ordinance (`1990-12-01`). -/
def cap71CommencementDate : YMD := { year := 1990, month := 12, day := 1 }

/-- Input bounds matching Python validators. -/
def maxAmountCents : Nat := 1000000000000000
def maxDays : Nat := 36500
def maxSch2Factors : Nat := 5
def minYear : Nat := 1900
def maxYear : Nat := 2100

/-! ## Types -/

inductive LiabilityCategory where
  | deathPersonalInjuryNegligence
  | otherNegligenceLoss
  | contractBreachTerm
  | consumerIndemnity
  | consumerGoodsGuarantee
  | sogoS14Title
  | sogoS15Description
  | sogoS16QualityFitness
  | sogoS17Sample
  | consumerArbitrationPredispute
  deriving Repr, DecidableEq

def LiabilityCategory.toSlug : LiabilityCategory → String
  | .deathPersonalInjuryNegligence => "death_personal_injury_negligence"
  | .otherNegligenceLoss => "other_negligence_loss"
  | .contractBreachTerm => "contract_breach_term"
  | .consumerIndemnity => "consumer_indemnity"
  | .consumerGoodsGuarantee => "consumer_goods_guarantee"
  | .sogoS14Title => "sogo_s14_title"
  | .sogoS15Description => "sogo_s15_description"
  | .sogoS16QualityFitness => "sogo_s16_quality_fitness"
  | .sogoS17Sample => "sogo_s17_sample"
  | .consumerArbitrationPredispute => "consumer_arbitration_predispute"

def LiabilityCategory.isSchedule1Covered : LiabilityCategory → Bool
  | .deathPersonalInjuryNegligence => true
  | .otherNegligenceLoss => true
  | .contractBreachTerm => true
  | .consumerIndemnity => true
  | _ => false

def LiabilityCategory.isSogoCategory : LiabilityCategory → Bool
  | .sogoS14Title => true
  | .sogoS15Description => true
  | .sogoS16QualityFitness => true
  | .sogoS17Sample => true
  | _ => false

inductive PartyRole where
  | consumer
  | b2bNonConsumer
  | privateNonBusiness
  deriving Repr, DecidableEq

def PartyRole.toSlug : PartyRole → String
  | .consumer => "consumer"
  | .b2bNonConsumer => "b2b_non_consumer"
  | .privateNonBusiness => "private_non_business"

inductive Schedule1Category where
  | none
  | insurance
  | landInterest
  | intellectualProperty
  | companyFormationDissolution
  | securitiesCreationTransfer
  | marineSalvageTowageCharterparty
  deriving Repr, DecidableEq

def Schedule1Category.toSlug : Schedule1Category → String
  | .none => "none"
  | .insurance => "insurance"
  | .landInterest => "land_interest"
  | .intellectualProperty => "intellectual_property"
  | .companyFormationDissolution => "company_formation_dissolution"
  | .securitiesCreationTransfer => "securities_creation_transfer"
  | .marineSalvageTowageCharterparty => "marine_salvage_towage_charterparty"

structure CecoInput where
  contractDate : YMD
  liabilityCategory : LiabilityCategory
  partyRole : PartyRole
  isWrittenStandardTerms : Bool := false
  isGoodsSupplyContract : Bool := true
  isNonContractualNotice : Bool := false
  partiesDifferentStates : Bool := false
  hasCrossBorderCarriageOrOfferDelivery : Bool := false
  properLawIsHkOnlyByChoice : Bool := false
  foreignLawClauseSelected : Bool := false
  foreignLawEvasionOrHkConsumer : Bool := false
  schedule1Category : Schedule1Category := .none
  reasonablenessTestSatisfied : Bool := false
  postDisputeWrittenConsent : Bool := false
  sch2FactorsMetCount : Nat := 0
  sellerInCourseOfBusiness : Bool := true
  defectDrawnToAttentionOrExamined : Bool := false
  buyerIntimatedAcceptance : Bool := false
  buyerInconsistentAct : Bool := false
  daysRetainedAfterDelivery : Nat := 0
  reasonableInspectionDays : Nat := 14
  hadReasonableOpportunityToExamine : Bool := true
  claimAmountCents : Nat := 0
  proposedLiabilityCapCents : Option Nat := none
  deriving Repr, DecidableEq

structure CecoResult where
  contractDate : YMD
  liabilityCategory : LiabilityCategory
  partyRole : PartyRole
  schedule1Category : Schedule1Category
  cap71InForce : Bool
  isInternationalSupplyContract : Bool
  s16ExemptApplies : Bool
  s17_1HkChoiceDisappliesSs7To12 : Bool
  s17_2ForeignLawExempt : Bool
  s17AntiEvasionTriggered : Bool
  schedule1AppliesToSection : Bool
  cap71Applies : Bool
  controllingSection : String
  exemptionOutcome : String
  exemptionHeldVoid : Bool
  exemptionEffective : Bool
  reasonablenessRequired : Bool
  sch2FactorsMetCount : Nat
  claimAmountCents : Nat
  proposedLiabilityCapCents : Option Nat
  cappedLiabilityCents : Nat
  effectiveExclusionCents : Nat
  sogoImpliedTermApplies : Bool
  s37LapseOfTimeMet : Bool
  s37DeemedAccepted : Bool
  buyerMayRejectGoods : Bool
  remedyMode : String
  s16S7_1Note : Option String
  deriving Repr, DecidableEq

/-! ## Pure Evaluation Logic -/

private def ymdGe (a b : YMD) : Bool :=
  decide (a.toKey ≥ b.toKey)

def isVoidOutcome (outcome : String) : Bool :=
  outcome == "void_absolute" || outcome == "void_consumer" || outcome == "void_unreasonable"

def sogoImpliedTermAppliesOf (inp : CecoInput) : Bool :=
  match inp.liabilityCategory with
  | .sogoS14Title | .sogoS15Description | .sogoS17Sample => inp.isGoodsSupplyContract
  | .sogoS16QualityFitness =>
    inp.isGoodsSupplyContract && inp.sellerInCourseOfBusiness && !inp.defectDrawnToAttentionOrExamined
  | _ => false

def noSogoSectionOf (cat : LiabilityCategory) (isGoods sellerBiz : Bool) : String :=
  if !isGoods then
    "Not Cap. 26 sale of goods"
  else if cat == .sogoS16QualityFitness then
    if !sellerBiz then "Cap. 26 s. 16(2) (non-business seller)"
    else "Cap. 26 s. 16(2) proviso"
  else
    "Not Cap. 26 sale of goods"

def routeControlledClause
    (cat : LiabilityCategory)
    (role : PartyRole)
    (isStandardTerms : Bool)
    (isGoods : Bool)
    (sellerBiz : Bool)
    (sogoApplies : Bool)
    (reasonablenessSatisfied : Bool)
    (postDisputeConsent : Bool) : String × String × Bool :=
  if cat.isSogoCategory && !sogoApplies then
    ("no_sogo_implied_term", noSogoSectionOf cat isGoods sellerBiz, false)
  else
    match cat with
    | .deathPersonalInjuryNegligence =>
      if role != .privateNonBusiness then ("void_absolute", "Cap. 71 s. 7(1)", false)
      else ("enforceable_not_controlled", "Cap. 71 s. 6(1) / s. 7(1)", false)
    | .otherNegligenceLoss =>
      if role != .privateNonBusiness then
        let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
        (outcome, "Cap. 71 s. 7(2)", true)
      else ("enforceable_not_controlled", "Cap. 71 s. 6(1) / s. 7(2)", false)
    | .contractBreachTerm =>
      if role == .consumer || (role == .b2bNonConsumer && isStandardTerms) then
        let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
        (outcome, "Cap. 71 s. 8", true)
      else ("enforceable_not_controlled", "Cap. 71 s. 8", false)
    | .consumerIndemnity =>
      if role == .consumer then
        let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
        (outcome, "Cap. 71 s. 9", true)
      else ("enforceable_not_controlled", "Cap. 71 s. 9", false)
    | .consumerGoodsGuarantee =>
      if role == .consumer then ("void_consumer", "Cap. 71 s. 10", false)
      else ("enforceable_not_controlled", "Cap. 71 s. 10", false)
    | .sogoS14Title =>
      ("void_absolute", "Cap. 71 s. 11(1) / Cap. 26 s. 14", false)
    | .sogoS15Description =>
      if role == .consumer then ("void_consumer", "Cap. 71 s. 11(2) / Cap. 26 s. 15", false)
      else
        let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
        (outcome, "Cap. 71 s. 11(3) / Cap. 26 s. 15", true)
    | .sogoS16QualityFitness =>
      if role == .consumer then ("void_consumer", "Cap. 71 s. 11(2) / Cap. 26 s. 16", false)
      else
        let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
        (outcome, "Cap. 71 s. 11(3) / Cap. 26 s. 16", true)
    | .sogoS17Sample =>
      if role == .consumer then ("void_consumer", "Cap. 71 s. 11(2) / Cap. 26 s. 17", false)
      else
        let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
        (outcome, "Cap. 71 s. 11(3) / Cap. 26 s. 17", true)
    | .consumerArbitrationPredispute =>
      if role == .consumer && !postDisputeConsent then ("void_consumer", "Cap. 71 s. 15", false)
      else ("enforceable_not_controlled", "Cap. 71 s. 15", false)

def cap71InForceOf (inp : CecoInput) : Bool :=
  ymdGe inp.contractDate cap71CommencementDate

def isIntlSupplyOf (inp : CecoInput) : Bool :=
  inp.isGoodsSupplyContract &&
  inp.partiesDifferentStates &&
  inp.hasCrossBorderCarriageOrOfferDelivery

def s16ExemptOf (inp : CecoInput) : Bool :=
  cap71InForceOf inp &&
  isIntlSupplyOf inp &&
  !inp.isNonContractualNotice &&
  inp.liabilityCategory != .consumerArbitrationPredispute &&
  inp.liabilityCategory != .deathPersonalInjuryNegligence

/-- Cap. 71 s. 17(2) anti-evasion only triggers where a foreign governing-law contract term is chosen. -/
def s17AntiEvasionOf (inp : CecoInput) : Bool :=
  cap71InForceOf inp &&
  inp.foreignLawClauseSelected &&
  inp.foreignLawEvasionOrHkConsumer &&
  !inp.isNonContractualNotice

/-- Non-evasive foreign governing-law clause on a contract (not a non-contractual notice) displaces Cap. 71. -/
def s17_2ForeignLawExemptOf (inp : CecoInput) : Bool :=
  cap71InForceOf inp &&
  inp.foreignLawClauseSelected &&
  !inp.foreignLawEvasionOrHkConsumer &&
  !inp.isNonContractualNotice

/-- Cap. 71 s. 17(1) disapplies ss. 7-12 only for HK law chosen as proper law of a contract (s. 15 & notices unaffected).
    An inactive s. 17(2) evasion flag (when `foreignLawClauseSelected = false`) does not suppress s. 17(1). -/
def s17_1HkChoiceOf (inp : CecoInput) : Bool :=
  cap71InForceOf inp &&
  inp.properLawIsHkOnlyByChoice &&
  !inp.foreignLawClauseSelected &&
  !inp.isNonContractualNotice &&
  inp.liabilityCategory != .consumerArbitrationPredispute

def sch1AppliesOf (inp : CecoInput) : Bool :=
  if inp.schedule1Category == .none || !inp.liabilityCategory.isSchedule1Covered || !cap71InForceOf inp || inp.isNonContractualNotice then
    false
  else if inp.schedule1Category == .marineSalvageTowageCharterparty then
    inp.partyRole != .consumer && inp.liabilityCategory != .deathPersonalInjuryNegligence
  else
    true

def noSogoBeforeScopeOf (inp : CecoInput) : Bool :=
  inp.liabilityCategory.isSogoCategory && !sogoImpliedTermAppliesOf inp

def decideExemptionOf (inp : CecoInput) : String × String × Bool :=
  if noSogoBeforeScopeOf inp then
    ("no_sogo_implied_term", noSogoSectionOf inp.liabilityCategory inp.isGoodsSupplyContract inp.sellerInCourseOfBusiness, false)
  else if !cap71InForceOf inp then
    ("pre_commencement_common_law", "Cap. 26 s. 57 / common law", false)
  else if s17_1HkChoiceOf inp then
    ("exempt_s17_1_hk_choice", "Cap. 71 s. 17(1)", false)
  else if s17_2ForeignLawExemptOf inp then
    ("exempt_foreign_law", "Cap. 71 s. 17(2)", false)
  else if sch1AppliesOf inp then
    ("exempt_schedule1", "Cap. 71 Sch. 1", false)
  else if s16ExemptOf inp then
    ("exempt_international_supply", "Cap. 71 s. 16", false)
  else
    routeControlledClause
      inp.liabilityCategory
      inp.partyRole
      inp.isWrittenStandardTerms
      inp.isGoodsSupplyContract
      inp.sellerInCourseOfBusiness
      (sogoImpliedTermAppliesOf inp)
      inp.reasonablenessTestSatisfied
      inp.postDisputeWrittenConsent

def effectiveCapped (effective : Bool) (claim : Nat) (cap : Option Nat) : Nat :=
  if effective then
    match cap with
    | some c => min claim c
    | none => claim
  else
    claim

def s16S7_1NoteText : String :=
  "Cap. 71 s. 16(1) refers to ordinance limits on contract terms generally, whereas HKSAR DoJ guidance treats s. 7(1) negligence death/PI as non-excludable; modeled as non-excludable."

def computeCecoResult (inp : CecoInput) : CecoResult :=
  let cap71InForce := cap71InForceOf inp
  let isIntl := isIntlSupplyOf inp
  let s16Exempt := s16ExemptOf inp
  let s17AntiEvasion := s17AntiEvasionOf inp
  let s17_2ForeignExempt := s17_2ForeignLawExemptOf inp
  let s17_1HkChoice := s17_1HkChoiceOf inp
  let sch1Applies := sch1AppliesOf inp
  let noSogoScope := noSogoBeforeScopeOf inp
  let cap71Applies := cap71InForce && !noSogoScope && !s17_1HkChoice && !s17_2ForeignExempt && !sch1Applies && !s16Exempt
  let dec := decideExemptionOf inp
  let outcome := dec.1
  let sec := dec.2.1
  let reqReas := dec.2.2
  let heldVoid := isVoidOutcome outcome
  let noSogoTerm := outcome == "no_sogo_implied_term"
  let effective := !heldVoid && !noSogoTerm
  let cappedLiability :=
    if noSogoTerm then 0
    else effectiveCapped effective inp.claimAmountCents inp.proposedLiabilityCapCents
  let effectiveExclusion :=
    if noSogoTerm then 0
    else inp.claimAmountCents - cappedLiability
  let sogoApplies := sogoImpliedTermAppliesOf inp
  let lapseMet :=
    inp.isGoodsSupplyContract &&
    inp.hadReasonableOpportunityToExamine &&
    inp.daysRetainedAfterDelivery ≥ inp.reasonableInspectionDays
  let deemedAccepted :=
    inp.isGoodsSupplyContract &&
    inp.hadReasonableOpportunityToExamine &&
    (inp.buyerIntimatedAcceptance || inp.buyerInconsistentAct || lapseMet)
  let totallyExcluded := sogoApplies && effective && (inp.proposedLiabilityCapCents == some 0)
  let mayReject := sogoApplies && !totallyExcluded && !deemedAccepted
  let remedy :=
    if !sogoApplies then "not_sogo_goods_term"
    else if totallyExcluded then "excluded_by_effective_term"
    else if mayReject then
      if effective && inp.proposedLiabilityCapCents.isSome then "reject_with_capped_damages"
      else "reject_and_damages"
    else "damages_only_warranty"
  let note :=
    if isIntl && inp.liabilityCategory == .deathPersonalInjuryNegligence then
      some s16S7_1NoteText
    else
      none
  {
    contractDate := inp.contractDate
    liabilityCategory := inp.liabilityCategory
    partyRole := inp.partyRole
    schedule1Category := inp.schedule1Category
    cap71InForce := cap71InForce
    isInternationalSupplyContract := isIntl
    s16ExemptApplies := s16Exempt
    s17_1HkChoiceDisappliesSs7To12 := s17_1HkChoice
    s17_2ForeignLawExempt := s17_2ForeignExempt
    s17AntiEvasionTriggered := s17AntiEvasion
    schedule1AppliesToSection := sch1Applies
    cap71Applies := cap71Applies
    controllingSection := sec
    exemptionOutcome := outcome
    exemptionHeldVoid := heldVoid
    exemptionEffective := effective
    reasonablenessRequired := reqReas
    sch2FactorsMetCount := inp.sch2FactorsMetCount
    claimAmountCents := inp.claimAmountCents
    proposedLiabilityCapCents := inp.proposedLiabilityCapCents
    cappedLiabilityCents := cappedLiability
    effectiveExclusionCents := effectiveExclusion
    sogoImpliedTermApplies := sogoApplies
    s37LapseOfTimeMet := lapseMet
    s37DeemedAccepted := deemedAccepted
    buyerMayRejectGoods := mayReject
    remedyMode := remedy
    s16S7_1Note := note
  }

def evalCecoSaleOfGoods (inp : CecoInput) : Except String CecoResult := do
  if inp.contractDate.year < minYear || inp.contractDate.year > maxYear then
    throw s!"contract_date must be between {minYear}-01-01 and {maxYear}-12-31."
  if inp.sch2FactorsMetCount > maxSch2Factors then
    throw s!"sch2_factors_met_count out of range (0..{maxSch2Factors})."
  if inp.daysRetainedAfterDelivery > maxDays then
    throw s!"days_retained_after_delivery out of range (0..{maxDays})."
  if inp.reasonableInspectionDays < 1 || inp.reasonableInspectionDays > maxDays then
    throw s!"reasonable_inspection_days out of range (1..{maxDays})."
  if inp.claimAmountCents > maxAmountCents then
    throw s!"claim_amount_cents out of range (0..{maxAmountCents})."
  match inp.proposedLiabilityCapCents with
  | some cap =>
    if cap > maxAmountCents then
      throw s!"proposed_liability_cap_cents out of range (0..{maxAmountCents})."
  | none => pure ()
  return computeCecoResult inp

/-! ## Universal Kernel-Proved Theorems -/

/-- Theorem 1: Cap. 71 commencement cutoff (`1990-12-01`) routes pre-commencement contracts (with active or non-SOGO terms) to common law. -/
theorem cap71_commencement_date_routing (inp : CecoInput) :
    (((computeCecoResult inp).cap71InForce = false ∧ noSogoBeforeScopeOf inp = false) →
      (computeCecoResult inp).exemptionOutcome = "pre_commencement_common_law" ∧
      (computeCecoResult inp).cap71Applies = false ∧
      (computeCecoResult inp).exemptionHeldVoid = false) ∧
    (inp.contractDate.toKey ≥ cap71CommencementDate.toKey →
      (computeCecoResult inp).cap71InForce = true) := by
  constructor
  · rintro ⟨h, hNoSogo⟩
    have hF : cap71InForceOf inp = false := h
    simp [computeCecoResult, decideExemptionOf, hNoSogo, hF, isVoidOutcome]
  · intro h
    simp [computeCecoResult, cap71InForceOf, ymdGe, h]

/-- Theorem 2: Under Cap. 71 s. 7(1), excluding business negligence death/personal injury is always `void_absolute`. -/
theorem cap71_s7_1_death_pi_absolute_bar
    (inp : CecoInput)
    (hForce : inp.contractDate.toKey ≥ cap71CommencementDate.toKey)
    (hCat : inp.liabilityCategory = .deathPersonalInjuryNegligence)
    (hRole : inp.partyRole ≠ .privateNonBusiness)
    (hNotS17 : inp.properLawIsHkOnlyByChoice = false ∨ inp.foreignLawClauseSelected = true ∨ inp.isNonContractualNotice = true)
    (hNotS17_2 : inp.foreignLawClauseSelected = false ∨ inp.foreignLawEvasionOrHkConsumer = true ∨ inp.isNonContractualNotice = true)
    (hNotSch1 : inp.schedule1Category = .none ∨ inp.schedule1Category = .marineSalvageTowageCharterparty) :
    (computeCecoResult inp).exemptionOutcome = "void_absolute" ∧
    (computeCecoResult inp).exemptionHeldVoid = true ∧
    (computeCecoResult inp).cappedLiabilityCents = inp.claimAmountCents := by
  have hF : cap71InForceOf inp = true := by simp [cap71InForceOf, ymdGe, hForce]
  have hNoSogo : noSogoBeforeScopeOf inp = false := by
    simp [noSogoBeforeScopeOf, hCat, LiabilityCategory.isSogoCategory]
  have hS17 : s17_1HkChoiceOf inp = false := by
    unfold s17_1HkChoiceOf
    rcases hNotS17 with h | h | h <;> simp [hF, h]
  have hS17_2 : s17_2ForeignLawExemptOf inp = false := by
    unfold s17_2ForeignLawExemptOf
    rcases hNotS17_2 with h | h | h <;> simp [hF, h]
  have hSch : sch1AppliesOf inp = false := by
    unfold sch1AppliesOf
    rcases hNotSch1 with h | h <;> simp [hF, hCat, h]
  have hS16 : s16ExemptOf inp = false := by
    simp [s16ExemptOf, hCat]
  have hRoleB : (inp.partyRole != .privateNonBusiness) = true := by
    cases h : inp.partyRole <;> simp_all
  simp [computeCecoResult, decideExemptionOf, hNoSogo, hF, hS17, hS17_2, hSch, hS16,
        routeControlledClause, hCat, LiabilityCategory.isSogoCategory,
        hRoleB, isVoidOutcome, effectiveCapped]

/-- Theorem 3: Cap. 71 s. 11(1) / Cap. 26 s. 14 title exclusion on a goods supply contract is always `void_absolute` whenever Cap. 71 is in force and neither s. 16 nor s. 17 disapplies it, even under any Schedule 1 category. -/
theorem cap71_s11_1_title_never_excludable
    (inp : CecoInput)
    (hForce : inp.contractDate.toKey ≥ cap71CommencementDate.toKey)
    (hCat : inp.liabilityCategory = .sogoS14Title)
    (hGoods : inp.isGoodsSupplyContract = true)
    (hNotS17 : inp.properLawIsHkOnlyByChoice = false ∨ inp.foreignLawClauseSelected = true ∨ inp.isNonContractualNotice = true)
    (hNotS17_2 : inp.foreignLawClauseSelected = false ∨ inp.foreignLawEvasionOrHkConsumer = true ∨ inp.isNonContractualNotice = true)
    (hNotS16 : (inp.partiesDifferentStates && inp.hasCrossBorderCarriageOrOfferDelivery && !inp.isNonContractualNotice) = false) :
    (computeCecoResult inp).schedule1AppliesToSection = false ∧
    (computeCecoResult inp).exemptionOutcome = "void_absolute" ∧
    (computeCecoResult inp).exemptionHeldVoid = true := by
  have hF : cap71InForceOf inp = true := by simp [cap71InForceOf, ymdGe, hForce]
  have hNoSogo : noSogoBeforeScopeOf inp = false := by
    simp [noSogoBeforeScopeOf, sogoImpliedTermAppliesOf, hCat, hGoods, LiabilityCategory.isSogoCategory]
  have hS17 : s17_1HkChoiceOf inp = false := by
    unfold s17_1HkChoiceOf
    rcases hNotS17 with h | h | h <;> simp [hF, h]
  have hS17_2 : s17_2ForeignLawExemptOf inp = false := by
    unfold s17_2ForeignLawExemptOf
    rcases hNotS17_2 with h | h | h <;> simp [hF, h]
  have hSch : sch1AppliesOf inp = false := by
    simp [sch1AppliesOf, hCat, LiabilityCategory.isSchedule1Covered]
  have hS16 : s16ExemptOf inp = false := by
    unfold s16ExemptOf isIntlSupplyOf
    rw [hF, hGoods]
    cases h2 : inp.partiesDifferentStates <;>
    cases h3 : inp.hasCrossBorderCarriageOrOfferDelivery <;>
    cases h4 : inp.isNonContractualNotice <;>
    simp_all
  have hSogo : sogoImpliedTermAppliesOf inp = true := by
    simp [sogoImpliedTermAppliesOf, hCat, hGoods]
  simp [computeCecoResult, decideExemptionOf, hNoSogo, hF, hS17, hS17_2, hSch, hS16,
        hSogo, routeControlledClause, hCat, isVoidOutcome]

/-- Theorem 4 (end-to-end on `computeCecoResult`): For active Cap. 26 ss. 15-17 terms under Cap. 71 (s. 11(4)), consumers get `void_consumer`, while all non-consumer buyers (regardless of seller business status) track `reasonablenessTestSatisfied`. -/
theorem cap71_s11_consumer_vs_b2b_goods_terms
    (inp : CecoInput)
    (hForce : inp.contractDate.toKey ≥ cap71CommencementDate.toKey)
    (hGoodsCat : inp.liabilityCategory = .sogoS15Description ∨
                 inp.liabilityCategory = .sogoS16QualityFitness ∨
                 inp.liabilityCategory = .sogoS17Sample)
    (hSogo : sogoImpliedTermAppliesOf inp = true)
    (hNotS17 : s17_1HkChoiceOf inp = false)
    (hNotS17_2 : s17_2ForeignLawExemptOf inp = false)
    (hNotS16 : s16ExemptOf inp = false) :
    (computeCecoResult { inp with partyRole := .consumer }).exemptionOutcome = "void_consumer" ∧
    (computeCecoResult { inp with partyRole := .b2bNonConsumer, reasonablenessTestSatisfied := true }).exemptionOutcome = "enforceable_reasonable" ∧
    (computeCecoResult { inp with partyRole := .b2bNonConsumer, reasonablenessTestSatisfied := false }).exemptionOutcome = "void_unreasonable" ∧
    (computeCecoResult { inp with partyRole := .privateNonBusiness, reasonablenessTestSatisfied := true }).exemptionOutcome = "enforceable_reasonable" ∧
    (computeCecoResult { inp with partyRole := .privateNonBusiness, reasonablenessTestSatisfied := false }).exemptionOutcome = "void_unreasonable" := by
  have hF : ymdGe inp.contractDate cap71CommencementDate = true := by simp [ymdGe, hForce]
  rcases hGoodsCat with h | h | h <;>
    simp [computeCecoResult, decideExemptionOf, noSogoBeforeScopeOf, cap71InForceOf, s17_1HkChoiceOf,
          s17_2ForeignLawExemptOf, s16ExemptOf, isIntlSupplyOf, sch1AppliesOf, sogoImpliedTermAppliesOf,
          routeControlledClause, LiabilityCategory.isSchedule1Covered, LiabilityCategory.isSogoCategory, h, hF] at hSogo hNotS17 hNotS17_2 hNotS16 ⊢ <;>
    (cases h1 : inp.properLawIsHkOnlyByChoice <;>
     cases h2 : inp.foreignLawClauseSelected <;>
     cases h3 : inp.foreignLawEvasionOrHkConsumer <;>
     cases h4 : inp.partiesDifferentStates <;>
     cases h5 : inp.hasCrossBorderCarriageOrOfferDelivery <;>
     cases h6 : inp.isNonContractualNotice <;>
     simp_all)

/-- Theorem 5 (end-to-end on `computeCecoResult`): Under Cap. 71 s. 15, pre-dispute consumer arbitration is NEVER disapplied by s. 17(1), s. 16, or Schedule 1; absent a non-evasive foreign governing-law clause, it is `void_consumer` without post-dispute written consent and `enforceable_not_controlled` with it or for B2B. -/
theorem cap71_s15_consumer_arbitration_gate
    (inp : CecoInput)
    (hForce : inp.contractDate.toKey ≥ cap71CommencementDate.toKey)
    (hCat : inp.liabilityCategory = .consumerArbitrationPredispute)
    (hNotS17_2 : s17_2ForeignLawExemptOf inp = false) :
    (computeCecoResult inp).s17_1HkChoiceDisappliesSs7To12 = false ∧
    (computeCecoResult inp).schedule1AppliesToSection = false ∧
    (computeCecoResult inp).s16ExemptApplies = false ∧
    (computeCecoResult { inp with partyRole := .consumer, postDisputeWrittenConsent := false }).exemptionOutcome = "void_consumer" ∧
    (computeCecoResult { inp with partyRole := .consumer, postDisputeWrittenConsent := true }).exemptionOutcome = "enforceable_not_controlled" ∧
    (computeCecoResult { inp with partyRole := .b2bNonConsumer, postDisputeWrittenConsent := false }).exemptionOutcome = "enforceable_not_controlled" := by
  have hF : ymdGe inp.contractDate cap71CommencementDate = true := by simp [ymdGe, hForce]
  simp [computeCecoResult, decideExemptionOf, noSogoBeforeScopeOf, cap71InForceOf, s17_1HkChoiceOf,
        s17_2ForeignLawExemptOf, sch1AppliesOf, s16ExemptOf, routeControlledClause, hCat,
        LiabilityCategory.isSchedule1Covered, LiabilityCategory.isSogoCategory, hF] at hNotS17_2 ⊢
  cases h1 : inp.foreignLawClauseSelected <;>
  cases h2 : inp.foreignLawEvasionOrHkConsumer <;>
  cases h3 : inp.isNonContractualNotice <;>
  simp_all

/-- Theorem 6: s. 17(2) anti-evasion requires a foreign governing-law contract term; an inactive evasion flag without a foreign-law term never triggers s. 17(2) or suppresses s. 17(1); non-contractual notices are never exempted by s. 16, s. 17(1), s. 17(2), or Schedule 1 and never trigger s. 17(2) anti-evasion. -/
theorem cap71_s16_s17_scope_exemption_and_evasion (inp : CecoInput) :
    (inp.foreignLawClauseSelected = false →
      (computeCecoResult inp).s17AntiEvasionTriggered = false ∧
      (computeCecoResult inp).s17_2ForeignLawExempt = false) ∧
    (inp.foreignLawClauseSelected = true → inp.foreignLawEvasionOrHkConsumer = true →
      (computeCecoResult inp).s17_1HkChoiceDisappliesSs7To12 = false ∧
      (computeCecoResult inp).s17_2ForeignLawExempt = false) ∧
    (inp.isNonContractualNotice = true →
      (computeCecoResult inp).s16ExemptApplies = false ∧
      (computeCecoResult inp).s17_1HkChoiceDisappliesSs7To12 = false ∧
      (computeCecoResult inp).s17_2ForeignLawExempt = false ∧
      (computeCecoResult inp).s17AntiEvasionTriggered = false ∧
      (computeCecoResult inp).schedule1AppliesToSection = false) := by
  refine ⟨?_, ?_, ?_⟩
  · intro h
    simp [computeCecoResult, s17AntiEvasionOf, s17_2ForeignLawExemptOf, h]
  · intro h1 h2
    simp [computeCecoResult, s17_1HkChoiceOf, s17_2ForeignLawExemptOf, h1, h2]
  · intro h
    simp [computeCecoResult, s16ExemptOf, s17_1HkChoiceOf, s17_2ForeignLawExemptOf, s17AntiEvasionOf, sch1AppliesOf, h]

/-- Theorem 7: Schedule 1 never exempts s. 11 sale of goods or s. 15 arbitration, and marine salvage/charterparty never exempts consumers. -/
theorem cap71_schedule1_scope_excludes_ss7_8_9_only (inp : CecoInput) :
    ((inp.liabilityCategory = .sogoS14Title ∨
      inp.liabilityCategory = .sogoS15Description ∨
      inp.liabilityCategory = .sogoS16QualityFitness ∨
      inp.liabilityCategory = .sogoS17Sample ∨
      inp.liabilityCategory = .consumerArbitrationPredispute ∨
      inp.liabilityCategory = .consumerGoodsGuarantee) →
      (computeCecoResult inp).schedule1AppliesToSection = false) ∧
    ((inp.schedule1Category = .marineSalvageTowageCharterparty ∧ inp.partyRole = .consumer) →
      (computeCecoResult inp).schedule1AppliesToSection = false) := by
  constructor
  · intro hCat
    rcases hCat with h | h | h | h | h | h <;>
      simp [computeCecoResult, sch1AppliesOf, h, LiabilityCategory.isSchedule1Covered]
  · rintro ⟨hSch, hRole⟩
    simp [computeCecoResult, sch1AppliesOf, hSch, hRole]

/-- Theorem 8: Whenever a `sogo_*` category has no implied term (checked before all scope exemptions including pre-commencement, s. 17(1), s. 17(2), Sch. 1, and s. 16), the receipt coherently reports `no_sogo_implied_term`, `exemptionHeldVoid = false`, `exemptionEffective = false`, and zero liability/exclusion amounts. -/
theorem cap26_no_sogo_implied_term_coherent
    (inp : CecoInput)
    (hCat : inp.liabilityCategory.isSogoCategory = true)
    (hNoTerm : sogoImpliedTermAppliesOf inp = false) :
    (computeCecoResult inp).cap71Applies = false ∧
    (computeCecoResult inp).exemptionOutcome = "no_sogo_implied_term" ∧
    (computeCecoResult inp).exemptionHeldVoid = false ∧
    (computeCecoResult inp).exemptionEffective = false ∧
    (computeCecoResult inp).cappedLiabilityCents = 0 ∧
    (computeCecoResult inp).effectiveExclusionCents = 0 ∧
    (computeCecoResult inp).buyerMayRejectGoods = false ∧
    (computeCecoResult inp).remedyMode = "not_sogo_goods_term" := by
  simp [computeCecoResult, decideExemptionOf, noSogoBeforeScopeOf, hCat, hNoTerm, isVoidOutcome]

/-- Theorem 9: Under Cap. 26 s. 37(2), no deemed acceptance occurs on non-goods contracts or without a reasonable opportunity to examine; an effective total exclusion (explicit `some 0` cap) blocks rejection coherently; omitted (`none`) cap or non-effective term allows rejection when unaccepted. -/
theorem cap26_s37_examination_gate_and_rejection (inp : CecoInput) :
    (inp.isGoodsSupplyContract = false →
      (computeCecoResult inp).s37DeemedAccepted = false ∧
      (computeCecoResult inp).s37LapseOfTimeMet = false) ∧
    (inp.hadReasonableOpportunityToExamine = false →
      (computeCecoResult inp).s37DeemedAccepted = false ∧
      (computeCecoResult inp).s37LapseOfTimeMet = false) ∧
    (((computeCecoResult inp).sogoImpliedTermApplies = true ∧
      (computeCecoResult inp).exemptionEffective = true ∧
      inp.proposedLiabilityCapCents = some 0) →
      (computeCecoResult inp).buyerMayRejectGoods = false ∧
      (computeCecoResult inp).remedyMode = "excluded_by_effective_term") ∧
    (((computeCecoResult inp).sogoImpliedTermApplies = true ∧
      (computeCecoResult inp).exemptionEffective = false ∧
      (computeCecoResult inp).s37DeemedAccepted = false) →
      (computeCecoResult inp).buyerMayRejectGoods = true ∧
      (computeCecoResult inp).remedyMode = "reject_and_damages") := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro h
    simp [computeCecoResult, h]
  · intro h
    simp [computeCecoResult, h]
  · rintro ⟨hSogo, hEff, hCap0⟩
    unfold computeCecoResult at hSogo hEff ⊢
    dsimp only at hSogo hEff ⊢
    simp [hSogo, hEff, hCap0]
  · rintro ⟨hSogo, hNotEff, hAcc⟩
    unfold computeCecoResult at hSogo hNotEff hAcc ⊢
    dsimp only at hSogo hNotEff hAcc ⊢
    simp [hSogo, hNotEff, hAcc]

/-- Theorem 10: Exact integer-cent liability conservation and bounds across all inputs (`no_sogo_implied_term` yields zero capped liability and zero effective exclusion). -/
theorem cap71_liability_conservation_and_bounds (inp : CecoInput) :
    let r := computeCecoResult inp
    (r.exemptionOutcome = "no_sogo_implied_term" →
      r.exemptionEffective = false ∧
      r.cappedLiabilityCents = 0 ∧
      r.effectiveExclusionCents = 0) ∧
    (r.exemptionOutcome ≠ "no_sogo_implied_term" →
      r.cappedLiabilityCents + r.effectiveExclusionCents = inp.claimAmountCents ∧
      r.cappedLiabilityCents ≤ inp.claimAmountCents ∧
      (r.exemptionHeldVoid = true →
        r.cappedLiabilityCents = inp.claimAmountCents ∧ r.effectiveExclusionCents = 0)) := by
  dsimp only
  simp only [computeCecoResult, effectiveCapped]
  cases hNo : ((decideExemptionOf inp).1 == "no_sogo_implied_term")
  · have hNe : (decideExemptionOf inp).1 ≠ "no_sogo_implied_term" := by
      intro heq; simp [heq] at hNo
    simp only [hNe, Bool.false_eq_true, ↓reduceIte,
               Bool.not_false, Bool.and_true, false_implies, true_and]
    cases isVoidOutcome (decideExemptionOf inp).1 <;>
      cases inp.proposedLiabilityCapCents <;>
      simp <;> omega
  · have hEq : (decideExemptionOf inp).1 = "no_sogo_implied_term" := by
      simpa using hNo
    simp [hEq]

/-- Theorem 11: Increasing `claimAmountCents` never decreases `cappedLiabilityCents`. -/
theorem cap71_claim_amount_monotonic (inp : CecoInput) (c1 c2 : Nat) (hLe : c1 ≤ c2) :
    (computeCecoResult { inp with claimAmountCents := c1 }).cappedLiabilityCents ≤
    (computeCecoResult { inp with claimAmountCents := c2 }).cappedLiabilityCents := by
  have hDec : decideExemptionOf { inp with claimAmountCents := c1 } =
              decideExemptionOf { inp with claimAmountCents := c2 } := by
    rfl
  simp only [computeCecoResult, effectiveCapped, hDec]
  cases ((decideExemptionOf { inp with claimAmountCents := c2 }).1 == "no_sogo_implied_term") <;>
    cases isVoidOutcome (decideExemptionOf { inp with claimAmountCents := c2 }).1 <;>
    cases inp.proposedLiabilityCapCents <;>
    simp <;> omega

/-! ## CLI Interface & Auto-Registration -/

def cap71LeanTheorems : List String := [
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_commencement_date_routing",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s7_1_death_pi_absolute_bar",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s11_1_title_never_excludable",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s11_consumer_vs_b2b_goods_terms",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s15_consumer_arbitration_gate",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s16_s17_scope_exemption_and_evasion",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_schedule1_scope_excludes_ss7_8_9_only",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap26_no_sogo_implied_term_coherent",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap26_s37_examination_gate_and_rejection",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_liability_conservation_and_bounds",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_claim_amount_monotonic"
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

private def parseLiabilityCategory (s : String) : Except String LiabilityCategory :=
  if s == "death_personal_injury_negligence" then .ok .deathPersonalInjuryNegligence
  else if s == "other_negligence_loss" then .ok .otherNegligenceLoss
  else if s == "contract_breach_term" then .ok .contractBreachTerm
  else if s == "consumer_indemnity" then .ok .consumerIndemnity
  else if s == "consumer_goods_guarantee" then .ok .consumerGoodsGuarantee
  else if s == "sogo_s14_title" then .ok .sogoS14Title
  else if s == "sogo_s15_description" then .ok .sogoS15Description
  else if s == "sogo_s16_quality_fitness" then .ok .sogoS16QualityFitness
  else if s == "sogo_s17_sample" then .ok .sogoS17Sample
  else if s == "consumer_arbitration_predispute" then .ok .consumerArbitrationPredispute
  else .error s!"Unsupported liability_category: {s}"

private def parsePartyRole (s : String) : Except String PartyRole :=
  if s == "consumer" then .ok .consumer
  else if s == "b2b_non_consumer" then .ok .b2bNonConsumer
  else if s == "private_non_business" then .ok .privateNonBusiness
  else .error s!"Unsupported party_role: {s}"

private def parseSchedule1Category (s : String) : Except String Schedule1Category :=
  if s == "none" then .ok .none
  else if s == "insurance" then .ok .insurance
  else if s == "land_interest" then .ok .landInterest
  else if s == "intellectual_property" then .ok .intellectualProperty
  else if s == "company_formation_dissolution" then .ok .companyFormationDissolution
  else if s == "securities_creation_transfer" then .ok .securitiesCreationTransfer
  else if s == "marine_salvage_towage_charterparty" then .ok .marineSalvageTowageCharterparty
  else .error s!"Unsupported schedule1_category: {s}"

private def parseOptNatStrict (label s : String) : Except String (Option Nat) :=
  if s == "none" then .ok none
  else
    match parseNatStrict label s with
    | .ok n => .ok (some n)
    | .error e => .error e

private def jOptNat : Option Nat → String
  | none => "null"
  | some n => jNat n

private def jOptStr : Option String → String
  | none => "null"
  | some s => jStr s

/--
  `hk-rules cap26-cap71-ceco <contract_date> <liability_category> <party_role>
  <is_written_standard_terms> <is_goods_supply_contract> <is_non_contractual_notice>
  <parties_different_states> <has_cross_border_carriage_or_offer_delivery>
  <proper_law_is_hk_only_by_choice> <foreign_law_clause_selected>
  <foreign_law_evasion_or_hk_consumer> <schedule1_category>
  <reasonableness_test_satisfied> <post_dispute_written_consent>
  <sch2_factors_met_count> <seller_in_course_of_business>
  <defect_drawn_to_attention_or_examined> <buyer_intimated_acceptance>
  <buyer_inconsistent_act> <days_retained_after_delivery>
  <reasonable_inspection_days> <had_reasonable_opportunity_to_examine>
  <claim_amount_cents> <proposed_liability_cap_cents>` (24 arguments).
-/
def evalCecoCli (args : List String) : Except String String := do
  match args with
  | [dateStr, catStr, roleStr, stdStr, goodsStr, noticeStr, diffStatesStr, xborderStr,
     hkChoiceStr, foreignSelStr, evasionStr, sch1Str, reasStr, postDispStr, sch2Str, sellerBizStr,
     defectKnownStr, intimatedStr, inconsStr, daysRetStr, reasDaysStr, oppExamStr,
     claimStr, capStr] =>
    let inp : CecoInput := {
      contractDate := ← parseIsoStrict "contract_date" dateStr
      liabilityCategory := ← parseLiabilityCategory catStr
      partyRole := ← parsePartyRole roleStr
      isWrittenStandardTerms := ← parseBoolStrict "is_written_standard_terms" stdStr
      isGoodsSupplyContract := ← parseBoolStrict "is_goods_supply_contract" goodsStr
      isNonContractualNotice := ← parseBoolStrict "is_non_contractual_notice" noticeStr
      partiesDifferentStates := ← parseBoolStrict "parties_different_states" diffStatesStr
      hasCrossBorderCarriageOrOfferDelivery := ← parseBoolStrict "has_cross_border_carriage_or_offer_delivery" xborderStr
      properLawIsHkOnlyByChoice := ← parseBoolStrict "proper_law_is_hk_only_by_choice" hkChoiceStr
      foreignLawClauseSelected := ← parseBoolStrict "foreign_law_clause_selected" foreignSelStr
      foreignLawEvasionOrHkConsumer := ← parseBoolStrict "foreign_law_evasion_or_hk_consumer" evasionStr
      schedule1Category := ← parseSchedule1Category sch1Str
      reasonablenessTestSatisfied := ← parseBoolStrict "reasonableness_test_satisfied" reasStr
      postDisputeWrittenConsent := ← parseBoolStrict "post_dispute_written_consent" postDispStr
      sch2FactorsMetCount := ← parseNatStrict "sch2_factors_met_count" sch2Str
      sellerInCourseOfBusiness := ← parseBoolStrict "seller_in_course_of_business" sellerBizStr
      defectDrawnToAttentionOrExamined := ← parseBoolStrict "defect_drawn_to_attention_or_examined" defectKnownStr
      buyerIntimatedAcceptance := ← parseBoolStrict "buyer_intimated_acceptance" intimatedStr
      buyerInconsistentAct := ← parseBoolStrict "buyer_inconsistent_act" inconsStr
      daysRetainedAfterDelivery := ← parseNatStrict "days_retained_after_delivery" daysRetStr
      reasonableInspectionDays := ← parseNatStrict "reasonable_inspection_days" reasDaysStr
      hadReasonableOpportunityToExamine := ← parseBoolStrict "had_reasonable_opportunity_to_examine" oppExamStr
      claimAmountCents := ← parseNatStrict "claim_amount_cents" claimStr
      proposedLiabilityCapCents := ← parseOptNatStrict "proposed_liability_cap_cents" capStr
    }
    let r ← evalCecoSaleOfGoods inp
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr "hksar.cap26_cap71.ceco_sale_of_goods"),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("contract_date", jStr r.contractDate.toISO),
      ("liability_category", jStr r.liabilityCategory.toSlug),
      ("party_role", jStr r.partyRole.toSlug),
      ("schedule1_category", jStr r.schedule1Category.toSlug),
      ("cap71_in_force", jBool r.cap71InForce),
      ("is_international_supply_contract", jBool r.isInternationalSupplyContract),
      ("s16_exempt_applies", jBool r.s16ExemptApplies),
      ("s17_1_hk_choice_disapplies_ss7_to_12", jBool r.s17_1HkChoiceDisappliesSs7To12),
      ("s17_2_foreign_law_exempt", jBool r.s17_2ForeignLawExempt),
      ("s17_anti_evasion_triggered", jBool r.s17AntiEvasionTriggered),
      ("schedule1_applies_to_section", jBool r.schedule1AppliesToSection),
      ("cap71_applies", jBool r.cap71Applies),
      ("controlling_section", jStr r.controllingSection),
      ("exemption_outcome", jStr r.exemptionOutcome),
      ("exemption_held_void", jBool r.exemptionHeldVoid),
      ("exemption_effective", jBool r.exemptionEffective),
      ("reasonableness_required", jBool r.reasonablenessRequired),
      ("sch2_factors_met_count", jNat r.sch2FactorsMetCount),
      ("claim_amount_cents", jNat r.claimAmountCents),
      ("proposed_liability_cap_cents", jOptNat r.proposedLiabilityCapCents),
      ("capped_liability_cents", jNat r.cappedLiabilityCents),
      ("effective_exclusion_cents", jNat r.effectiveExclusionCents),
      ("sogo_implied_term_applies", jBool r.sogoImpliedTermApplies),
      ("s37_lapse_of_time_met", jBool r.s37LapseOfTimeMet),
      ("s37_deemed_accepted", jBool r.s37DeemedAccepted),
      ("buyer_may_reject_goods", jBool r.buyerMayRejectGoods),
      ("remedy_mode", jStr r.remedyMode),
      ("s16_s7_1_note", jOptStr r.s16S7_1Note),
      ("lean_theorems", jArr (cap71LeanTheorems.map jStr))
    ]
  | _ => .error "expected 24 arguments"

private def runCecoCli (args : List String) : IO UInt32 := do
  if args.length != 24 then
    IO.eprintln "Usage: hk-rules cap26-cap71-ceco <contract_date> <liability_category> <party_role> <is_written_standard_terms> <is_goods_supply_contract> <is_non_contractual_notice> <parties_different_states> <has_cross_border_carriage_or_offer_delivery> <proper_law_is_hk_only_by_choice> <foreign_law_clause_selected> <foreign_law_evasion_or_hk_consumer> <schedule1_category> <reasonableness_test_satisfied> <post_dispute_written_consent> <sch2_factors_met_count> <seller_in_course_of_business> <defect_drawn_to_attention_or_examined> <buyer_intimated_acceptance> <buyer_inconsistent_act> <days_retained_after_delivery> <reasonable_inspection_days> <had_reasonable_opportunity_to_examine> <claim_amount_cents> <proposed_liability_cap_cents>"
    return 1
  match evalCecoCli args with
  | .ok out =>
    IO.println out
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap26-cap71-ceco", runCecoCli)
]

end HKRules.Rules.Cap71.CecoSaleOfGoods
