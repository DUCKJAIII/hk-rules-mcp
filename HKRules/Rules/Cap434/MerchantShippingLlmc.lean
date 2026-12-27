import HKRules.Core

namespace HKRules.Rules.Cap434.MerchantShippingLlmc

open HKRules.Core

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
  incidentDate : Nat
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
  amendedLimitsApply : Bool
  effectiveTonnage : Nat
  conductBarringLimitation : Bool
  limitationAvailable : Bool
  capSdr : Nat
  capMilliSdr : Nat
  claimWithinCap : Bool
  excessMilliSdr : Nat
deriving DecidableEq, Repr

def bandCap (base rate2 rate3 rate4 tonnage : Nat) : Nat :=
  base + min (tonnage - 2000) 28000 * rate2 + min (tonnage - 30000) 40000 * rate3 +
    (tonnage - 70000) * rate4

def amendedPersonalCap (tonnage : Nat) : Nat := bandCap 3020000 1208 906 604 tonnage
def amendedOtherCap (tonnage : Nat) : Nat := bandCap 1510000 604 453 302 tonnage
def priorPersonalCap (tonnage : Nat) : Nat := bandCap 2000000 800 600 400 tonnage
def priorOtherCap (tonnage : Nat) : Nat := bandCap 1000000 400 300 200 tonnage
def passengerCap (capacity : Nat) : Nat := capacity * 175000

def LlmcInput.amended (input : LlmcInput) : Bool := 20171204 <= input.incidentDate

def LlmcInput.effectiveTonnage (input : LlmcInput) : Nat :=
  if input.salvorDeemedTonnageApplies then 1500 else input.grossTonnage

def LlmcInput.capSdr (input : LlmcInput) : Nat :=
  match input.claimType with
  | .passengerClaims => passengerCap input.passengerCapacity
  | .personalInjuryDeath =>
      if input.amended then amendedPersonalCap input.effectiveTonnage
      else priorPersonalCap input.effectiveTonnage
  | .otherClaims =>
      if input.amended then amendedOtherCap input.effectiveTonnage
      else priorOtherCap input.effectiveTonnage

def LlmcInput.conductBarring (input : LlmcInput) : Bool :=
  input.personalActOrOmission && (input.intentToCauseLoss || input.recklessWithKnowledgeLossProbable)

def LlmcInput.receipt (input : LlmcInput) : LlmcResult where
  amendedLimitsApply := input.amended
  effectiveTonnage := input.effectiveTonnage
  conductBarringLimitation := input.conductBarring
  limitationAvailable := (input.personType != .other) && !input.conductBarring
  capSdr := input.capSdr
  capMilliSdr := input.capSdr * 1000
  claimWithinCap := input.claimAmountMilliSdr <= input.capSdr * 1000
  excessMilliSdr := input.claimAmountMilliSdr - input.capSdr * 1000

def LlmcInput.firstError (input : LlmcInput) : Option String :=
  if input.grossTonnage > 10000000 then some "gross_tonnage exceeds bound"
  else if input.claimAmountMilliSdr > 1000000000000000 then some "claim_amount_milli_sdr exceeds bound"
  else if input.passengerCapacity > 1000000 then some "passenger_capacity exceeds bound"
  else none

def evalLlmc (input : LlmcInput) : Except String LlmcResult :=
  match input.firstError with
  | some error => .error error
  | none => .ok input.receipt

theorem evalLlmc_ok_iff (input : LlmcInput) (result : LlmcResult) :
    evalLlmc input = .ok result ↔ input.firstError = none ∧ result = input.receipt := by
  unfold evalLlmc
  cases h : input.firstError with
  | none => simp
  | some error => simp

theorem amended_personal_cap_eq_two_mul_other (tonnage : Nat) :
    amendedPersonalCap tonnage = 2 * amendedOtherCap tonnage := by
  unfold amendedPersonalCap amendedOtherCap bandCap
  omega

theorem prior_personal_cap_eq_two_mul_other (tonnage : Nat) :
    priorPersonalCap tonnage = 2 * priorOtherCap tonnage := by
  unfold priorPersonalCap priorOtherCap bandCap
  omega

theorem amended_personal_cap_monotone {a b : Nat} (h : a <= b) :
    amendedPersonalCap a <= amendedPersonalCap b := by
  unfold amendedPersonalCap bandCap
  omega

theorem amended_other_cap_monotone {a b : Nat} (h : a <= b) :
    amendedOtherCap a <= amendedOtherCap b := by
  unfold amendedOtherCap bandCap
  omega

theorem passenger_cap_formula (capacity : Nat) :
    passengerCap capacity = capacity * 175000 := rfl

theorem amended_regime_from_cutoff (input : LlmcInput)
    (h : 20171204 <= input.incidentDate) : input.amended = true := by
  simp [LlmcInput.amended, h]

theorem prior_regime_before_cutoff (input : LlmcInput)
    (h : input.incidentDate < 20171204) : input.amended = false := by
  simp [LlmcInput.amended, h]

theorem salvor_deemed_tonnage (input : LlmcInput)
    (h : input.salvorDeemedTonnageApplies = true) : input.effectiveTonnage = 1500 := by
  simp [LlmcInput.effectiveTonnage, h]

theorem conduct_barring_blocks_limitation (input : LlmcInput) (result : LlmcResult)
    (hEval : evalLlmc input = .ok result)
    (hPersonal : input.personalActOrOmission = true)
    (hConduct : input.intentToCauseLoss = true ∨ input.recklessWithKnowledgeLossProbable = true) :
    result.limitationAvailable = false := by
  obtain ⟨_, rfl⟩ := (evalLlmc_ok_iff input result).mp hEval
  simp [LlmcInput.receipt, LlmcInput.conductBarring, hPersonal, hConduct]

theorem other_person_no_limitation (input : LlmcInput) (result : LlmcResult)
    (hEval : evalLlmc input = .ok result) (hPerson : input.personType = .other) :
    result.limitationAvailable = false := by
  obtain ⟨_, rfl⟩ := (evalLlmc_ok_iff input result).mp hEval
  simp [LlmcInput.receipt, hPerson]

theorem claim_within_cap_iff (input : LlmcInput) (result : LlmcResult)
    (hEval : evalLlmc input = .ok result) :
    result.claimWithinCap = true ↔ input.claimAmountMilliSdr <= result.capMilliSdr := by
  obtain ⟨_, rfl⟩ := (evalLlmc_ok_iff input result).mp hEval
  simp [LlmcInput.receipt]

theorem excess_eq_claim_sub_cap (input : LlmcInput) (result : LlmcResult)
    (hEval : evalLlmc input = .ok result) :
    result.excessMilliSdr = input.claimAmountMilliSdr - result.capMilliSdr := by
  obtain ⟨_, rfl⟩ := (evalLlmc_ok_iff input result).mp hEval
  rfl

def theoremNames : List String := [
  "HKRules.Rules.Cap434.MerchantShippingLlmc.evalLlmc_ok_iff",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.amended_personal_cap_eq_two_mul_other",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.prior_personal_cap_eq_two_mul_other",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.amended_personal_cap_monotone",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.amended_other_cap_monotone",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.passenger_cap_formula",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.amended_regime_from_cutoff",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.prior_regime_before_cutoff",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.salvor_deemed_tonnage",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.conduct_barring_blocks_limitation",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.other_person_no_limitation",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.claim_within_cap_iff",
  "HKRules.Rules.Cap434.MerchantShippingLlmc.excess_eq_claim_sub_cap"
]

def ClaimType.toSlug : ClaimType -> String
  | .personalInjuryDeath => "personal_injury_death"
  | .otherClaims => "other_claims"
  | .passengerClaims => "passenger_claims"

def PersonType.toSlug : PersonType -> String
  | .shipowner => "shipowner"
  | .salvor => "salvor"
  | .other => "other"

def parseClaimType (value : String) : Except String ClaimType :=
  match value with
  | "personal_injury_death" => .ok .personalInjuryDeath
  | "other_claims" => .ok .otherClaims
  | "passenger_claims" => .ok .passengerClaims
  | _ => .error "claim_type must be personal_injury_death, other_claims or passenger_claims"

def parsePersonType (value : String) : Except String PersonType :=
  match value with
  | "shipowner" => .ok .shipowner
  | "salvor" => .ok .salvor
  | "other" => .ok .other
  | _ => .error "person_type must be shipowner, salvor or other"

def renderResult (input : LlmcInput) (result : LlmcResult) : String :=
  "{\"ok\":true,\"rule_id\":\"cap434.merchant_shipping_limitation_llmc\"," ++
  "\"rule_ref\":\"Cap. 434 Sch. 2 Arts. 4, 6 and 7\",\"ordinance_chapter\":434," ++
  "\"amended_limits_apply\":" ++ jsonBool result.amendedLimitsApply ++ "," ++
  "\"claim_type\":\"" ++ input.claimType.toSlug ++ "\"," ++
  "\"person_type\":\"" ++ input.personType.toSlug ++ "\"," ++
  "\"gross_tonnage\":" ++ toString input.grossTonnage ++ "," ++
  "\"effective_tonnage\":" ++ toString result.effectiveTonnage ++ "," ++
  "\"conduct_barring_limitation\":" ++ jsonBool result.conductBarringLimitation ++ "," ++
  "\"limitation_available\":" ++ jsonBool result.limitationAvailable ++ "," ++
  "\"cap_sdr\":" ++ toString result.capSdr ++ "," ++
  "\"cap_milli_sdr\":" ++ toString result.capMilliSdr ++ "," ++
  "\"claim_amount_milli_sdr\":" ++ toString input.claimAmountMilliSdr ++ "," ++
  "\"claim_within_cap\":" ++ jsonBool result.claimWithinCap ++ "," ++
  "\"excess_milli_sdr\":" ++ toString result.excessMilliSdr ++ "," ++
  "\"verification_tier\":\"tier3_lean4_proved\",\"lean_theorems\":" ++ jsonStringList theoremNames ++ "}"

def runCli (args : List String) : Except String String := do
  let [incidentDate, grossTonnage, claimType, claimAmount, personType, salvorDeemed,
    passengerCapacity, personalAct, intent, reckless] := args
    | .error "expected incident_date gross_tonnage claim_type claim_amount_milli_sdr person_type salvor_deemed_tonnage_applies passenger_capacity personal_act_or_omission intent_to_cause_loss reckless_with_knowledge_loss_probable"
  let input : LlmcInput := {
    incidentDate := <- parseDateCode "incident_date" incidentDate
    grossTonnage := <- parseNat "gross_tonnage" grossTonnage
    claimType := <- parseClaimType claimType
    claimAmountMilliSdr := <- parseNat "claim_amount_milli_sdr" claimAmount
    personType := <- parsePersonType personType
    salvorDeemedTonnageApplies := <- parseBool "salvor_deemed_tonnage_applies" salvorDeemed
    passengerCapacity := <- parseNat "passenger_capacity" passengerCapacity
    personalActOrOmission := <- parseBool "personal_act_or_omission" personalAct
    intentToCauseLoss := <- parseBool "intent_to_cause_loss" intent
    recklessWithKnowledgeLossProbable := <- parseBool "reckless_with_knowledge_loss_probable" reckless
  }
  let result <- evalLlmc input
  return renderResult input result

def cliCommands : List CliCommand := [
  { name := "cap434_merchant_shipping_limitation_llmc", run := runCli }
]

end HKRules.Rules.Cap434.MerchantShippingLlmc
