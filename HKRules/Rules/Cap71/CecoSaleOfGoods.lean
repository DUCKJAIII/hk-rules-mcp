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
  - s. 15 consumer pre-dispute arbitration gate
  - s. 16 international supply contract scope exemption (contract terms only, excluding
    s. 7(1) death/personal injury and s. 15 consumer arbitration)
  - s. 17(1)-(2) choice-of-law carve-out and anti-evasion override
  - Schedule 1 scope (excludes ss. 7-9 only; marine salvage/charterparty preserves consumers
    and s. 7(1) death/personal injury)
  - Cap. 26 s. 16 merchantable quality/fitness proviso and s. 37(1)-(2) acceptance rules
    and examination gate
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
  proposedLiabilityCapCents : Nat := 0
  deriving Repr, DecidableEq

structure CecoResult where
  contractDate : YMD
  liabilityCategory : LiabilityCategory
  partyRole : PartyRole
  schedule1Category : Schedule1Category
  cap71InForce : Bool
  isInternationalSupplyContract : Bool
  s16ExemptApplies : Bool
  s17ForeignLawOverridesCap71 : Bool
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
  proposedLiabilityCapCents : Nat
  cappedLiabilityCents : Nat
  disallowedExclusionCents : Nat
  sogoImpliedTermApplies : Bool
  s37LapseOfTimeMet : Bool
  s37DeemedAccepted : Bool
  buyerMayRejectGoods : Bool
  remedyMode : String
  deriving Repr, DecidableEq

/-! ## Pure Evaluation Logic -/

private def ymdGe (a b : YMD) : Bool :=
  decide (a.toKey ≥ b.toKey)

def isVoidOutcome (outcome : String) : Bool :=
  outcome == "void_absolute" || outcome == "void_consumer" || outcome == "void_unreasonable"

def routeControlledClause
    (cat : LiabilityCategory)
    (role : PartyRole)
    (isStandardTerms : Bool)
    (reasonablenessSatisfied : Bool)
    (postDisputeConsent : Bool) : String × String × Bool :=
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
    match role with
    | .consumer => ("void_consumer", "Cap. 71 s. 11(2) / Cap. 26 s. 15", false)
    | .b2bNonConsumer =>
      let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
      (outcome, "Cap. 71 s. 11(3) / Cap. 26 s. 15", true)
    | .privateNonBusiness => ("enforceable_not_controlled", "Cap. 71 s. 11 / Cap. 26 s. 15", false)
  | .sogoS16QualityFitness =>
    match role with
    | .consumer => ("void_consumer", "Cap. 71 s. 11(2) / Cap. 26 s. 16", false)
    | .b2bNonConsumer =>
      let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
      (outcome, "Cap. 71 s. 11(3) / Cap. 26 s. 16", true)
    | .privateNonBusiness => ("enforceable_not_controlled", "Cap. 71 s. 11 / Cap. 26 s. 16", false)
  | .sogoS17Sample =>
    match role with
    | .consumer => ("void_consumer", "Cap. 71 s. 11(2) / Cap. 26 s. 17", false)
    | .b2bNonConsumer =>
      let outcome := if reasonablenessSatisfied then "enforceable_reasonable" else "void_unreasonable"
      (outcome, "Cap. 71 s. 11(3) / Cap. 26 s. 17", true)
    | .privateNonBusiness => ("enforceable_not_controlled", "Cap. 71 s. 11 / Cap. 26 s. 17", false)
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

def s17ForeignOverridesOf (inp : CecoInput) : Bool :=
  cap71InForceOf inp && inp.properLawIsHkOnlyByChoice && !inp.foreignLawEvasionOrHkConsumer

def sch1AppliesOf (inp : CecoInput) : Bool :=
  if inp.schedule1Category == .none || !inp.liabilityCategory.isSchedule1Covered || !cap71InForceOf inp then
    false
  else if inp.schedule1Category == .marineSalvageTowageCharterparty then
    inp.partyRole != .consumer && inp.liabilityCategory != .deathPersonalInjuryNegligence
  else
    true

def decideExemptionOf (inp : CecoInput) : String × String × Bool :=
  if !cap71InForceOf inp then
    ("pre_commencement_common_law", "Cap. 26 s. 57 / common law", false)
  else if s17ForeignOverridesOf inp then
    ("exempt_foreign_proper_law", "Cap. 71 s. 17(1)", false)
  else if sch1AppliesOf inp then
    ("exempt_schedule1", "Cap. 71 Sch. 1", false)
  else if s16ExemptOf inp then
    ("exempt_international_supply", "Cap. 71 s. 16", false)
  else
    routeControlledClause
      inp.liabilityCategory
      inp.partyRole
      inp.isWrittenStandardTerms
      inp.reasonablenessTestSatisfied
      inp.postDisputeWrittenConsent

def effectiveCapped (effective : Bool) (claim cap : Nat) : Nat :=
  if effective then min claim cap else claim

def computeCecoResult (inp : CecoInput) : CecoResult :=
  let cap71InForce := cap71InForceOf inp
  let isIntl := isIntlSupplyOf inp
  let s16Exempt := s16ExemptOf inp
  let s17AntiEvasion := cap71InForce && inp.foreignLawEvasionOrHkConsumer
  let s17ForeignOverrides := s17ForeignOverridesOf inp
  let sch1Applies := sch1AppliesOf inp
  let cap71Applies := cap71InForce && !s17ForeignOverrides && !sch1Applies && !s16Exempt
  let dec := decideExemptionOf inp
  let outcome := dec.1
  let sec := dec.2.1
  let reqReas := dec.2.2
  let heldVoid := isVoidOutcome outcome
  let effective := !heldVoid
  let cappedLiability := effectiveCapped effective inp.claimAmountCents inp.proposedLiabilityCapCents
  let disallowed := inp.claimAmountCents - cappedLiability
  let sogoApplies :=
    match inp.liabilityCategory with
    | .sogoS14Title | .sogoS15Description | .sogoS17Sample => inp.isGoodsSupplyContract
    | .sogoS16QualityFitness =>
      inp.isGoodsSupplyContract && inp.sellerInCourseOfBusiness && !inp.defectDrawnToAttentionOrExamined
    | _ => false
  let lapseMet :=
    inp.hadReasonableOpportunityToExamine &&
    inp.daysRetainedAfterDelivery ≥ inp.reasonableInspectionDays
  let deemedAccepted :=
    inp.hadReasonableOpportunityToExamine &&
    (inp.buyerIntimatedAcceptance || inp.buyerInconsistentAct || lapseMet)
  let mayReject := sogoApplies && !deemedAccepted
  let remedy :=
    if !sogoApplies then "not_sogo_goods_term"
    else if mayReject then "reject_and_damages"
    else "damages_only_warranty"
  {
    contractDate := inp.contractDate
    liabilityCategory := inp.liabilityCategory
    partyRole := inp.partyRole
    schedule1Category := inp.schedule1Category
    cap71InForce := cap71InForce
    isInternationalSupplyContract := isIntl
    s16ExemptApplies := s16Exempt
    s17ForeignLawOverridesCap71 := s17ForeignOverrides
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
    disallowedExclusionCents := disallowed
    sogoImpliedTermApplies := sogoApplies
    s37LapseOfTimeMet := lapseMet
    s37DeemedAccepted := deemedAccepted
    buyerMayRejectGoods := mayReject
    remedyMode := remedy
  }

def evalCecoSaleOfGoods (inp : CecoInput) : Except String CecoResult := do
  if inp.contractDate.year < minYear || inp.contractDate.year > maxYear then
    throw s!"contract_date must be between {minYear}-01-01 and {maxYear}-12-31."
  if inp.sch2FactorsMetCount > maxSch2Factors then
    throw s!"sch2_factors_met_count out of range (0..{maxSch2Factors})."
  if inp.daysRetainedAfterDelivery > maxDays then
    throw s!"days_retained_after_delivery out of range (0..{maxDays})."
  if inp.reasonableInspectionDays > maxDays then
    throw s!"reasonable_inspection_days out of range (0..{maxDays})."
  if inp.claimAmountCents > maxAmountCents then
    throw s!"claim_amount_cents out of range (0..{maxAmountCents})."
  if inp.proposedLiabilityCapCents > maxAmountCents then
    throw s!"proposed_liability_cap_cents out of range (0..{maxAmountCents})."
  return computeCecoResult inp

/-! ## Universal Kernel-Proved Theorems -/

/-- Theorem 1: Cap. 71 commencement cutoff (`1990-12-01`) routes pre-commencement contracts to common law. -/
theorem cap71_commencement_date_routing (inp : CecoInput) :
    ((computeCecoResult inp).cap71InForce = false →
      (computeCecoResult inp).exemptionOutcome = "pre_commencement_common_law" ∧
      (computeCecoResult inp).cap71Applies = false ∧
      (computeCecoResult inp).exemptionHeldVoid = false) ∧
    (inp.contractDate.toKey ≥ cap71CommencementDate.toKey →
      (computeCecoResult inp).cap71InForce = true) := by
  constructor
  · intro h
    have hF : cap71InForceOf inp = false := h
    simp [computeCecoResult, decideExemptionOf, hF, isVoidOutcome]
  · intro h
    simp [computeCecoResult, cap71InForceOf, ymdGe, h]

/-- Theorem 2: Under Cap. 71 s. 7(1), excluding business negligence death/personal injury is always `void_absolute`. -/
theorem cap71_s7_1_death_pi_absolute_bar
    (inp : CecoInput)
    (hForce : inp.contractDate.toKey ≥ cap71CommencementDate.toKey)
    (hCat : inp.liabilityCategory = .deathPersonalInjuryNegligence)
    (hRole : inp.partyRole ≠ .privateNonBusiness)
    (hNotS17 : inp.properLawIsHkOnlyByChoice = false ∨ inp.foreignLawEvasionOrHkConsumer = true)
    (hNotSch1 : inp.schedule1Category = .none ∨ inp.schedule1Category = .marineSalvageTowageCharterparty) :
    (computeCecoResult inp).exemptionOutcome = "void_absolute" ∧
    (computeCecoResult inp).exemptionHeldVoid = true ∧
    (computeCecoResult inp).cappedLiabilityCents = inp.claimAmountCents := by
  have hF : cap71InForceOf inp = true := by simp [cap71InForceOf, ymdGe, hForce]
  have hS17 : s17ForeignOverridesOf inp = false := by
    unfold s17ForeignOverridesOf
    rcases hNotS17 with h | h <;> simp [hF, h]
  have hSch : sch1AppliesOf inp = false := by
    unfold sch1AppliesOf
    rcases hNotSch1 with h | h <;> simp [hF, hCat, h]
  have hS16 : s16ExemptOf inp = false := by
    simp [s16ExemptOf, hCat]
  have hRoleB : (inp.partyRole != .privateNonBusiness) = true := by
    cases h : inp.partyRole <;> simp_all
  simp [computeCecoResult, decideExemptionOf, hF, hS17, hSch, hS16,
        routeControlledClause, hCat, hRoleB, isVoidOutcome, effectiveCapped]

/-- Theorem 3: Cap. 71 s. 11(1) / Cap. 26 s. 14 title exclusion is always `void_absolute` whenever Cap. 71 is in force and neither s. 16 nor s. 17 exempts it, even under any Schedule 1 category. -/
theorem cap71_s11_1_title_never_excludable
    (inp : CecoInput)
    (hForce : inp.contractDate.toKey ≥ cap71CommencementDate.toKey)
    (hCat : inp.liabilityCategory = .sogoS14Title)
    (hNotS17 : inp.properLawIsHkOnlyByChoice = false ∨ inp.foreignLawEvasionOrHkConsumer = true)
    (hNotS16 : (inp.isGoodsSupplyContract && inp.partiesDifferentStates && inp.hasCrossBorderCarriageOrOfferDelivery && !inp.isNonContractualNotice) = false) :
    (computeCecoResult inp).schedule1AppliesToSection = false ∧
    (computeCecoResult inp).exemptionOutcome = "void_absolute" ∧
    (computeCecoResult inp).exemptionHeldVoid = true := by
  have hF : cap71InForceOf inp = true := by simp [cap71InForceOf, ymdGe, hForce]
  have hS17 : s17ForeignOverridesOf inp = false := by
    unfold s17ForeignOverridesOf
    rcases hNotS17 with h | h <;> simp [hF, h]
  have hSch : sch1AppliesOf inp = false := by
    simp [sch1AppliesOf, hCat, LiabilityCategory.isSchedule1Covered]
  have hS16 : s16ExemptOf inp = false := by
    unfold s16ExemptOf isIntlSupplyOf
    rw [hF]
    cases h1 : inp.isGoodsSupplyContract <;>
    cases h2 : inp.partiesDifferentStates <;>
    cases h3 : inp.hasCrossBorderCarriageOrOfferDelivery <;>
    cases h4 : inp.isNonContractualNotice <;>
    simp_all
  simp [computeCecoResult, decideExemptionOf, hF, hS17, hSch, hS16,
        routeControlledClause, hCat, isVoidOutcome]

/-- Theorem 4: For Cap. 26 ss. 15-17, consumers get `void_consumer` unconditionally while B2B outcomes track `reasonablenessTestSatisfied`. -/
theorem cap71_s11_consumer_vs_b2b_goods_terms
    (cat : LiabilityCategory)
    (hGoods : cat = .sogoS15Description ∨ cat = .sogoS16QualityFitness ∨ cat = .sogoS17Sample)
    (std reas post : Bool) :
    (routeControlledClause cat .consumer std reas post).1 = "void_consumer" ∧
    (routeControlledClause cat .b2bNonConsumer std true post).1 = "enforceable_reasonable" ∧
    (routeControlledClause cat .b2bNonConsumer std false post).1 = "void_unreasonable" := by
  rcases hGoods with rfl | rfl | rfl <;>
    simp [routeControlledClause]

/-- Theorem 5: Under Cap. 71 s. 15, pre-dispute consumer arbitration is unenforceable without post-dispute written consent and uncontrolled with it or for non-consumers. -/
theorem cap71_s15_consumer_arbitration_gate (std reas : Bool) :
    (routeControlledClause .consumerArbitrationPredispute .consumer std reas false).1 = "void_consumer" ∧
    (routeControlledClause .consumerArbitrationPredispute .consumer std reas true).1 = "enforceable_not_controlled" ∧
    (routeControlledClause .consumerArbitrationPredispute .b2bNonConsumer std reas false).1 = "enforceable_not_controlled" := by
  simp [routeControlledClause]

/-- Theorem 6: s. 17(2) anti-evasion disables the s. 17(1) foreign-law carve-out, and non-contractual notices are never exempted by s. 16. -/
theorem cap71_s16_s17_scope_exemption_and_evasion (inp : CecoInput) :
    (inp.foreignLawEvasionOrHkConsumer = true →
      (computeCecoResult inp).s17ForeignLawOverridesCap71 = false) ∧
    (inp.isNonContractualNotice = true →
      (computeCecoResult inp).s16ExemptApplies = false) := by
  constructor
  · intro h
    simp [computeCecoResult, s17ForeignOverridesOf, h]
  · intro h
    simp [computeCecoResult, s16ExemptOf, h]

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

/-- Theorem 8: Under Cap. 26 s. 37(2), no deemed acceptance occurs without a reasonable opportunity to examine, and active goods terms without deemed acceptance allow rejection. -/
theorem cap26_s37_examination_gate_and_rejection (inp : CecoInput) :
    (inp.hadReasonableOpportunityToExamine = false →
      (computeCecoResult inp).s37DeemedAccepted = false ∧
      (computeCecoResult inp).s37LapseOfTimeMet = false) ∧
    (((computeCecoResult inp).sogoImpliedTermApplies = true ∧
      (computeCecoResult inp).s37DeemedAccepted = false) →
      (computeCecoResult inp).buyerMayRejectGoods = true ∧
      (computeCecoResult inp).remedyMode = "reject_and_damages") := by
  constructor
  · intro h
    simp [computeCecoResult, h]
  · rintro ⟨hSogo, hAcc⟩
    unfold computeCecoResult at hSogo hAcc ⊢
    dsimp only at hSogo hAcc ⊢
    rw [hSogo, hAcc]
    decide

/-- Theorem 9: Exact integer-cent liability conservation and bounds across all inputs. -/
theorem cap71_liability_conservation_and_bounds (inp : CecoInput) :
    let r := computeCecoResult inp
    r.cappedLiabilityCents + r.disallowedExclusionCents = inp.claimAmountCents ∧
    r.cappedLiabilityCents ≤ inp.claimAmountCents ∧
    (r.exemptionHeldVoid = true →
      r.cappedLiabilityCents = inp.claimAmountCents ∧ r.disallowedExclusionCents = 0) := by
  dsimp only
  simp only [computeCecoResult, effectiveCapped]
  cases isVoidOutcome (decideExemptionOf inp).1 <;> simp <;> omega

/-- Theorem 10: Increasing `claimAmountCents` never decreases `cappedLiabilityCents`. -/
theorem cap71_claim_amount_monotonic (inp : CecoInput) (c1 c2 : Nat) (hLe : c1 ≤ c2) :
    (computeCecoResult { inp with claimAmountCents := c1 }).cappedLiabilityCents ≤
    (computeCecoResult { inp with claimAmountCents := c2 }).cappedLiabilityCents := by
  have hDec : decideExemptionOf { inp with claimAmountCents := c1 } =
              decideExemptionOf { inp with claimAmountCents := c2 } := by
    rfl
  simp only [computeCecoResult, effectiveCapped, hDec]
  cases isVoidOutcome (decideExemptionOf { inp with claimAmountCents := c2 }).1 <;> simp <;> omega

/-! ## CLI Interface & Auto-Registration -/

def cap71LeanTheorems : List String := [
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_commencement_date_routing",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s7_1_death_pi_absolute_bar",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s11_1_title_never_excludable",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s11_consumer_vs_b2b_goods_terms",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s15_consumer_arbitration_gate",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s16_s17_scope_exemption_and_evasion",
  "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_schedule1_scope_excludes_ss7_8_9_only",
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

/--
  `hk-rules cap26-cap71-ceco <contract_date> <liability_category> <party_role>
  <is_written_standard_terms> <is_goods_supply_contract> <is_non_contractual_notice>
  <parties_different_states> <has_cross_border_carriage_or_offer_delivery>
  <proper_law_is_hk_only_by_choice> <foreign_law_evasion_or_hk_consumer>
  <schedule1_category> <reasonableness_test_satisfied> <post_dispute_written_consent>
  <sch2_factors_met_count> <seller_in_course_of_business> <defect_drawn_to_attention_or_examined>
  <buyer_intimated_acceptance> <buyer_inconsistent_act> <days_retained_after_delivery>
  <reasonable_inspection_days> <had_reasonable_opportunity_to_examine>
  <claim_amount_cents> <proposed_liability_cap_cents>` (23 arguments).
-/
def evalCecoCli (args : List String) : Except String String := do
  match args with
  | [dateStr, catStr, roleStr, stdStr, goodsStr, noticeStr, diffStatesStr, xborderStr,
     hkChoiceStr, evasionStr, sch1Str, reasStr, postDispStr, sch2Str, sellerBizStr,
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
      proposedLiabilityCapCents := ← parseNatStrict "proposed_liability_cap_cents" capStr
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
      ("s17_foreign_law_overrides_cap71", jBool r.s17ForeignLawOverridesCap71),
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
      ("proposed_liability_cap_cents", jNat r.proposedLiabilityCapCents),
      ("capped_liability_cents", jNat r.cappedLiabilityCents),
      ("disallowed_exclusion_cents", jNat r.disallowedExclusionCents),
      ("sogo_implied_term_applies", jBool r.sogoImpliedTermApplies),
      ("s37_lapse_of_time_met", jBool r.s37LapseOfTimeMet),
      ("s37_deemed_accepted", jBool r.s37DeemedAccepted),
      ("buyer_may_reject_goods", jBool r.buyerMayRejectGoods),
      ("remedy_mode", jStr r.remedyMode),
      ("lean_theorems", jArr (cap71LeanTheorems.map jStr))
    ]
  | _ => .error "expected 23 arguments"

private def runCecoCli (args : List String) : IO UInt32 := do
  if args.length != 23 then
    IO.eprintln "Usage: hk-rules cap26-cap71-ceco <contract_date> <liability_category> <party_role> <is_written_standard_terms> <is_goods_supply_contract> <is_non_contractual_notice> <parties_different_states> <has_cross_border_carriage_or_offer_delivery> <proper_law_is_hk_only_by_choice> <foreign_law_evasion_or_hk_consumer> <schedule1_category> <reasonableness_test_satisfied> <post_dispute_written_consent> <sch2_factors_met_count> <seller_in_course_of_business> <defect_drawn_to_attention_or_examined> <buyer_intimated_acceptance> <buyer_inconsistent_act> <days_retained_after_delivery> <reasonable_inspection_days> <had_reasonable_opportunity_to_examine> <claim_amount_cents> <proposed_liability_cap_cents>"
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
