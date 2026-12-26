/-
  HKRules.Rules.Commercial.TradeDescriptions
  Clean-room formalization of the Hong Kong Trade Descriptions Ordinance (Cap. 362):
  - Effective-date routing: 1981-04-01 ordinance commencement (s. 7 goods only) and
    2013-07-19 fair trading amendments (s. 7A services, ss. 13E-13I unfair trade
    practices, s. 36 civil action for damages)
  - Schedule 3 exempt persons (acting in professional capacity: exempt from s. 7A and
    ss. 13E-13I only, NOT s. 7 goods)
  - s. 2(4) immovable property carve-out (distinct from Schedule 4)
  - Schedule 4 excluded financial products (Cap. 41, Cap. 155, Cap. 485, Cap. 571)
  - s. 16E concurrent jurisdiction regulator routing (OFCA_CA for Cap. 106/562 telecom
    and broadcasting licensees directly providing those services; CED otherwise)
  - s. 19 dual prosecution limitation: min(offence + 3y, discovery + 1y) with Feb 29 clamping
  - s. 18 penalty ceilings (indictment HK$500k / 60m vs summary HK$100k / 24m)
  - s. 30L/30M/30N civil compliance undertaking bar (SJ-consented s. 30L undertaking
    not withdrawn under s. 30N bars investigation/prosecution under s. 30M)
  - s. 36 civil damages availability, contracting-out voidness, 6-year limitation,
    and monetary forum hint routed by 2018-12-03 Judiciary revision (Cap. 338/336):
    pre-2018-12-03 SCT <= HK$50k / DC <= HK$1M; from 2018-12-03 SCT <= HK$75k / DC <= HK$3M
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.Commercial.TradeDescriptions

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-! ## Statutory Constants -/

def ordinanceFrom : YMD := { year := 1981, month := 4, day := 1 }
def fairTradingCutoff : YMD := { year := 2013, month := 7, day := 19 }
def civilForum2018Cutoff : YMD := { year := 2018, month := 12, day := 3 }
def lastAllowedDate : YMD := { year := 2099, month := 12, day := 31 }

def indictmentMaxFineCents : Nat := 50000000
def indictmentMaxImprisonmentMonths : Nat := 60
def summaryMaxFineCents : Nat := 10000000
def summaryMaxImprisonmentMonths : Nat := 24

def s19OffenceYears : Nat := 3
def s19DiscoveryYears : Nat := 1
def s36LimitationYears : Nat := 6

def pre2018SctMaxCents : Nat := 5000000
def pre2018DcMaxCents : Nat := 100000000
def sctMaxCents : Nat := 7500000
def dcMaxCents : Nat := 300000000
def maxLossCents : Nat := 10000000000000

def ruleId : String := "cap362.tdo.penalties_enforcement"

def leanTheorems : List String := [
  "HKRules.Rules.Commercial.TradeDescriptions.addYears_month_end_clamp",
  "HKRules.Rules.Commercial.TradeDescriptions.addYears_monotone_years",
  "HKRules.Rules.Commercial.TradeDescriptions.pre_2013_goods_only_in_scope",
  "HKRules.Rules.Commercial.TradeDescriptions.sch3_does_not_exempt_s7_goods",
  "HKRules.Rules.Commercial.TradeDescriptions.sch3_exclusion_takes_precedence_and_zeroes_penalties",
  "HKRules.Rules.Commercial.TradeDescriptions.sch4_exclusion_blocks_scope_and_zeroes_penalties",
  "HKRules.Rules.Commercial.TradeDescriptions.regulator_routing_exact",
  "HKRules.Rules.Commercial.TradeDescriptions.s19_deadline_is_exact_min",
  "HKRules.Rules.Commercial.TradeDescriptions.s19_time_barred_iff_strictly_after_deadline",
  "HKRules.Rules.Commercial.TradeDescriptions.s19_discovery_monotonicity",
  "HKRules.Rules.Commercial.TradeDescriptions.s18_indictment_strictly_dominates_summary",
  "HKRules.Rules.Commercial.TradeDescriptions.s30l_undertaking_precludes_iff_in_scope",
  "HKRules.Rules.Commercial.TradeDescriptions.s36_contracting_out_void_and_forum_tiers"
]

/-! ## Domain Types -/

inductive ConductType where
  | falseTdGoods
  | falseTdServices
  | misleadingOmission
  | aggressivePractice
  | baitAdvertising
  | baitAndSwitch
  | wronglyAcceptingPayment
  deriving Repr, DecidableEq

def ConductType.toSlug : ConductType → String
  | .falseTdGoods => "false_td_goods"
  | .falseTdServices => "false_td_services"
  | .misleadingOmission => "misleading_omission"
  | .aggressivePractice => "aggressive_practice"
  | .baitAdvertising => "bait_advertising"
  | .baitAndSwitch => "bait_and_switch"
  | .wronglyAcceptingPayment => "wrongly_accepting_payment"

def ConductType.sectionCite : ConductType → String
  | .falseTdGoods => "s. 7"
  | .falseTdServices => "s. 7A"
  | .misleadingOmission => "s. 13E"
  | .aggressivePractice => "s. 13F"
  | .baitAdvertising => "s. 13G"
  | .baitAndSwitch => "s. 13H"
  | .wronglyAcceptingPayment => "s. 13I"

def parseConductType? (s : String) : Option ConductType :=
  [
    ConductType.falseTdGoods,
    .falseTdServices,
    .misleadingOmission,
    .aggressivePractice,
    .baitAdvertising,
    .baitAndSwitch,
    .wronglyAcceptingPayment
  ].find? (·.toSlug == s)

inductive ExemptPerson where
  | none
  | cpa
  | solicitor
  | barrister
  | doctor
  | dentist
  | estateAgent
  | otherSch3Exempt
  deriving Repr, DecidableEq

def ExemptPerson.toSlug : ExemptPerson → String
  | .none => "none"
  | .cpa => "cpa"
  | .solicitor => "solicitor"
  | .barrister => "barrister"
  | .doctor => "doctor"
  | .dentist => "dentist"
  | .estateAgent => "estate_agent"
  | .otherSch3Exempt => "other_sch3_exempt"

def parseExemptPerson? (s : String) : Option ExemptPerson :=
  [
    ExemptPerson.none,
    .cpa,
    .solicitor,
    .barrister,
    .doctor,
    .dentist,
    .estateAgent,
    .otherSch3Exempt
  ].find? (·.toSlug == s)

inductive ExcludedProduct where
  | none
  | immovablePropertyS24
  | bankingCap155
  | sfcCap571
  | insuranceCap41
  | mpfCap485
  deriving Repr, DecidableEq

def ExcludedProduct.toSlug : ExcludedProduct → String
  | .none => "none"
  | .immovablePropertyS24 => "immovable_property_s2_4"
  | .bankingCap155 => "banking_cap155"
  | .sfcCap571 => "sfc_cap571"
  | .insuranceCap41 => "insurance_cap41"
  | .mpfCap485 => "mpf_cap485"

def parseExcludedProduct? (s : String) : Option ExcludedProduct :=
  [
    ExcludedProduct.none,
    .immovablePropertyS24,
    .bankingCap155,
    .sfcCap571,
    .insuranceCap41,
    .mpfCap485
  ].find? (·.toSlug == s)

inductive ConvictionMode where
  | summary
  | indictment
  deriving Repr, DecidableEq

def ConvictionMode.toSlug : ConvictionMode → String
  | .summary => "summary"
  | .indictment => "indictment"

def parseConvictionMode? (s : String) : Option ConvictionMode :=
  [ConvictionMode.summary, .indictment].find? (·.toSlug == s)

inductive Regulator where
  | ced
  | ofcaCa
  deriving Repr, DecidableEq

def Regulator.toSlug : Regulator → String
  | .ced => "CED"
  | .ofcaCa => "OFCA_CA"

inductive CivilForum where
  | sct
  | dc
  | cfi
  deriving Repr, DecidableEq

def CivilForum.toSlug : CivilForum → String
  | .sct => "SCT"
  | .dc => "DC"
  | .cfi => "CFI"

inductive LimitationArm where
  | offence3yr
  | discovery1yr
  | tie
  deriving Repr, DecidableEq

def LimitationArm.toSlug : LimitationArm → String
  | .offence3yr => "offence_3yr"
  | .discovery1yr => "discovery_1yr"
  | .tie => "tie"

/-! ## Calendar & Helper Functions -/

/-- Add `years` to a calendar date, clamping Feb 29 to Feb 28 in non-leap target years. -/
def addYears (d : YMD) (years : Nat) : YMD :=
  let targetYear := d.year + years
  { year := targetYear, month := d.month, day := min d.day (daysInMonth targetYear d.month) }

def routeRegulator (isTelecomOrBroadcasting inScope : Bool) (conductType : ConductType) : Regulator :=
  if isTelecomOrBroadcasting && inScope && (conductType != .falseTdGoods) then .ofcaCa else .ced

def routeCivilForum (lossCents : Nat) (forumDate : YMD) : CivilForum :=
  let (sctLimit, dcLimit) :=
    if forumDate.toKey < civilForum2018Cutoff.toKey then
      (pre2018SctMaxCents, pre2018DcMaxCents)
    else
      (sctMaxCents, dcMaxCents)
  if lossCents ≤ sctLimit then .sct
  else if lossCents ≤ dcLimit then .dc
  else .cfi

/-! ## Core Evaluator -/

structure TdoInput where
  offenceDate : YMD
  conductType : ConductType
  exemptPerson : ExemptPerson
  excludedProduct : ExcludedProduct
  isTelecomOrBroadcasting : Bool
  discoveryDate? : Option YMD
  prosecutionDate? : Option YMD
  convictionMode : ConvictionMode
  undertakingAcceptedS30l : Bool
  civilClaimLossCents? : Option Nat
  civilAccrualDate? : Option YMD
  civilFilingDate? : Option YMD
  deriving Repr, DecidableEq

structure TdoResult where
  fairTradingRegimeInForce : Bool
  conductInForce : Bool
  inTdoScope : Bool
  exclusionReason? : Option String
  regulator : Regulator
  offenceArmDeadline : YMD
  discoveryArmDeadline? : Option YMD
  prosecutionDeadline : YMD
  bindingLimitationArm : LimitationArm
  prosecutionTimeBarred? : Option Bool
  maxFineCents : Nat
  maxImprisonmentMonths : Nat
  s30lCivilUndertakingAccepted : Bool
  s30lPrecludesProsecution : Bool
  s36Available : Bool
  contractingOutVoid : Bool
  civilAccrualDate : YMD
  civilLimitationDeadline? : Option YMD
  civilTimeBarred? : Option Bool
  civilForumHint? : Option CivilForum
  deriving Repr, DecidableEq

def evalTdo (inp : TdoInput) : TdoResult :=
  let fairTradingInForce := decide (fairTradingCutoff.toKey ≤ inp.offenceDate.toKey)
  let conductInForce := fairTradingInForce || (inp.conductType == .falseTdGoods)
  let exclusionReason? : Option String :=
    if inp.exemptPerson != .none && inp.conductType != .falseTdGoods then
      some s!"sch3_exempt_person:{inp.exemptPerson.toSlug}"
    else if inp.excludedProduct == .immovablePropertyS24 then
      some "s2_4_immovable_property"
    else if inp.excludedProduct != .none then
      some s!"sch4_excluded_product:{inp.excludedProduct.toSlug}"
    else if !conductInForce then
      some "pre_2013_07_19_commencement"
    else
      none
  let inScope := exclusionReason?.isNone
  let offDeadline := addYears inp.offenceDate s19OffenceYears
  let discDeadline? := inp.discoveryDate?.map (fun d => addYears d s19DiscoveryYears)
  let (deadline, bindingArm) :=
    match discDeadline? with
    | none => (offDeadline, LimitationArm.offence3yr)
    | some dd =>
      if dd.toKey < offDeadline.toKey then
        (dd, LimitationArm.discovery1yr)
      else if offDeadline.toKey < dd.toKey then
        (offDeadline, LimitationArm.offence3yr)
      else
        (offDeadline, LimitationArm.tie)
  let prosBarred? := inp.prosecutionDate?.map (fun p => decide (deadline.toKey < p.toKey))
  let (maxFine, maxMonths) :=
    if !inScope then
      (0, 0)
    else
      match inp.convictionMode with
      | .indictment => (indictmentMaxFineCents, indictmentMaxImprisonmentMonths)
      | .summary => (summaryMaxFineCents, summaryMaxImprisonmentMonths)
  let s36Ok := fairTradingInForce && inScope
  let accrual := inp.civilAccrualDate?.getD inp.offenceDate
  let civDeadline? := if s36Ok then some (addYears accrual s36LimitationYears) else none
  let civBarred? :=
    match civDeadline?, inp.civilFilingDate? with
    | some cd, some f => some (decide (cd.toKey < f.toKey))
    | _, _ => none
  let forumDate := inp.civilFilingDate?.getD accrual
  let forum? :=
    if s36Ok then inp.civilClaimLossCents?.map (fun loss => routeCivilForum loss forumDate) else none
  {
    fairTradingRegimeInForce := fairTradingInForce
    conductInForce := conductInForce
    inTdoScope := inScope
    exclusionReason? := exclusionReason?
    regulator := routeRegulator inp.isTelecomOrBroadcasting inScope inp.conductType
    offenceArmDeadline := offDeadline
    discoveryArmDeadline? := discDeadline?
    prosecutionDeadline := deadline
    bindingLimitationArm := bindingArm
    prosecutionTimeBarred? := prosBarred?
    maxFineCents := maxFine
    maxImprisonmentMonths := maxMonths
    s30lCivilUndertakingAccepted := inp.undertakingAcceptedS30l
    s30lPrecludesProsecution := fairTradingInForce && inScope && inp.undertakingAcceptedS30l
    s36Available := s36Ok
    contractingOutVoid := s36Ok
    civilAccrualDate := accrual
    civilLimitationDeadline? := civDeadline?
    civilTimeBarred? := civBarred?
    civilForumHint? := forum?
  }

/-! ## General Property Theorems -/

private theorem daysInMonth_pos (y m : Nat) (h1 : 1 ≤ m) (h2 : m ≤ 12) : 1 ≤ daysInMonth y m := by
  have : m = 1 ∨ m = 2 ∨ m = 3 ∨ m = 4 ∨ m = 5 ∨ m = 6 ∨
         m = 7 ∨ m = 8 ∨ m = 9 ∨ m = 10 ∨ m = 11 ∨ m = 12 := by omega
  rcases this with rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl
  all_goals simp only [daysInMonth]
  all_goals first | decide | (cases isLeapYear y <;> decide)

private theorem daysInMonth_le_31 (y m : Nat) : daysInMonth y m ≤ 31 := by
  unfold daysInMonth
  split <;> try decide
  cases isLeapYear y <;> decide

/-- `addYears` always produces a valid day within `daysInMonth`, clamping Feb 29 to Feb 28 in non-leap years. -/
theorem addYears_month_end_clamp (d : YMD) (k : Nat)
    (hm1 : 1 ≤ d.month) (hm2 : d.month ≤ 12) (hd : 1 ≤ d.day) :
    1 ≤ (addYears d k).day ∧
      (addYears d k).day ≤ daysInMonth (d.year + k) d.month ∧
      (d.month = 2 ∧ d.day = 29 ∧ isLeapYear (d.year + k) = false → (addYears d k).day = 28) := by
  refine ⟨?_, ?_, ?_⟩
  · unfold addYears
    dsimp only
    exact Nat.le_min.mpr ⟨hd, daysInMonth_pos (d.year + k) d.month hm1 hm2⟩
  · unfold addYears
    exact Nat.min_le_right _ _
  · rintro ⟨hm, hday, hnl⟩
    simp [addYears, hm, hday, daysInMonth, hnl]

/-- `addYears` is monotonically non-decreasing in the number of years added. -/
theorem addYears_monotone_years (d : YMD) (k₁ k₂ : Nat) (h : k₁ ≤ k₂) :
    (addYears d k₁).toKey ≤ (addYears d k₂).toKey := by
  unfold addYears YMD.toKey
  dsimp only
  have hD1 : min d.day (daysInMonth (d.year + k₁) d.month) ≤ 31 :=
    Nat.le_trans (Nat.min_le_right _ _) (daysInMonth_le_31 _ _)
  have hD2 : min d.day (daysInMonth (d.year + k₂) d.month) ≤ 31 :=
    Nat.le_trans (Nat.min_le_right _ _) (daysInMonth_le_31 _ _)
  by_cases hEq : k₁ = k₂
  · rw [hEq]
    exact Nat.le_refl _
  · have hLt : d.year + k₁ < d.year + k₂ := by omega
    omega

/-- Before `2013-07-19`, only `s. 7` goods conduct is in scope (absent s. 2(4)/Sch. 4 exclusions),
    while `s. 7A` / `ss. 13E-13I` conduct is excluded and `s. 36` civil action is unavailable. -/
theorem pre_2013_goods_only_in_scope (inp : TdoInput)
    (hPre : inp.offenceDate.toKey < fairTradingCutoff.toKey)
    (hNoP : inp.exemptPerson = .none)
    (hNoProd : inp.excludedProduct = .none) :
    (evalTdo inp).fairTradingRegimeInForce = false ∧
      (evalTdo inp).s36Available = false ∧
      (inp.conductType = .falseTdGoods → (evalTdo inp).inTdoScope = true ∧ (evalTdo inp).exclusionReason? = none) ∧
      (inp.conductType ≠ .falseTdGoods →
        (evalTdo inp).inTdoScope = false ∧
          (evalTdo inp).exclusionReason? = some "pre_2013_07_19_commencement") := by
  have hFt : decide (fairTradingCutoff.toKey ≤ inp.offenceDate.toKey) = false := by
    simp only [decide_eq_false_iff_not]
    omega
  refine ⟨by simp [evalTdo, hFt], by simp [evalTdo, hFt], ?_, ?_⟩
  · intro hGoods
    simp [evalTdo, hFt, hNoP, hNoProd, hGoods]
  · intro hNotGoods
    have hBeq : (inp.conductType == .falseTdGoods) = false := beq_false_of_ne hNotGoods
    simp [evalTdo, hFt, hNoP, hNoProd, hBeq]

/-- Schedule 3 does NOT exempt `s. 7` (`false_td_goods`), even for listed regulated professionals. -/
theorem sch3_does_not_exempt_s7_goods (inp : TdoInput)
    (hGoods : inp.conductType = .falseTdGoods)
    (hNoProd : inp.excludedProduct = .none) :
    (evalTdo inp).inTdoScope = true ∧ (evalTdo inp).exclusionReason? = none := by
  simp [evalTdo, hGoods, hNoProd]

/-- Any Schedule 3 exempt person acting in professional capacity on non-`s. 7` conduct
    (`s. 7A`, `ss. 13E-13I`) is excluded from TDO scope, with zeroed s. 18 penalties and no s. 36 right. -/
theorem sch3_exclusion_takes_precedence_and_zeroes_penalties (inp : TdoInput)
    (hEx : inp.exemptPerson ≠ .none)
    (hNotGoods : inp.conductType ≠ .falseTdGoods) :
    let r := evalTdo inp
    r.inTdoScope = false ∧
      r.exclusionReason? = some s!"sch3_exempt_person:{inp.exemptPerson.toSlug}" ∧
      r.maxFineCents = 0 ∧
      r.maxImprisonmentMonths = 0 ∧
      r.s36Available = false ∧
      r.contractingOutVoid = false := by
  have hNe : (inp.exemptPerson != .none) = true := bne_iff_ne.mpr hEx
  have hNg : (inp.conductType != .falseTdGoods) = true := bne_iff_ne.mpr hNotGoods
  simp [evalTdo, hNe, hNg]

/-- Any Schedule 4 excluded financial product (`Cap. 41/155/485/571`) excludes TDO scope,
    disables s. 36, and zeroes s. 18 penalties (distinct from `s. 2(4)` immovable property). -/
theorem sch4_exclusion_blocks_scope_and_zeroes_penalties (inp : TdoInput)
    (hNoSch3 : inp.exemptPerson = .none ∨ inp.conductType = .falseTdGoods)
    (hProd : inp.excludedProduct ≠ .none)
    (hNotS24 : inp.excludedProduct ≠ .immovablePropertyS24) :
    let r := evalTdo inp
    r.inTdoScope = false ∧
      r.exclusionReason? = some s!"sch4_excluded_product:{inp.excludedProduct.toSlug}" ∧
      r.maxFineCents = 0 ∧
      r.maxImprisonmentMonths = 0 ∧
      r.s36Available = false ∧
      r.contractingOutVoid = false := by
  have hNe : (inp.excludedProduct != .none) = true := bne_iff_ne.mpr hProd
  have hS24 : (inp.excludedProduct == .immovablePropertyS24) = false := beq_false_of_ne hNotS24
  rcases hNoSch3 with hNoP | hGoods
  · simp [evalTdo, hNoP, hNe, hS24]
  · simp [evalTdo, hGoods, hNe, hS24]

/-- Under s. 16E, `OFCA_CA` applies iff the trader is a Cap. 106/562 licensee,
    the conduct is in TDO scope, and it is not standalone `s. 7` goods; otherwise `CED`. -/
theorem regulator_routing_exact (inp : TdoInput) :
    ((evalTdo inp).regulator = .ofcaCa ↔
      inp.isTelecomOrBroadcasting = true ∧ (evalTdo inp).inTdoScope = true ∧ inp.conductType ≠ .falseTdGoods) ∧
    ((evalTdo inp).regulator = .ced ↔
      ¬ (inp.isTelecomOrBroadcasting = true ∧ (evalTdo inp).inTdoScope = true ∧ inp.conductType ≠ .falseTdGoods)) := by
  have h1 : (evalTdo inp).regulator = .ofcaCa ↔
      inp.isTelecomOrBroadcasting = true ∧ (evalTdo inp).inTdoScope = true ∧ inp.conductType ≠ .falseTdGoods := by
    simp only [evalTdo, routeRegulator]
    cases inp.isTelecomOrBroadcasting <;> cases hSc : (if inp.exemptPerson != .none && inp.conductType != .falseTdGoods
        then some s!"sch3_exempt_person:{inp.exemptPerson.toSlug}"
        else if inp.excludedProduct == .immovablePropertyS24 then some "s2_4_immovable_property"
        else if inp.excludedProduct != .none then some s!"sch4_excluded_product:{inp.excludedProduct.toSlug}"
        else if !(decide (fairTradingCutoff.toKey ≤ inp.offenceDate.toKey) || (inp.conductType == .falseTdGoods))
        then some "pre_2013_07_19_commencement" else none).isNone <;>
      cases hG : (inp.conductType != .falseTdGoods) <;> simp_all
  refine ⟨h1, ?_⟩
  cases hReg : (evalTdo inp).regulator
  · simp [← h1, hReg]
  · simp [← h1, hReg]

/-- Under s. 19, when `discoveryDate? = some disc`, the prosecution deadline is exactly the earlier
    of `offenceDate + 3 years` and `disc + 1 year`. -/
theorem s19_deadline_is_exact_min (inp : TdoInput) (disc : YMD)
    (hDisc : inp.discoveryDate? = some disc) :
    let r := evalTdo inp
    let off3 := addYears inp.offenceDate s19OffenceYears
    let disc1 := addYears disc s19DiscoveryYears
    r.offenceArmDeadline = off3 ∧
      r.discoveryArmDeadline? = some disc1 ∧
      r.prosecutionDeadline.toKey ≤ off3.toKey ∧
      r.prosecutionDeadline.toKey ≤ disc1.toKey ∧
      (r.prosecutionDeadline = off3 ∨ r.prosecutionDeadline = disc1) := by
  simp only [evalTdo, hDisc, Option.map_some]
  split
  · rename_i hLt
    exact ⟨trivial, trivial, Nat.le_of_lt hLt, Nat.le_refl _, Or.inr rfl⟩
  · split
    · rename_i hNotLt hGt
      exact ⟨trivial, trivial, Nat.le_refl _, Nat.le_of_lt hGt, Or.inl rfl⟩
    · rename_i hNotLt hNotGt
      have hEq : (addYears disc s19DiscoveryYears).toKey =
          (addYears inp.offenceDate s19OffenceYears).toKey := by omega
      exact ⟨trivial, trivial, Nat.le_refl _, Nat.le_of_eq hEq.symm, Or.inl rfl⟩

/-- A prosecution is time-barred iff `prosecutionDate` is strictly after the s. 19 deadline
    (filing on the exact deadline day is in time). -/
theorem s19_time_barred_iff_strictly_after_deadline (inp : TdoInput) (p : YMD)
    (hPros : inp.prosecutionDate? = some p) :
    (evalTdo inp).prosecutionTimeBarred? =
        some (decide ((evalTdo inp).prosecutionDeadline.toKey < p.toKey)) ∧
      (p.toKey ≤ (evalTdo inp).prosecutionDeadline.toKey →
        (evalTdo inp).prosecutionTimeBarred? = some false) := by
  simp only [evalTdo, hPros, Option.map_some, true_and]
  intro hLe
  simp only [Option.some.injEq, decide_eq_false_iff_not]
  omega

private theorem addYears_key_le (d₁ d₂ : YMD) (k : Nat)
    (h1m : d₁.month ≤ 12) (h1d : d₁.day ≤ 31)
    (h2m : d₂.month ≤ 12) (h2d : d₂.day ≤ 31)
    (hOrd : d₁.toKey ≤ d₂.toKey) :
    (addYears d₁ k).toKey ≤ (addYears d₂ k).toKey := by
  have hOrd' : d₁.year * 10000 + d₁.month * 100 + d₁.day ≤
      d₂.year * 10000 + d₂.month * 100 + d₂.day := hOrd
  have hD1 : min d₁.day (daysInMonth (d₁.year + k) d₁.month) ≤ 31 :=
    Nat.le_trans (Nat.min_le_right _ _) (daysInMonth_le_31 _ _)
  unfold addYears YMD.toKey
  dsimp only
  by_cases hY : d₁.year < d₂.year
  · have h1 : d₁.month * 100 + min d₁.day (daysInMonth (d₁.year + k) d₁.month) ≤ 10000 :=
      Nat.le_trans (Nat.add_le_add (Nat.mul_le_mul_right 100 h1m) hD1) (by decide)
    have h2 : (d₁.year + k) * 10000 + 10000 ≤ (d₂.year + k) * 10000 := by
      have : (d₁.year + k + 1) * 10000 ≤ (d₂.year + k) * 10000 :=
        Nat.mul_le_mul_right 10000 (by omega)
      simpa [Nat.add_mul] using this
    calc (d₁.year + k) * 10000 + d₁.month * 100 + min d₁.day (daysInMonth (d₁.year + k) d₁.month)
        = (d₁.year + k) * 10000 + (d₁.month * 100 + min d₁.day (daysInMonth (d₁.year + k) d₁.month)) :=
          Nat.add_assoc _ _ _
      _ ≤ (d₁.year + k) * 10000 + 10000 := Nat.add_le_add_left h1 _
      _ ≤ (d₂.year + k) * 10000 := h2
      _ ≤ (d₂.year + k) * 10000 + d₂.month * 100 := Nat.le_add_right _ _
      _ ≤ (d₂.year + k) * 10000 + d₂.month * 100 + min d₂.day (daysInMonth (d₂.year + k) d₂.month) :=
          Nat.le_add_right _ _
  · have hYeq : d₁.year = d₂.year := by omega
    rw [hYeq] at hOrd' ⊢
    by_cases hM : d₁.month < d₂.month
    · have h1 : min d₁.day (daysInMonth (d₂.year + k) d₁.month) ≤ 100 :=
        Nat.le_trans (Nat.le_trans (Nat.min_le_right _ _) (daysInMonth_le_31 _ _)) (by decide)
      have h2 : d₁.month * 100 + 100 ≤ d₂.month * 100 := by
        have : (d₁.month + 1) * 100 ≤ d₂.month * 100 := Nat.mul_le_mul_right 100 (by omega)
        simpa [Nat.add_mul] using this
      calc (d₂.year + k) * 10000 + d₁.month * 100 + min d₁.day (daysInMonth (d₂.year + k) d₁.month)
          = (d₂.year + k) * 10000 + (d₁.month * 100 + min d₁.day (daysInMonth (d₂.year + k) d₁.month)) :=
            Nat.add_assoc _ _ _
        _ ≤ (d₂.year + k) * 10000 + d₂.month * 100 :=
            Nat.add_le_add_left (Nat.le_trans (Nat.add_le_add_left h1 _) h2) _
        _ ≤ (d₂.year + k) * 10000 + d₂.month * 100 + min d₂.day (daysInMonth (d₂.year + k) d₂.month) :=
            Nat.le_add_right _ _
    · have hMeq : d₁.month = d₂.month := by omega
      have hDayLe : d₁.day ≤ d₂.day := by omega
      rw [hMeq]
      have hMin : min d₁.day (daysInMonth (d₂.year + k) d₂.month) ≤
          min d₂.day (daysInMonth (d₂.year + k) d₂.month) :=
        Nat.le_min.mpr ⟨Nat.le_trans (Nat.min_le_left _ _) hDayLe, Nat.min_le_right _ _⟩
      exact Nat.add_le_add_left hMin _

private theorem s19_pick_toKey (off disc : YMD) :
    (if disc.toKey < off.toKey then (disc, LimitationArm.discovery1yr)
     else if off.toKey < disc.toKey then (off, LimitationArm.offence3yr)
     else (off, LimitationArm.tie)).1.toKey =
    if disc.toKey < off.toKey then disc.toKey else off.toKey := by
  by_cases h1 : disc.toKey < off.toKey
  · simp [h1]
  · by_cases h2 : off.toKey < disc.toKey <;> simp [h1, h2]

/-- For calendar-valid dates, an earlier discovery date never extends the s. 19 prosecution deadline. -/
theorem s19_discovery_monotonicity (inp : TdoInput) (d₁ d₂ : YMD)
    (h1m : d₁.month ≤ 12) (h1d : d₁.day ≤ 31)
    (h2m : d₂.month ≤ 12) (h2d : d₂.day ≤ 31)
    (hOrd : d₁.toKey ≤ d₂.toKey) :
    (evalTdo { inp with discoveryDate? := some d₁ }).prosecutionDeadline.toKey ≤
      (evalTdo { inp with discoveryDate? := some d₂ }).prosecutionDeadline.toKey := by
  have hAddKey : (addYears d₁ s19DiscoveryYears).toKey ≤ (addYears d₂ s19DiscoveryYears).toKey :=
    addYears_key_le d₁ d₂ s19DiscoveryYears h1m h1d h2m h2d hOrd
  simp only [evalTdo, Option.map_some, s19_pick_toKey]
  split <;> split <;> omega

/-- When in TDO scope, indictment ceilings (HK$500k, 60m) strictly exceed summary ceilings (HK$100k, 24m). -/
theorem s18_indictment_strictly_dominates_summary (inp : TdoInput)
    (hScope : (evalTdo inp).inTdoScope = true) :
    (evalTdo { inp with convictionMode := .summary }).maxFineCents <
        (evalTdo { inp with convictionMode := .indictment }).maxFineCents ∧
      (evalTdo { inp with convictionMode := .summary }).maxImprisonmentMonths <
        (evalTdo { inp with convictionMode := .indictment }).maxImprisonmentMonths := by
  have hNone : (if inp.exemptPerson != .none && inp.conductType != .falseTdGoods
      then some s!"sch3_exempt_person:{inp.exemptPerson.toSlug}"
      else if inp.excludedProduct == .immovablePropertyS24 then some "s2_4_immovable_property"
      else if inp.excludedProduct != .none then some s!"sch4_excluded_product:{inp.excludedProduct.toSlug}"
      else if !(decide (fairTradingCutoff.toKey ≤ inp.offenceDate.toKey) || (inp.conductType == .falseTdGoods))
      then some "pre_2013_07_19_commencement" else none).isNone = true := by
    simpa [evalTdo] using hScope
  simp only [evalTdo, hNone, Bool.not_true, Bool.false_eq_true, ↓reduceIte]
  decide

/-- Under Part IIIB (in force from `2013-07-19`), an accepted SJ-consented `s. 30L` written
    undertaking (not withdrawn under `s. 30N`) bars prosecution under `s. 30M` iff `fairTradingRegimeInForce`
    and `inTdoScope` are both true. -/
theorem s30l_undertaking_precludes_iff_in_scope (inp : TdoInput) :
    (evalTdo inp).s30lPrecludesProsecution = true ↔
      (evalTdo inp).fairTradingRegimeInForce = true ∧
        (evalTdo inp).inTdoScope = true ∧
        inp.undertakingAcceptedS30l = true := by
  simp only [evalTdo, Bool.and_eq_true, and_assoc]

/-- Whenever s. 36 applies, contracting out is void, limitation is 6 years from accrual,
    and monetary forum hints follow the 2018-12-03 Judiciary cutoff (Cap. 338/336):
    pre-2018-12-03 (HK$50k SCT / HK$1M DC), from 2018-12-03 (HK$75k SCT / HK$3M DC). -/
theorem s36_contracting_out_void_and_forum_tiers (inp : TdoInput) (loss : Nat)
    (hS36 : (evalTdo inp).s36Available = true)
    (hLoss : inp.civilClaimLossCents? = some loss) :
    let r := evalTdo inp
    let forumDate := inp.civilFilingDate?.getD (inp.civilAccrualDate?.getD inp.offenceDate)
    r.contractingOutVoid = true ∧
      r.civilLimitationDeadline? = some (addYears (inp.civilAccrualDate?.getD inp.offenceDate) s36LimitationYears) ∧
      (forumDate.toKey < civilForum2018Cutoff.toKey →
        (loss ≤ pre2018SctMaxCents → r.civilForumHint? = some .sct) ∧
        (pre2018SctMaxCents < loss ∧ loss ≤ pre2018DcMaxCents → r.civilForumHint? = some .dc) ∧
        (pre2018DcMaxCents < loss → r.civilForumHint? = some .cfi)) ∧
      (civilForum2018Cutoff.toKey ≤ forumDate.toKey →
        (loss ≤ sctMaxCents → r.civilForumHint? = some .sct) ∧
        (sctMaxCents < loss ∧ loss ≤ dcMaxCents → r.civilForumHint? = some .dc) ∧
        (dcMaxCents < loss → r.civilForumHint? = some .cfi)) := by
  have hS36' : (decide (fairTradingCutoff.toKey ≤ inp.offenceDate.toKey) &&
      (if inp.exemptPerson != .none && inp.conductType != .falseTdGoods
       then some s!"sch3_exempt_person:{inp.exemptPerson.toSlug}"
       else if inp.excludedProduct == .immovablePropertyS24 then some "s2_4_immovable_property"
       else if inp.excludedProduct != .none then some s!"sch4_excluded_product:{inp.excludedProduct.toSlug}"
       else if !(decide (fairTradingCutoff.toKey ≤ inp.offenceDate.toKey) || (inp.conductType == .falseTdGoods))
       then some "pre_2013_07_19_commencement" else none).isNone) = true := by
    simpa [evalTdo] using hS36
  simp only [evalTdo, hS36', ↓reduceIte, hLoss, Option.map_some, true_and]
  refine ⟨?_, ?_⟩
  · intro hPre
    have hRf : routeCivilForum loss (inp.civilFilingDate?.getD (inp.civilAccrualDate?.getD inp.offenceDate)) =
        if loss ≤ pre2018SctMaxCents then .sct else if loss ≤ pre2018DcMaxCents then .dc else .cfi := by
      unfold routeCivilForum
      rw [ite_eq_left hPre]
    refine ⟨?_, ?_, ?_⟩
    · intro h
      rw [hRf, ite_eq_left h]
    · rintro ⟨h1, h2⟩
      have hNot1 : ¬ loss ≤ pre2018SctMaxCents := by unfold pre2018SctMaxCents pre2018DcMaxCents at *; omega
      rw [hRf, ite_eq_right hNot1, ite_eq_left h2]
    · intro h
      have hNot1 : ¬ loss ≤ pre2018SctMaxCents := by unfold pre2018SctMaxCents pre2018DcMaxCents at *; omega
      have hNot2 : ¬ loss ≤ pre2018DcMaxCents := by unfold pre2018SctMaxCents pre2018DcMaxCents at *; omega
      rw [hRf, ite_eq_right hNot1, ite_eq_right hNot2]
  · intro hPost
    have hNotPre : ¬ (inp.civilFilingDate?.getD (inp.civilAccrualDate?.getD inp.offenceDate)).toKey <
        civilForum2018Cutoff.toKey := by omega
    have hRf : routeCivilForum loss (inp.civilFilingDate?.getD (inp.civilAccrualDate?.getD inp.offenceDate)) =
        if loss ≤ sctMaxCents then .sct else if loss ≤ dcMaxCents then .dc else .cfi := by
      unfold routeCivilForum
      rw [ite_eq_right hNotPre]
    refine ⟨?_, ?_, ?_⟩
    · intro h
      rw [hRf, ite_eq_left h]
    · rintro ⟨h1, h2⟩
      have hNot1 : ¬ loss ≤ sctMaxCents := by unfold sctMaxCents dcMaxCents at *; omega
      rw [hRf, ite_eq_right hNot1, ite_eq_left h2]
    · intro h
      have hNot1 : ¬ loss ≤ sctMaxCents := by unfold sctMaxCents dcMaxCents at *; omega
      have hNot2 : ¬ loss ≤ dcMaxCents := by unfold sctMaxCents dcMaxCents at *; omega
      rw [hRf, ite_eq_right hNot1, ite_eq_right hNot2]

/-! ## Strict CLI Parser & Entry Point -/

private def isStrictAsciiDigit (c : Char) : Bool :=
  c ≥ '0' && c ≤ '9'

private def parseStrictDigits (field s : String) : Except String Nat := do
  if s.isEmpty || !s.all isStrictAsciiDigit then
    throw s!"{field} must be a non-negative integer without whitespace or separators: {s}"
  if s.length > 1 && s.startsWith "0" then
    throw s!"{field} must not have leading zeros: {s}"
  match s.toNat? with
  | some n => return n
  | none => throw s!"{field} is not a valid integer: {s}"

private def parseStrictISO (field s : String) : Except String YMD := do
  if s.length != 10 then
    throw s!"{field} must be strict YYYY-MM-DD: {s}"
  let parts := s.splitOn "-"
  match parts with
  | [yStr, mStr, dStr] =>
    if yStr.length != 4 || mStr.length != 2 || dStr.length != 2 then
      throw s!"{field} must be strict YYYY-MM-DD: {s}"
    if !yStr.all isStrictAsciiDigit || !mStr.all isStrictAsciiDigit || !dStr.all isStrictAsciiDigit then
      throw s!"{field} must contain ASCII digits only: {s}"
    match yStr.toNat?, mStr.toNat?, dStr.toNat? with
    | some y, some m, some d =>
      let maxDay := daysInMonth y m
      if m < 1 || m > 12 || d < 1 || d > maxDay then
        throw s!"{field} is not a valid calendar date: {s}"
      let ymd : YMD := { year := y, month := m, day := d }
      if ymd.toKey < ordinanceFrom.toKey || ymd.toKey > lastAllowedDate.toKey then
        throw s!"{field} must be within 1981-04-01..2099-12-31: {s}"
      return ymd
    | _, _, _ => throw s!"{field} is not a valid calendar date: {s}"
  | _ => throw s!"{field} must be strict YYYY-MM-DD: {s}"

private def parseOptISO (field s : String) : Except String (Option YMD) :=
  if s == "-" then .ok none else (parseStrictISO field s).map some

private def parseStrictBool (field s : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"{field} must be 'true' or 'false': {s}"

private def parseOptLoss (s : String) : Except String (Option Nat) := do
  if s == "-" then
    return none
  let n ← parseStrictDigits "civil_claim_loss_cents" s
  if n > maxLossCents then
    throw s!"civil_claim_loss_cents exceeds maximum {maxLossCents}."
  return some n

private def jOptStr : Option String → String
  | some s => jStr s
  | none => "null"

private def jOptBool : Option Bool → String
  | some b => jBool b
  | none => "null"

private def jOptYmd : Option YMD → String
  | some d => jStr d.toISO
  | none => "null"

def evalTdoCli
    (offStr conductStr exemptStr prodStr telecomStr discStr prosStr convStr s30lStr lossStr accStr filStr : String) :
    Except String String := do
  let offenceDate ← parseStrictISO "offence_date" offStr
  let some conductType := parseConductType? conductStr
    | throw s!"Unsupported conduct_type: {conductStr}"
  let some exemptPerson := parseExemptPerson? exemptStr
    | throw s!"Unsupported exempt_person_category: {exemptStr}"
  let some excludedProduct := parseExcludedProduct? prodStr
    | throw s!"Unsupported excluded_product_category: {prodStr}"
  let isTelecom ← parseStrictBool "is_telecom_or_broadcasting_licensee" telecomStr
  let disc? ← parseOptISO "discovery_date" discStr
  let pros? ← parseOptISO "prosecution_date" prosStr
  let some convMode := parseConvictionMode? convStr
    | throw s!"Unsupported conviction_mode: {convStr}"
  let s30l ← parseStrictBool "undertaking_accepted_s30l" s30lStr
  let loss? ← parseOptLoss lossStr
  let acc? ← parseOptISO "civil_accrual_date" accStr
  let fil? ← parseOptISO "civil_filing_date" filStr
  if let some d := disc? then
    if d.toKey < offenceDate.toKey then
      throw "discovery_date cannot precede offence_date."
  if let some p := pros? then
    if p.toKey < offenceDate.toKey then
      throw "prosecution_date cannot precede offence_date."
  if let some a := acc? then
    if a.toKey < offenceDate.toKey then
      throw "civil_accrual_date cannot precede offence_date."
  let effectiveAccrual := acc?.getD offenceDate
  if let some f := fil? then
    if f.toKey < effectiveAccrual.toKey then
      throw "civil_filing_date cannot precede civil_accrual_date."
  let r := evalTdo {
    offenceDate := offenceDate
    conductType := conductType
    exemptPerson := exemptPerson
    excludedProduct := excludedProduct
    isTelecomOrBroadcasting := isTelecom
    discoveryDate? := disc?
    prosecutionDate? := pros?
    convictionMode := convMode
    undertakingAcceptedS30l := s30l
    civilClaimLossCents? := loss?
    civilAccrualDate? := acc?
    civilFilingDate? := fil?
  }
  return jObj [
    ("ok", jBool true),
    ("rule_id", jStr ruleId),
    ("verification_tier", jStr "tier3_lean4_proved"),
    ("offence_date", jStr offenceDate.toISO),
    ("conduct_type", jStr conductType.toSlug),
    ("section_cite", jStr conductType.sectionCite),
    ("fair_trading_regime_in_force", jBool r.fairTradingRegimeInForce),
    ("conduct_in_force", jBool r.conductInForce),
    ("exempt_person_category", jStr exemptPerson.toSlug),
    ("excluded_product_category", jStr excludedProduct.toSlug),
    ("in_tdo_scope", jBool r.inTdoScope),
    ("exclusion_reason", jOptStr r.exclusionReason?),
    ("is_telecom_or_broadcasting_licensee", jBool isTelecom),
    ("regulator", jStr r.regulator.toSlug),
    ("discovery_date", jOptYmd disc?),
    ("prosecution_date", jOptYmd pros?),
    ("s19_offence_arm_deadline", jStr r.offenceArmDeadline.toISO),
    ("s19_discovery_arm_deadline", jOptYmd r.discoveryArmDeadline?),
    ("s19_prosecution_deadline", jStr r.prosecutionDeadline.toISO),
    ("s19_binding_limitation_arm", jStr r.bindingLimitationArm.toSlug),
    ("prosecution_time_barred", jOptBool r.prosecutionTimeBarred?),
    ("conviction_mode", jStr convMode.toSlug),
    ("s18_max_fine_cents", jNat r.maxFineCents),
    ("s18_max_imprisonment_months", jNat r.maxImprisonmentMonths),
    ("s30l_civil_undertaking_accepted", jBool r.s30lCivilUndertakingAccepted),
    ("s30l_precludes_prosecution", jBool r.s30lPrecludesProsecution),
    ("s36_available", jBool r.s36Available),
    ("contracting_out_void", jBool r.contractingOutVoid),
    ("civil_accrual_date", jStr r.civilAccrualDate.toISO),
    ("s36_civil_limitation_deadline", jOptYmd r.civilLimitationDeadline?),
    ("civil_time_barred", jOptBool r.civilTimeBarred?),
    ("civil_forum_hint", jOptStr (r.civilForumHint?.map CivilForum.toSlug)),
    ("lean_theorems", jArr (leanTheorems.map jStr))
  ]

private def runTdoCli (args : List String) : IO UInt32 := do
  match args with
  | [offStr, conductStr, exemptStr, prodStr, telecomStr, discStr, prosStr, convStr, s30lStr, lossStr, accStr, filStr] =>
    match evalTdoCli offStr conductStr exemptStr prodStr telecomStr discStr prosStr convStr s30lStr lossStr accStr filStr with
    | .ok out =>
      IO.println out
      return 0
    | .error err =>
      IO.println (jObj [("ok", jBool false), ("error", jStr err)])
      return 1
  | _ =>
    IO.println (jObj [("ok", jBool false), ("error", jStr "Usage: hk-rules cap362-tdo <offence_date> <conduct_type> <exempt_person_category> <excluded_product_category> <is_telecom_or_broadcasting_licensee> <discovery_date|-> <prosecution_date|-> <conviction_mode> <undertaking_accepted_s30l> <civil_claim_loss_cents|-> <civil_accrual_date|-> <civil_filing_date|->")])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap362-tdo", runTdoCli)
]

end HKRules.Rules.Commercial.TradeDescriptions
