/-
  HKRules.Rules.IRD.DoubleTaxCreditS50
  Clean-room formalization of Hong Kong Inland Revenue Ordinance (Cap. 112)
  double taxation relief tax credits and statutory claim/adjustment windows:
  - s. 50(1)/(2)/(4)/(5): CDTA bilateral tax credit, HK resident gate, lower-of
    foreign tax vs HK tax attributable cap, excess uncredited foreign tax deduction
    against income (no carry-forward, no cash refund)
  - s. 50AA(2): reasonable steps to minimize foreign tax cap
  - s. 50AAA & Sch. 54 (Ord. No. 17 of 2022, eff. 2023-01-01; expanded by
    Ord. No. 32 of 2023, eff. 2024-01-01): unilateral tax credit for FSIE classes
    including 10% equity holding threshold for underlying dividend corporate tax
  - s. 50AAAD (Ord. No. 21 of 2025, gazetted 2025-06-06, FYs from 2025-01-01):
    denies credit for foreign IIR/UTPR/non-qualified DMTT; permits qualifying
    foreign QDMTT on PE income or investee-company dividend profits
  - s. 8(1A)(c) salaries exemption & s. 16(1)(c)/s. 16(2J) profits tax deduction
    routing for CDTA territories from YA 2018/19 (Ord. No. 27 of 2018)
  - s. 50(9): 2 years post-YA (pre-YA 2018/19) vs later of 6 years post-YA or
    6 months post-HK tax assessment notice (YA 2018/19 onward)
  - s. 50(10): 24-month (2-year) adjustment claim/reassessment window
  - s. 50AA(5): 3-month mandatory written notice when relief becomes excessive
    (from YA 2018/19), with s. 80(2G) HK$10,000 fine and s. 82A(1A) 1x cap

  Exact integer arithmetic; pure Lean 4.36.0 with zero external dependencies.
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json
import HKRules.Rules.Cap117.StampingRollover

namespace HKRules.Rules.IRD.DoubleTaxCreditS50

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json
open HKRules.Rules.Cap117.StampingRollover (toDayNum)

def cap112S50RuleId : String :=
  "ird.cap112.double_tax_credit_s50"

def cap112S50VerificationTier : String :=
  "tier3_lean4_proved"

def amendment2018YaStartYear : Nat := 2018
def ord27_2018GazetteDate : YMD := { year := 2018, month := 7, day := 13 }
def fsieS50aaaStartDate : YMD := { year := 2023, month := 1, day := 1 }
def fsieDisposal2024StartDate : YMD := { year := 2024, month := 1, day := 1 }
def s50aaadMinTaxFyStartDate : YMD := { year := 2025, month := 1, day := 1 }

def legacyClaimYearsPostYa : Nat := 2
def currentClaimYearsPostYa : Nat := 6
def currentClaimMonthsPostNotice : Nat := 6
def s50_10AdjustmentMonths : Nat := 24
def s50aa_5ExcessiveNoticeMonths : Nat := 3
def underlyingDividendHoldingBps : Nat := 1000
def bpsDenominator : Nat := 10000
def s80_2gMaxFineCents : Nat := 1000000
def maxAmountCentsBound : Nat := 100000000000000
def minSupportedYear : Nat := 1900
def maxSupportedYear : Nat := 2100

def mode1Theorems : List String := [
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_credit_bounded_by_hk_and_foreign",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_hk_tax_conservation",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_foreign_tax_conservation",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_non_resident_gets_zero_credit",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_non_cdta_general_gets_zero_credit",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_cdta_post2018_blocks_s8_1ac_and_s16_1c",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aa_minimization_never_increases_credit",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aaa_unilateral_requires_fsie_cutoff",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aaad_iir_utpr_denied_from_2025",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_credit_monotone_in_hk_tax",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_underlying_requires_dividend_and_10pct"
]

def mode2Theorems : List String := [
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_six_year_strictly_after_two_year",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_effective_ge_primary",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_effective_ge_notice_6m",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_timely_iff_le_deadline",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_days_remaining_overdue_partition",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_legacy_ignores_notice_extension"
]

def mode3Theorems : List String := [
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_10_within_window_iff_le_deadline",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_10_days_remaining_overdue_partition",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aa_5_notice_only_when_excessive_and_post2018",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aa_5_notice_deadline_le_s50_10_deadline",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s80_2g_offence_iff_overdue_unexcused",
  "HKRules.Rules.IRD.DoubleTaxCreditS50.s80_2g_and_s82a_zero_when_reasonable_excuse"
]

inductive EvalMode where
  | creditCapAndDeduction
  | claimWindowS50_9
  | foreignTaxAdjustment
  deriving Repr, DecidableEq

def EvalMode.toSlug : EvalMode → String
  | .creditCapAndDeduction => "credit_cap_and_deduction"
  | .claimWindowS50_9 => "claim_window_s50_9"
  | .foreignTaxAdjustment => "foreign_tax_adjustment_s50_10_s50aa_5"

def parseEvalMode (s : String) : Option EvalMode :=
  match s with
  | "credit_cap_and_deduction" => some .creditCapAndDeduction
  | "claim_window_s50_9" => some .claimWindowS50_9
  | "foreign_tax_adjustment_s50_10_s50aa_5" => some .foreignTaxAdjustment
  | _ => none

inductive ArrangementType where
  | cdtaS50
  | nonCdtaFsieS50aaa
  | nonCdtaGeneral
  deriving Repr, DecidableEq

def ArrangementType.toSlug : ArrangementType → String
  | .cdtaS50 => "cdta_s50"
  | .nonCdtaFsieS50aaa => "non_cdta_fsie_s50aaa"
  | .nonCdtaGeneral => "non_cdta_general"

def parseArrangementType (s : String) : Option ArrangementType :=
  match s with
  | "cdta_s50" => some .cdtaS50
  | "non_cdta_fsie_s50aaa" => some .nonCdtaFsieS50aaa
  | "non_cdta_general" => some .nonCdtaGeneral
  | _ => none

inductive IncomeClass where
  | businessProfits
  | employmentServices
  | interest
  | dividend
  | ipIncome
  | equityDisposalGain
  | ipDisposalGain
  | nonIpDisposalGain
  deriving Repr, DecidableEq

def IncomeClass.toSlug : IncomeClass → String
  | .businessProfits => "business_profits"
  | .employmentServices => "employment_services"
  | .interest => "interest"
  | .dividend => "dividend"
  | .ipIncome => "ip_income"
  | .equityDisposalGain => "equity_disposal_gain"
  | .ipDisposalGain => "ip_disposal_gain"
  | .nonIpDisposalGain => "non_ip_disposal_gain"

def parseIncomeClass (s : String) : Option IncomeClass :=
  match s with
  | "business_profits" => some .businessProfits
  | "employment_services" => some .employmentServices
  | "interest" => some .interest
  | "dividend" => some .dividend
  | "ip_income" => some .ipIncome
  | "equity_disposal_gain" => some .equityDisposalGain
  | "ip_disposal_gain" => some .ipDisposalGain
  | "non_ip_disposal_gain" => some .nonIpDisposalGain
  | _ => none

inductive ForeignTopUpTaxKind where
  | none
  | foreignIir
  | foreignUtpr
  | foreignQdmttPe
  | foreignQdmttInvesteeDividend
  | foreignQdmttOther
  | foreignDmttNonQualified
  deriving Repr, DecidableEq

def ForeignTopUpTaxKind.toSlug : ForeignTopUpTaxKind → String
  | .none => "none"
  | .foreignIir => "foreign_iir"
  | .foreignUtpr => "foreign_utpr"
  | .foreignQdmttPe => "foreign_qdmtt_pe"
  | .foreignQdmttInvesteeDividend => "foreign_qdmtt_investee_dividend"
  | .foreignQdmttOther => "foreign_qdmtt_other"
  | .foreignDmttNonQualified => "foreign_dmtt_non_qualified"

def parseForeignTopUpTaxKind (s : String) : Option ForeignTopUpTaxKind :=
  match s with
  | "none" => some .none
  | "foreign_iir" => some .foreignIir
  | "foreign_utpr" => some .foreignUtpr
  | "foreign_qdmtt_pe" => some .foreignQdmttPe
  | "foreign_qdmtt_investee_dividend" => some .foreignQdmttInvesteeDividend
  | "foreign_qdmtt_other" => some .foreignQdmttOther
  | "foreign_dmtt_non_qualified" => some .foreignDmttNonQualified
  | _ => none

inductive AdjustmentDirection where
  | creditExcessiveReduced
  | creditInsufficientIncreased
  deriving Repr, DecidableEq

def AdjustmentDirection.toSlug : AdjustmentDirection → String
  | .creditExcessiveReduced => "credit_excessive_foreign_tax_reduced"
  | .creditInsufficientIncreased => "credit_insufficient_foreign_tax_increased"

def parseAdjustmentDirection (s : String) : Option AdjustmentDirection :=
  match s with
  | "credit_excessive_foreign_tax_reduced" => some .creditExcessiveReduced
  | "credit_insufficient_foreign_tax_increased" => some .creditInsufficientIncreased
  | _ => none

def pad2 (n : Nat) : String :=
  if n < 10 then s!"0{n}" else toString n

def yaLabel (yaStartYear : Nat) : String :=
  s!"{yaStartYear}/{pad2 ((yaStartYear + 1) % 100)}"

def yaEndDate (yaStartYear : Nat) : YMD :=
  { year := yaStartYear + 1, month := 3, day := 31 }

def addMonthsClamped (d : YMD) (months : Nat) : YMD :=
  let totalMonths := d.year * 12 + (d.month - 1) + months
  let ny := totalMonths / 12
  let nm := (totalMonths % 12) + 1
  let maxDay := daysInMonth ny nm
  let nd := if d.day > maxDay then maxDay else d.day
  { year := ny, month := nm, day := nd }

def isFsie2023Class : IncomeClass → Bool
  | .interest | .dividend | .ipIncome | .equityDisposalGain => true
  | _ => false

def isFsie2024AddedClass : IncomeClass → Bool
  | .ipDisposalGain | .nonIpDisposalGain => true
  | _ => false

def underlyingTaxEligible (cls : IncomeClass) (holdingBps : Nat) : Bool :=
  cls == .dividend && decide (holdingBps ≥ underlyingDividendHoldingBps)

def s50aaadDeniedReason
    (s50aaadInForce : Bool)
    (cls : IncomeClass)
    (holdingBps : Nat)
    (kind : ForeignTopUpTaxKind) : Option String :=
  if !s50aaadInForce then none
  else
    match kind with
    | .none => none
    | .foreignIir => some "s50aaad_foreign_iir_denied"
    | .foreignUtpr => some "s50aaad_foreign_utpr_denied"
    | .foreignDmttNonQualified => some "s50aaad_non_qualified_dmtt_denied"
    | .foreignQdmttPe => none
    | .foreignQdmttInvesteeDividend =>
      if cls == .dividend && decide (holdingBps ≥ underlyingDividendHoldingBps) then none
      else some "s50aaad_qdmtt_outside_pe_or_dividend"
    | .foreignQdmttOther => some "s50aaad_qdmtt_outside_pe_or_dividend"

structure CreditResult where
  regime : String
  s50aaadInForce : Bool
  creditEligible : Bool
  creditChannel : String
  creditDeniedReason : Option String
  underlyingEligible : Bool
  eligibleUnderlyingCents : Nat
  disallowedUnderlyingCents : Nat
  s50aaMinimizationApplied : Bool
  disallowedNonMinimizedCents : Nat
  claimableForeignTaxCents : Nat
  allowedTaxCreditCents : Nat
  uncreditedExcessForeignTaxCents : Nat
  netHkTaxPayableCents : Nat
  s50_5ExcessDeductibleCents : Nat
  s8_1acExemptionAvailable : Bool
  s16_1cDeductionAvailable : Bool
  s16_2jBlocksDeduction : Bool
  deriving Repr, DecidableEq

def creditBaseDenied
    (arrangement : ArrangementType)
    (incomeClass : IncomeClass)
    (incomeDate : YMD)
    (isHkResident : Bool)
    (dividendEquityHoldingBps : Nat)
    (topUpKind : ForeignTopUpTaxKind) : Option String :=
  let s50aaadInForce := decide (s50aaadMinTaxFyStartDate.toKey ≤ incomeDate.toKey)
  if !isHkResident then some "not_hk_resident"
  else
    match arrangement with
    | .cdtaS50 => s50aaadDeniedReason s50aaadInForce incomeClass dividendEquityHoldingBps topUpKind
    | .nonCdtaFsieS50aaa =>
      if isFsie2023Class incomeClass then
        if decide (fsieS50aaaStartDate.toKey ≤ incomeDate.toKey) then
          s50aaadDeniedReason s50aaadInForce incomeClass dividendEquityHoldingBps topUpKind
        else some "fsie_pre_2023_commencement"
      else if isFsie2024AddedClass incomeClass then
        if decide (fsieDisposal2024StartDate.toKey ≤ incomeDate.toKey) then
          s50aaadDeniedReason s50aaadInForce incomeClass dividendEquityHoldingBps topUpKind
        else some "fsie_non_equity_disposal_pre_2024"
      else some "fsie_income_class_not_in_scope"
    | .nonCdtaGeneral => some "no_cdta_or_fsie_credit_basis"

def evalCreditCap
    (arrangement : ArrangementType)
    (incomeClass : IncomeClass)
    (yaStartYear : Nat)
    (incomeDate : YMD)
    (isHkResident : Bool)
    (foreignTaxPaidCents : Nat)
    (underlyingForeignTaxCents : Nat)
    (dividendEquityHoldingBps : Nat)
    (minimizedForeignTaxCents? : Option Nat)
    (hkTaxAttributableCents : Nat)
    (topUpKind : ForeignTopUpTaxKind) : CreditResult :=
  let post2018 := decide (yaStartYear ≥ amendment2018YaStartYear)
  let s50aaadInForce := decide (s50aaadMinTaxFyStartDate.toKey ≤ incomeDate.toKey)
  let undElig := underlyingTaxEligible incomeClass dividendEquityHoldingBps
  let eligUnd := if undElig then underlyingForeignTaxCents else 0
  let disUnd := underlyingForeignTaxCents - eligUnd
  let capDirect :=
    match minimizedForeignTaxCents? with
    | some m => Nat.min foreignTaxPaidCents m
    | none => foreignTaxPaidCents
  let minApplied := decide (capDirect < foreignTaxPaidCents)
  let disMin := foreignTaxPaidCents - capDirect
  let claimable := capDirect + eligUnd
  let baseDenied := creditBaseDenied arrangement incomeClass incomeDate isHkResident dividendEquityHoldingBps topUpKind
  let creditElig := baseDenied.isNone
  let channel :=
    if !creditElig then "none"
    else
      match arrangement with
      | .cdtaS50 => "cdta_s50"
      | .nonCdtaFsieS50aaa => "unilateral_s50aaa_sch54"
      | .nonCdtaGeneral => "none"
  let regime :=
    match arrangement with
    | .cdtaS50 =>
      if post2018 then "cdta_s50_post_2018_exclusive" else "cdta_s50_legacy_pre_2018"
    | .nonCdtaFsieS50aaa =>
      if decide (fsieDisposal2024StartDate.toKey ≤ incomeDate.toKey) then
        "non_cdta_fsie_s50aaa_2024_expanded"
      else if decide (fsieS50aaaStartDate.toKey ≤ incomeDate.toKey) then
        "non_cdta_fsie_s50aaa_2023"
      else
        "non_cdta_fsie_pre_2023_no_s50aaa"
    | .nonCdtaGeneral => "non_cdta_no_credit_regime"
  let allowed := if creditElig then Nat.min claimable hkTaxAttributableCents else 0
  let excess := if creditElig then claimable - allowed else claimable
  let netHk := hkTaxAttributableCents - allowed
  let s50_5Ded := if creditElig && decide (allowed == hkTaxAttributableCents) && decide (excess > 0) then excess else 0
  let cdtaBlocksUnilateral := arrangement == .cdtaS50 && post2018 && creditElig
  let s8_1acAvail :=
    if incomeClass != .employmentServices then false
    else if arrangement == .cdtaS50 && post2018 && isHkResident then false
    else true
  let s16_1cAvail :=
    if incomeClass != .interest then false
    else if cdtaBlocksUnilateral then false
    else true
  let s16_2jBlocks := (incomeClass == .interest) && cdtaBlocksUnilateral
  {
    regime := regime
    s50aaadInForce := s50aaadInForce
    creditEligible := creditElig
    creditChannel := channel
    creditDeniedReason := baseDenied
    underlyingEligible := undElig
    eligibleUnderlyingCents := eligUnd
    disallowedUnderlyingCents := disUnd
    s50aaMinimizationApplied := minApplied
    disallowedNonMinimizedCents := disMin
    claimableForeignTaxCents := claimable
    allowedTaxCreditCents := allowed
    uncreditedExcessForeignTaxCents := excess
    netHkTaxPayableCents := netHk
    s50_5ExcessDeductibleCents := s50_5Ded
    s8_1acExemptionAvailable := s8_1acAvail
    s16_1cDeductionAvailable := s16_1cAvail
    s16_2jBlocksDeduction := s16_2jBlocks
  }

/-! ## Mode 1 Universal General-Property Theorems -/

theorem s50_credit_bounded_by_hk_and_foreign
    (arr : ArrangementType) (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind) :
    let r := evalCreditCap arr cls ya d res ft und hold minF? hk top
    r.allowedTaxCreditCents ≤ hk ∧ r.allowedTaxCreditCents ≤ r.claimableForeignTaxCents := by
  dsimp [evalCreditCap]
  by_cases hE : (creditBaseDenied arr cls d res hold top).isNone = true
  · simp only [hE, ite_true]
    exact ⟨Nat.min_le_right _ _, Nat.min_le_left _ _⟩
  · simp [hE]

theorem s50_hk_tax_conservation
    (arr : ArrangementType) (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind) :
    let r := evalCreditCap arr cls ya d res ft und hold minF? hk top
    r.allowedTaxCreditCents + r.netHkTaxPayableCents = hk := by
  dsimp [evalCreditCap]
  by_cases hE : (creditBaseDenied arr cls d res hold top).isNone = true
  · simp only [hE, ite_true]
    exact Nat.add_sub_of_le (Nat.min_le_right _ _)
  · simp [hE]

theorem s50_foreign_tax_conservation
    (arr : ArrangementType) (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind) :
    let r := evalCreditCap arr cls ya d res ft und hold minF? hk top
    r.allowedTaxCreditCents + r.uncreditedExcessForeignTaxCents +
      r.disallowedNonMinimizedCents + r.disallowedUnderlyingCents = ft + und := by
  dsimp [evalCreditCap]
  generalize hc : (match minF? with | some m => Nat.min ft m | none => ft) = c
  generalize hu : (if underlyingTaxEligible cls hold = true then und else 0) = u
  have hCapAdd : c + (ft - c) = ft := by
    rw [← hc]
    cases minF? with
    | none => simp
    | some m => exact Nat.add_sub_of_le (Nat.min_le_left ft m)
  have hUndAdd : u + (und - u) = und := by
    rw [← hu]
    by_cases hU : underlyingTaxEligible cls hold = true
    · simp [hU]
    · simp [hU]
  by_cases hE : (creditBaseDenied arr cls d res hold top).isNone = true
  · simp only [hE, ite_true]
    have hMinAdd : Nat.min (c + u) hk + ((c + u) - Nat.min (c + u) hk) = c + u :=
      Nat.add_sub_of_le (Nat.min_le_left _ _)
    omega
  · simp [hE]
    omega

theorem s50_non_resident_gets_zero_credit
    (arr : ArrangementType) (cls : IncomeClass) (ya : Nat) (d : YMD)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind) :
    let r := evalCreditCap arr cls ya d false ft und hold minF? hk top
    r.creditEligible = false ∧ r.allowedTaxCreditCents = 0 := by
  simp [evalCreditCap, creditBaseDenied]

theorem s50_non_cdta_general_gets_zero_credit
    (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind) :
    let r := evalCreditCap .nonCdtaGeneral cls ya d res ft und hold minF? hk top
    r.creditEligible = false ∧ r.allowedTaxCreditCents = 0 := by
  cases res <;> simp [evalCreditCap, creditBaseDenied]

theorem s50_cdta_post2018_blocks_s8_1ac_and_s16_1c
    (cls : IncomeClass) (ya : Nat) (d : YMD)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind)
    (hya : ya ≥ amendment2018YaStartYear)
    (hNoTopDeny : (s50aaadDeniedReason (decide (s50aaadMinTaxFyStartDate.toKey ≤ d.toKey)) cls hold top).isNone = true) :
    let r := evalCreditCap .cdtaS50 cls ya d true ft und hold minF? hk top
    r.s8_1acExemptionAvailable = false ∧
      r.s16_1cDeductionAvailable = false ∧
      (cls = .interest → r.s16_2jBlocksDeduction = true) := by
  have hyaDec : decide (ya ≥ amendment2018YaStartYear) = true := decide_eq_true hya
  cases cls <;> simp [evalCreditCap, creditBaseDenied, hyaDec, hNoTopDeny]

theorem s50aa_minimization_never_increases_credit
    (arr : ArrangementType) (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold m : Nat) (hk : Nat) (top : ForeignTopUpTaxKind) :
    (evalCreditCap arr cls ya d res ft und hold (some m) hk top).allowedTaxCreditCents ≤
      (evalCreditCap arr cls ya d res ft und hold none hk top).allowedTaxCreditCents := by
  dsimp [evalCreditCap]
  have hle : Nat.min ft m ≤ ft := Nat.min_le_left _ _
  by_cases hE : (creditBaseDenied arr cls d res hold top).isNone = true
  · simp only [hE, ite_true]
    have hAdd : Nat.min ft m + (if underlyingTaxEligible cls hold = true then und else 0) ≤
        ft + (if underlyingTaxEligible cls hold = true then und else 0) :=
      Nat.add_le_add_right hle _
    exact Nat.le_min.mpr ⟨Nat.le_trans (Nat.min_le_left _ _) hAdd, Nat.min_le_right _ _⟩
  · simp [hE]

theorem s50aaa_unilateral_requires_fsie_cutoff
    (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind)
    (hOut :
      (isFsie2023Class cls = true ∧ d.toKey < fsieS50aaaStartDate.toKey) ∨
      (isFsie2024AddedClass cls = true ∧ d.toKey < fsieDisposal2024StartDate.toKey) ∨
      (isFsie2023Class cls = false ∧ isFsie2024AddedClass cls = false)) :
    (evalCreditCap .nonCdtaFsieS50aaa cls ya d res ft und hold minF? hk top).allowedTaxCreditCents = 0 := by
  cases res
  · simp [evalCreditCap, creditBaseDenied]
  · rcases hOut with ⟨h23, hlt⟩ | ⟨h24, hlt⟩ | ⟨h23, h24⟩
    · have hnot : ¬ (fsieS50aaaStartDate.toKey ≤ d.toKey) := Nat.not_le_of_gt hlt
      simp [evalCreditCap, creditBaseDenied, h23, hnot]
    · have h23f : isFsie2023Class cls = false := by
        cases cls <;> simp [isFsie2023Class, isFsie2024AddedClass] at h24 ⊢
      have hnot : ¬ (fsieDisposal2024StartDate.toKey ≤ d.toKey) := Nat.not_le_of_gt hlt
      simp [evalCreditCap, creditBaseDenied, h23f, h24, hnot]
    · simp [evalCreditCap, creditBaseDenied, h23, h24]

theorem s50aaad_iir_utpr_denied_from_2025
    (arr : ArrangementType) (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind)
    (hInForce : s50aaadMinTaxFyStartDate.toKey ≤ d.toKey)
    (hKind : top = .foreignIir ∨ top = .foreignUtpr ∨ top = .foreignDmttNonQualified) :
    (evalCreditCap arr cls ya d res ft und hold minF? hk top).allowedTaxCreditCents = 0 := by
  have hDec : decide (s50aaadMinTaxFyStartDate.toKey ≤ d.toKey) = true := decide_eq_true hInForce
  have hDeny : ∀ (k : ForeignTopUpTaxKind),
      (k = .foreignIir ∨ k = .foreignUtpr ∨ k = .foreignDmttNonQualified) →
      (s50aaadDeniedReason true cls hold k).isNone = false := by
    intro k hknd
    rcases hknd with rfl | rfl | rfl <;> rfl
  have hd := hDeny top hKind
  have hBase : (creditBaseDenied arr cls d res hold top).isNone = false := by
    cases res
    · simp [creditBaseDenied]
    · cases arr
      · simp [creditBaseDenied, hDec, hd]
      · simp only [creditBaseDenied, Bool.not_true, Bool.false_eq_true, ite_false, hDec]
        cases isFsie2023Class cls
        · cases isFsie2024AddedClass cls
          · rfl
          · by_cases h24 : fsieDisposal2024StartDate.toKey ≤ d.toKey
            · simp [h24, hd]
            · simp [h24]
        · by_cases h23 : fsieS50aaaStartDate.toKey ≤ d.toKey
          · simp [h23, hd]
          · simp [h23]
      · simp [creditBaseDenied]
  simp [evalCreditCap, hBase]

theorem s50_credit_monotone_in_hk_tax
    (arr : ArrangementType) (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold : Nat) (minF? : Option Nat) (hk1 hk2 : Nat) (top : ForeignTopUpTaxKind)
    (hle : hk1 ≤ hk2) :
    (evalCreditCap arr cls ya d res ft und hold minF? hk1 top).allowedTaxCreditCents ≤
      (evalCreditCap arr cls ya d res ft und hold minF? hk2 top).allowedTaxCreditCents := by
  dsimp [evalCreditCap]
  by_cases hE : (creditBaseDenied arr cls d res hold top).isNone = true
  · simp only [hE, ite_true]
    exact Nat.le_min.mpr ⟨Nat.min_le_left _ _, Nat.le_trans (Nat.min_le_right _ _) hle⟩
  · simp [hE]

theorem s50_underlying_requires_dividend_and_10pct
    (arr : ArrangementType) (cls : IncomeClass) (ya : Nat) (d : YMD) (res : Bool)
    (ft und hold : Nat) (minF? : Option Nat) (hk : Nat) (top : ForeignTopUpTaxKind)
    (hPos : (evalCreditCap arr cls ya d res ft und hold minF? hk top).eligibleUnderlyingCents > 0) :
    cls = .dividend ∧ hold ≥ underlyingDividendHoldingBps := by
  dsimp [evalCreditCap] at hPos
  by_cases hU : underlyingTaxEligible cls hold = true
  · cases cls <;> simp [underlyingTaxEligible] at hU
    exact ⟨rfl, hU⟩
  · simp [hU] at hPos

/-! ## Mode 2: s. 50(9) Claim Window (2y Legacy vs 6y / 6m Post-2018/19) -/

structure ClaimWindowResult where
  regime : String
  statutoryYearsPostYa : Nat
  primaryDeadline : YMD
  extensionApplies : Bool
  secondary6mDeadline : Option YMD
  effectiveDeadline : YMD
  deadlineRuleUsed : String
  claimTimely : Bool
  daysRemaining : Nat
  daysOverdue : Nat
  deriving Repr, DecidableEq

def evalClaimWindow (yaStartYear : Nat) (noticeDate? : Option YMD) (claimDate : YMD) : ClaimWindowResult :=
  let post2018 := decide (yaStartYear ≥ amendment2018YaStartYear)
  let years := if post2018 then currentClaimYearsPostYa else legacyClaimYearsPostYa
  let primary : YMD := { year := yaStartYear + 1 + years, month := 3, day := 31 }
  let sec? : Option YMD :=
    if post2018 then noticeDate?.map (fun nd => addMonthsClamped nd currentClaimMonthsPostNotice)
    else none
  let (eff, ruleUsed) : YMD × String :=
    match sec? with
    | some sd =>
      if decide (primary.toKey < sd.toKey) then (sd, "secondary_6m_post_notice")
      else (primary, "primary_6y_post_ya")
    | none =>
      (primary, if post2018 then "primary_6y_post_ya" else "primary_2y_post_ya")
  let effDay := toDayNum eff
  let claimDay := toDayNum claimDate
  let timely := decide (claimDate.toKey ≤ eff.toKey)
  let dRem := if claimDay ≤ effDay then effDay - claimDay else 0
  let dOver := if effDay < claimDay then claimDay - effDay else 0
  {
    regime := if post2018 then "post_2018_6y_or_6m_s50_9" else "legacy_2y_s50_9"
    statutoryYearsPostYa := years
    primaryDeadline := primary
    extensionApplies := sec?.isSome
    secondary6mDeadline := sec?
    effectiveDeadline := eff
    deadlineRuleUsed := ruleUsed
    claimTimely := timely
    daysRemaining := dRem
    daysOverdue := dOver
  }

/-! ## Mode 2 Universal General-Property Theorems -/

theorem s50_9_six_year_strictly_after_two_year (ya : Nat) :
    let d2 : YMD := { year := ya + 1 + legacyClaimYearsPostYa, month := 3, day := 31 }
    let d6 : YMD := { year := ya + 1 + currentClaimYearsPostYa, month := 3, day := 31 }
    d2.toKey < d6.toKey := by
  dsimp [YMD.toKey, legacyClaimYearsPostYa, currentClaimYearsPostYa]
  omega

theorem s50_9_effective_ge_primary (ya : Nat) (notice? : Option YMD) (claimDate : YMD) :
    let r := evalClaimWindow ya notice? claimDate
    r.primaryDeadline.toKey ≤ r.effectiveDeadline.toKey := by
  dsimp [evalClaimWindow]
  by_cases hPost : ya ≥ amendment2018YaStartYear
  · have hDec : decide (ya ≥ amendment2018YaStartYear) = true := decide_eq_true hPost
    simp only [hDec, ite_true]
    cases notice? with
    | none => exact Nat.le_refl _
    | some nd =>
      simp only [Option.map_some]
      by_cases hLt : ({ year := ya + 1 + currentClaimYearsPostYa, month := 3, day := 31 : YMD }).toKey <
          (addMonthsClamped nd currentClaimMonthsPostNotice).toKey
      · have hLtDec : decide (({ year := ya + 1 + currentClaimYearsPostYa, month := 3, day := 31 : YMD }).toKey <
            (addMonthsClamped nd currentClaimMonthsPostNotice).toKey) = true := decide_eq_true hLt
        simp only [hLtDec, ite_true]
        exact Nat.le_of_lt hLt
      · have hLtDec : decide (({ year := ya + 1 + currentClaimYearsPostYa, month := 3, day := 31 : YMD }).toKey <
            (addMonthsClamped nd currentClaimMonthsPostNotice).toKey) = false := decide_eq_false hLt
        simp only [hLtDec, Bool.false_eq_true, ite_false]
        exact Nat.le_refl _
  · have hDec : decide (ya ≥ amendment2018YaStartYear) = false := decide_eq_false hPost
    simp only [hDec, Bool.false_eq_true, ite_false]
    exact Nat.le_refl _

theorem s50_9_effective_ge_notice_6m (ya : Nat) (nd claimDate : YMD) (hya : ya ≥ amendment2018YaStartYear) :
    let r := evalClaimWindow ya (some nd) claimDate
    (addMonthsClamped nd currentClaimMonthsPostNotice).toKey ≤ r.effectiveDeadline.toKey := by
  have hDec : decide (ya ≥ amendment2018YaStartYear) = true := decide_eq_true hya
  simp only [evalClaimWindow, hDec, ite_true, Option.map_some]
  split
  · exact Nat.le_refl _
  · rename_i hnot
    exact Nat.le_of_not_gt (fun h => hnot (decide_eq_true h))

theorem s50_9_timely_iff_le_deadline (ya : Nat) (notice? : Option YMD) (claimDate : YMD) :
    let r := evalClaimWindow ya notice? claimDate
    r.claimTimely = true ↔ claimDate.toKey ≤ r.effectiveDeadline.toKey := by
  simp [evalClaimWindow]

theorem s50_9_days_remaining_overdue_partition (ya : Nat) (notice? : Option YMD) (claimDate : YMD) :
    let r := evalClaimWindow ya notice? claimDate
    r.daysRemaining = 0 ∨ r.daysOverdue = 0 := by
  dsimp [evalClaimWindow]
  set_option pp.all false in
  exact (by
    generalize hEff :
      (match
        if decide (ya ≥ amendment2018YaStartYear) = true then
          Option.map (fun nd => addMonthsClamped nd currentClaimMonthsPostNotice) notice?
        else none with
      | some sd =>
        if decide ({ year := ya + 1 + if decide (ya ≥ amendment2018YaStartYear) = true then currentClaimYearsPostYa else legacyClaimYearsPostYa, month := 3, day := 31 : YMD }.toKey < sd.toKey) = true then
          (sd, "secondary_6m_post_notice")
        else
          ({ year := ya + 1 + if decide (ya ≥ amendment2018YaStartYear) = true then currentClaimYearsPostYa else legacyClaimYearsPostYa, month := 3, day := 31 }, "primary_6y_post_ya")
      | none =>
        ({ year := ya + 1 + if decide (ya ≥ amendment2018YaStartYear) = true then currentClaimYearsPostYa else legacyClaimYearsPostYa, month := 3, day := 31 },
          if decide (ya ≥ amendment2018YaStartYear) = true then "primary_6y_post_ya" else "primary_2y_post_ya")).fst = eff
    by_cases h : toDayNum claimDate ≤ toDayNum eff
    · right; have hn : ¬ (toDayNum eff < toDayNum claimDate) := Nat.not_lt_of_ge h; simp [hn]
    · left; simp [h])

theorem s50_9_legacy_ignores_notice_extension (ya : Nat) (nd claimDate : YMD) (hya : ya < amendment2018YaStartYear) :
    let r := evalClaimWindow ya (some nd) claimDate
    r.extensionApplies = false ∧
      r.secondary6mDeadline = none ∧
      r.statutoryYearsPostYa = legacyClaimYearsPostYa ∧
      r.effectiveDeadline = r.primaryDeadline := by
  have hDec : decide (ya ≥ amendment2018YaStartYear) = false := decide_eq_false (Nat.not_le_of_gt hya)
  simp [evalClaimWindow, hDec]

/-! ## Mode 3: s. 50(10) 2y Adjustment Window & s. 50AA(5) 3m Notice -/

structure AdjustmentResult where
  regime : String
  s50_10Deadline : YMD
  s50_10WithinWindow : Bool
  s50_10DaysRemaining : Nat
  s50_10DaysOverdue : Nat
  s50aa_5NoticeRequired : Bool
  s50aa_5NoticeDeadline : Option YMD
  s50aa_5NoticeTimely : Option Bool
  s50aa_5DaysRemaining : Nat
  s50aa_5DaysOverdue : Nat
  s50aa_5PreGazetteTransitionNote : Bool
  s80_2gOffenceRisk : Bool
  s80_2gMaxFineCents : Nat
  s82a_1aMaxAdditionalTaxCents : Nat
  deriving Repr, DecidableEq

def evalAdjustment
    (direction : AdjustmentDirection)
    (yaStartYear : Nat)
    (adjustmentDate : YMD)
    (actionDate : YMD)
    (excessReliefCents : Nat)
    (hasReasonableExcuse : Bool) : AdjustmentResult :=
  let post2018 := decide (yaStartYear ≥ amendment2018YaStartYear)
  let actDay := toDayNum actionDate
  let d10 := addMonthsClamped adjustmentDate s50_10AdjustmentMonths
  let d10Day := toDayNum d10
  let in10 := decide (actionDate.toKey ≤ d10.toKey)
  let rem10 := if actDay ≤ d10Day then d10Day - actDay else 0
  let over10 := if d10Day < actDay then actDay - d10Day else 0
  let noticeReq := (direction == .creditExcessiveReduced) && post2018
  let d5? : Option YMD := if noticeReq then some (addMonthsClamped adjustmentDate s50aa_5ExcessiveNoticeMonths) else none
  let timely5? : Option Bool := d5?.map (fun d5 => decide (actionDate.toKey ≤ d5.toKey))
  let (rem5, over5) :=
    match d5? with
    | some d5 =>
      let d5Day := toDayNum d5
      (if actDay ≤ d5Day then d5Day - actDay else 0, if d5Day < actDay then actDay - d5Day else 0)
    | none => (0, 0)
  let preGazette := noticeReq && decide (adjustmentDate.toKey < ord27_2018GazetteDate.toKey)
  let offenceRisk :=
    match timely5? with
    | some false => !hasReasonableExcuse
    | _ => false
  let fine := if offenceRisk then s80_2gMaxFineCents else 0
  let addTax := if offenceRisk then excessReliefCents else 0
  let regime :=
    if noticeReq then "s50_10_plus_s50aa_5_post_2018"
    else "s50_10_adjustment_only"
  {
    regime := regime
    s50_10Deadline := d10
    s50_10WithinWindow := in10
    s50_10DaysRemaining := rem10
    s50_10DaysOverdue := over10
    s50aa_5NoticeRequired := noticeReq
    s50aa_5NoticeDeadline := d5?
    s50aa_5NoticeTimely := timely5?
    s50aa_5DaysRemaining := rem5
    s50aa_5DaysOverdue := over5
    s50aa_5PreGazetteTransitionNote := preGazette
    s80_2gOffenceRisk := offenceRisk
    s80_2gMaxFineCents := fine
    s82a_1aMaxAdditionalTaxCents := addTax
  }

/-! ## Mode 3 Universal General-Property Theorems -/

theorem s50_10_within_window_iff_le_deadline
    (dir : AdjustmentDirection) (ya : Nat) (adj act : YMD) (ex : Nat) (exc : Bool) :
    let r := evalAdjustment dir ya adj act ex exc
    r.s50_10WithinWindow = true ↔ act.toKey ≤ r.s50_10Deadline.toKey := by
  simp [evalAdjustment]

theorem s50_10_days_remaining_overdue_partition
    (dir : AdjustmentDirection) (ya : Nat) (adj act : YMD) (ex : Nat) (exc : Bool) :
    let r := evalAdjustment dir ya adj act ex exc
    r.s50_10DaysRemaining = 0 ∨ r.s50_10DaysOverdue = 0 := by
  dsimp [evalAdjustment]
  by_cases h : toDayNum act ≤ toDayNum (addMonthsClamped adj s50_10AdjustmentMonths)
  · right; have hn := Nat.not_lt_of_ge h; simp [hn]
  · left; simp [h]

theorem s50aa_5_notice_only_when_excessive_and_post2018
    (dir : AdjustmentDirection) (ya : Nat) (adj act : YMD) (ex : Nat) (exc : Bool) :
    let r := evalAdjustment dir ya adj act ex exc
    r.s50aa_5NoticeRequired = true ↔ (dir = .creditExcessiveReduced ∧ ya ≥ amendment2018YaStartYear) := by
  cases dir <;> simp [evalAdjustment]

private theorem key_le_of_year_lt {y1 m1 d1 y2 m2 d2 : Nat}
    (hy : y1 + 1 ≤ y2) (hm : m1 ≤ 12) (hd : d1 ≤ 31) :
    y1 * 10000 + m1 * 100 + d1 ≤ y2 * 10000 + m2 * 100 + d2 := by
  have hmul : y1 * 10000 + 10000 ≤ y2 * 10000 := by
    simpa [Nat.add_mul] using Nat.mul_le_mul_right 10000 hy
  have hlow : m1 * 100 + d1 ≤ 10000 := by
    have hm' : m1 * 100 ≤ 1200 := Nat.mul_le_mul_right 100 hm
    exact Nat.le_trans (Nat.add_le_add hm' hd) (by decide)
  calc
    y1 * 10000 + m1 * 100 + d1 = y1 * 10000 + (m1 * 100 + d1) := Nat.add_assoc _ _ _
    _ ≤ y1 * 10000 + 10000 := Nat.add_le_add_left hlow _
    _ ≤ y2 * 10000 := hmul
    _ ≤ y2 * 10000 + (m2 * 100 + d2) := Nat.le_add_right _ _
    _ = y2 * 10000 + m2 * 100 + d2 := (Nat.add_assoc _ _ _).symm

private theorem daysInMonth_le_31 (y m : Nat) (hm : 1 ≤ m ∧ m ≤ 12) : daysInMonth y m ≤ 31 := by
  have hcase : m = 1 ∨ m = 2 ∨ m = 3 ∨ m = 4 ∨ m = 5 ∨ m = 6 ∨
               m = 7 ∨ m = 8 ∨ m = 9 ∨ m = 10 ∨ m = 11 ∨ m = 12 := by omega
  rcases hcase with h | h | h | h | h | h | h | h | h | h | h | h <;>
    simp [daysInMonth, h]
  cases isLeapYear y <;> decide

private theorem addMonthsClamped_3_le_24 (d : YMD) :
    (addMonthsClamped d 3).toKey ≤ (addMonthsClamped d 24).toKey := by
  dsimp [addMonthsClamped, YMD.toKey]
  have hym : (d.year * 12 + (d.month - 1) + 3) / 12 + 1 ≤ (d.year * 12 + (d.month - 1) + 24) / 12 := by
    omega
  have hm1_range :
      1 ≤ (d.year * 12 + (d.month - 1) + 3) % 12 + 1 ∧
      (d.year * 12 + (d.month - 1) + 3) % 12 + 1 ≤ 12 := by omega
  have hdays1 := daysInMonth_le_31
    ((d.year * 12 + (d.month - 1) + 3) / 12)
    ((d.year * 12 + (d.month - 1) + 3) % 12 + 1)
    hm1_range
  have hd1 :
      (if d.day > daysInMonth ((d.year * 12 + (d.month - 1) + 3) / 12) ((d.year * 12 + (d.month - 1) + 3) % 12 + 1)
       then daysInMonth ((d.year * 12 + (d.month - 1) + 3) / 12) ((d.year * 12 + (d.month - 1) + 3) % 12 + 1)
       else d.day) ≤ 31 := by
    split <;> omega
  exact key_le_of_year_lt hym hm1_range.2 hd1

theorem s50aa_5_notice_deadline_le_s50_10_deadline (d : YMD) :
    (addMonthsClamped d s50aa_5ExcessiveNoticeMonths).toKey ≤
      (addMonthsClamped d s50_10AdjustmentMonths).toKey :=
  addMonthsClamped_3_le_24 d

theorem s80_2g_offence_iff_overdue_unexcused
    (dir : AdjustmentDirection) (ya : Nat) (adj act : YMD) (ex : Nat) (exc : Bool) :
    let r := evalAdjustment dir ya adj act ex exc
    r.s80_2gOffenceRisk = true ↔
      (r.s50aa_5NoticeTimely = some false ∧ exc = false) := by
  dsimp [evalAdjustment]
  cases h : (if ((dir == .creditExcessiveReduced) && decide (ya ≥ amendment2018YaStartYear)) = true then
      some (addMonthsClamped adj s50aa_5ExcessiveNoticeMonths) else none) with
  | none => simp
  | some d5 =>
    dsimp [Option.map]
    cases ht : decide (act.toKey ≤ d5.toKey) <;> cases exc <;> simp

theorem s80_2g_and_s82a_zero_when_reasonable_excuse
    (dir : AdjustmentDirection) (ya : Nat) (adj act : YMD) (ex : Nat) :
    let r := evalAdjustment dir ya adj act ex true
    r.s80_2gOffenceRisk = false ∧ r.s80_2gMaxFineCents = 0 ∧ r.s82a_1aMaxAdditionalTaxCents = 0 := by
  dsimp [evalAdjustment]
  cases h : (if ((dir == .creditExcessiveReduced) && decide (ya ≥ amendment2018YaStartYear)) = true then
      some (addMonthsClamped adj s50aa_5ExcessiveNoticeMonths) else none) with
  | none => simp
  | some d5 =>
    dsimp [Option.map]
    by_cases hd : act.toKey ≤ d5.toKey <;> simp [hd]

/-! ## Strict CLI Parsers & JSON Formatting -/

def jNull : String := "null"

def jOptStr (o : Option String) : String :=
  match o with
  | some s => jStr s
  | none => jNull

def jOptBool (o : Option Bool) : String :=
  match o with
  | some b => jBool b
  | none => jNull

def parseISOStrict (s : String) : Option YMD :=
  if s.length != 10 then none
  else
    match s.toList with
    | [y1, y2, y3, y4, '-', m1, m2, '-', d1, d2] =>
      if [y1, y2, y3, y4, m1, m2, d1, d2].all Char.isDigit then parseISO s
      else none
    | _ => none

def parseOptISOStrict (s : String) : Except String (Option YMD) :=
  if s.isEmpty then .ok none
  else
    match parseISOStrict s with
    | some d => .ok (some d)
    | none => .error s!"Invalid ISO date: {s}"

def parseNatStrict (s : String) : Option Nat :=
  if s.isEmpty then none
  else if s.toList.all Char.isDigit then s.toNat?
  else none

def parseNatBounded (s : String) (lo hi : Nat) (label : String) : Except String Nat :=
  match parseNatStrict s with
  | some n =>
    if n ≥ lo && n ≤ hi then .ok n
    else .error s!"Field {label} out of range ({lo}..{hi}): {s}"
  | none => .error s!"Invalid integer for {label}: {s}"

def parseOptNatBounded (s : String) (lo hi : Nat) (label : String) : Except String (Option Nat) :=
  if s.isEmpty then .ok none
  else
    match parseNatBounded s lo hi label with
    | .ok n => .ok (some n)
    | .error e => .error e

def parseBoolStrict (s : String) (label : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"Invalid boolean for {label}: {s}"

def creditSectionRefs (arr : ArrangementType) (post2018 : Bool) (top : ForeignTopUpTaxKind) (s50aaadOn : Bool) : List String :=
  let base :=
    match arr with
    | .cdtaS50 =>
      if post2018 then
        ["Cap. 112 s. 49", "Cap. 112 s. 50(1)/(2)/(4)/(5)", "Cap. 112 s. 50AA(2)", "Cap. 112 s. 8(1A)(c)", "Cap. 112 s. 16(2J)"]
      else
        ["Cap. 112 s. 49", "Cap. 112 s. 50(1)/(2)/(4)/(5)", "Cap. 112 s. 8(1A)(c)", "Cap. 112 s. 16(1)(c)"]
    | .nonCdtaFsieS50aaa =>
      ["Cap. 112 s. 50AAA", "Cap. 112 Sch. 54", "Cap. 112 s. 15H", "Cap. 112 s. 50(4)/(5)"]
    | .nonCdtaGeneral =>
      ["Cap. 112 s. 50", "Cap. 112 s. 8(1A)(c)", "Cap. 112 s. 16(1)(c)"]
  if s50aaadOn && top != .none then base ++ ["Cap. 112 s. 50AAAD"] else base

def evalMode1Cli (rest : List String) : Except String String :=
  match rest with
  | [arrS, clsS, yaS, incDateS, resS, ftS, undS, holdS, minS, hkS, topS] => do
    let arr ← match parseArrangementType arrS with
      | some a => .ok a
      | none => .error s!"Invalid arrangement_type: {arrS}"
    let cls ← match parseIncomeClass clsS with
      | some c => .ok c
      | none => .error s!"Invalid income_class: {clsS}"
    let ya ← parseNatBounded yaS minSupportedYear maxSupportedYear "ya_start_year"
    let incDate ← match parseISOStrict incDateS with
      | some d => .ok d
      | none => .error s!"Invalid income_date: {incDateS}"
    let isRes ← parseBoolStrict resS "is_hk_resident"
    let ft ← parseNatBounded ftS 0 maxAmountCentsBound "foreign_tax_paid_cents"
    let und ← parseNatBounded undS 0 maxAmountCentsBound "underlying_foreign_tax_cents"
    let hold ← parseNatBounded holdS 0 bpsDenominator "dividend_equity_holding_bps"
    let minF? ← parseOptNatBounded minS 0 maxAmountCentsBound "minimized_foreign_tax_cents"
    let hk ← parseNatBounded hkS 0 maxAmountCentsBound "hk_tax_attributable_cents"
    let top ← match parseForeignTopUpTaxKind topS with
      | some t => .ok t
      | none => .error s!"Invalid foreign_top_up_tax_kind: {topS}"
    let r := evalCreditCap arr cls ya incDate isRes ft und hold minF? hk top
    let refs := creditSectionRefs arr (decide (ya ≥ amendment2018YaStartYear)) top r.s50aaadInForce
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr cap112S50RuleId),
      ("mode", jStr EvalMode.creditCapAndDeduction.toSlug),
      ("ya_start_year", jNat ya),
      ("ya_label", jStr (yaLabel ya)),
      ("ya_end_date", jStr (yaEndDate ya).toISO),
      ("regime", jStr r.regime),
      ("arrangement_type", jStr arr.toSlug),
      ("income_class", jStr cls.toSlug),
      ("income_date", jStr incDate.toISO),
      ("is_hk_resident", jBool isRes),
      ("foreign_top_up_tax_kind", jStr top.toSlug),
      ("s50aaad_in_force", jBool r.s50aaadInForce),
      ("credit_eligible", jBool r.creditEligible),
      ("credit_channel", jStr r.creditChannel),
      ("credit_denied_reason", jOptStr r.creditDeniedReason),
      ("underlying_tax_eligible", jBool r.underlyingEligible),
      ("eligible_underlying_cents", jNat r.eligibleUnderlyingCents),
      ("disallowed_underlying_tax_cents", jNat r.disallowedUnderlyingCents),
      ("s50aa_minimization_applied", jBool r.s50aaMinimizationApplied),
      ("disallowed_non_minimized_cents", jNat r.disallowedNonMinimizedCents),
      ("foreign_tax_paid_cents", jNat ft),
      ("underlying_foreign_tax_cents", jNat und),
      ("claimable_foreign_tax_cents", jNat r.claimableForeignTaxCents),
      ("hk_tax_attributable_cents", jNat hk),
      ("allowed_tax_credit_cents", jNat r.allowedTaxCreditCents),
      ("uncredited_excess_foreign_tax_cents", jNat r.uncreditedExcessForeignTaxCents),
      ("net_hk_tax_payable_cents", jNat r.netHkTaxPayableCents),
      ("s50_5_excess_deductible_against_income_cents", jNat r.s50_5ExcessDeductibleCents),
      ("credit_carryforward_allowed", jBool false),
      ("cash_refund_of_excess_allowed", jBool false),
      ("s8_1a_c_exemption_available", jBool r.s8_1acExemptionAvailable),
      ("s16_1c_deduction_available", jBool r.s16_1cDeductionAvailable),
      ("s16_2j_blocks_deduction", jBool r.s16_2jBlocksDeduction),
      ("section_references", jArr (refs.map jStr)),
      ("verification_tier", jStr cap112S50VerificationTier),
      ("lean_theorems", jArr (mode1Theorems.map jStr))
    ]
  | _ => .error "Expected 11 arguments for credit_cap_and_deduction"

def evalMode2Cli (rest : List String) : Except String String :=
  match rest with
  | [arrS, yaS, noticeS, claimS] => do
    let arr ← match parseArrangementType arrS with
      | some a =>
        match a with
        | .nonCdtaGeneral => .error "claim_window_s50_9 supports cdta_s50 or non_cdta_fsie_s50aaa"
        | _ => .ok a
      | none => .error s!"Invalid arrangement_type: {arrS}"
    let ya ← parseNatBounded yaS minSupportedYear maxSupportedYear "ya_start_year"
    let notice? ← parseOptISOStrict noticeS
    let claimDate ← match parseISOStrict claimS with
      | some d => .ok d
      | none => .error s!"Invalid claim_date: {claimS}"
    let r := evalClaimWindow ya notice? claimDate
    let refs :=
      match arr with
      | .cdtaS50 => ["Cap. 112 s. 50(9)", "Ord. No. 27 of 2018"]
      | _ => ["Cap. 112 s. 50(9)", "Cap. 112 s. 50AAA", "Cap. 112 Sch. 54"]
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr cap112S50RuleId),
      ("mode", jStr EvalMode.claimWindowS50_9.toSlug),
      ("ya_start_year", jNat ya),
      ("ya_label", jStr (yaLabel ya)),
      ("ya_end_date", jStr (yaEndDate ya).toISO),
      ("regime", jStr r.regime),
      ("arrangement_type", jStr arr.toSlug),
      ("hk_assessment_notice_date", jOptStr (notice?.map YMD.toISO)),
      ("claim_date", jStr claimDate.toISO),
      ("statutory_years_post_ya", jNat r.statutoryYearsPostYa),
      ("primary_deadline", jStr r.primaryDeadline.toISO),
      ("assessment_notice_extension_applies", jBool r.extensionApplies),
      ("secondary_6m_deadline", jOptStr (r.secondary6mDeadline.map YMD.toISO)),
      ("effective_deadline", jStr r.effectiveDeadline.toISO),
      ("deadline_rule_used", jStr r.deadlineRuleUsed),
      ("claim_timely", jBool r.claimTimely),
      ("days_remaining_to_claim", jNat r.daysRemaining),
      ("days_overdue_to_claim", jNat r.daysOverdue),
      ("section_references", jArr (refs.map jStr)),
      ("verification_tier", jStr cap112S50VerificationTier),
      ("lean_theorems", jArr (mode2Theorems.map jStr))
    ]
  | _ => .error "Expected 4 arguments for claim_window_s50_9"

def evalMode3Cli (rest : List String) : Except String String :=
  match rest with
  | [dirS, yaS, adjS, actS, exS, excS] => do
    let dir ← match parseAdjustmentDirection dirS with
      | some d => .ok d
      | none => .error s!"Invalid adjustment_direction: {dirS}"
    let ya ← parseNatBounded yaS minSupportedYear maxSupportedYear "ya_start_year"
    let adjDate ← match parseISOStrict adjS with
      | some d => .ok d
      | none => .error s!"Invalid adjustment_date: {adjS}"
    let actDate ← match parseISOStrict actS with
      | some d => .ok d
      | none => .error s!"Invalid action_date: {actS}"
    let ex ← parseNatBounded exS 0 maxAmountCentsBound "excess_relief_cents"
    let exc ← parseBoolStrict excS "has_reasonable_excuse"
    let r := evalAdjustment dir ya adjDate actDate ex exc
    let refs :=
      if r.s50aa_5NoticeRequired then
        ["Cap. 112 s. 50(10)", "Cap. 112 s. 50AA(5)", "Cap. 112 s. 80(2G)", "Cap. 112 s. 82A(1A)", "Cap. 221 Sch. 8"]
      else
        ["Cap. 112 s. 50(10)"]
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr cap112S50RuleId),
      ("mode", jStr EvalMode.foreignTaxAdjustment.toSlug),
      ("ya_start_year", jNat ya),
      ("ya_label", jStr (yaLabel ya)),
      ("ya_end_date", jStr (yaEndDate ya).toISO),
      ("regime", jStr r.regime),
      ("adjustment_direction", jStr dir.toSlug),
      ("adjustment_date", jStr adjDate.toISO),
      ("action_date", jStr actDate.toISO),
      ("excess_relief_cents", jNat ex),
      ("has_reasonable_excuse", jBool exc),
      ("s50_10_deadline", jStr r.s50_10Deadline.toISO),
      ("s50_10_within_window", jBool r.s50_10WithinWindow),
      ("s50_10_days_remaining", jNat r.s50_10DaysRemaining),
      ("s50_10_days_overdue", jNat r.s50_10DaysOverdue),
      ("s50aa_5_notice_required", jBool r.s50aa_5NoticeRequired),
      ("s50aa_5_notice_deadline", jOptStr (r.s50aa_5NoticeDeadline.map YMD.toISO)),
      ("s50aa_5_notice_timely", jOptBool r.s50aa_5NoticeTimely),
      ("s50aa_5_days_remaining", jNat r.s50aa_5DaysRemaining),
      ("s50aa_5_days_overdue", jNat r.s50aa_5DaysOverdue),
      ("s50aa_5_pre_gazette_transition_note", jBool r.s50aa_5PreGazetteTransitionNote),
      ("s80_2g_offence_risk", jBool r.s80_2gOffenceRisk),
      ("s80_2g_max_fine_cents", jNat r.s80_2gMaxFineCents),
      ("s82a_1a_max_additional_tax_cents", jNat r.s82a_1aMaxAdditionalTaxCents),
      ("section_references", jArr (refs.map jStr)),
      ("verification_tier", jStr cap112S50VerificationTier),
      ("lean_theorems", jArr (mode3Theorems.map jStr))
    ]
  | _ => .error "Expected 6 arguments for foreign_tax_adjustment_s50_10_s50aa_5"

def evalCap112S50Cli (args : List String) : Except String String :=
  match args with
  | modeS :: rest =>
    match parseEvalMode modeS with
    | some .creditCapAndDeduction => evalMode1Cli rest
    | some .claimWindowS50_9 => evalMode2Cli rest
    | some .foreignTaxAdjustment => evalMode3Cli rest
    | none => .error s!"Invalid mode: {modeS}"
  | [] => .error "Missing mode argument"

def runCap112S50Cli (args : List String) : IO UInt32 := do
  match evalCap112S50Cli args with
  | .ok out =>
    IO.println out
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap112-double-tax-credit", runCap112S50Cli)
]

end HKRules.Rules.IRD.DoubleTaxCreditS50
