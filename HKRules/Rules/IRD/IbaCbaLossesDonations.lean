/-
  HKRules.Rules.IRD.IbaCbaLossesDonations
  Clean-room formalization of Hong Kong Inland Revenue Ordinance (Cap. 112):
  - ss. 33A-36 Industrial & Commercial Building Allowances (IBA / CBA), including
    the YA 2024/25 (2024-04-01) abolition of the 25-year / 50-year claiming time limit
    and s. 35 balancing allowance / balancing charge capped at total allowances granted
  - ss. 16D & 26C approved charitable donations (HK$100 aggregate floor, 10%/25%/35%
    historical cap routing, no carry-forward of excess)
  - ss. 19C & 61B indefinite tax loss carry-forward (no group loss relief) and
    change-in-shareholding anti-avoidance flag
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.IRD.IbaCbaLossesDonations

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-- Canonical rule identifier matching `hk_rules_mcp/rules/cap112_iba_cba_losses_donations.py`. -/
def ruleId : String := "ird.cap112.iba_cba_losses_donations"

/-- Verification tier emitted by the Lean 4 kernel-verified evaluator. -/
def verificationTier : String := "tier3_lean4_proved"

/-- YA 2024/25 abolition of IBA/CBA annual allowance claiming time limit (`2024-04-01`). -/
def buildingLimitAbolitionKey : Nat := 20240401

/-- YA 2003/04 approved charitable donation ceiling increase to 25% (`2003-04-01`). -/
def donationCap25CutoffKey : Nat := 20030401

/-- YA 2008/09 approved charitable donation ceiling increase to 35% (`2008-04-01`). -/
def donationCap35CutoffKey : Nat := 20080401

/-- Basis-point denominator (`10,000` bps = `100%`). -/
def bpsDenom : Nat := 10000

/-- s. 34(1) IBA initial allowance rate (`20%` = `2,000` bps). -/
def ibaInitialRateBps : Nat := 2000

/-- s. 34(2) IBA annual allowance rate from YA 1965/66 (`4%` = `400` bps). -/
def ibaAnnualRateBps : Nat := 400

/-- s. 34(2) legacy IBA annual allowance rate before YA 1965/66 (`2%` = `200` bps). -/
def ibaPre1965AnnualRateBps : Nat := 200

/-- Legacy IBA claiming period limit from YA 1965/66 (`25` years). -/
def ibaLegacyTimeLimitYears : Nat := 25

/-- Legacy IBA claiming period limit before YA 1965/66 (`50` years). -/
def ibaPre1965LegacyTimeLimitYears : Nat := 50

/-- s. 33A CBA initial allowance rate (`0%`). -/
def cbaInitialRateBps : Nat := 0

/-- s. 33A CBA annual allowance rate (`4%` = `400` bps). -/
def cbaAnnualRateBps : Nat := 400

/-- Legacy CBA claiming period limit (`25` years). -/
def cbaLegacyTimeLimitYears : Nat := 25

/-- ss. 16D / 26C aggregate charitable donation floor (`HK$100` = `10,000` cents). -/
def donationMinFloorCents : Nat := 10000

/-- Pre-YA 2003/04 donation cap (`10%` = `1,000` bps). -/
def donationCapPre2003Bps : Nat := 1000

/-- YA 2003/04 to 2007/08 donation cap (`25%` = `2,500` bps). -/
def donationCap2003To2007Bps : Nat := 2500

/-- YA 2008/09 onwards donation cap (`35%` = `3,500` bps). -/
def donationCapFrom2008Bps : Nat := 3500

/-- Upper cent bound enforced at the CLI/API boundary (`10^15`). -/
def maxCentsBound : Nat := 1000000000000000

/-- Upper years-since-first-use bound enforced at the CLI/API boundary (`200`). -/
def maxYearsSinceFirstUse : Nat := 200

/-- Exported Lean 4 theorem names embedded in Proof-Carrying JSON receipts. -/
def leanTheorems : List String := [
  "HKRules.Rules.IRD.IbaCbaLossesDonations.time_limit_removed_from_2024_04_01",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.pre_2024_time_limit_blocks_annual_allowance",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.cba_has_zero_initial_allowance",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.building_allowances_conserve_residue",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.balancing_charge_capped_at_total_allowances",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.donation_floor_and_cap_invariants",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.donation_cap_rate_routes_by_cutoff",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.donation_never_creates_loss",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.loss_set_off_conserves_and_respects_s61b",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.loss_set_off_monotone_in_brought_forward",
  "HKRules.Rules.IRD.IbaCbaLossesDonations.iba_pre1965_uses_legacy_rate_and_50y_limit"
]

/-- Qualifying building classification under Cap. 112 Part VI. -/
inductive BuildingType where
  | iba
  | cba
  deriving Repr, DecidableEq

def BuildingType.toSlug : BuildingType → String
  | .iba => "iba"
  | .cba => "cba"

/-- Input record matching `hk_cap112_iba_cba_losses_eval`. -/
structure EvalInput where
  basisPeriodStartDate : YMD
  buildingType : BuildingType := .cba
  isNewConstruction : Bool := false
  firstUsedBefore196566 : Bool := false
  yearsSinceFirstUse : Nat := 0
  qualifyingCostCents : Nat := 0
  residueBeforeCents : Nat := 0
  priorAllowancesGrantedCents : Nat := 0
  isDisposed : Bool := false
  disposalProceedsCents : Nat := 0
  assessableProfitsBeforeDonationsCents : Nat := 0
  charitableDonationsCents : Nat := 0
  broughtForwardLossCents : Nat := 0
  currentYearLossCents : Nat := 0
  shareholdingChangeDominantTaxPurpose : Bool := false
  deriving Repr, DecidableEq

/-- Output record matching `hk_cap112_iba_cba_losses_eval`. -/
structure EvalResult where
  basisPeriodStartDate : YMD
  buildingType : BuildingType
  isNewConstruction : Bool
  firstUsedBefore196566 : Bool
  buildingLimitAbolished : Bool
  legacyTimeLimitYears : Nat
  timeLimitBlocked : Bool
  initialRateBps : Nat
  annualRateBps : Nat
  initialAllowanceCents : Nat
  annualAllowanceCents : Nat
  totalBuildingAllowanceCents : Nat
  balancingAllowanceCents : Nat
  balancingChargeCents : Nat
  residueAfterCents : Nat
  donationCapBps : Nat
  donationFloorMet : Bool
  donationCapCents : Nat
  deductibleDonationCents : Nat
  excessDonationNonDeductibleCents : Nat
  donationCarryForwardAllowed : Bool
  netProfitsAfterDonationsCents : Nat
  s61bAntiAvoidanceFlagged : Bool
  lossSetOffCents : Nat
  netChargeableProfitsCents : Nat
  lossCarriedForwardCents : Nat
  lossCarryForwardIndefinite : Bool
  groupLossReliefAllowed : Bool
  deriving Repr, DecidableEq

/-- Compute initial rate, annual rate, and legacy claiming limit for a building. -/
def buildingSchedule (bt : BuildingType) (isNew pre65 : Bool) : Nat × Nat × Nat :=
  match bt with
  | .iba =>
    let ia := if isNew then ibaInitialRateBps else 0
    if pre65 then (ia, ibaPre1965AnnualRateBps, ibaPre1965LegacyTimeLimitYears)
    else (ia, ibaAnnualRateBps, ibaLegacyTimeLimitYears)
  | .cba =>
    (cbaInitialRateBps, cbaAnnualRateBps, cbaLegacyTimeLimitYears)

/-- Route statutory charitable donation cap rate by basis-period start date. -/
def donationCapRateFor (dateKey : Nat) : Nat :=
  if dateKey ≥ donationCap35CutoffKey then donationCapFrom2008Bps
  else if dateKey ≥ donationCap25CutoffKey then donationCap2003To2007Bps
  else donationCapPre2003Bps

/-- Deterministic Cap. 112 ss. 33A-36, 16D/26C, 19C/61B evaluator. -/
def evalRule (inp : EvalInput) : EvalResult :=
  let dateKey := inp.basisPeriodStartDate.toKey
  let limitAbolished := decide (dateKey ≥ buildingLimitAbolitionKey)
  let (initialRate, annualRate, legacyLimit) :=
    buildingSchedule inp.buildingType inp.isNewConstruction inp.firstUsedBefore196566
  let rawIa := (inp.qualifyingCostCents * initialRate) / bpsDenom
  let ia := min rawIa inp.residueBeforeCents
  let resAfterIa := inp.residueBeforeCents - ia
  let timeLimitBlocked := !limitAbolished && decide (inp.yearsSinceFirstUse ≥ legacyLimit)
  let (aa, balAllow, balCharge, resAfter) :=
    if inp.isDisposed then
      if inp.disposalProceedsCents < resAfterIa then
        (0, resAfterIa - inp.disposalProceedsCents, 0, 0)
      else if inp.disposalProceedsCents > resAfterIa then
        (0, 0, min (inp.disposalProceedsCents - resAfterIa) (inp.priorAllowancesGrantedCents + ia), 0)
      else
        (0, 0, 0, 0)
    else
      let rawAa := if timeLimitBlocked then 0 else min ((inp.qualifyingCostCents * annualRate) / bpsDenom) resAfterIa
      (rawAa, 0, 0, resAfterIa - rawAa)
  let donCapBps := donationCapRateFor dateKey
  let donFloorMet := decide (inp.charitableDonationsCents ≥ donationMinFloorCents)
  let donCapCents := (inp.assessableProfitsBeforeDonationsCents * donCapBps) / bpsDenom
  let dedDon := if donFloorMet then min inp.charitableDonationsCents donCapCents else 0
  let excessDon := inp.charitableDonationsCents - dedDon
  let netAfterDon := inp.assessableProfitsBeforeDonationsCents - dedDon
  let s61bFlag := inp.shareholdingChangeDominantTaxPurpose
  let lossSetOff := if s61bFlag then 0 else min inp.broughtForwardLossCents netAfterDon
  let lossCf :=
    if s61bFlag then inp.currentYearLossCents
    else (inp.broughtForwardLossCents - lossSetOff) + inp.currentYearLossCents
  let netChargeable := netAfterDon - lossSetOff
  {
    basisPeriodStartDate := inp.basisPeriodStartDate
    buildingType := inp.buildingType
    isNewConstruction := inp.isNewConstruction
    firstUsedBefore196566 := inp.firstUsedBefore196566
    buildingLimitAbolished := limitAbolished
    legacyTimeLimitYears := legacyLimit
    timeLimitBlocked := timeLimitBlocked
    initialRateBps := initialRate
    annualRateBps := annualRate
    initialAllowanceCents := ia
    annualAllowanceCents := aa
    totalBuildingAllowanceCents := ia + aa
    balancingAllowanceCents := balAllow
    balancingChargeCents := balCharge
    residueAfterCents := resAfter
    donationCapBps := donCapBps
    donationFloorMet := donFloorMet
    donationCapCents := donCapCents
    deductibleDonationCents := dedDon
    excessDonationNonDeductibleCents := excessDon
    donationCarryForwardAllowed := false
    netProfitsAfterDonationsCents := netAfterDon
    s61bAntiAvoidanceFlagged := s61bFlag
    lossSetOffCents := lossSetOff
    netChargeableProfitsCents := netChargeable
    lossCarriedForwardCents := lossCf
    lossCarryForwardIndefinite := true
    groupLossReliefAllowed := false
  }

/-! ## General Property Theorems -/

/-- Theorem 1: From 2024-04-01 (YA 2024/25), the claiming time limit is abolished and never blocks annual allowances. -/
theorem time_limit_removed_from_2024_04_01 (inp : EvalInput)
    (hPost : inp.basisPeriodStartDate.toKey ≥ buildingLimitAbolitionKey) :
    let out := evalRule inp
    out.buildingLimitAbolished = true ∧
      out.timeLimitBlocked = false ∧
      (inp.isDisposed = false →
        out.annualAllowanceCents =
          min ((inp.qualifyingCostCents * out.annualRateBps) / bpsDenom)
              (inp.residueBeforeCents - out.initialAllowanceCents)) := by
  have hTrue : decide (inp.basisPeriodStartDate.toKey ≥ buildingLimitAbolitionKey) = true :=
    decide_eq_true hPost
  refine ⟨?_, ?_, ?_⟩
  · simp [evalRule, hTrue]
  · simp [evalRule, hTrue]
  · intro hNotDisp
    simp [evalRule, hTrue, hNotDisp]

/-- Theorem 2: Before 2024-04-01, reaching or exceeding the legacy 25y/50y limit blocks annual allowance to 0. -/
theorem pre_2024_time_limit_blocks_annual_allowance (inp : EvalInput)
    (hPre : inp.basisPeriodStartDate.toKey < buildingLimitAbolitionKey)
    (hOver : inp.yearsSinceFirstUse ≥ (evalRule inp).legacyTimeLimitYears) :
    let out := evalRule inp
    out.buildingLimitAbolished = false ∧
      out.timeLimitBlocked = true ∧
      out.annualAllowanceCents = 0 := by
  have hFalse : decide (inp.basisPeriodStartDate.toKey ≥ buildingLimitAbolitionKey) = false :=
    decide_eq_false (by omega)
  have hLim : inp.yearsSinceFirstUse ≥ (buildingSchedule inp.buildingType inp.isNewConstruction inp.firstUsedBefore196566).2.2 := hOver
  have hLimTrue :
      decide (inp.yearsSinceFirstUse ≥
        (buildingSchedule inp.buildingType inp.isNewConstruction inp.firstUsedBefore196566).2.2) = true :=
    decide_eq_true hLim
  cases hDisp : inp.isDisposed <;>
    simp [evalRule, hFalse, hLimTrue, hDisp]
  split
  · rfl
  · split <;> rfl

/-- Theorem 3: Commercial buildings (s. 33A) never receive an initial allowance and always use 4% / legacy 25y. -/
theorem cba_has_zero_initial_allowance (inp : EvalInput)
    (hCba : inp.buildingType = .cba) :
    let out := evalRule inp
    out.initialRateBps = 0 ∧
      out.initialAllowanceCents = 0 ∧
      out.annualRateBps = cbaAnnualRateBps ∧
      out.legacyTimeLimitYears = cbaLegacyTimeLimitYears := by
  simp [evalRule, buildingSchedule, hCba, cbaInitialRateBps]

/-- Theorem 4: When not disposed, initial allowance + annual allowance + closing residue = opening residue. -/
theorem building_allowances_conserve_residue (inp : EvalInput)
    (hNotDisp : inp.isDisposed = false) :
    let out := evalRule inp
    out.initialAllowanceCents + out.annualAllowanceCents + out.residueAfterCents =
      inp.residueBeforeCents := by
  dsimp [evalRule]
  simp only [hNotDisp, Bool.false_eq_true, ↓reduceIte]
  have hIaLe : min ((inp.qualifyingCostCents * (buildingSchedule inp.buildingType inp.isNewConstruction inp.firstUsedBefore196566).1) / bpsDenom) inp.residueBeforeCents ≤ inp.residueBeforeCents :=
    Nat.min_le_right _ _
  split <;> omega

/-- Theorem 5: On disposal (s. 35), balancing charge is capped at total allowances granted and mutually exclusive with balancing allowance. -/
theorem balancing_charge_capped_at_total_allowances (inp : EvalInput)
    (hDisp : inp.isDisposed = true) :
    let out := evalRule inp
    out.annualAllowanceCents = 0 ∧
      out.residueAfterCents = 0 ∧
      out.balancingChargeCents ≤ inp.priorAllowancesGrantedCents + out.initialAllowanceCents ∧
      (out.balancingAllowanceCents = 0 ∨ out.balancingChargeCents = 0) := by
  dsimp [evalRule]
  simp only [hDisp, ↓reduceIte]
  split
  · simp
  · split
    · exact ⟨rfl, rfl, Nat.min_le_right _ _, Or.inl rfl⟩
    · simp

/-- Theorem 6: Donation deduction enforces the HK$100 aggregate floor, the percentage cap, and exact conservation. -/
theorem donation_floor_and_cap_invariants (inp : EvalInput) :
    let out := evalRule inp
    (inp.charitableDonationsCents < donationMinFloorCents → out.deductibleDonationCents = 0) ∧
      out.deductibleDonationCents ≤ inp.charitableDonationsCents ∧
      out.deductibleDonationCents ≤ out.donationCapCents ∧
      out.deductibleDonationCents + out.excessDonationNonDeductibleCents =
        inp.charitableDonationsCents := by
  dsimp [evalRule]
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro hLt
    have hF : decide (inp.charitableDonationsCents ≥ donationMinFloorCents) = false :=
      decide_eq_false (by omega)
    simp [hF]
  · split
    · exact Nat.min_le_left _ _
    · exact Nat.zero_le _
  · split
    · exact Nat.min_le_right _ _
    · exact Nat.zero_le _
  · split <;> omega

/-- Theorem 7: Charitable donation cap routes across all three historical statutory regimes and never exceeds 35%. -/
theorem donation_cap_rate_routes_by_cutoff (inp : EvalInput) :
    let k := inp.basisPeriodStartDate.toKey
    let out := evalRule inp
    (k < donationCap25CutoffKey → out.donationCapBps = donationCapPre2003Bps) ∧
      (donationCap25CutoffKey ≤ k → k < donationCap35CutoffKey → out.donationCapBps = donationCap2003To2007Bps) ∧
      (donationCap35CutoffKey ≤ k → out.donationCapBps = donationCapFrom2008Bps) ∧
      out.donationCapBps ≤ donationCapFrom2008Bps := by
  dsimp [evalRule, donationCapRateFor]
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro h1
    have h35 : ¬ (inp.basisPeriodStartDate.toKey ≥ donationCap35CutoffKey) := by
      dsimp [donationCap25CutoffKey, donationCap35CutoffKey] at h1 ⊢; omega
    have h25 : ¬ (inp.basisPeriodStartDate.toKey ≥ donationCap25CutoffKey) := by omega
    simp [h35, h25]
  · intro h1 h2
    have h35 : ¬ (inp.basisPeriodStartDate.toKey ≥ donationCap35CutoffKey) := by omega
    have h25 : inp.basisPeriodStartDate.toKey ≥ donationCap25CutoffKey := by omega
    simp [h35, h25]
  · intro h1
    have h35 : inp.basisPeriodStartDate.toKey ≥ donationCap35CutoffKey := by omega
    simp [h35]
  · split
    · exact Nat.le_refl _
    · split <;> simp [donationCap2003To2007Bps, donationCapPre2003Bps, donationCapFrom2008Bps]

/-- Theorem 8: Deductible charitable donations never exceed assessable profits and cannot create a tax loss. -/
theorem donation_never_creates_loss (inp : EvalInput) :
    let out := evalRule inp
    out.deductibleDonationCents ≤ inp.assessableProfitsBeforeDonationsCents ∧
      out.netProfitsAfterDonationsCents + out.deductibleDonationCents =
        inp.assessableProfitsBeforeDonationsCents := by
  have hBps : donationCapRateFor inp.basisPeriodStartDate.toKey ≤ bpsDenom := by
    dsimp [donationCapRateFor]
    split
    · simp [donationCapFrom2008Bps, bpsDenom]
    · split <;> simp [donationCap2003To2007Bps, donationCapPre2003Bps, bpsDenom]
  have hCapLe :
      (inp.assessableProfitsBeforeDonationsCents * donationCapRateFor inp.basisPeriodStartDate.toKey) / bpsDenom ≤
        inp.assessableProfitsBeforeDonationsCents := by
    have hMul :
        inp.assessableProfitsBeforeDonationsCents * donationCapRateFor inp.basisPeriodStartDate.toKey ≤
          inp.assessableProfitsBeforeDonationsCents * bpsDenom :=
      Nat.mul_le_mul_left _ hBps
    have hDiv := Nat.div_le_div_right hMul (c := bpsDenom)
    simpa [bpsDenom] using hDiv
  have hDedLe : (evalRule inp).deductibleDonationCents ≤ inp.assessableProfitsBeforeDonationsCents := by
    dsimp [evalRule]
    split
    · exact Nat.le_trans (Nat.min_le_right _ _) hCapLe
    · exact Nat.zero_le _
  refine ⟨hDedLe, ?_⟩
  dsimp [evalRule] at hDedLe ⊢
  omega

/-- Theorem 9: s. 19C loss set-off conserves profits and losses, and s. 61B blocks brought-forward loss utilization. -/
theorem loss_set_off_conserves_and_respects_s61b (inp : EvalInput) :
    let out := evalRule inp
    (inp.shareholdingChangeDominantTaxPurpose = true →
      out.s61bAntiAvoidanceFlagged = true ∧
        out.lossSetOffCents = 0 ∧
        out.netChargeableProfitsCents = out.netProfitsAfterDonationsCents) ∧
    out.lossSetOffCents + out.netChargeableProfitsCents = out.netProfitsAfterDonationsCents ∧
    out.lossSetOffCents ≤ inp.broughtForwardLossCents ∧
    (inp.shareholdingChangeDominantTaxPurpose = false →
      out.lossSetOffCents + out.lossCarriedForwardCents =
        inp.broughtForwardLossCents + inp.currentYearLossCents) := by
  dsimp [evalRule]
  cases hFlag : inp.shareholdingChangeDominantTaxPurpose
  · simp only [Bool.false_eq_true, ↓reduceIte, true_implies]
    refine ⟨?_, ?_, ?_, ?_⟩
    · intro h; cases h
    · exact Nat.add_sub_of_le (Nat.min_le_right _ _)
    · exact Nat.min_le_left _ _
    · have hL := Nat.min_le_left inp.broughtForwardLossCents
        (inp.assessableProfitsBeforeDonationsCents -
          if decide (inp.charitableDonationsCents ≥ donationMinFloorCents) = true then
            min inp.charitableDonationsCents
              (inp.assessableProfitsBeforeDonationsCents * donationCapRateFor inp.basisPeriodStartDate.toKey / bpsDenom)
          else 0)
      omega
  · simp

/-- Theorem 10: Increasing brought-forward tax losses never decreases loss set-off or increases net chargeable profits. -/
theorem loss_set_off_monotone_in_brought_forward (inp : EvalInput)
    (bf2 : Nat)
    (hLe : inp.broughtForwardLossCents ≤ bf2) :
    let out1 := evalRule inp
    let out2 := evalRule { inp with broughtForwardLossCents := bf2 }
    out1.lossSetOffCents ≤ out2.lossSetOffCents ∧
      out2.netChargeableProfitsCents ≤ out1.netChargeableProfitsCents := by
  dsimp [evalRule]
  cases hFlag : inp.shareholdingChangeDominantTaxPurpose <;> simp
  omega

/-- Theorem 11: Industrial buildings first used before YA 1965/66 route to the legacy 2% rate and 50-year limit. -/
theorem iba_pre1965_uses_legacy_rate_and_50y_limit (inp : EvalInput)
    (hIba : inp.buildingType = .iba)
    (hPre65 : inp.firstUsedBefore196566 = true) :
    let out := evalRule inp
    out.annualRateBps = ibaPre1965AnnualRateBps ∧
      out.legacyTimeLimitYears = ibaPre1965LegacyTimeLimitYears ∧
      (inp.isNewConstruction = true → out.initialRateBps = ibaInitialRateBps) := by
  refine ⟨?_, ?_, ?_⟩
  · simp [evalRule, buildingSchedule, hIba, hPre65]
  · simp [evalRule, buildingSchedule, hIba, hPre65]
  · intro hNew
    simp [evalRule, buildingSchedule, hIba, hPre65, hNew]

/-! ## Strict CLI Parser & Receipt Renderer -/

/-- Reject leading zeros (except bare `"0"`), whitespace, underscores, signs, and non-ASCII digits. -/
private def parseStrictNatIn (label : String) (lo hi : Nat) (s : String) : Except String Nat :=
  if s.isEmpty || !s.all (fun c => '0' ≤ c && c ≤ '9') then
    .error s!"Invalid non-negative integer for {label}: {s}"
  else if s.length > 1 && s.startsWith "0" then
    .error s!"Leading zeros not permitted for {label}: {s}"
  else
    match s.toNat? with
    | some n =>
      if lo ≤ n && n ≤ hi then .ok n
      else .error s!"{label} out of range ({lo}..{hi}): {s}"
    | none => .error s!"Invalid non-negative integer for {label}: {s}"

private def parseStrictBool01 (label s : String) : Except String Bool :=
  match s with
  | "0" => .ok false
  | "1" => .ok true
  | _ => .error s!"Invalid 0/1 flag for {label}: {s}"

private def parseStrictBuildingType (s : String) : Except String BuildingType :=
  match s with
  | "iba" => .ok .iba
  | "cba" => .ok .cba
  | _ => .error s!"Invalid building_type (expected 'iba' or 'cba'): {s}"

private def isDigitsOnly (s : String) : Bool :=
  !s.isEmpty && s.all (fun c => '0' ≤ c && c ≤ '9')

/-- Reject leading/trailing whitespace, non-ASCII characters, and out-of-range dates. -/
private def parseStrictIsoDate (label s : String) : Except String YMD :=
  match s.splitOn "-" with
  | [yStr, mStr, dStr] =>
    if yStr.length == 4 && mStr.length == 2 && dStr.length == 2 &&
        isDigitsOnly yStr && isDigitsOnly mStr && isDigitsOnly dStr then
      match yStr.toNat?, mStr.toNat?, dStr.toNat? with
      | some y, some m, some d =>
        let maxDay := daysInMonth y m
        if y ≥ 1900 && y ≤ 2100 && m ≥ 1 && m ≤ 12 && d ≥ 1 && d ≤ maxDay then
          .ok { year := y, month := m, day := d }
        else
          .error s!"Invalid YYYY-MM-DD date for {label}: {s}"
      | _, _, _ => .error s!"Invalid YYYY-MM-DD date for {label}: {s}"
    else
      .error s!"Invalid YYYY-MM-DD date for {label}: {s}"
  | _ => .error s!"Invalid YYYY-MM-DD date for {label}: {s}"

/-- Serialize an `EvalResult` into its canonical Proof-Carrying JSON receipt. -/
def renderJsonReceipt (r : EvalResult) : String :=
  jObj [
    ("ok", jBool true),
    ("rule_id", jStr ruleId),
    ("verification_tier", jStr verificationTier),
    ("basis_period_start_date", jStr r.basisPeriodStartDate.toISO),
    ("building_type", jStr r.buildingType.toSlug),
    ("is_new_construction", jBool r.isNewConstruction),
    ("first_used_before_1965_66", jBool r.firstUsedBefore196566),
    ("building_limit_abolished", jBool r.buildingLimitAbolished),
    ("legacy_time_limit_years", jNat r.legacyTimeLimitYears),
    ("time_limit_blocked", jBool r.timeLimitBlocked),
    ("initial_rate_bps", jNat r.initialRateBps),
    ("annual_rate_bps", jNat r.annualRateBps),
    ("initial_allowance_cents", jNat r.initialAllowanceCents),
    ("annual_allowance_cents", jNat r.annualAllowanceCents),
    ("total_building_allowance_cents", jNat r.totalBuildingAllowanceCents),
    ("balancing_allowance_cents", jNat r.balancingAllowanceCents),
    ("balancing_charge_cents", jNat r.balancingChargeCents),
    ("residue_after_cents", jNat r.residueAfterCents),
    ("donation_cap_bps", jNat r.donationCapBps),
    ("donation_floor_met", jBool r.donationFloorMet),
    ("donation_cap_cents", jNat r.donationCapCents),
    ("deductible_donation_cents", jNat r.deductibleDonationCents),
    ("excess_donation_non_deductible_cents", jNat r.excessDonationNonDeductibleCents),
    ("donation_carry_forward_allowed", jBool r.donationCarryForwardAllowed),
    ("net_profits_after_donations_cents", jNat r.netProfitsAfterDonationsCents),
    ("s61b_anti_avoidance_flagged", jBool r.s61bAntiAvoidanceFlagged),
    ("loss_set_off_cents", jNat r.lossSetOffCents),
    ("net_chargeable_profits_cents", jNat r.netChargeableProfitsCents),
    ("loss_carried_forward_cents", jNat r.lossCarriedForwardCents),
    ("loss_carry_forward_indefinite", jBool r.lossCarryForwardIndefinite),
    ("group_loss_relief_allowed", jBool r.groupLossReliefAllowed),
    ("lean_theorems", jArr (leanTheorems.map jStr))
  ]

/--
  `hk-rules cap112-iba-cba <basis_period_start_date> <building_type iba|cba>
  <is_new_construction 0|1> <first_used_before_1965_66 0|1> <years_since_first_use>
  <qualifying_cost_cents> <residue_before_cents> <prior_allowances_granted_cents>
  <is_disposed 0|1> <disposal_proceeds_cents> <assessable_profits_before_donations_cents>
  <charitable_donations_cents> <brought_forward_loss_cents> <current_year_loss_cents>
  <shareholding_change_dominant_tax_purpose 0|1>`
-/
def evalCli
    (startStr btypeStr newStr pre65Str yearsStr costStr resStr priorStr dispStr procStr
      profStr donStr bfLossStr cyLossStr s61bStr : String) : Except String String := do
  let inp : EvalInput := {
    basisPeriodStartDate := ← parseStrictIsoDate "basis_period_start_date" startStr
    buildingType := ← parseStrictBuildingType btypeStr
    isNewConstruction := ← parseStrictBool01 "is_new_construction" newStr
    firstUsedBefore196566 := ← parseStrictBool01 "first_used_before_1965_66" pre65Str
    yearsSinceFirstUse := ← parseStrictNatIn "years_since_first_use" 0 maxYearsSinceFirstUse yearsStr
    qualifyingCostCents := ← parseStrictNatIn "qualifying_cost_cents" 0 maxCentsBound costStr
    residueBeforeCents := ← parseStrictNatIn "residue_before_cents" 0 maxCentsBound resStr
    priorAllowancesGrantedCents := ← parseStrictNatIn "prior_allowances_granted_cents" 0 maxCentsBound priorStr
    isDisposed := ← parseStrictBool01 "is_disposed" dispStr
    disposalProceedsCents := ← parseStrictNatIn "disposal_proceeds_cents" 0 maxCentsBound procStr
    assessableProfitsBeforeDonationsCents := ← parseStrictNatIn "assessable_profits_before_donations_cents" 0 maxCentsBound profStr
    charitableDonationsCents := ← parseStrictNatIn "charitable_donations_cents" 0 maxCentsBound donStr
    broughtForwardLossCents := ← parseStrictNatIn "brought_forward_loss_cents" 0 maxCentsBound bfLossStr
    currentYearLossCents := ← parseStrictNatIn "current_year_loss_cents" 0 maxCentsBound cyLossStr
    shareholdingChangeDominantTaxPurpose := ← parseStrictBool01 "shareholding_change_dominant_tax_purpose" s61bStr
  }
  return renderJsonReceipt (evalRule inp)

private def runCli (args : List String) : IO UInt32 := do
  match args with
  | [startStr, btypeStr, newStr, pre65Str, yearsStr, costStr, resStr, priorStr, dispStr, procStr,
      profStr, donStr, bfLossStr, cyLossStr, s61bStr] =>
    match evalCli startStr btypeStr newStr pre65Str yearsStr costStr resStr priorStr dispStr procStr
        profStr donStr bfLossStr cyLossStr s61bStr with
    | .ok out =>
      IO.println out
      return 0
    | .error err =>
      IO.println (jObj [("ok", jBool false), ("error", jStr err)])
      return 1
  | _ =>
    IO.eprintln "Usage: hk-rules cap112-iba-cba <basis_period_start_date> <building_type iba|cba> <is_new_construction 0|1> <first_used_before_1965_66 0|1> <years_since_first_use> <qualifying_cost_cents> <residue_before_cents> <prior_allowances_granted_cents> <is_disposed 0|1> <disposal_proceeds_cents> <assessable_profits_before_donations_cents> <charitable_donations_cents> <brought_forward_loss_cents> <current_year_loss_cents> <shareholding_change_dominant_tax_purpose 0|1>"
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap112-iba-cba", runCli)
]

end HKRules.Rules.IRD.IbaCbaLossesDonations
