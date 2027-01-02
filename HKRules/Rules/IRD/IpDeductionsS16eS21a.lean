/-
  HKRules.Rules.IRD.IpDeductionsS16eS21a
  Clean-room formalization of Hong Kong Inland Revenue Ordinance (Cap. 112):
  - ss. 16E, 16EA, 16EB & 16EC capital expenditure deductions for 8 IP categories:
    * s. 16E: patent rights and rights to know-how (100% immediate write-off, 1 year)
    * s. 16EA: specified IPRs (5-year straight-line or shorter remaining protection period
      under s. 16EA(4)); original 3 classes effective 2011-12-16 (Ord. No. 21 of 2011),
      2018-expanded 3 classes effective 2018-06-29 (Ord. No. 24 of 2018)
    * s. 16EC: associate purchase bar (s. 16EC(2)), sale-and-leaseback bar (s. 16EC(4)(a))
      subject to s. 16EC(5)/(6) end-user safe harbour, and offshore licensee use bar
      (s. 16EC(4)(b))
    * s. 16E(3) / s. 16EB: disposal proceeds clawback capped at prior allowed deductions
  - ss. 15(1)(a)/(b)/(ba) & s. 21A(1)(a)/(b) royalty deeming rates:
    * s. 15(1)(ba) offshore-use deductible royalties effective 2004-06-25 (Ord. No. 12 of 2004)
    * s. 21A(1)(b): 10% pre-2003-04-01, 30% from 2003-04-01 (Ord. No. 24 of 2003)
    * s. 21A(1)(a): 100% when recipient is an associate and IP was previously owned in HK
    * Profits tax rates: corporation 16.5% (8.25% first HK$2M), unincorporated 15% (7.5%
      first HK$2M) from 2018-04-01 when eligible

  Every exported theorem quantifies over the same evaluator functions invoked by the
  `hk-rules cap112-ip-s16e-s21a` CLI command.
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.IRD.IpDeductionsS16eS21a

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-! ## Statutory Constants & Cutoffs -/

def ruleId : String := "ird.cap112.ip_deductions_s16e_s21a"
def bpsDenominator : Nat := 10000
def maxCentsBound : Nat := 10000000000000000
def maxProtectionYears : Nat := 100
def s16eSpreadYears : Nat := 1
def s16eaStdSpreadYears : Nat := 5
def twoTierCapCents : Nat := 200000000
def pre2003DeemedBps : Nat := 1000
def standardDeemedBps : Nat := 3000
def associateDeemedBps : Nat := 10000

def cutoff2003Key : Nat := 20030401
def cutoff2004Key : Nat := 20040625
def cutoff2011Key : Nat := 20111216
def cutoff2018TwoTierKey : Nat := 20180401
def cutoff2018IpExpansionKey : Nat := 20180629

def outOfScopeNote : String :=
  "Sch. 17FD 5% Patent Box is in hk_rd_patent_box_eval. The 2026 IP Expenditure Bill (gazetted 2026-10-16, LegCo 2026-10-28, proposed from 2026-04-01) is excluded pending enactment."

/-! ## Types -/

inductive IpCategory where
  | patentRight
  | knowHow
  | copyright
  | registeredDesign
  | registeredTradeMark
  | performersEconomicRight
  | protectedLayoutDesign
  | protectedPlantVarietyRight
  deriving Repr, DecidableEq

def IpCategory.toSlug : IpCategory → String
  | .patentRight => "patent_right"
  | .knowHow => "know_how"
  | .copyright => "copyright"
  | .registeredDesign => "registered_design"
  | .registeredTradeMark => "registered_trade_mark"
  | .performersEconomicRight => "performers_economic_right"
  | .protectedLayoutDesign => "protected_layout_design"
  | .protectedPlantVarietyRight => "protected_plant_variety_right"

def IpCategory.statutorySection : IpCategory → String
  | .patentRight | .knowHow => "s.16E"
  | .copyright | .registeredDesign | .registeredTradeMark
  | .performersEconomicRight | .protectedLayoutDesign | .protectedPlantVarietyRight => "s.16EA"

def IpCategory.isS16e : IpCategory → Bool
  | .patentRight | .knowHow => true
  | _ => false

def IpCategory.isOriginalSipr : IpCategory → Bool
  | .copyright | .registeredDesign | .registeredTradeMark => true
  | _ => false

def IpCategory.isExpanded2018Sipr : IpCategory → Bool
  | .performersEconomicRight | .protectedLayoutDesign | .protectedPlantVarietyRight => true
  | _ => false

def IpCategory.inForce (cat : IpCategory) (dateKey : Nat) : Bool :=
  if cat.isS16e then true
  else if cat.isOriginalSipr then decide (dateKey ≥ cutoff2011Key)
  else decide (dateKey ≥ cutoff2018IpExpansionKey)

inductive DeemingHead where
  | s151aFilmBroadcast
  | s151bIpUsedInHk
  | s151baIpUsedOutsideHkDeductible
  deriving Repr, DecidableEq

def DeemingHead.toSlug : DeemingHead → String
  | .s151aFilmBroadcast => "s15_1_a_film_broadcast"
  | .s151bIpUsedInHk => "s15_1_b_ip_used_in_hk"
  | .s151baIpUsedOutsideHkDeductible => "s15_1_ba_ip_used_outside_hk_deductible"

def DeemingHead.inForce (h : DeemingHead) (dateKey : Nat) : Bool :=
  match h with
  | .s151baIpUsedOutsideHkDeductible => decide (dateKey ≥ cutoff2004Key)
  | .s151aFilmBroadcast | .s151bIpUsedInHk => true

inductive EntityType where
  | corporation
  | unincorporated
  deriving Repr, DecidableEq

def EntityType.toSlug : EntityType → String
  | .corporation => "corporation"
  | .unincorporated => "unincorporated"

def EntityType.standardRateBps : EntityType → Nat
  | .corporation => 1650
  | .unincorporated => 1500

def EntityType.firstTierRateBps : EntityType → Nat
  | .corporation => 825
  | .unincorporated => 750

/-! ## Mode 1: IP Capital Expenditure Deductions (ss. 16E-16EC) -/

structure IpDeductionInput where
  dateKey : Nat
  ipCategory : IpCategory
  capitalExpenditureCents : Nat
  chargeableProfitsUseBps : Nat
  remainingProtectionYears : Nat
  purchasedFromAssociate : Bool
  saleAndLeaseback : Bool
  s16ec5EndUserSafeHarbourMet : Bool
  usedPrincipallyOutsideHkByOther : Bool
  subsequentDisposalProceedsCents : Nat
  priorDeductionsAllowedCents : Nat
  deriving Repr, DecidableEq

structure IpDeductionResult where
  statutorySection : String
  categoryInForce : Bool
  antiAvoidanceDisqualified : Bool
  disqualificationReason : String
  deductionAllowed : Bool
  qualifyingExpenditureCents : Nat
  spreadYears : Nat
  annualBaseDeductionCents : Nat
  remainderCents : Nat
  totalDeductibleOverScheduleCents : Nat
  clawbackTradingReceiptCents : Nat
  capitalGainExcessCents : Nat
  deriving Repr, DecidableEq

def evalIpDeductions (inp : IpDeductionInput) : IpDeductionResult :=
  let statSec := inp.ipCategory.statutorySection
  let catInForce := inp.ipCategory.inForce inp.dateKey
  let leasebackBlocked := inp.saleAndLeaseback && !inp.s16ec5EndUserSafeHarbourMet
  let disq := inp.purchasedFromAssociate || leasebackBlocked || inp.usedPrincipallyOutsideHkByOther
  let reason :=
    if !catInForce then "not_yet_in_force"
    else if inp.purchasedFromAssociate then "s16ec2_associate_purchase"
    else if leasebackBlocked then "s16ec4a_sale_and_leaseback"
    else if inp.usedPrincipallyOutsideHkByOther then "s16ec4b_offshore_licensee_use"
    else "none"
  let allowed := catInForce && !disq
  let qualifying := if allowed then (inp.capitalExpenditureCents * inp.chargeableProfitsUseBps) / bpsDenominator else 0
  let spread :=
    if !allowed then 0
    else if inp.ipCategory.isS16e then s16eSpreadYears
    else Nat.min s16eaStdSpreadYears inp.remainingProtectionYears
  let annualBase := if spread > 0 then qualifying / spread else 0
  let rem := if spread > 0 then qualifying % spread else 0
  let clawback := Nat.min inp.subsequentDisposalProceedsCents inp.priorDeductionsAllowedCents
  let excess := inp.subsequentDisposalProceedsCents - clawback
  {
    statutorySection := statSec
    categoryInForce := catInForce
    antiAvoidanceDisqualified := disq
    disqualificationReason := reason
    deductionAllowed := allowed
    qualifyingExpenditureCents := qualifying
    spreadYears := spread
    annualBaseDeductionCents := annualBase
    remainderCents := rem
    totalDeductibleOverScheduleCents := qualifying
    clawbackTradingReceiptCents := clawback
    capitalGainExcessCents := excess
  }

/-! ## Mode 2: Royalty Deeming Rates (ss. 15(1)(a)/(b)/(ba) & 21A) -/

structure S21aInput where
  dateKey : Nat
  deemingHead : DeemingHead
  grossRoyaltyCents : Nat
  entityType : EntityType
  recipientIsAssociate : Bool
  ipPreviouslyOwnedInHk : Bool
  twoTieredEligible : Bool
  deriving Repr, DecidableEq

structure S21aResult where
  headInForce : Bool
  twoTieredInForce : Bool
  twoTieredApplied : Bool
  s21a100pctTriggered : Bool
  s21aBasisCode : String
  deemedProfitRatioBps : Nat
  deemedAssessableProfitsCents : Nat
  standardTaxRateBps : Nat
  firstTierTaxRateBps : Nat
  firstTierCapCents : Nat
  taxPayableCents : Nat
  effectiveGrossTaxRateBps : Nat
  netRoyaltyAfterTaxCents : Nat
  deriving Repr, DecidableEq

def evalS21aRoyalty (inp : S21aInput) : S21aResult :=
  let headInForce := inp.deemingHead.inForce inp.dateKey
  let twoTierInForce := decide (inp.dateKey ≥ cutoff2018TwoTierKey)
  let twoTierApplied := headInForce && inp.twoTieredEligible && twoTierInForce
  let trig100 := headInForce && inp.recipientIsAssociate && inp.ipPreviouslyOwnedInHk
  let basisCode :=
    if !headInForce then "s15_1_ba_not_yet_in_force"
    else if trig100 then "s21a_1_a_100pct_associate_prior_hk_owner"
    else if inp.dateKey ≥ cutoff2003Key then "s21a_1_b_30pct_standard"
    else "s21a_1_b_10pct_pre_2003"
  let deemedBps :=
    if !headInForce then 0
    else if trig100 then associateDeemedBps
    else if inp.dateKey ≥ cutoff2003Key then standardDeemedBps
    else pre2003DeemedBps
  let deemedProfits := (inp.grossRoyaltyCents * deemedBps) / bpsDenominator
  let stdRate := inp.entityType.standardRateBps
  let tier1Rate := inp.entityType.firstTierRateBps
  let taxPayable :=
    if twoTierApplied then
      let tier1 := Nat.min deemedProfits twoTierCapCents
      let tier2 := deemedProfits - tier1
      (tier1 * tier1Rate) / bpsDenominator + (tier2 * stdRate) / bpsDenominator
    else
      (deemedProfits * stdRate) / bpsDenominator
  let effBps := if inp.grossRoyaltyCents > 0 then (taxPayable * bpsDenominator) / inp.grossRoyaltyCents else 0
  let netRoyalty := inp.grossRoyaltyCents - taxPayable
  {
    headInForce := headInForce
    twoTieredInForce := twoTierInForce
    twoTieredApplied := twoTierApplied
    s21a100pctTriggered := trig100
    s21aBasisCode := basisCode
    deemedProfitRatioBps := deemedBps
    deemedAssessableProfitsCents := deemedProfits
    standardTaxRateBps := stdRate
    firstTierTaxRateBps := tier1Rate
    firstTierCapCents := twoTierCapCents
    taxPayableCents := taxPayable
    effectiveGrossTaxRateBps := effBps
    netRoyaltyAfterTaxCents := netRoyalty
  }

/-! ## Theorem Lists -/

def ipDeductionLeanTheorems : List String := [
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16e_immediate_one_year_when_allowed",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16ea_spread_bounded_1_to_5",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16ea_original_sipr_requires_2011_cutoff",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16ea_2018_sipr_requires_2018_cutoff",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16ec_disqualification_zeros_deduction",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.ip_installment_conservation",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16eb_clawback_capped_and_conserves_proceeds"
]

def s21aLeanTheorems : List String := [
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s15_1_ba_requires_2004_cutoff",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_100pct_iff_associate_and_prior_hk_owner",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_standard_rate_cutoff_2003",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_two_tiered_requires_2018_and_eligible",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_two_tiered_never_exceeds_standard",
  "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_tax_conservation_and_bounds"
]

/-! ## Universal Kernel-Checked Properties -/

theorem s16e_immediate_one_year_when_allowed
    (inp : IpDeductionInput)
    (hS16e : inp.ipCategory.isS16e = true)
    (hAllowed : (evalIpDeductions inp).deductionAllowed = true) :
    (evalIpDeductions inp).spreadYears = 1 ∧
      (evalIpDeductions inp).annualBaseDeductionCents = (evalIpDeductions inp).qualifyingExpenditureCents ∧
      (evalIpDeductions inp).remainderCents = 0 := by
  unfold evalIpDeductions at hAllowed ⊢
  dsimp only at hAllowed ⊢
  simp only [hAllowed, Bool.not_true, Bool.false_eq_true, ite_false, ite_true, hS16e, s16eSpreadYears]
  exact ⟨trivial, by simp, Nat.mod_one _⟩

theorem s16ea_spread_bounded_1_to_5
    (inp : IpDeductionInput)
    (hNotS16e : inp.ipCategory.isS16e = false)
    (hPos : 1 ≤ inp.remainingProtectionYears)
    (hAllowed : (evalIpDeductions inp).deductionAllowed = true) :
    1 ≤ (evalIpDeductions inp).spreadYears ∧ (evalIpDeductions inp).spreadYears ≤ 5 := by
  unfold evalIpDeductions at hAllowed ⊢
  dsimp only at hAllowed ⊢
  simp only [hAllowed, Bool.not_true, Bool.false_eq_true, ite_false, hNotS16e, s16eaStdSpreadYears]
  exact ⟨Nat.le_min.mpr ⟨by decide, hPos⟩, Nat.min_le_left _ _⟩

theorem s16ea_original_sipr_requires_2011_cutoff
    (inp : IpDeductionInput)
    (hOrig : inp.ipCategory.isOriginalSipr = true)
    (hPre : inp.dateKey < cutoff2011Key) :
    (evalIpDeductions inp).categoryInForce = false ∧
      (evalIpDeductions inp).deductionAllowed = false ∧
      (evalIpDeductions inp).qualifyingExpenditureCents = 0 := by
  have hDec : ¬(inp.dateKey ≥ cutoff2011Key) := by omega
  have hInForce : inp.ipCategory.inForce inp.dateKey = false := by
    cases hCat : inp.ipCategory <;>
      simp_all [IpCategory.isOriginalSipr, IpCategory.inForce, IpCategory.isS16e]
  simp [evalIpDeductions, hInForce]

theorem s16ea_2018_sipr_requires_2018_cutoff
    (inp : IpDeductionInput)
    (hExp : inp.ipCategory.isExpanded2018Sipr = true)
    (hPre : inp.dateKey < cutoff2018IpExpansionKey) :
    (evalIpDeductions inp).categoryInForce = false ∧
      (evalIpDeductions inp).deductionAllowed = false ∧
      (evalIpDeductions inp).qualifyingExpenditureCents = 0 := by
  have hDec : ¬(inp.dateKey ≥ cutoff2018IpExpansionKey) := by omega
  have hInForce : inp.ipCategory.inForce inp.dateKey = false := by
    cases hCat : inp.ipCategory <;>
      simp_all [IpCategory.isExpanded2018Sipr, IpCategory.inForce, IpCategory.isS16e, IpCategory.isOriginalSipr]
  simp [evalIpDeductions, hInForce]

theorem s16ec_disqualification_zeros_deduction
    (inp : IpDeductionInput)
    (hDisq :
      inp.purchasedFromAssociate = true ∨
        (inp.saleAndLeaseback = true ∧ inp.s16ec5EndUserSafeHarbourMet = false) ∨
        inp.usedPrincipallyOutsideHkByOther = true) :
    (evalIpDeductions inp).deductionAllowed = false ∧
      (evalIpDeductions inp).qualifyingExpenditureCents = 0 ∧
      (evalIpDeductions inp).spreadYears = 0 ∧
      (evalIpDeductions inp).annualBaseDeductionCents = 0 := by
  have hBool :
      (inp.purchasedFromAssociate || (inp.saleAndLeaseback && !inp.s16ec5EndUserSafeHarbourMet) ||
        inp.usedPrincipallyOutsideHkByOther) = true := by
    rcases hDisq with hA | ⟨hL, hS⟩ | hO
    · simp [hA]
    · simp [hL, hS]
    · simp [hO]
  simp [evalIpDeductions, hBool]

theorem ip_installment_conservation
    (inp : IpDeductionInput)
    (hUse : inp.chargeableProfitsUseBps ≤ bpsDenominator)
    (hPos : 1 ≤ inp.remainingProtectionYears) :
    (evalIpDeductions inp).annualBaseDeductionCents * (evalIpDeductions inp).spreadYears +
        (evalIpDeductions inp).remainderCents =
      (evalIpDeductions inp).qualifyingExpenditureCents ∧
      (evalIpDeductions inp).qualifyingExpenditureCents ≤ inp.capitalExpenditureCents := by
  unfold evalIpDeductions
  dsimp only
  constructor
  · by_cases hAllowed :
        (inp.ipCategory.inForce inp.dateKey &&
          !(inp.purchasedFromAssociate || (inp.saleAndLeaseback && !inp.s16ec5EndUserSafeHarbourMet) ||
            inp.usedPrincipallyOutsideHkByOther)) = true
    · simp only [hAllowed, Bool.not_true, Bool.false_eq_true, ite_false, ite_true]
      let sp :=
        if inp.ipCategory.isS16e = true then s16eSpreadYears
        else Nat.min s16eaStdSpreadYears inp.remainingProtectionYears
      have hSpPos : sp > 0 := by
        show (if inp.ipCategory.isS16e = true then s16eSpreadYears
              else Nat.min s16eaStdSpreadYears inp.remainingProtectionYears) > 0
        split
        · decide
        · exact Nat.lt_of_lt_of_le (by decide : 0 < 1) (Nat.le_min.mpr ⟨by decide, hPos⟩)
      show (if sp > 0 then (inp.capitalExpenditureCents * inp.chargeableProfitsUseBps / bpsDenominator) / sp else 0) * sp +
             (if sp > 0 then (inp.capitalExpenditureCents * inp.chargeableProfitsUseBps / bpsDenominator) % sp else 0) =
           inp.capitalExpenditureCents * inp.chargeableProfitsUseBps / bpsDenominator
      simp only [hSpPos, ite_true]
      rw [Nat.mul_comm]
      exact Nat.div_add_mod _ _
    · have hF :
          (inp.ipCategory.inForce inp.dateKey &&
            !(inp.purchasedFromAssociate || (inp.saleAndLeaseback && !inp.s16ec5EndUserSafeHarbourMet) ||
              inp.usedPrincipallyOutsideHkByOther)) = false := Bool.eq_false_iff.mpr hAllowed
      simp only [hF, Bool.not_false, Bool.false_eq_true, ite_false, ite_true, Nat.lt_irrefl,
        Nat.mul_zero, Nat.add_zero]
  · split
    · calc
        inp.capitalExpenditureCents * inp.chargeableProfitsUseBps / bpsDenominator
            ≤ inp.capitalExpenditureCents * bpsDenominator / bpsDenominator :=
          Nat.div_le_div_right (Nat.mul_le_mul_left _ hUse)
        _ = inp.capitalExpenditureCents :=
          Nat.mul_div_cancel _ (by decide : 0 < bpsDenominator)
    · exact Nat.zero_le _

theorem s16eb_clawback_capped_and_conserves_proceeds (inp : IpDeductionInput) :
    (evalIpDeductions inp).clawbackTradingReceiptCents ≤ inp.priorDeductionsAllowedCents ∧
      (evalIpDeductions inp).clawbackTradingReceiptCents +
          (evalIpDeductions inp).capitalGainExcessCents =
        inp.subsequentDisposalProceedsCents := by
  unfold evalIpDeductions
  dsimp only
  exact ⟨Nat.min_le_right _ _, Nat.add_sub_of_le (Nat.min_le_left _ _)⟩

theorem s15_1_ba_requires_2004_cutoff
    (inp : S21aInput)
    (hHead : inp.deemingHead = .s151baIpUsedOutsideHkDeductible)
    (hPre : inp.dateKey < cutoff2004Key) :
    (evalS21aRoyalty inp).headInForce = false ∧
      (evalS21aRoyalty inp).deemedProfitRatioBps = 0 ∧
      (evalS21aRoyalty inp).deemedAssessableProfitsCents = 0 ∧
      (evalS21aRoyalty inp).taxPayableCents = 0 := by
  have hDec : ¬(inp.dateKey ≥ cutoff2004Key) := by omega
  simp [evalS21aRoyalty, hHead, DeemingHead.inForce, hDec]

theorem s21a_100pct_iff_associate_and_prior_hk_owner
    (inp : S21aInput)
    (hHead : (evalS21aRoyalty inp).headInForce = true) :
    ((evalS21aRoyalty inp).s21a100pctTriggered = true ↔
        (inp.recipientIsAssociate = true ∧ inp.ipPreviouslyOwnedInHk = true)) ∧
      ((evalS21aRoyalty inp).s21a100pctTriggered = true →
        (evalS21aRoyalty inp).deemedProfitRatioBps = 10000 ∧
          (evalS21aRoyalty inp).deemedAssessableProfitsCents = inp.grossRoyaltyCents) := by
  simp only [evalS21aRoyalty] at hHead ⊢
  simp only [hHead, Bool.true_and, Bool.not_true, Bool.false_eq_true, ite_false]
  constructor
  · simp [Bool.and_eq_true]
  · intro hTrig
    simp [hTrig, associateDeemedBps, bpsDenominator]

theorem s21a_standard_rate_cutoff_2003
    (inp : S21aInput)
    (hHead : (evalS21aRoyalty inp).headInForce = true)
    (hNot100 : (evalS21aRoyalty inp).s21a100pctTriggered = false) :
    (inp.dateKey ≥ cutoff2003Key → (evalS21aRoyalty inp).deemedProfitRatioBps = 3000) ∧
      (inp.dateKey < cutoff2003Key → (evalS21aRoyalty inp).deemedProfitRatioBps = 1000) := by
  simp only [evalS21aRoyalty] at hHead hNot100 ⊢
  simp only [hHead, Bool.true_and, Bool.not_true, Bool.false_eq_true, ite_false] at hNot100 ⊢
  simp only [hNot100, Bool.false_eq_true, ite_false]
  constructor
  · intro hGe
    simp [hGe, standardDeemedBps]
  · intro hLt
    have hNotGe : ¬(inp.dateKey ≥ cutoff2003Key) := by omega
    simp [hNotGe, pre2003DeemedBps]

theorem s21a_two_tiered_requires_2018_and_eligible (inp : S21aInput) :
    (evalS21aRoyalty inp).twoTieredApplied =
        (inp.deemingHead.inForce inp.dateKey && inp.twoTieredEligible &&
          decide (inp.dateKey ≥ cutoff2018TwoTierKey)) ∧
      ((evalS21aRoyalty inp).twoTieredApplied = false →
        (evalS21aRoyalty inp).taxPayableCents =
          ((evalS21aRoyalty inp).deemedAssessableProfitsCents *
            inp.entityType.standardRateBps) / bpsDenominator) := by
  unfold evalS21aRoyalty
  dsimp only
  constructor
  · rfl
  · intro hOff
    simp [hOff]

private theorem two_tier_tax_le_standard (p t1 std cap : Nat) (hLe : t1 ≤ std) :
    (Nat.min p cap * t1) / bpsDenominator + ((p - Nat.min p cap) * std) / bpsDenominator ≤
      (p * std) / bpsDenominator := by
  have hDivSum : ∀ a b d : Nat, a / d + b / d ≤ (a + b) / d := by
    intro a b d
    cases d with
    | zero => simp
    | succ d' =>
      have hd : 0 < d' + 1 := Nat.succ_pos d'
      have h1 : (a / (d' + 1)) * (d' + 1) ≤ a := Nat.div_mul_le_self a (d' + 1)
      have h2 : (b / (d' + 1)) * (d' + 1) ≤ b := Nat.div_mul_le_self b (d' + 1)
      have hSum : (a / (d' + 1) + b / (d' + 1)) * (d' + 1) ≤ a + b := by
        rw [Nat.add_mul]
        exact Nat.add_le_add h1 h2
      exact (Nat.le_div_iff_mul_le hd).mpr hSum
  have hSplit : Nat.min p cap * t1 + (p - Nat.min p cap) * std ≤ p * std := by
    have hM : Nat.min p cap ≤ p := Nat.min_le_left p cap
    calc
      Nat.min p cap * t1 + (p - Nat.min p cap) * std
          ≤ Nat.min p cap * std + (p - Nat.min p cap) * std :=
        Nat.add_le_add_right (Nat.mul_le_mul_left _ hLe) _
      _ = (Nat.min p cap + (p - Nat.min p cap)) * std := (Nat.add_mul _ _ _).symm
      _ = p * std := by rw [Nat.add_sub_of_le hM]
  exact Nat.le_trans (hDivSum _ _ bpsDenominator) (Nat.div_le_div_right hSplit)

theorem s21a_two_tiered_never_exceeds_standard (inp : S21aInput) :
    (evalS21aRoyalty { inp with twoTieredEligible := true }).taxPayableCents ≤
      (evalS21aRoyalty { inp with twoTieredEligible := false }).taxPayableCents := by
  unfold evalS21aRoyalty
  dsimp only
  simp only [Bool.and_false, Bool.false_and, Bool.false_eq_true, ite_false]
  split
  · apply two_tier_tax_le_standard
    cases inp.entityType <;> decide
  · exact Nat.le_refl _

theorem s21a_tax_conservation_and_bounds (inp : S21aInput) :
    (evalS21aRoyalty inp).taxPayableCents ≤ (evalS21aRoyalty inp).deemedAssessableProfitsCents ∧
      (evalS21aRoyalty inp).deemedAssessableProfitsCents ≤ inp.grossRoyaltyCents ∧
      (evalS21aRoyalty inp).taxPayableCents + (evalS21aRoyalty inp).netRoyaltyAfterTaxCents =
        inp.grossRoyaltyCents := by
  have hStdLe : inp.entityType.standardRateBps ≤ bpsDenominator := by
    cases inp.entityType <;> decide
  have hDeemedLe : (evalS21aRoyalty inp).deemedAssessableProfitsCents ≤ inp.grossRoyaltyCents := by
    unfold evalS21aRoyalty
    dsimp only
    have hBpsLe :
        (if !inp.deemingHead.inForce inp.dateKey = true then 0
         else if (inp.deemingHead.inForce inp.dateKey && inp.recipientIsAssociate &&
                  inp.ipPreviouslyOwnedInHk) = true then associateDeemedBps
         else if inp.dateKey ≥ cutoff2003Key then standardDeemedBps
         else pre2003DeemedBps) ≤ bpsDenominator := by
      split
      · decide
      · split
        · decide
        · split <;> decide
    calc
      inp.grossRoyaltyCents *
          (if !inp.deemingHead.inForce inp.dateKey = true then 0
           else if (inp.deemingHead.inForce inp.dateKey && inp.recipientIsAssociate &&
                    inp.ipPreviouslyOwnedInHk) = true then associateDeemedBps
           else if inp.dateKey ≥ cutoff2003Key then standardDeemedBps
           else pre2003DeemedBps) / bpsDenominator
          ≤ inp.grossRoyaltyCents * bpsDenominator / bpsDenominator :=
        Nat.div_le_div_right (Nat.mul_le_mul_left _ hBpsLe)
      _ = inp.grossRoyaltyCents :=
        Nat.mul_div_cancel _ (by decide : 0 < bpsDenominator)
  have hTaxLe : (evalS21aRoyalty inp).taxPayableCents ≤ (evalS21aRoyalty inp).deemedAssessableProfitsCents := by
    have hBase :
        ((evalS21aRoyalty inp).deemedAssessableProfitsCents * inp.entityType.standardRateBps) /
            bpsDenominator ≤
          (evalS21aRoyalty inp).deemedAssessableProfitsCents := by
      calc
        ((evalS21aRoyalty inp).deemedAssessableProfitsCents * inp.entityType.standardRateBps) /
            bpsDenominator
            ≤ ((evalS21aRoyalty inp).deemedAssessableProfitsCents * bpsDenominator) /
                bpsDenominator :=
          Nat.div_le_div_right (Nat.mul_le_mul_left _ hStdLe)
        _ = (evalS21aRoyalty inp).deemedAssessableProfitsCents :=
          Nat.mul_div_cancel _ (by decide : 0 < bpsDenominator)
    unfold evalS21aRoyalty
    dsimp only
    split
    · have hTier := two_tier_tax_le_standard
        (evalS21aRoyalty inp).deemedAssessableProfitsCents
        inp.entityType.firstTierRateBps
        inp.entityType.standardRateBps
        twoTierCapCents
        (by cases inp.entityType <;> decide)
      exact Nat.le_trans hTier hBase
    · exact hBase
  refine ⟨hTaxLe, hDeemedLe, ?_⟩
  have hNet :
      (evalS21aRoyalty inp).netRoyaltyAfterTaxCents =
        inp.grossRoyaltyCents - (evalS21aRoyalty inp).taxPayableCents := by
    rfl
  rw [hNet]
  omega

/-! ## Strict CLI Parsers & JSON Output -/

private def allAsciiDigits (s : String) : Bool :=
  !s.isEmpty && s.all (fun c => decide (c.val.toNat ≥ 48 ∧ c.val.toNat ≤ 57))

private def parseNatIn (label : String) (lo hi : Nat) (s : String) : Except String Nat :=
  if allAsciiDigits s then
    match s.toNat? with
    | some n => if lo ≤ n ∧ n ≤ hi then .ok n else .error s!"{label} out of range ({lo}..{hi}): {s}"
    | none => .error s!"Invalid integer for {label}: {s}"
  else
    .error s!"Invalid non-negative integer for {label}: {s}"

private def parseBoolStr (label s : String) : Except String Bool :=
  match s with
  | "0" | "false" => .ok false
  | "1" | "true" => .ok true
  | _ => .error s!"Invalid boolean for {label}: {s}"

private def parseCanonicalDate (label s : String) : Except String (Nat × String) :=
  let trimmed := s.trimAscii.toString
  match trimmed.splitOn "-" with
  | [yStr, mStr, dStr] =>
    if yStr.length == 4 && mStr.length == 2 && dStr.length == 2 &&
        allAsciiDigits yStr && allAsciiDigits mStr && allAsciiDigits dStr then
      match yStr.toNat?, mStr.toNat?, dStr.toNat? with
      | some y, some m, some d =>
        let maxDay := daysInMonth y m
        if y ≥ 1900 && y ≤ 2100 && m ≥ 1 && m ≤ 12 && d ≥ 1 && d ≤ maxDay then
          let ymd : YMD := { year := y, month := m, day := d }
          .ok (ymd.toKey, ymd.toISO)
        else
          .error s!"Invalid calendar date for {label}: {s}"
      | _, _, _ => .error s!"Invalid ISO date for {label}: {s}"
    else
      .error s!"Invalid ISO date format for {label}: {s}"
  | _ => .error s!"Invalid ISO date format for {label}: {s}"

private def parseIpCategory? (s : String) : Option IpCategory :=
  [IpCategory.patentRight, .knowHow, .copyright, .registeredDesign, .registeredTradeMark,
   .performersEconomicRight, .protectedLayoutDesign, .protectedPlantVarietyRight].find?
    (·.toSlug == s)

private def parseDeemingHead? (s : String) : Option DeemingHead :=
  [DeemingHead.s151aFilmBroadcast, .s151bIpUsedInHk, .s151baIpUsedOutsideHkDeductible].find?
    (·.toSlug == s)

private def parseEntityType? (s : String) : Option EntityType :=
  [EntityType.corporation, .unincorporated].find? (·.toSlug == s)

private def evalIpDeductionCli (args : List String) : Except String String := do
  match args with
  | [govStr, catStr, capStr, useStr, remStr, assocStr, slbStr, safeStr, offStr, procStr, priorStr] =>
    let (dateKey, govIso) ← parseCanonicalDate "governing_date" govStr
    let some cat := parseIpCategory? catStr
      | throw s!"Unsupported ip_category: {catStr}"
    let inp : IpDeductionInput := {
      dateKey := dateKey
      ipCategory := cat
      capitalExpenditureCents := ← parseNatIn "capital_expenditure_cents" 0 maxCentsBound capStr
      chargeableProfitsUseBps := ← parseNatIn "chargeable_profits_use_bps" 0 bpsDenominator useStr
      remainingProtectionYears := ← parseNatIn "remaining_protection_years" 1 maxProtectionYears remStr
      purchasedFromAssociate := ← parseBoolStr "purchased_from_associate" assocStr
      saleAndLeaseback := ← parseBoolStr "sale_and_leaseback" slbStr
      s16ec5EndUserSafeHarbourMet := ← parseBoolStr "s16ec5_end_user_safe_harbour_met" safeStr
      usedPrincipallyOutsideHkByOther := ← parseBoolStr "used_principally_outside_hk_by_other" offStr
      subsequentDisposalProceedsCents := ← parseNatIn "subsequent_disposal_proceeds_cents" 0 maxCentsBound procStr
      priorDeductionsAllowedCents := ← parseNatIn "prior_deductions_allowed_cents" 0 maxCentsBound priorStr
    }
    let r := evalIpDeductions inp
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr ruleId),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("mode", jStr "ip_capital_deduction"),
      ("governing_date", jStr govIso),
      ("out_of_scope_note", jStr outOfScopeNote),
      ("ip_category", jStr cat.toSlug),
      ("statutory_section", jStr r.statutorySection),
      ("category_in_force", jBool r.categoryInForce),
      ("capital_expenditure_cents", jNat inp.capitalExpenditureCents),
      ("chargeable_profits_use_bps", jNat inp.chargeableProfitsUseBps),
      ("remaining_protection_years", jNat inp.remainingProtectionYears),
      ("purchased_from_associate", jBool inp.purchasedFromAssociate),
      ("sale_and_leaseback", jBool inp.saleAndLeaseback),
      ("s16ec5_end_user_safe_harbour_met", jBool inp.s16ec5EndUserSafeHarbourMet),
      ("used_principally_outside_hk_by_other", jBool inp.usedPrincipallyOutsideHkByOther),
      ("anti_avoidance_disqualified", jBool r.antiAvoidanceDisqualified),
      ("disqualification_reason", jStr r.disqualificationReason),
      ("deduction_allowed", jBool r.deductionAllowed),
      ("qualifying_expenditure_cents", jNat r.qualifyingExpenditureCents),
      ("spread_years", jNat r.spreadYears),
      ("annual_base_deduction_cents", jNat r.annualBaseDeductionCents),
      ("remainder_cents", jNat r.remainderCents),
      ("total_deductible_over_schedule_cents", jNat r.totalDeductibleOverScheduleCents),
      ("subsequent_disposal_proceeds_cents", jNat inp.subsequentDisposalProceedsCents),
      ("prior_deductions_allowed_cents", jNat inp.priorDeductionsAllowedCents),
      ("clawback_trading_receipt_cents", jNat r.clawbackTradingReceiptCents),
      ("capital_gain_excess_cents", jNat r.capitalGainExcessCents),
      ("lean_theorems", jArr (ipDeductionLeanTheorems.map jStr))
    ]
  | _ => throw "Expected 11 arguments for mode ip_capital_deduction"

private def evalS21aCli (args : List String) : Except String String := do
  match args with
  | [govStr, headStr, grossStr, entStr, assocStr, priorHkStr, twoTierStr] =>
    let (dateKey, govIso) ← parseCanonicalDate "governing_date" govStr
    let some head := parseDeemingHead? headStr
      | throw s!"Unsupported deeming_head: {headStr}"
    let some ent := parseEntityType? entStr
      | throw s!"Unsupported entity_type: {entStr}"
    let inp : S21aInput := {
      dateKey := dateKey
      deemingHead := head
      grossRoyaltyCents := ← parseNatIn "gross_royalty_cents" 0 maxCentsBound grossStr
      entityType := ent
      recipientIsAssociate := ← parseBoolStr "recipient_is_associate" assocStr
      ipPreviouslyOwnedInHk := ← parseBoolStr "ip_previously_owned_in_hk" priorHkStr
      twoTieredEligible := ← parseBoolStr "two_tiered_eligible" twoTierStr
    }
    let r := evalS21aRoyalty inp
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr ruleId),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("mode", jStr "s21a_royalty_deeming"),
      ("governing_date", jStr govIso),
      ("out_of_scope_note", jStr outOfScopeNote),
      ("deeming_head", jStr head.toSlug),
      ("head_in_force", jBool r.headInForce),
      ("gross_royalty_cents", jNat inp.grossRoyaltyCents),
      ("entity_type", jStr ent.toSlug),
      ("recipient_is_associate", jBool inp.recipientIsAssociate),
      ("ip_previously_owned_in_hk", jBool inp.ipPreviouslyOwnedInHk),
      ("two_tiered_eligible", jBool inp.twoTieredEligible),
      ("two_tiered_in_force", jBool r.twoTieredInForce),
      ("two_tiered_applied", jBool r.twoTieredApplied),
      ("s21a_100pct_triggered", jBool r.s21a100pctTriggered),
      ("s21a_basis_code", jStr r.s21aBasisCode),
      ("deemed_profit_ratio_bps", jNat r.deemedProfitRatioBps),
      ("deemed_assessable_profits_cents", jNat r.deemedAssessableProfitsCents),
      ("standard_tax_rate_bps", jNat r.standardTaxRateBps),
      ("first_tier_tax_rate_bps", jNat r.firstTierTaxRateBps),
      ("first_tier_cap_cents", jNat r.firstTierCapCents),
      ("tax_payable_cents", jNat r.taxPayableCents),
      ("effective_gross_tax_rate_bps", jNat r.effectiveGrossTaxRateBps),
      ("net_royalty_after_tax_cents", jNat r.netRoyaltyAfterTaxCents),
      ("lean_theorems", jArr (s21aLeanTheorems.map jStr))
    ]
  | _ => throw "Expected 7 arguments for mode s21a_royalty_deeming"

private def runIpDeductionsCli (args : List String) : IO UInt32 := do
  let res :=
    match args with
    | "ip_capital_deduction" :: rest => evalIpDeductionCli rest
    | "s21a_royalty_deeming" :: rest => evalS21aCli rest
    | mode :: _ => .error s!"Unsupported mode: {mode}"
    | [] => .error "Usage: hk-rules cap112-ip-s16e-s21a <mode> ..."
  match res with
  | .ok out =>
    IO.println out
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap112-ip-s16e-s21a", runIpDeductionsCli)
]

end HKRules.Rules.IRD.IpDeductionsS16eS21a
