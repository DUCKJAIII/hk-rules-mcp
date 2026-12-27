import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

namespace HKRules.Rules.Cap434.MerchantShippingLlmc

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

inductive ClaimType where
  | personalInjuryDeath
  | otherClaims
  | passengerClaims
deriving DecidableEq, Repr

inductive PersonType where
  | shipowner
  | salvor
  | other
deriving DecidableEq, Repr

structure LlmcInput where
  incidentDate : YMD
  grossTonnage : Nat
  claimType : ClaimType
  claimAmountMilliSdr : Nat
  personType : PersonType
  salvorDeemedTonnageApplies : Bool
  passengerCapacity : Nat
  personalActOrOmission : Bool
  intentToCauseLoss : Bool
  recklessWithKnowledgeLossProbable : Bool
deriving DecidableEq, Repr

structure LlmcResult where
  ok : Bool
  amendedLimitsApply : Bool
  effectiveTonnage : Nat
  conductBarringLimitation : Bool
  limitationAvailable : Bool
  capSdr : Nat
  capMilliSdr : Nat
  claimWithinCap : Bool
  excessMilliSdr : Nat
deriving DecidableEq, Repr

def validDate (d : YMD) : Bool :=
  decide (1900 ≤ d.year ∧ d.year ≤ 2100 ∧ 1 ≤ d.month ∧ d.month ≤ 12 ∧
    1 ≤ d.day ∧ d.day ≤ daysInMonth d.year d.month)

def validInput (input : LlmcInput) : Bool :=
  validDate input.incidentDate && decide (input.grossTonnage ≤ 10000000) &&
    decide (input.claimAmountMilliSdr ≤ 1000000000000000) &&
    decide (input.passengerCapacity ≤ 1000000)

def bandCap (base rate2 rate3 rate4 tonnage : Nat) : Nat :=
  base + min (tonnage - 2000) 28000 * rate2 +
    min (tonnage - 30000) 40000 * rate3 + (tonnage - 70000) * rate4

def amendedPersonalCap (tonnage : Nat) : Nat := bandCap 3020000 1208 906 604 tonnage
def amendedOtherCap (tonnage : Nat) : Nat := bandCap 1510000 604 453 302 tonnage
def priorPersonalCap (tonnage : Nat) : Nat := bandCap 2000000 800 600 400 tonnage
def priorOtherCap (tonnage : Nat) : Nat := bandCap 1000000 400 300 200 tonnage
def passengerCap (capacity : Nat) : Nat := capacity * 175000

def amendedLimitsApply (d : YMD) : Bool := decide (20171204 ≤ d.toKey)

def effectiveTonnage (input : LlmcInput) : Nat :=
  if input.salvorDeemedTonnageApplies && input.personType == .salvor &&
      input.claimType != .passengerClaims then 1500 else input.grossTonnage

def capSdr (input : LlmcInput) : Nat :=
  match input.claimType with
  | .passengerClaims => passengerCap input.passengerCapacity
  | .personalInjuryDeath =>
      if amendedLimitsApply input.incidentDate then
        amendedPersonalCap (effectiveTonnage input)
      else priorPersonalCap (effectiveTonnage input)
  | .otherClaims =>
      if amendedLimitsApply input.incidentDate then
        amendedOtherCap (effectiveTonnage input)
      else priorOtherCap (effectiveTonnage input)

def conductBarring (input : LlmcInput) : Bool :=
  input.personalActOrOmission &&
    (input.intentToCauseLoss || input.recklessWithKnowledgeLossProbable)

def limitationAvailable (input : LlmcInput) : Bool :=
  (input.personType == .shipowner || input.personType == .salvor) &&
    !conductBarring input

def evalLlmc (input : LlmcInput) : LlmcResult :=
  if validInput input then
    { ok := true
      amendedLimitsApply := amendedLimitsApply input.incidentDate
      effectiveTonnage := effectiveTonnage input
      conductBarringLimitation := conductBarring input
      limitationAvailable := limitationAvailable input
      capSdr := capSdr input
      capMilliSdr := capSdr input * 1000
      claimWithinCap := decide (input.claimAmountMilliSdr ≤ capSdr input * 1000)
      excessMilliSdr := input.claimAmountMilliSdr - capSdr input * 1000 }
  else
    { ok := false
      amendedLimitsApply := false
      effectiveTonnage := 0
      conductBarringLimitation := false
      limitationAvailable := false
      capSdr := 0
      capMilliSdr := 0
      claimWithinCap := false
      excessMilliSdr := 0 }

theorem evalLlmc_ok_iff (input : LlmcInput) :
    (evalLlmc input).ok = true ↔ validInput input = true := by
  unfold evalLlmc
  split <;> simp_all

theorem amended_personal_cap_eq_two_mul_other (tonnage : Nat) :
    amendedPersonalCap tonnage = 2 * amendedOtherCap tonnage := by
  unfold amendedPersonalCap amendedOtherCap bandCap
  omega

theorem prior_personal_cap_eq_two_mul_other (tonnage : Nat) :
    priorPersonalCap tonnage = 2 * priorOtherCap tonnage := by
  unfold priorPersonalCap priorOtherCap bandCap
  omega

theorem amended_personal_cap_monotone {a b : Nat} (h : a ≤ b) :
    amendedPersonalCap a ≤ amendedPersonalCap b := by
  unfold amendedPersonalCap bandCap
  omega

theorem amended_other_cap_monotone {a b : Nat} (h : a ≤ b) :
    amendedOtherCap a ≤ amendedOtherCap b := by
  unfold amendedOtherCap bandCap
  omega

theorem passenger_cap_formula (capacity : Nat) :
    passengerCap capacity = capacity * 175000 := rfl

theorem amended_regime_from_cutoff {d : YMD} (h : 20171204 ≤ d.toKey) :
    amendedLimitsApply d = true := by
  unfold amendedLimitsApply
  simp [h]

theorem prior_regime_before_cutoff {d : YMD} (h : d.toKey < 20171204) :
    amendedLimitsApply d = false := by
  unfold amendedLimitsApply
  simp [Nat.not_le.mpr h]

theorem salvor_deemed_tonnage {input : LlmcInput}
    (hp : input.personType = .salvor)
    (hd : input.salvorDeemedTonnageApplies = true)
    (hc : input.claimType ≠ .passengerClaims) :
    effectiveTonnage input = 1500 := by
  unfold effectiveTonnage
  simp [hp, hd, hc]

theorem conduct_barring_blocks_limitation {input : LlmcInput}
    (h : conductBarring input = true) :
    limitationAvailable input = false := by
  unfold limitationAvailable
  simp [h]

theorem other_person_no_limitation {input : LlmcInput}
    (hp : input.personType = .other) :
    limitationAvailable input = false := by
  unfold limitationAvailable
  simp [hp]

theorem claim_within_cap_iff {input : LlmcInput}
    (hv : validInput input = true) :
    (evalLlmc input).claimWithinCap = true ↔
      input.claimAmountMilliSdr ≤ capSdr input * 1000 := by
  unfold evalLlmc
  simp [hv]

theorem excess_eq_claim_sub_cap {input : LlmcInput}
    (hv : validInput input = true) :
    (evalLlmc input).excessMilliSdr =
      input.claimAmountMilliSdr - capSdr input * 1000 := by
  unfold evalLlmc
  simp [hv]

def parseNatStrict (s : String) : Option Nat :=
  if s.isEmpty then none
  else if s.toList.all Char.isDigit then s.toNat? else none

def parseBoolStrict (s : String) : Option Bool :=
  match s with
  | "true" => some true
  | "false" => some false
  | _ => none

def parseClaimType (s : String) : Option ClaimType :=
  match s with
  | "personal_injury_death" => some .personalInjuryDeath
  | "other_claims" => some .otherClaims
  | "passenger_claims" => some .passengerClaims
  | _ => none

def parsePersonType (s : String) : Option PersonType :=
  match s with
  | "shipowner" => some .shipowner
  | "salvor" => some .salvor
  | "other" => some .other
  | _ => none

def parseDateStrict (s : String) : Option YMD :=
  if s.length == 10 then parseISO s else none

def runCli (args : List String) : String :=
  match args with
  | [dateS, tonnageS, claimS, claimAmountS, personS, deemedS, capacityS,
      personalS, intentS, recklessS] =>
    match parseDateStrict dateS, parseNatStrict tonnageS, parseClaimType claimS,
        parseNatStrict claimAmountS, parsePersonType personS,
        parseBoolStrict deemedS, parseNatStrict capacityS,
        parseBoolStrict personalS, parseBoolStrict intentS,
        parseBoolStrict recklessS with
    | some date, some tonnage, some claimType, some claimAmount,
        some personType, some deemed, some capacity, some personal,
        some intent, some reckless =>
      let input : LlmcInput :=
        { incidentDate := date
          grossTonnage := tonnage
          claimType := claimType
          claimAmountMilliSdr := claimAmount
          personType := personType
          salvorDeemedTonnageApplies := deemed
          passengerCapacity := capacity
          personalActOrOmission := personal
          intentToCauseLoss := intent
          recklessWithKnowledgeLossProbable := reckless }
      let result := evalLlmc input
      if result.ok then
        jObj [
          ("ok", jBool true),
          ("incident_date", jStr date.toISO),
          ("amended_limits_apply", jBool result.amendedLimitsApply),
          ("effective_tonnage", jNat result.effectiveTonnage),
          ("conduct_barring_limitation", jBool result.conductBarringLimitation),
          ("limitation_available", jBool result.limitationAvailable),
          ("cap_sdr", jNat result.capSdr),
          ("cap_milli_sdr", jNat result.capMilliSdr),
          ("claim_within_cap", jBool result.claimWithinCap),
          ("excess_milli_sdr", jNat result.excessMilliSdr)]
      else
        jObj [("ok", jBool false), ("error", jStr "invalid input")]
    | _, _, _, _, _, _, _, _, _, _ =>
      jObj [("ok", jBool false), ("error", jStr "invalid input")]
  | _ => jObj [("ok", jBool false), ("error", jStr "invalid input")]

def cliCommands : List (String × (List String → String)) :=
  [("cap434_merchant_shipping_limitation_llmc", runCli)]

end HKRules.Rules.Cap434.MerchantShippingLlmc
