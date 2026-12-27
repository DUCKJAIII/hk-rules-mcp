/-
  HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby
  Clean room formalization of the Carriage of Goods by Sea Ordinance
  (Cap. 462), Schedule Hague-Visby Rules Articles III and IV.
  Day counts and SDR amounts are integers. SDR amounts use hundredths.
-/
import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json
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
def liabilityCap (packages weightGrams : Nat) : Nat := max (packageCap packages) (weightCap weightGrams)
def payable (claim cap : Nat) : Nat := min claim cap
theorem cap462_suit_timely_iff (suitDay deadlineDay : Int) : suitTimely suitDay deadlineDay = true ↔ suitDay <= deadlineDay := by simp [suitTimely]
theorem cap462_notice_timely_iff (noticeDay deadlineDay : Int) : noticeTimely noticeDay deadlineDay = true ↔ noticeDay <= deadlineDay := by simp [noticeTimely]
theorem cap462_indemnity_timely_iff (suitDay deadlineDay : Int) : indemnityTimely suitDay deadlineDay = true ↔ suitDay <= deadlineDay := by simp [indemnityTimely]
theorem cap462_cap_eq_max (packages weightGrams : Nat) : liabilityCap packages weightGrams = max (66667 * packages) (weightGrams * 200 / 1000) := by simp [liabilityCap, packageCap, weightCap, perPackageSdrCents, perKgSdrCents]
theorem cap462_package_cap_le_cap (packages weightGrams : Nat) : packageCap packages <= liabilityCap packages weightGrams := Nat.le_max_left _ _
theorem cap462_weight_cap_le_cap (packages weightGrams : Nat) : weightCap weightGrams <= liabilityCap packages weightGrams := Nat.le_max_right _ _
theorem cap462_payable_le_cap (claim cap : Nat) : payable claim cap <= cap := Nat.min_le_right _ _
theorem cap462_payable_le_claim (claim cap : Nat) : payable claim cap <= claim := Nat.min_le_left _ _
theorem cap462_constants : perPackageSdrCents = 66667 ∧ perKgSdrCents = 200 ∧ suitBarYears = 1 ∧ nonApparentNoticeDays = 3 ∧ indemnityMonths = 3 := ⟨rfl, rfl, rfl, rfl, rfl⟩
structure Civil where
  year : Nat
  month : Nat
  day : Nat
deriving Repr
def parseCivil (s : String) : Option Civil := (HKRules.Kernel.EffectiveDate.parseISO s).map fun d => ⟨d.year, d.month, d.day⟩
def optCivil (s : String) : Option (Option Civil) := if s = "-" then some none else (parseCivil s).map some
def flagOk (s : String) : Bool := s = "0" || s = "1"
def isLeap (y : Nat) : Bool := (y % 4 = 0 && y % 100 != 0) || y % 400 = 0
def dim (y m : Nat) : Nat := match m with | 2 => if isLeap y then 29 else 28 | 4 | 6 | 9 | 11 => 30 | _ => 31
def addYears (d : Civil) (n : Nat) : Civil := ⟨d.year + n, d.month, min d.day (dim (d.year + n) d.month)⟩
def addMonths (d : Civil) (n : Nat) : Civil := let total := d.year * 12 + (d.month - 1) + n; let y := total / 12; let m := total % 12 + 1; ⟨y, m, min d.day (dim y m)⟩
def daysBeforeYear (y : Nat) : Nat := 365 * (y - 1) + (y - 1) / 4 - (y - 1) / 100 + (y - 1) / 400
def daysBeforeMonth (y m : Nat) : Nat := match m with | 1 => 0 | 2 => 31 | 3 => 59 | 4 => 90 | 5 => 120 | 6 => 151 | 7 => 181 | 8 => 212 | 9 => 243 | 10 => 273 | 11 => 304 | 12 => 334 | _ => 0
def dayNum (d : Civil) : Nat := daysBeforeYear d.year + daysBeforeMonth d.year d.month + (if d.month > 2 && isLeap d.year then 1 else 0) + d.day
def civilOfDayNum (n : Nat) : Civil := Id.run do
  let mut y := n / 365 + 1
  while daysBeforeYear (y + 1) < n do y := y + 1
  while daysBeforeYear y >= n do y := y - 1
  let mut rem := n - daysBeforeYear y
  let mut m := 1
  while m < 12 && rem > dim y m do rem := rem - dim y m; m := m + 1
  return ⟨y, m, rem⟩
def addDays (d : Civil) (n : Nat) : Civil := civilOfDayNum (dayNum d + n)
def fmt (d : Civil) : String := s!"{d.year}-{if d.month < 10 then "0" else ""}{d.month}-{if d.day < 10 then "0" else ""}{d.day}"
def boolStr (b : Bool) : String := if b then "true" else "false"
def run (args : List String) : IO UInt32 := do
  match args with
  | [deliveryS, suitS, noticeS, apparentS, extDaysS, extAgreedS, packagesS, enumeratedS, containerS, weightS, claimS, declaredS, declaredInBillS, intentionalS, rateS, settlementS, indemnitySuitS] =>
    match parseCivil deliveryS, parseCivil suitS, optCivil noticeS, extDaysS.toNat?, packagesS.toNat?, enumeratedS.toNat?, weightS.toNat?, claimS.toNat?, declaredS.toNat?, rateS.toNat?, optCivil settlementS, optCivil indemnitySuitS with
    | some delivery, some suit, some notice, some extDays, some packages, some enumerated, some weight, some claim, some declared, some rate, some settlement, some indemnitySuit =>
      if !(flagOk apparentS && flagOk extAgreedS && flagOk containerS && flagOk declaredInBillS && flagOk intentionalS && (extDays = 0 || extAgreedS = "1")) then
        IO.eprintln "invalid flag or extension without agreement"
        return 1
      let apparent := apparentS = "1"
      let deadline := addDays (addYears delivery suitBarYears) extDays
      let noticeDeadline := if apparent then delivery else addDays delivery nonApparentNoticeDays
      let effectivePackages := if containerS = "1" && enumerated != 0 then enumerated else packages
      let pkgCap := packageCap effectivePackages
      let wtCap := weightCap weight
      let statutory := max pkgCap wtCap
      let declaredApplied := declaredInBillS = "1" && declared > statutory
      let cap := if declaredApplied then declared else statutory
      let capBasis := if declaredApplied then "declared_value" else if wtCap > pkgCap then "weight" else "package"
      let pay := if intentionalS = "1" then claim else payable claim cap
      let indemnityDeadline := settlement.map fun s => addMonths s indemnityMonths
      let noticeTimelyStr := match notice with | some n => boolStr (dayNum n <= dayNum noticeDeadline) | none => "null"
      let primaFacieStr := match notice with | some n => boolStr (dayNum n > dayNum noticeDeadline) | none => "null"
      let indemnityDeadlineStr := match indemnityDeadline with | some d => "\"" ++ fmt d ++ "\"" | none => "null"
      let indemnityTimelyStr := match indemnitySuit, indemnityDeadline with | some s, some d => boolStr (dayNum s <= dayNum d) | _, _ => "null"
      let capHkdStr := if rate = 0 then "null" else toString (cap * rate / 100)
      let payHkdStr := if rate = 0 then "null" else toString (pay * rate / 100)
      IO.println ("{" ++ "\"suit_deadline\":\"" ++ fmt deadline ++ "\"," ++ "\"suit_timely\":" ++ boolStr (dayNum suit <= dayNum deadline) ++ "," ++ "\"suit_barred\":" ++ boolStr (dayNum suit > dayNum deadline) ++ "," ++ "\"notice_deadline\":\"" ++ fmt noticeDeadline ++ "\"," ++ "\"notice_timely\":" ++ noticeTimelyStr ++ "," ++ "\"prima_facie_delivery\":" ++ primaFacieStr ++ "," ++ "\"effective_packages\":" ++ toString effectivePackages ++ "," ++ "\"package_cap_sdr_cents\":" ++ toString pkgCap ++ "," ++ "\"weight_cap_sdr_cents\":" ++ toString wtCap ++ "," ++ "\"statutory_cap_sdr_cents\":" ++ toString statutory ++ "," ++ "\"declared_value_applied\":" ++ boolStr declaredApplied ++ "," ++ "\"liability_cap_sdr_cents\":" ++ toString cap ++ "," ++ "\"cap_basis\":\"" ++ capBasis ++ "\"," ++ "\"cap_unavailable_intentional_or_reckless\":" ++ boolStr (intentionalS = "1") ++ "," ++ "\"payable_sdr_cents\":" ++ toString pay ++ "," ++ "\"liability_cap_hkd_cents\":" ++ capHkdStr ++ "," ++ "\"payable_hkd_cents\":" ++ payHkdStr ++ "," ++ "\"indemnity_deadline\":" ++ indemnityDeadlineStr ++ "," ++ "\"indemnity_timely\":" ++ indemnityTimelyStr ++ "}")
      return 0
    | _, _, _, _, _, _, _, _, _, _, _, _ =>
      IO.eprintln "invalid arguments"
      return 1
  | _ =>
    IO.eprintln "usage: delivery suit notice|- apparent extDays extAgreed packages enumerated container weight claim declared declaredInBill intentional rate settlement|- indemnitySuit|-"
    return 1
end HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby
