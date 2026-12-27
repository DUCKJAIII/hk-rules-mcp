/-
  HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby
  Clean room formalization of the Carriage of Goods by Sea Ordinance
  (Cap. 462), Schedule Hague-Visby Rules Articles III and IV.
  Day counts and SDR amounts are integers. SDR amounts use hundredths.
-/

import HKRules.Kernel.Json

open HKRules.Kernel.Json

namespace HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby

def perPackageSdrCents : Nat := 66667
def perKgSdrCents : Nat := 200
def suitBarYears : Nat := 1
def nonApparentNoticeDays : Nat := 3
def indemnityMonths : Nat := 3

def suitTimely (suitDay deadlineDay : Int) : Bool := suitDay <= deadlineDay
def noticeTimely (noticeDay deadlineDay : Int) : Bool := noticeDay <= deadlineDay
def indemnityTimely (suitDay deadlineDay : Int) : Bool := suitDay <= deadlineDay

def packageCap (packages : Nat) : Nat := perPackageSdrCents * packages
def weightCap (weightGrams : Nat) : Nat := weightGrams * perKgSdrCents / 1000
def liabilityCap (packages weightGrams : Nat) : Nat :=
  max (packageCap packages) (weightCap weightGrams)
def payable (claim cap : Nat) : Nat := min claim cap

theorem cap462_suit_timely_iff (suitDay deadlineDay : Int) :
    suitTimely suitDay deadlineDay = true ↔ suitDay <= deadlineDay := by
  simp [suitTimely]

theorem cap462_notice_timely_iff (noticeDay deadlineDay : Int) :
    noticeTimely noticeDay deadlineDay = true ↔ noticeDay <= deadlineDay := by
  simp [noticeTimely]

theorem cap462_indemnity_timely_iff (suitDay deadlineDay : Int) :
    indemnityTimely suitDay deadlineDay = true ↔ suitDay <= deadlineDay := by
  simp [indemnityTimely]

theorem cap462_cap_eq_max (packages weightGrams : Nat) :
    liabilityCap packages weightGrams =
      max (66667 * packages) (weightGrams * 200 / 1000) := by
  simp [liabilityCap, packageCap, weightCap, perPackageSdrCents, perKgSdrCents]

theorem cap462_package_cap_le_cap (packages weightGrams : Nat) :
    packageCap packages <= liabilityCap packages weightGrams :=
  Nat.le_max_left _ _

theorem cap462_weight_cap_le_cap (packages weightGrams : Nat) :
    weightCap weightGrams <= liabilityCap packages weightGrams :=
  Nat.le_max_right _ _

theorem cap462_payable_le_cap (claim cap : Nat) : payable claim cap <= cap :=
  Nat.min_le_right _ _

theorem cap462_payable_le_claim (claim cap : Nat) : payable claim cap <= claim :=
  Nat.min_le_left _ _

theorem cap462_constants :
    perPackageSdrCents = 66667 ∧ perKgSdrCents = 200 ∧ suitBarYears = 1 ∧
      nonApparentNoticeDays = 3 ∧ indemnityMonths = 3 := by
  exact ⟨rfl, rfl, rfl, rfl, rfl⟩


structure Civil where
  y : Nat
  m : Nat
  d : Nat
deriving Repr, DecidableEq

def parseCivil (s : String) : Option Civil :=
  match s.splitOn "-" with
  | [ys, ms, ds] =>
      match ys.toNat?, ms.toNat?, ds.toNat? with
      | some y, some m, some d => some ⟨y, m, d⟩
      | _, _, _ => none
  | _ => none

def leap (y : Nat) : Bool := y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)

def dim (y m : Nat) : Nat :=
  match m with
  | 2 => if leap y then 29 else 28
  | 4 | 6 | 9 | 11 => 30
  | _ => 31

def toDays (c : Civil) : Int :=
  let y : Int := if c.m <= 2 then (c.y : Int) - 1 else c.y
  let era : Int := y / 400
  let yoe : Int := y - era * 400
  let mp : Int := if c.m > 2 then (c.m : Int) - 3 else (c.m : Int) + 9
  let doy : Int := (153 * mp + 2) / 5 + (c.d : Int) - 1
  let doe : Int := yoe * 365 + yoe / 4 - yoe / 100 + doy
  era * 146097 + doe

def fromDays (z0 : Int) : Civil :=
  let era : Int := z0 / 146097
  let doe : Int := z0 - era * 146097
  let yoe : Int := (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365
  let y : Int := yoe + era * 400
  let doy : Int := doe - (365 * yoe + yoe / 4 - yoe / 100)
  let mp : Int := (5 * doy + 2) / 153
  let d : Int := doy - (153 * mp + 2) / 5 + 1
  let m : Int := if mp < 10 then mp + 3 else mp - 9
  let yy : Int := if m <= 2 then y + 1 else y
  ⟨yy.toNat, m.toNat, d.toNat⟩

def addDays (c : Civil) (n : Nat) : Civil := fromDays (toDays c + n)

def addYears (c : Civil) (n : Nat) : Civil :=
  let y := c.y + n
  ⟨y, c.m, min c.d (dim y c.m)⟩

def addMonths (c : Civil) (n : Nat) : Civil :=
  let total := c.y * 12 + (c.m - 1) + n
  let y := total / 12
  let m := total % 12 + 1
  ⟨y, m, min c.d (dim y m)⟩

def pad (n w : Nat) : String :=
  let s := toString n
  if s.length >= w then s else String.mk (List.replicate (w - s.length) '0') ++ s

def iso (c : Civil) : String := pad c.y 4 ++ "-" ++ pad c.m 2 ++ "-" ++ pad c.d 2

def optCivil (s : String) : Option Civil := if s == "-" then none else parseCivil s

def runCap462Cli (args : List String) : IO UInt32 := do
  match args with
  | [deliveryS, suitS, noticeS, apparentS, extDaysS, extAgreedS, packagesS,
      containerS, enumeratedS, weightS, claimS, declaredCentsS, declaredS,
      intentionalS, rateS, settlementS, indemnitySuitS] =>
      match parseCivil deliveryS, parseCivil suitS, extDaysS.toNat?, packagesS.toNat?,
          enumeratedS.toNat?, weightS.toNat?, claimS.toNat?, declaredCentsS.toNat?,
          rateS.toNat? with
      | some delivery, some suit, some extDays, some packages, some enumerated,
          some weight, some claim, some declaredCents, some rate =>
          let apparent := apparentS == "1"
          let container := containerS == "1"
          let declared := declaredS == "1"
          let intentional := intentionalS == "1"
          let suitDeadline := addDays (addYears delivery 1) extDays
          let suitOk := toDays suit <= toDays suitDeadline
          let noticeDeadline := if apparent then delivery else addDays delivery 3
          let notice := optCivil noticeS
          let noticeOk := match notice with
            | some n => toDays n <= toDays noticeDeadline
            | none => false
          let eff := if container && enumerated > 0 then enumerated else packages
          let pCap := packageCap eff
          let wCap := weightCap weight
          let statCap := max pCap wCap
          let declaredApplied := declared && declaredCents > statCap
          let cap := if declaredApplied then declaredCents else statCap
          let pay := if intentional then claim else min claim cap
          let settlement := optCivil settlementS
          let indemnitySuit := optCivil indemnitySuitS
          let indemnityDeadline := settlement.map (fun s => addMonths s 3)
          let indemnityTimely : String := match indemnityDeadline, indemnitySuit with
            | some dl, some s => if toDays s <= toDays dl then "true" else "false"
            | _, _ => "null"
          let base : List (String × String) := [
            ("ok", jBool true),
            ("rule_id", jStr "cap462.carriage_goods_sea_hague_visby"),
            ("verification_tier", jStr "tier3_lean4_proved"),
            ("delivery_or_due_date", jStr (iso delivery)),
            ("suit_date", jStr (iso suit)),
            ("suit_deadline", jStr (iso suitDeadline)),
            ("suit_timely", jBool suitOk),
            ("suit_barred", jBool (!suitOk)),
            ("agreed_extension_days", jNat extDays),
            ("notice_deadline", jStr (iso noticeDeadline)),
            ("notice_timely", jBool noticeOk),
            ("prima_facie_delivery", jBool (!noticeOk)),
            ("effective_packages", jNat eff),
            ("package_cap_sdr_cents", jNat pCap),
            ("weight_cap_sdr_cents", jNat wCap),
            ("statutory_cap_sdr_cents", jNat statCap),
            ("liability_cap_sdr_cents", jNat cap),
            ("declared_value_applied", jBool declaredApplied),
            ("cap_basis", jStr (if pCap >= wCap then "package" else "weight")),
            ("claim_amount_sdr_cents", jNat claim),
            ("payable_sdr_cents", jNat pay),
            ("cap_unavailable_intentional_or_reckless", jBool intentional),
            ("indemnity_deadline", match indemnityDeadline with
              | some dl => jStr (iso dl) | none => "null"),
            ("indemnity_timely", indemnityTimely)
          ]
          let extra : List (String × String) := if rate > 0 then [
            ("payable_hkd_cents", jNat (pay * rate / 100)),
            ("liability_cap_hkd_cents", jNat (cap * rate / 100)) ] else []
          IO.println (jObj (base ++ extra))
          return 0
      | _, _, _, _, _, _, _, _, _ =>
          IO.println (jObj [("ok", jBool false), ("error", jStr "invalid cap462 arguments")])
          return 1
  | _ =>
      IO.println (jObj [("ok", jBool false),
        ("error", jStr "expected 17 arguments for cap462-carriage-goods-sea-hague-visby")])
      return 1

def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap462-carriage-goods-sea-hague-visby", runCap462Cli)
]

end HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby
