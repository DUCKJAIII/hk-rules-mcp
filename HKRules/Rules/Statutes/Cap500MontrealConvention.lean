import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json

/-
Cap. 500 Carriage by Air Ordinance: Montreal Convention SDR limits,
Article 31 complaint windows and the Article 35 two year suit bar.

Clean room parameters only (numbers and day counts), mirrored from
`facts/cap500_montreal_convention.json`.  The revised limits took
effect on 28 December 2024 (L.N. 188 of 2024) in both Schedule 1A
(international carriage) and Schedule 3 (non international carriage
and mail or postal packages).  Dates are modelled as day counts so
the suit bar arithmetic is exact integer arithmetic.
-/

namespace HKRules.Rules.Statutes.Cap500MontrealConvention

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json

/-- Revised death or injury strict liability threshold, SDR. -/
def revisedDeathInjuryThresholdSdr : Nat := 151880

/-- Revised passenger delay limit, SDR. -/
def revisedPassengerDelaySdr : Nat := 6303

/-- Revised baggage limit, SDR. -/
def revisedBaggageSdr : Nat := 1519

/-- Revised cargo limit, SDR per kilogram. -/
def revisedCargoPerKgSdr : Nat := 26

/-- Pre revision death or injury strict liability threshold, SDR. -/
def preRevisionDeathInjuryThresholdSdr : Nat := 128821

/-- Pre revision passenger delay limit, SDR. -/
def preRevisionPassengerDelaySdr : Nat := 5346

/-- Pre revision baggage limit, SDR. -/
def preRevisionBaggageSdr : Nat := 1288

/-- Pre revision cargo limit, SDR per kilogram. -/
def preRevisionCargoPerKgSdr : Nat := 22

/-- Article 31 checked baggage damage complaint window, days. -/
def baggageDamageComplaintDays : Nat := 7

/-- Article 31 cargo damage complaint window, days. -/
def cargoDamageComplaintDays : Nat := 14

/-- Article 31 baggage or cargo delay complaint window, days. -/
def delayComplaintDays : Nat := 21

/-- Article 35 suit bar, years. -/
def suitBarYears : Nat := 2

/-- Cargo limit for a given weight in kilograms, revised generation. -/
def revisedCargoLimitSdr (weightKg : Nat) : Nat :=
  revisedCargoPerKgSdr * weightKg

/-- Recoverable damages capped at a limit, in whole SDR. -/
def cappedRecoverableSdr (damagesSdr limitSdr : Nat) : Nat :=
  Nat.min damagesSdr limitSdr

/-- Whether an action day count is within the two year bar, where
`barDay` is the day count of the corresponding date two years after
the Article 35 reckoning date. -/
def actionTimely (actionDay barDay : Nat) : Bool :=
  actionDay <= barDay

theorem cap500_revised_limits_exact :
    revisedDeathInjuryThresholdSdr = 151880
      ∧ revisedPassengerDelaySdr = 6303
      ∧ revisedBaggageSdr = 1519
      ∧ revisedCargoPerKgSdr = 26 := by
  decide

theorem cap500_pre_revision_limits_exact :
    preRevisionDeathInjuryThresholdSdr = 128821
      ∧ preRevisionPassengerDelaySdr = 5346
      ∧ preRevisionBaggageSdr = 1288
      ∧ preRevisionCargoPerKgSdr = 22 := by
  decide

theorem cap500_revised_limits_exceed_pre_revision :
    preRevisionDeathInjuryThresholdSdr < revisedDeathInjuryThresholdSdr
      ∧ preRevisionPassengerDelaySdr < revisedPassengerDelaySdr
      ∧ preRevisionBaggageSdr < revisedBaggageSdr
      ∧ preRevisionCargoPerKgSdr < revisedCargoPerKgSdr := by
  decide

theorem cap500_cargo_limit_scales_with_weight (weightKg : Nat) :
    revisedCargoLimitSdr weightKg = 26 * weightKg := by
  rfl

theorem cap500_recoverable_never_exceeds_limit
    (damagesSdr limitSdr : Nat) :
    cappedRecoverableSdr damagesSdr limitSdr <= limitSdr := by
  exact Nat.min_le_right damagesSdr limitSdr

theorem cap500_complaint_windows_exact :
    baggageDamageComplaintDays = 7
      ∧ cargoDamageComplaintDays = 14
      ∧ delayComplaintDays = 21 := by
  decide

theorem cap500_suit_bar_two_years_exact : suitBarYears = 2 := by
  decide

theorem cap500_action_on_bar_date_timely (barDay : Nat) :
    actionTimely barDay barDay = true := by
  simp [actionTimely]

theorem cap500_action_after_bar_date_extinguished
    (actionDay barDay : Nat) (h : barDay < actionDay) :
    actionTimely actionDay barDay = false := by
  simp [actionTimely, Nat.not_le.mpr h]


/-- Days from civil date (Howard Hinnant algorithm), exact integers. -/
def daysFromCivil (y m d : Int) : Int :=
  let y' := if m <= 2 then y - 1 else y
  let era := (if y' >= 0 then y' else y' - 399) / 400
  let yoe := y' - era * 400
  let mp := (m + 9) % 12
  let doy := (153 * mp + 2) / 5 + d - 1
  let doe := yoe * 365 + yoe / 4 - yoe / 100 + doy
  era * 146097 + doe - 719468

/-- Civil date from day count, inverse of `daysFromCivil`. -/
def civilFromDays (z : Int) : YMD :=
  let z' := z + 719468
  let era := (if z' >= 0 then z' else z' - 146096) / 146097
  let doe := z' - era * 146097
  let yoe := (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365
  let y := yoe + era * 400
  let doy := doe - (365 * yoe + yoe / 4 - yoe / 100)
  let mp := (5 * doy + 2) / 153
  let d := doy - (153 * mp + 2) / 5 + 1
  let m := if mp < 10 then mp + 3 else mp - 9
  let y'' := if m <= 2 then y + 1 else y
  { year := y''.toNat, month := m.toNat, day := d.toNat }

def ymdOrdinal (date : YMD) : Int :=
  daysFromCivil (Int.ofNat date.year) (Int.ofNat date.month) (Int.ofNat date.day)

def addDaysYmd (date : YMD) (days : Nat) : YMD :=
  civilFromDays (ymdOrdinal date + Int.ofNat days)

def addYearsYmd (date : YMD) (years : Nat) : YMD :=
  let year := date.year + years
  let day := Nat.min date.day (daysInMonth year date.month)
  { year := year, month := date.month, day := day }

private def parseBoolStrict (label s : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"Field '{label}' must be 'true' or 'false'."

private def parseNatStrict (label s : String) (maxVal : Nat) : Except String Nat :=
  if s.isEmpty || !s.all Char.isDigit then
    .error s!"Field '{label}' must be a non-negative integer."
  else
    match String.toNat? s with
    | some n =>
      if n ≤ maxVal then .ok n
      else .error s!"Field '{label}' exceeds maximum {maxVal}."
    | none => .error s!"Field '{label}' must be a valid integer."

private def parseOptNat (label s : String) (maxVal : Nat) : Except String (Option Nat) :=
  if s == "-" then .ok none else (parseNatStrict label s maxVal).map some

private def parseOptYmd (name value : String) : Except String (Option YMD) :=
  if value == "-" then .ok none
  else match parseISO value with
    | some date => .ok (some date)
    | none => .error (name ++ " must be YYYY-MM-DD or -")

private def runCap500Cli : List String -> IO UInt32
  | [regime, claim, incidentS, damagesS, weightS, complaintKind,
      receiptS, complaintS, fraudS, triggerS, actionS, contributionS] => do
    let res : Except String String := do
      let incident ← parseOptYmd "incident_date" incidentS
      let incident ← match incident with
        | some date => .ok date
        | none => .error "incident_date is required"
      let damages ← parseNatStrict "damages_sdr" damagesS 100000000
      let weight ← parseNatStrict "cargo_weight_kg" weightS 1000000
      let receipt ← parseOptYmd "receipt_date" receiptS
      let complaint ← parseOptYmd "complaint_date" complaintS
      let fraud ← parseBoolStrict "carrier_fraud" fraudS
      let trigger ← parseOptYmd "trigger_date" triggerS
      let action ← parseOptYmd "action_date" actionS
      let contribution ← parseBoolStrict "contribution_proceedings" contributionS
      let montreal := regime == "montreal_international"
        || regime == "montreal_non_international"
      let revised := incident.toKey >= 20241228
      let limit : Nat :=
        if !montreal then 0
        else if claim == "death_injury" then
          if revised then revisedDeathInjuryThresholdSdr
          else preRevisionDeathInjuryThresholdSdr
        else if claim == "passenger_delay" then
          if revised then revisedPassengerDelaySdr
          else preRevisionPassengerDelaySdr
        else if claim == "baggage" then
          if revised then revisedBaggageSdr else preRevisionBaggageSdr
        else
          (if revised then revisedCargoPerKgSdr
           else preRevisionCargoPerKgSdr) * weight
      let recoverable : Nat :=
        if !montreal then 0
        else if claim == "death_injury" then damages
        else cappedRecoverableSdr damages limit
      let window : Nat :=
        if complaintKind == "baggage_damage" then baggageDamageComplaintDays
        else if complaintKind == "cargo_damage" then cargoDamageComplaintDays
        else if complaintKind == "baggage_delay" || complaintKind == "cargo_delay"
          then delayComplaintDays
        else 0
      let deadline : Option YMD := receipt.map (fun r => addDaysYmd r window)
      let complaintTimely : Bool :=
        match complaint, deadline with
        | some c, some d => c.toKey <= d.toKey
        | _, _ => false
      let complaintBar : Bool :=
        window != 0 && !complaintTimely && !fraud
      let barDate : Option YMD := trigger.map (fun t => addYearsYmd t suitBarYears)
      let suitTimely : Bool :=
        match action, barDate with
        | some a, some b => a.toKey <= b.toKey
        | _, _ => false
      let extinguished : Bool :=
        action.isSome && barDate.isSome && !suitTimely && !contribution
      return jObj [
        ("montreal_route", jBool montreal),
        ("limit_generation", jStr (if revised then "revised" else "pre_revision")),
        ("limit_sdr", jNat limit),
        ("recoverable_sdr", jNat recoverable),
        ("within_limit", jBool (damages <= limit)),
        ("complaint_window_days", jNat window),
        ("complaint_deadline", jStr (deadline.map YMD.toISO |>.getD "")),
        ("complaint_timely", jBool complaintTimely),
        ("complaint_bar_applies", jBool complaintBar),
        ("suit_bar_date", jStr (barDate.map YMD.toISO |>.getD "")),
        ("suit_timely", jBool suitTimely),
        ("right_extinguished", jBool extinguished)]
    match res with
    | .ok out =>
      IO.println out
      return 0
    | .error err =>
      IO.println (jObj [("ok", jBool false), ("error", jStr err)])
      return 1
  | _ => do
    IO.eprintln "Usage: hk-rules cap500-montreal <12 args>"
    return 1

/-- Drop in CLI command table auto registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String -> IO UInt32)) := [
  ("cap500-montreal", runCap500Cli)
]

end HKRules.Rules.Statutes.Cap500MontrealConvention
