/-
  HKRules.Rules.Banking.ExposureCapital
  Clean-room formalization of Hong Kong Banking Ordinance (Cap. 155 Sch. 7 para. 6 & s. 14)
  three-tier AI authorization gates and Banking (Exposure Limits) Rules (Cap. 155S Parts 2, 7, 8;
  L.N. 152 of 2025), mirroring `hk_cap155s_banking_exposure_eval` in
  `hk_rules_mcp/rules/cap155s_banking_exposure_capital.py`:
  - Cap. 155 Sch. 7 paid-up share capital floors (Licensed Bank HK$300M, RLB HK$100M, DTC HK$25M)
  - Cap. 155 s. 14 / Sch. 1 deposit size and original maturity floors
    (LB any/0, RLB HK$500k/0, DTC HK$100k/3 months)
  - Cap. 155S commencement (`2019-07-01`) and L.N. 152 of 2025 (`2026-01-01`) r. 87(c) routing
  - Part 7 r. 44(1) single counterparty / linked group 25% vs r. 44(2) local G-SIB-to-G-SIB 15%
  - Part 2 r. 11 aggregate non-exempt equity exposure 25%
  - Part 8 r. 87(a) 15% ACPE, r. 87(b) 5% ACNPE, and r. 87(c) ASCP connected natural person cap
    (flat HK$10M pre-2026; lower of HK$20M and 5% of Tier 1 capital from 2026-01-01 under L.N. 152 of 2025 r. 34)

  The exported theorems are stated about `evalBankingExposure` (the function the
  `hk-rules cap155s-banking` CLI calls), except `cap155s_gsib_limit_strictly_tighter_than_general`,
  which is stated directly about `capCents`.
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.Banking.ExposureCapital

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-! ## Parameters -/

/-- Commencement date of Cap. 155S Banking (Exposure Limits) Rules. -/
def cap155sCommencementDate : YMD := { year := 2019, month := 7, day := 1 }

/-- Commencement date of L.N. 152 of 2025 (amending r. 87(c) ASCP cap to HK$20M). -/
def ln1522025CommencementDate : YMD := { year := 2026, month := 1, day := 1 }

/-- Cap. 155 Sch. 7 para. 6 minimum paid-up share capital in integer HK cents. -/
def licensedBankMinCapitalCents : Nat := 30000000000
def rlbMinCapitalCents : Nat := 10000000000
def dtcMinCapitalCents : Nat := 2500000000

/-- Cap. 155 s. 14 / Sch. 1 minimum deposit principal (cents) and original maturity (months). -/
def rlbMinDepositCents : Nat := 50000000
def dtcMinDepositCents : Nat := 10000000
def dtcMinMaturityMonths : Nat := 3

/-- Cap. 155S Tier 1 capital percentage limits in integer basis points (`10000 bps = 100%`). -/
def bpsDenom : Nat := 10000
def part2EquityLimitBps : Nat := 2500
def part7SingleLimitBps : Nat := 2500
def part7GsibPairLimitBps : Nat := 1500
def part8AcpeLimitBps : Nat := 1500
def part8AcnpeLimitBps : Nat := 500

/-- Cap. 155S Part 8 r. 87(c) ASCP monetary caps in integer HK cents. -/
def ascpPre2026CapCents : Nat := 1000000000
def ascp2026CapCents : Nat := 2000000000

/-- Input bounds matching the Python tool (`MAX_AMOUNT_CENTS`, `MAX_MONTHS`). -/
def maxAmountCents : Nat := 1000000000000000
def maxMonths : Nat := 1200

/-! ## Types -/

inductive AiTier where
  | licensedBank
  | restrictedLicenceBank
  | depositTakingCompany
  deriving Repr, DecidableEq

def AiTier.toSlug : AiTier → String
  | .licensedBank => "licensed_bank"
  | .restrictedLicenceBank => "restricted_licence_bank"
  | .depositTakingCompany => "deposit_taking_company"

def AiTier.minCapitalCents : AiTier → Nat
  | .licensedBank => licensedBankMinCapitalCents
  | .restrictedLicenceBank => rlbMinCapitalCents
  | .depositTakingCompany => dtcMinCapitalCents

def AiTier.minDepositCents : AiTier → Nat
  | .licensedBank => 0
  | .restrictedLicenceBank => rlbMinDepositCents
  | .depositTakingCompany => dtcMinDepositCents

def AiTier.minMaturityMonths : AiTier → Nat
  | .licensedBank => 0
  | .restrictedLicenceBank => 0
  | .depositTakingCompany => dtcMinMaturityMonths

structure BankingExposureInput where
  assessmentDate : YMD
  aiTier : AiTier
  paidUpCapitalCents : Nat := 0
  depositAmountCents : Nat := 0
  depositMaturityMonths : Nat := 0
  tier1CapitalCents : Nat := 0
  singleCounterpartyExposureCents : Nat := 0
  isLocalGsib : Bool := false
  counterpartyIsGsib : Bool := false
  equityExposureCents : Nat := 0
  connectedPartiesTotalExposureCents : Nat := 0
  connectedNaturalPersonsTotalExposureCents : Nat := 0
  singleConnectedNaturalPersonExposureCents : Nat := 0
  deriving Repr, DecidableEq

structure BankingExposureResult where
  assessmentDate : YMD
  aiTier : AiTier
  cap155sInForce : Bool
  ln1522025InForce : Bool
  connectedRegime : String
  requiredCapitalFloorCents : Nat
  capitalCompliant : Bool
  capitalShortfallCents : Nat
  minDepositCents : Nat
  minMaturityMonths : Nat
  depositSizeCompliant : Bool
  depositMaturityCompliant : Bool
  depositGateCompliant : Bool
  tierGateCompliant : Bool
  gsibPairLimitApplied : Bool
  singleCounterpartyLimitBps : Nat
  singleCounterpartyLimitCents : Nat
  singleCounterpartyCompliant : Bool
  singleCounterpartyExcessCents : Nat
  equityLimitBps : Nat
  equityLimitCents : Nat
  equityCompliant : Bool
  equityExcessCents : Nat
  acpeLimitBps : Nat
  acpeLimitCents : Nat
  acpeCompliant : Bool
  acpeExcessCents : Nat
  acnpeLimitBps : Nat
  acnpeLimitCents : Nat
  acnpeCompliant : Bool
  acnpeExcessCents : Nat
  ascpMonetaryCapCents : Nat
  ascpLimitCents : Nat
  ascpCompliant : Bool
  ascpExcessCents : Nat
  exposureLimitsCompliant : Bool
  overallCompliant : Bool
  deriving Repr, DecidableEq

/-! ## Helpers & Evaluator -/

def capCents (tier1Cents bps : Nat) : Nat :=
  (tier1Cents * bps) / bpsDenom

def BankingExposureInput.firstError (inp : BankingExposureInput) : Option String :=
  if maxAmountCents < inp.paidUpCapitalCents then
    some s!"Field 'paid_up_capital_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.depositAmountCents then
    some s!"Field 'deposit_amount_cents' out of range (0..{maxAmountCents})."
  else if maxMonths < inp.depositMaturityMonths then
    some s!"Field 'deposit_maturity_months' out of range (0..{maxMonths})."
  else if maxAmountCents < inp.tier1CapitalCents then
    some s!"Field 'tier1_capital_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.singleCounterpartyExposureCents then
    some s!"Field 'single_counterparty_exposure_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.equityExposureCents then
    some s!"Field 'equity_exposure_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.connectedPartiesTotalExposureCents then
    some s!"Field 'connected_parties_total_exposure_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.connectedNaturalPersonsTotalExposureCents then
    some s!"Field 'connected_natural_persons_total_exposure_cents' out of range (0..{maxAmountCents})."
  else if maxAmountCents < inp.singleConnectedNaturalPersonExposureCents then
    some s!"Field 'single_connected_natural_person_exposure_cents' out of range (0..{maxAmountCents})."
  else
    none

def BankingExposureInput.receipt (inp : BankingExposureInput) : BankingExposureResult :=
  let cap155sInForce := decide (cap155sCommencementDate.toKey ≤ inp.assessmentDate.toKey)
  let ln152InForce := decide (ln1522025CommencementDate.toKey ≤ inp.assessmentDate.toKey)
  let connRegime :=
    if !cap155sInForce then "pre_cap155s"
    else if ln152InForce then "cap155s_ln152_2025_ascp_20m"
    else "cap155s_2019_ascp_10m"
  let reqCap := inp.aiTier.minCapitalCents
  let minDep := inp.aiTier.minDepositCents
  let minMat := inp.aiTier.minMaturityMonths
  let capOk := decide (reqCap ≤ inp.paidUpCapitalCents)
  let capShort := if capOk then 0 else reqCap - inp.paidUpCapitalCents
  let depSizeOk := decide (minDep ≤ inp.depositAmountCents)
  let depMatOk := decide (minMat ≤ inp.depositMaturityMonths)
  let depGateOk := depSizeOk && depMatOk
  let tierOk := capOk && depGateOk
  let gsibPair := inp.isLocalGsib && inp.counterpartyIsGsib
  let singleBps := if gsibPair then part7GsibPairLimitBps else part7SingleLimitBps
  let singleLim := capCents inp.tier1CapitalCents singleBps
  let singleOk := !cap155sInForce || decide (inp.singleCounterpartyExposureCents ≤ singleLim)
  let singleExc := if singleOk then 0 else inp.singleCounterpartyExposureCents - singleLim
  let equityLim := capCents inp.tier1CapitalCents part2EquityLimitBps
  let equityOk := !cap155sInForce || decide (inp.equityExposureCents ≤ equityLim)
  let equityExc := if equityOk then 0 else inp.equityExposureCents - equityLim
  let acpeLim := capCents inp.tier1CapitalCents part8AcpeLimitBps
  let acpeOk := !cap155sInForce || decide (inp.connectedPartiesTotalExposureCents ≤ acpeLim)
  let acpeExc := if acpeOk then 0 else inp.connectedPartiesTotalExposureCents - acpeLim
  let acnpeLim := capCents inp.tier1CapitalCents part8AcnpeLimitBps
  let acnpeOk := !cap155sInForce || decide (inp.connectedNaturalPersonsTotalExposureCents ≤ acnpeLim)
  let acnpeExc := if acnpeOk then 0 else inp.connectedNaturalPersonsTotalExposureCents - acnpeLim
  let ascpMon := if ln152InForce then ascp2026CapCents else ascpPre2026CapCents
  let ascpLim := if ln152InForce then Nat.min ascp2026CapCents acnpeLim else ascpPre2026CapCents
  let ascpOk := !cap155sInForce || decide (inp.singleConnectedNaturalPersonExposureCents ≤ ascpLim)
  let ascpExc := if ascpOk then 0 else inp.singleConnectedNaturalPersonExposureCents - ascpLim
  let expOk := singleOk && equityOk && acpeOk && acnpeOk && ascpOk
  let overall := tierOk && expOk
  {
    assessmentDate := inp.assessmentDate
    aiTier := inp.aiTier
    cap155sInForce := cap155sInForce
    ln1522025InForce := ln152InForce
    connectedRegime := connRegime
    requiredCapitalFloorCents := reqCap
    capitalCompliant := capOk
    capitalShortfallCents := capShort
    minDepositCents := minDep
    minMaturityMonths := minMat
    depositSizeCompliant := depSizeOk
    depositMaturityCompliant := depMatOk
    depositGateCompliant := depGateOk
    tierGateCompliant := tierOk
    gsibPairLimitApplied := gsibPair
    singleCounterpartyLimitBps := singleBps
    singleCounterpartyLimitCents := singleLim
    singleCounterpartyCompliant := singleOk
    singleCounterpartyExcessCents := singleExc
    equityLimitBps := part2EquityLimitBps
    equityLimitCents := equityLim
    equityCompliant := equityOk
    equityExcessCents := equityExc
    acpeLimitBps := part8AcpeLimitBps
    acpeLimitCents := acpeLim
    acpeCompliant := acpeOk
    acpeExcessCents := acpeExc
    acnpeLimitBps := part8AcnpeLimitBps
    acnpeLimitCents := acnpeLim
    acnpeCompliant := acnpeOk
    acnpeExcessCents := acnpeExc
    ascpMonetaryCapCents := ascpMon
    ascpLimitCents := ascpLim
    ascpCompliant := ascpOk
    ascpExcessCents := ascpExc
    exposureLimitsCompliant := expOk
    overallCompliant := overall
  }

/-- `hk_cap155s_banking_exposure_eval`: first validation error, or the receipt. Called by the CLI. -/
def evalBankingExposure (inp : BankingExposureInput) : Except String BankingExposureResult :=
  match inp.firstError with
  | some msg => .error msg
  | none => .ok inp.receipt

/-! ## Helper Lemmas -/

private theorem eval_ok_iff (inp : BankingExposureInput) (r : BankingExposureResult) :
    evalBankingExposure inp = .ok r ↔ inp.firstError = none ∧ inp.receipt = r := by
  unfold evalBankingExposure
  cases inp.firstError <;> simp

private theorem capCents_mono (t1 t2 bps : Nat) (h : t1 ≤ t2) :
    capCents t1 bps ≤ capCents t2 bps := by
  unfold capCents
  exact Nat.div_le_div_right (Nat.mul_le_mul_right bps h)

private theorem excess_eq_sub (e l : Nat) :
    (if e ≤ l then 0 else e - l) = e - l := by
  by_cases h : e ≤ l <;> simp [h]

private theorem excess_mono (e l₁ l₂ : Nat) (h : l₁ ≤ l₂) :
    (if e ≤ l₂ then 0 else e - l₂) ≤ (if e ≤ l₁ then 0 else e - l₁) := by
  rw [excess_eq_sub, excess_eq_sub]; omega

private theorem bool_excess_eq_sub (e l : Nat) :
    (if decide (e ≤ l) = true then 0 else e - l) = e - l := by
  by_cases h : e ≤ l <;> simp [h]

private theorem bool_excess_mono (e l₁ l₂ : Nat) (h : l₁ ≤ l₂) :
    (if decide (e ≤ l₂) = true then 0 else e - l₂) ≤ (if decide (e ≤ l₁) = true then 0 else e - l₁) := by
  rw [bool_excess_eq_sub, bool_excess_eq_sub]; omega

/-! ## Exported General-Property Theorems -/

/-- Cap. 155 Sch. 7 para. 6 minimum paid-up share capital floors (LB HK$300M, RLB HK$100M, DTC HK$25M)
    and exact shortfall calculation. -/
theorem cap155_sch7_capital_floors_exact
    (inp : BankingExposureInput) (r : BankingExposureResult) (h : evalBankingExposure inp = .ok r) :
    r.requiredCapitalFloorCents = inp.aiTier.minCapitalCents ∧
      (inp.aiTier = .licensedBank → r.requiredCapitalFloorCents = 30000000000) ∧
      (inp.aiTier = .restrictedLicenceBank → r.requiredCapitalFloorCents = 10000000000) ∧
      (inp.aiTier = .depositTakingCompany → r.requiredCapitalFloorCents = 2500000000) ∧
      (r.capitalCompliant = true ↔ r.requiredCapitalFloorCents ≤ inp.paidUpCapitalCents) ∧
      r.capitalShortfallCents = r.requiredCapitalFloorCents - inp.paidUpCapitalCents := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold BankingExposureInput.receipt
  refine ⟨rfl, ?_, ?_, ?_, ?_, ?_⟩
  · intro ht; simp [ht, AiTier.minCapitalCents, licensedBankMinCapitalCents]
  · intro ht; simp [ht, AiTier.minCapitalCents, rlbMinCapitalCents]
  · intro ht; simp [ht, AiTier.minCapitalCents, dtcMinCapitalCents]
  · simp [decide_eq_true_eq]
  · dsimp only
    by_cases hOk : inp.aiTier.minCapitalCents ≤ inp.paidUpCapitalCents
    · simp [hOk]
    · simp [hOk]

/-- Cap. 155 s. 14 / Sch. 1 deposit size and original maturity floors per AI tier. -/
theorem cap155_deposit_size_and_maturity_gates
    (inp : BankingExposureInput) (r : BankingExposureResult) (h : evalBankingExposure inp = .ok r) :
    (inp.aiTier = .licensedBank → r.depositGateCompliant = true) ∧
      (inp.aiTier = .restrictedLicenceBank →
        (r.depositGateCompliant = true ↔ rlbMinDepositCents ≤ inp.depositAmountCents)) ∧
      (inp.aiTier = .depositTakingCompany →
        (r.depositGateCompliant = true ↔
          dtcMinDepositCents ≤ inp.depositAmountCents ∧ dtcMinMaturityMonths ≤ inp.depositMaturityMonths)) ∧
      (r.overallCompliant = true → r.tierGateCompliant = true) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold BankingExposureInput.receipt
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro ht; simp [ht, AiTier.minDepositCents, AiTier.minMaturityMonths]
  · intro ht; simp [ht, AiTier.minDepositCents, AiTier.minMaturityMonths]
  · intro ht; simp [ht, AiTier.minDepositCents, AiTier.minMaturityMonths]
  · intro ho; dsimp only at ho ⊢; rw [Bool.and_eq_true] at ho; exact ho.1

/-- Cap. 155S commencement (`2019-07-01`) and L.N. 152 of 2025 (`2026-01-01`) r. 87(c) routing. -/
theorem cap155s_commencement_and_ln152_cutoff_routing
    (inp : BankingExposureInput) (r : BankingExposureResult) (h : evalBankingExposure inp = .ok r) :
    r.cap155sInForce = decide (cap155sCommencementDate.toKey ≤ inp.assessmentDate.toKey) ∧
      r.ln1522025InForce = decide (ln1522025CommencementDate.toKey ≤ inp.assessmentDate.toKey) ∧
      (r.cap155sInForce = false →
        r.connectedRegime = "pre_cap155s" ∧
          r.exposureLimitsCompliant = true ∧
          r.singleCounterpartyExcessCents = 0 ∧
          r.equityExcessCents = 0 ∧
          r.acpeExcessCents = 0 ∧
          r.acnpeExcessCents = 0 ∧
          r.ascpExcessCents = 0) ∧
      (r.cap155sInForce = true → r.ln1522025InForce = false →
        r.connectedRegime = "cap155s_2019_ascp_10m" ∧ r.ascpMonetaryCapCents = ascpPre2026CapCents) ∧
      (r.cap155sInForce = true → r.ln1522025InForce = true →
        r.connectedRegime = "cap155s_ln152_2025_ascp_20m" ∧ r.ascpMonetaryCapCents = ascp2026CapCents) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold BankingExposureInput.receipt
  cases hC : decide (cap155sCommencementDate.toKey ≤ inp.assessmentDate.toKey) <;>
    cases hL : decide (ln1522025CommencementDate.toKey ≤ inp.assessmentDate.toKey) <;>
    simp

/-- Part 7 r. 44 single counterparty / linked group limit: 25% general vs 15% local G-SIB-to-G-SIB,
    with exact integer cent scaling (`exposure ≤ floor(tier1 * bps / 10000) ↔ exposure * 10000 ≤ tier1 * bps`). -/
theorem cap155s_part7_large_exposure_gsib_gate
    (inp : BankingExposureInput) (r : BankingExposureResult) (h : evalBankingExposure inp = .ok r) :
    r.gsibPairLimitApplied = (inp.isLocalGsib && inp.counterpartyIsGsib) ∧
      r.singleCounterpartyLimitBps = (if r.gsibPairLimitApplied then 1500 else 2500) ∧
      r.singleCounterpartyLimitCents = (inp.tier1CapitalCents * r.singleCounterpartyLimitBps) / bpsDenom ∧
      (r.cap155sInForce = true →
        (r.singleCounterpartyCompliant = true ↔
          inp.singleCounterpartyExposureCents * bpsDenom ≤
            inp.tier1CapitalCents * r.singleCounterpartyLimitBps) ∧
        r.singleCounterpartyExcessCents =
          inp.singleCounterpartyExposureCents - r.singleCounterpartyLimitCents) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold BankingExposureInput.receipt capCents
  refine ⟨rfl, ?_, rfl, ?_⟩
  · cases hG : inp.isLocalGsib <;> cases hC : inp.counterpartyIsGsib <;>
      simp [part7GsibPairLimitBps, part7SingleLimitBps]
  · intro hIn
    have hIn' : decide (cap155sCommencementDate.toKey ≤ inp.assessmentDate.toKey) = true := hIn
    dsimp only
    simp only [hIn', Bool.not_true, Bool.false_or, decide_eq_true_eq]
    constructor
    · exact Nat.le_div_iff_mul_le (by decide : 0 < bpsDenom)
    · exact excess_eq_sub _ _

/-- Part 2 r. 11 aggregate non-exempt equity exposure cap: 25% of Tier 1 capital and exact excess. -/
theorem cap155s_part2_equity_exposure_cap
    (inp : BankingExposureInput) (r : BankingExposureResult) (h : evalBankingExposure inp = .ok r) :
    r.equityLimitBps = 2500 ∧
      r.equityLimitCents = (inp.tier1CapitalCents * 2500) / bpsDenom ∧
      (r.cap155sInForce = true →
        (r.equityCompliant = true ↔ inp.equityExposureCents * bpsDenom ≤ inp.tier1CapitalCents * 2500) ∧
        r.equityExcessCents = inp.equityExposureCents - r.equityLimitCents) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold BankingExposureInput.receipt capCents
  refine ⟨rfl, rfl, ?_⟩
  intro hIn
  have hIn' : decide (cap155sCommencementDate.toKey ≤ inp.assessmentDate.toKey) = true := hIn
  dsimp only
  simp only [hIn', Bool.not_true, Bool.false_or, decide_eq_true_eq]
  exact ⟨Nat.le_div_iff_mul_le (by decide : 0 < bpsDenom), excess_eq_sub _ _⟩

/-- Part 8 r. 87 connected-party caps: 15% ACPE, 5% ACNPE, and r. 87(c) ASCP
    (flat HK$10M pre-2026; `min(HK$20M, 5% Tier 1)` from `2026-01-01` under L.N. 152 of 2025 r. 34). -/
theorem cap155s_part8_connected_party_caps
    (inp : BankingExposureInput) (r : BankingExposureResult) (h : evalBankingExposure inp = .ok r) :
    r.acpeLimitBps = 1500 ∧
      r.acnpeLimitBps = 500 ∧
      r.acpeLimitCents = (inp.tier1CapitalCents * 1500) / bpsDenom ∧
      r.acnpeLimitCents = (inp.tier1CapitalCents * 500) / bpsDenom ∧
      r.ascpLimitCents =
        (if r.ln1522025InForce then Nat.min r.ascpMonetaryCapCents r.acnpeLimitCents
         else r.ascpMonetaryCapCents) ∧
      (r.cap155sInForce = true →
        (r.acpeCompliant = true ↔ inp.connectedPartiesTotalExposureCents ≤ r.acpeLimitCents) ∧
        (r.acnpeCompliant = true ↔ inp.connectedNaturalPersonsTotalExposureCents ≤ r.acnpeLimitCents) ∧
        (r.ascpCompliant = true ↔ inp.singleConnectedNaturalPersonExposureCents ≤ r.ascpLimitCents) ∧
        r.acpeExcessCents = inp.connectedPartiesTotalExposureCents - r.acpeLimitCents ∧
        r.acnpeExcessCents = inp.connectedNaturalPersonsTotalExposureCents - r.acnpeLimitCents ∧
        r.ascpExcessCents = inp.singleConnectedNaturalPersonExposureCents - r.ascpLimitCents) := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp r).mp h
  unfold BankingExposureInput.receipt capCents
  refine ⟨rfl, rfl, rfl, rfl, ?_, ?_⟩
  · cases hL : decide (ln1522025CommencementDate.toKey ≤ inp.assessmentDate.toKey) <;> simp
  intro hIn
  have hIn' : decide (cap155sCommencementDate.toKey ≤ inp.assessmentDate.toKey) = true := hIn
  dsimp only
  simp only [hIn', Bool.not_true, Bool.false_or, decide_eq_true_eq]
  exact ⟨trivial, trivial, trivial, excess_eq_sub _ _, excess_eq_sub _ _, excess_eq_sub _ _⟩

/-- Inter-G-SIB 15% cap is always ≤ the 25% general cap, and strictly smaller when `tier1 ≥ 100` (HK$1.00). -/
theorem cap155s_gsib_limit_strictly_tighter_than_general (tier1Cents : Nat) :
    capCents tier1Cents part7GsibPairLimitBps ≤ capCents tier1Cents part7SingleLimitBps ∧
      (100 ≤ tier1Cents →
        capCents tier1Cents part7GsibPairLimitBps < capCents tier1Cents part7SingleLimitBps) := by
  unfold capCents part7GsibPairLimitBps part7SingleLimitBps bpsDenom
  constructor
  · exact Nat.div_le_div_right (Nat.mul_le_mul_left tier1Cents (by decide))
  · intro h100
    omega

/-- Monotonicity: raising paid-up share capital and Tier 1 capital (holding tier, date, flags,
    and exposures fixed) preserves compliance and weakly decreases every shortfall/excess. -/
theorem cap155s_tier1_capital_and_paid_up_monotonic
    (inp₁ inp₂ : BankingExposureInput) (r₁ r₂ : BankingExposureResult)
    (h₁ : evalBankingExposure inp₁ = .ok r₁)
    (h₂ : evalBankingExposure inp₂ = .ok r₂)
    (hDate : inp₁.assessmentDate = inp₂.assessmentDate)
    (hTier : inp₁.aiTier = inp₂.aiTier)
    (hPaid : inp₁.paidUpCapitalCents ≤ inp₂.paidUpCapitalCents)
    (hDep : inp₁.depositAmountCents = inp₂.depositAmountCents)
    (hMat : inp₁.depositMaturityMonths = inp₂.depositMaturityMonths)
    (hT1 : inp₁.tier1CapitalCents ≤ inp₂.tier1CapitalCents)
    (hSingle : inp₁.singleCounterpartyExposureCents = inp₂.singleCounterpartyExposureCents)
    (hGsib1 : inp₁.isLocalGsib = inp₂.isLocalGsib)
    (hGsib2 : inp₁.counterpartyIsGsib = inp₂.counterpartyIsGsib)
    (hEq : inp₁.equityExposureCents = inp₂.equityExposureCents)
    (hAcpe : inp₁.connectedPartiesTotalExposureCents = inp₂.connectedPartiesTotalExposureCents)
    (hAcnpe : inp₁.connectedNaturalPersonsTotalExposureCents = inp₂.connectedNaturalPersonsTotalExposureCents)
    (hAscp : inp₁.singleConnectedNaturalPersonExposureCents = inp₂.singleConnectedNaturalPersonExposureCents) :
    (r₁.overallCompliant = true → r₂.overallCompliant = true) ∧
      r₂.capitalShortfallCents ≤ r₁.capitalShortfallCents ∧
      r₂.singleCounterpartyExcessCents ≤ r₁.singleCounterpartyExcessCents ∧
      r₂.equityExcessCents ≤ r₁.equityExcessCents ∧
      r₂.acpeExcessCents ≤ r₁.acpeExcessCents ∧
      r₂.acnpeExcessCents ≤ r₁.acnpeExcessCents ∧
      r₂.ascpExcessCents ≤ r₁.ascpExcessCents := by
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp₁ r₁).mp h₁
  obtain ⟨-, rfl⟩ := (eval_ok_iff inp₂ r₂).mp h₂
  unfold BankingExposureInput.receipt
  dsimp only
  rw [← hDate, ← hTier, ← hDep, ← hMat, ← hSingle, ← hGsib1, ← hGsib2, ← hEq, ← hAcpe, ← hAcnpe, ← hAscp]
  have hEL : capCents inp₁.tier1CapitalCents part2EquityLimitBps ≤ capCents inp₂.tier1CapitalCents part2EquityLimitBps :=
    capCents_mono _ _ _ hT1
  have hAP : capCents inp₁.tier1CapitalCents part8AcpeLimitBps ≤ capCents inp₂.tier1CapitalCents part8AcpeLimitBps :=
    capCents_mono _ _ _ hT1
  have hAN : capCents inp₁.tier1CapitalCents part8AcnpeLimitBps ≤ capCents inp₂.tier1CapitalCents part8AcnpeLimitBps :=
    capCents_mono _ _ _ hT1
  have hMinAN : Nat.min ascp2026CapCents (capCents inp₁.tier1CapitalCents part8AcnpeLimitBps) ≤
      Nat.min ascp2026CapCents (capCents inp₂.tier1CapitalCents part8AcnpeLimitBps) :=
    Nat.le_min.mpr ⟨Nat.min_le_left _ _, Nat.le_trans (Nat.min_le_right _ _) hAN⟩
  have hAS : ∀ b : Bool,
      (if b then Nat.min ascp2026CapCents (capCents inp₁.tier1CapitalCents part8AcnpeLimitBps)
       else ascpPre2026CapCents) ≤
      (if b then Nat.min ascp2026CapCents (capCents inp₂.tier1CapitalCents part8AcnpeLimitBps)
       else ascpPre2026CapCents) :=
    fun b => by
      cases b
      · simp
      · simpa using hMinAN
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · intro ho
    simp only [Bool.and_eq_true, Bool.or_eq_true, decide_eq_true_eq] at ho ⊢
    refine ⟨⟨by omega, ho.1.2⟩, ⟨⟨⟨⟨?_, ?_⟩, ?_⟩, ?_⟩, ?_⟩⟩
    · rcases ho.2.1.1.1.1 with hOff | hLe
      · exact Or.inl hOff
      · exact Or.inr (Nat.le_trans hLe (capCents_mono _ _ _ hT1))
    · rcases ho.2.1.1.1.2 with hOff | hLe
      · exact Or.inl hOff
      · exact Or.inr (Nat.le_trans hLe hEL)
    · rcases ho.2.1.1.2 with hOff | hLe
      · exact Or.inl hOff
      · exact Or.inr (Nat.le_trans hLe hAP)
    · rcases ho.2.1.2 with hOff | hLe
      · exact Or.inl hOff
      · exact Or.inr (Nat.le_trans hLe hAN)
    · rcases ho.2.2 with hOff | hLe
      · exact Or.inl hOff
      · exact Or.inr (by
          by_cases hL : ln1522025CommencementDate.toKey ≤ inp₁.assessmentDate.toKey
          · simp only [hL, ↓reduceIte] at hLe ⊢
            exact Nat.le_trans hLe hMinAN
          · simp only [hL, ↓reduceIte] at hLe ⊢
            exact hLe)
  · by_cases c1 : inp₁.aiTier.minCapitalCents ≤ inp₁.paidUpCapitalCents
    · have c2 : inp₁.aiTier.minCapitalCents ≤ inp₂.paidUpCapitalCents := by omega
      simp [c1, c2]
    · by_cases c2 : inp₁.aiTier.minCapitalCents ≤ inp₂.paidUpCapitalCents
      · simp [c1, c2]
      · simp [c1, c2]; omega
  · cases hIn : decide (cap155sCommencementDate.toKey ≤ inp₁.assessmentDate.toKey)
    · simp
    · simp only [Bool.not_true, Bool.false_or]
      exact bool_excess_mono _ _ _ (capCents_mono _ _ _ hT1)
  · cases hIn : decide (cap155sCommencementDate.toKey ≤ inp₁.assessmentDate.toKey)
    · simp
    · simp only [Bool.not_true, Bool.false_or]
      exact bool_excess_mono _ _ _ hEL
  · cases hIn : decide (cap155sCommencementDate.toKey ≤ inp₁.assessmentDate.toKey)
    · simp
    · simp only [Bool.not_true, Bool.false_or]
      exact bool_excess_mono _ _ _ hAP
  · cases hIn : decide (cap155sCommencementDate.toKey ≤ inp₁.assessmentDate.toKey)
    · simp
    · simp only [Bool.not_true, Bool.false_or]
      exact bool_excess_mono _ _ _ hAN
  · cases hIn : decide (cap155sCommencementDate.toKey ≤ inp₁.assessmentDate.toKey)
    · simp
    · simp only [Bool.not_true, Bool.false_or]
      exact bool_excess_mono _ _ _ (hAS _)

/-! ## CLI -/

def cap155sLeanTheorems : List String := [
  "HKRules.Rules.Banking.ExposureCapital.cap155_sch7_capital_floors_exact",
  "HKRules.Rules.Banking.ExposureCapital.cap155_deposit_size_and_maturity_gates",
  "HKRules.Rules.Banking.ExposureCapital.cap155s_commencement_and_ln152_cutoff_routing",
  "HKRules.Rules.Banking.ExposureCapital.cap155s_part7_large_exposure_gsib_gate",
  "HKRules.Rules.Banking.ExposureCapital.cap155s_part2_equity_exposure_cap",
  "HKRules.Rules.Banking.ExposureCapital.cap155s_part8_connected_party_caps",
  "HKRules.Rules.Banking.ExposureCapital.cap155s_gsib_limit_strictly_tighter_than_general",
  "HKRules.Rules.Banking.ExposureCapital.cap155s_tier1_capital_and_paid_up_monotonic"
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

private def parseAiTier (s : String) : Except String AiTier :=
  if s == "licensed_bank" then .ok .licensedBank
  else if s == "restricted_licence_bank" then .ok .restrictedLicenceBank
  else if s == "deposit_taking_company" then .ok .depositTakingCompany
  else .error s!"Unsupported ai_tier: {s}"

/--
  `hk-rules cap155s-banking <assessment_date> <ai_tier> <paid_up_capital_cents>
  <deposit_amount_cents> <deposit_maturity_months> <tier1_capital_cents>
  <single_counterparty_exposure_cents> <is_local_gsib> <counterparty_is_gsib>
  <equity_exposure_cents> <connected_parties_total_exposure_cents>
  <connected_natural_persons_total_exposure_cents> <single_connected_natural_person_exposure_cents>`.
-/
def evalBankingExposureCli (args : List String) : Except String String := do
  match args with
  | [dateStr, tierStr, paidStr, depStr, matStr, t1Str, singleStr, localGsibStr, cpGsibStr,
     eqStr, acpeStr, acnpeStr, ascpStr] =>
    let inp : BankingExposureInput := {
      assessmentDate := ← parseIsoStrict "assessment_date" dateStr
      aiTier := ← parseAiTier tierStr
      paidUpCapitalCents := ← parseNatStrict "paid_up_capital_cents" paidStr
      depositAmountCents := ← parseNatStrict "deposit_amount_cents" depStr
      depositMaturityMonths := ← parseNatStrict "deposit_maturity_months" matStr
      tier1CapitalCents := ← parseNatStrict "tier1_capital_cents" t1Str
      singleCounterpartyExposureCents := ← parseNatStrict "single_counterparty_exposure_cents" singleStr
      isLocalGsib := ← parseBoolStrict "is_local_gsib" localGsibStr
      counterpartyIsGsib := ← parseBoolStrict "counterparty_is_gsib" cpGsibStr
      equityExposureCents := ← parseNatStrict "equity_exposure_cents" eqStr
      connectedPartiesTotalExposureCents := ← parseNatStrict "connected_parties_total_exposure_cents" acpeStr
      connectedNaturalPersonsTotalExposureCents := ← parseNatStrict "connected_natural_persons_total_exposure_cents" acnpeStr
      singleConnectedNaturalPersonExposureCents := ← parseNatStrict "single_connected_natural_person_exposure_cents" ascpStr
    }
    let r ← evalBankingExposure inp
    return jObj [
      ("ok", jBool true),
      ("rule_id", jStr "hkma.cap155s.banking_exposure_capital"),
      ("verification_tier", jStr "tier3_lean4_proved"),
      ("assessment_date", jStr r.assessmentDate.toISO),
      ("ai_tier", jStr r.aiTier.toSlug),
      ("cap155s_in_force", jBool r.cap155sInForce),
      ("ln152_2025_in_force", jBool r.ln1522025InForce),
      ("connected_regime", jStr r.connectedRegime),
      ("required_capital_floor_cents", jNat r.requiredCapitalFloorCents),
      ("capital_compliant", jBool r.capitalCompliant),
      ("capital_shortfall_cents", jNat r.capitalShortfallCents),
      ("min_deposit_cents", jNat r.minDepositCents),
      ("min_maturity_months", jNat r.minMaturityMonths),
      ("deposit_size_compliant", jBool r.depositSizeCompliant),
      ("deposit_maturity_compliant", jBool r.depositMaturityCompliant),
      ("deposit_gate_compliant", jBool r.depositGateCompliant),
      ("tier_gate_compliant", jBool r.tierGateCompliant),
      ("gsib_pair_limit_applied", jBool r.gsibPairLimitApplied),
      ("single_counterparty_limit_bps", jNat r.singleCounterpartyLimitBps),
      ("single_counterparty_limit_cents", jNat r.singleCounterpartyLimitCents),
      ("single_counterparty_compliant", jBool r.singleCounterpartyCompliant),
      ("single_counterparty_excess_cents", jNat r.singleCounterpartyExcessCents),
      ("equity_limit_bps", jNat r.equityLimitBps),
      ("equity_limit_cents", jNat r.equityLimitCents),
      ("equity_compliant", jBool r.equityCompliant),
      ("equity_excess_cents", jNat r.equityExcessCents),
      ("acpe_limit_bps", jNat r.acpeLimitBps),
      ("acpe_limit_cents", jNat r.acpeLimitCents),
      ("acpe_compliant", jBool r.acpeCompliant),
      ("acpe_excess_cents", jNat r.acpeExcessCents),
      ("acnpe_limit_bps", jNat r.acnpeLimitBps),
      ("acnpe_limit_cents", jNat r.acnpeLimitCents),
      ("acnpe_compliant", jBool r.acnpeCompliant),
      ("acnpe_excess_cents", jNat r.acnpeExcessCents),
      ("ascp_monetary_cap_cents", jNat r.ascpMonetaryCapCents),
      ("ascp_limit_cents", jNat r.ascpLimitCents),
      ("ascp_compliant", jBool r.ascpCompliant),
      ("ascp_excess_cents", jNat r.ascpExcessCents),
      ("exposure_limits_compliant", jBool r.exposureLimitsCompliant),
      ("overall_compliant", jBool r.overallCompliant),
      ("lean_theorems", jArr (cap155sLeanTheorems.map jStr))
    ]
  | _ => .error "expected 13 arguments"

private def runBankingExposureCli (args : List String) : IO UInt32 := do
  if args.length != 13 then
    IO.eprintln "Usage: hk-rules cap155s-banking <assessment_date> <ai_tier> <paid_up_capital_cents> <deposit_amount_cents> <deposit_maturity_months> <tier1_capital_cents> <single_counterparty_exposure_cents> <is_local_gsib> <counterparty_is_gsib> <equity_exposure_cents> <connected_parties_total_exposure_cents> <connected_natural_persons_total_exposure_cents> <single_connected_natural_person_exposure_cents>"
    return 1
  match evalBankingExposureCli args with
  | .ok out =>
    IO.println out
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap155s-banking", runBankingExposureCli)
]

end HKRules.Rules.Banking.ExposureCapital
