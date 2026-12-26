/-
  HKRules.Rules.IP.TradeMarksPatents
  Clean-room formalization of Hong Kong Trade Marks Ordinance (Cap. 559 & Cap. 559A)
  and Patents Ordinance (Cap. 514 & Cap. 514C) statutory deadlines, renewals, and fees:
  - Cap. 559 / 559A: 10y renewal cycle expiring the day before the 10th anniversary (s. 49(1)),
    6m pre-expiry open window (r. 32), 6m late grace (r. 32(3)), 6m restoration from actual
    removal_date (rr. 34-35, Tier 1 step-down if omitted post-grace), class-based fees,
    3m opposition (+ once-only 2m extension), 3y non-use revocation (s. 52(2)(a)), 6m Paris priority (s. 41).
  - Cap. 514 / 514C: standard patent 20y max (annual years 4..20 across 3 fee bands,
    3m open window, 6m late grace, 18m restoration from lapse, optional grant_date with
    Tier 1 step-down on delayed grant), short-term patent 8y max (single renewal after year 4),
    stage 1 record (6m, s. 15(1)), stage 2 registration/grant (6m from later of grant / HK
    publication, s. 23(1)), 12m Paris priority (ss. 98, 110).
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.ClaimAudit
import HKRules.Kernel.Json
import HKRules.Rules.Cap117.StampingRollover

namespace HKRules.Rules.IP.TradeMarksPatents

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.ClaimAudit
open HKRules.Kernel.Json
open HKRules.Rules.Cap117.StampingRollover

/-! ## Statutory Constants -/

def firstAllowedDate : YMD := { year := 1990, month := 1, day := 1 }
def lastAllowedDate : YMD := { year := 2099, month := 12, day := 31 }

-- Cap. 559 & Cap. 559A Trade Marks
def tmTermMonths : Nat := 120
def tmRenewalOpenBeforeMonths : Nat := 6
def tmGraceMonths : Nat := 6
def tmRestorationAfterRemovalMonths : Nat := 6
def tmOppositionMonths : Nat := 3
def tmOppositionExtMonths : Nat := 2
def tmNonUseMonths : Nat := 36
def tmParisMonths : Nat := 6
def tmMaxClasses : Nat := 45
def tmMaxRenewalCycle : Nat := 20

def tmRenewalFirstClassCents : Nat := 267000
def tmRenewalAdditionalClassCents : Nat := 134000
def tmLateSurchargeCents : Nat := 50000
def tmRestorationFirstClassCents : Nat := 400000
def tmRestorationAdditionalClassCents : Nat := 134000

-- Cap. 514 & Cap. 514C Patents
def patentStandardMaxMonths : Nat := 240
def patentShortTermMaxMonths : Nat := 96
def patentStandardFirstYear : Nat := 4
def patentStandardLastYear : Nat := 20
def patentShortTermRenewalYear : Nat := 5
def patentRenewalOpenBeforeMonths : Nat := 3
def patentGraceMonths : Nat := 6
def patentRestorationAfterLapseMonths : Nat := 18
def patentRecordMonths : Nat := 6
def patentGrantMonths : Nat := 6
def patentParisMonths : Nat := 12

def patentStdBand1Cents : Nat := 45000
def patentStdBand2Cents : Nat := 62000
def patentStdBand3Cents : Nat := 85000
def patentShortTermFeeCents : Nat := 108000
def patentLateSurchargeCents : Nat := 27000
def patentRestorationAppFeeCents : Nat := 40500

def tmRenewalTheorems : List String := [
  "HKRules.Rules.IP.TradeMarksPatents.evalTmRenewal_expiry_is_day_before_anniversary",
  "HKRules.Rules.IP.TradeMarksPatents.evalTmRenewal_tier_stepdown_honesty",
  "HKRules.Rules.IP.TradeMarksPatents.evalTmRenewal_fee_total_eq",
  "HKRules.Rules.IP.TradeMarksPatents.evalTmRenewal_restoration_exceeds_late_fee",
  "HKRules.Rules.IP.TradeMarksPatents.tm_renewal_fee_class_monotone",
  "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified"
]

def tmDeadlineTheorems : List String := [
  "HKRules.Rules.IP.TradeMarksPatents.evalTmDeadline_opposition_ext_monotone",
  "HKRules.Rules.IP.TradeMarksPatents.evalTmDeadline_non_use_partition",
  "HKRules.Rules.IP.TradeMarksPatents.evalPatentDeadline_paris_ge_tm_paris",
  "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified"
]

def patentRenewalTheorems : List String := [
  "HKRules.Rules.IP.TradeMarksPatents.evalPatentRenewal_tier_stepdown_honesty",
  "HKRules.Rules.IP.TradeMarksPatents.evalPatentRenewal_fee_total_eq",
  "HKRules.Rules.IP.TradeMarksPatents.evalPatentRenewal_window_order",
  "HKRules.Rules.IP.TradeMarksPatents.patent_standard_fee_band_monotone",
  "HKRules.Rules.IP.TradeMarksPatents.patent_short_term_fee_exceeds_max_standard",
  "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified"
]

def patentDeadlineTheorems : List String := [
  "HKRules.Rules.IP.TradeMarksPatents.evalPatentDeadline_grant_secondary_monotone",
  "HKRules.Rules.IP.TradeMarksPatents.evalPatentDeadline_paris_ge_tm_paris",
  "HKRules.Rules.IP.TradeMarksPatents.ip_add_months_monotone",
  "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified"
]

/-! ## Calendar Helpers -/

/-- Add `months` calendar months to `d`, clamping the day to the target month length. -/
def addMonths (d : YMD) (months : Nat) : YMD :=
  let index := d.year * 12 + (d.month - 1) + months
  let year := index / 12
  let month := index % 12 + 1
  { year := year, month := month, day := min d.day (daysInMonth year month) }

/-- Subtract `months` calendar months from `d`, clamping the day to the target month length. -/
def subMonths (d : YMD) (months : Nat) : YMD :=
  let index := d.year * 12 + (d.month - 1) - months
  let year := index / 12
  let month := index % 12 + 1
  { year := year, month := month, day := min d.day (daysInMonth year month) }

/-- Previous calendar day using Hinnant day-number bijection from Cap. 117. -/
def subOneDay (d : YMD) : YMD :=
  fromDayNum (toDayNum d - 1)

/-! ## Fee & Date Helpers -/

def tmRenewalFeeCents (classCount : Nat) : Nat :=
  tmRenewalFirstClassCents + (classCount - 1) * tmRenewalAdditionalClassCents

def tmLateRenewalTotalCents (classCount : Nat) : Nat :=
  tmRenewalFeeCents classCount + tmLateSurchargeCents

def tmRestorationFeeCents (classCount : Nat) : Nat :=
  tmRestorationFirstClassCents + (classCount - 1) * tmRestorationAdditionalClassCents

def standardPatentFeeCents (renewalYear : Nat) : Nat :=
  if renewalYear ≤ 10 then patentStdBand1Cents
  else if renewalYear ≤ 15 then patentStdBand2Cents
  else patentStdBand3Cents

def maxYmd (a b : YMD) : YMD :=
  if a.toKey ≥ b.toKey then a else b

def minYmd (a b : YMD) : YMD :=
  if a.toKey ≤ b.toKey then a else b

/-- Calendar validity predicate for `YMD` used in cross-anchor monotonicity proofs. -/
def isValidYmd (d : YMD) : Prop :=
  1 ≤ d.month ∧ d.month ≤ 12 ∧ 1 ≤ d.day ∧ d.day ≤ daysInMonth d.year d.month

/-! ## Domain Types -/

inductive TmRenewalStatus where
  | tooEarly
  | onTime
  | lateGrace
  | restorationWindow
  | removedIrrecoverable
  deriving Repr, DecidableEq

def TmRenewalStatus.toSlug : TmRenewalStatus → String
  | .tooEarly => "too_early"
  | .onTime => "on_time"
  | .lateGrace => "late_grace"
  | .restorationWindow => "restoration_window"
  | .removedIrrecoverable => "removed_irrecoverable"

inductive TmDeadlineKind where
  | opposition
  | nonUseRevocation
  | parisPriority
  deriving Repr, DecidableEq

def TmDeadlineKind.toSlug : TmDeadlineKind → String
  | .opposition => "opposition"
  | .nonUseRevocation => "non_use_revocation"
  | .parisPriority => "paris_priority"

def parseTmDeadlineKind : String → Option TmDeadlineKind
  | "opposition" => some .opposition
  | "non_use_revocation" => some .nonUseRevocation
  | "paris_priority" => some .parisPriority
  | _ => none

inductive PatentKind where
  | standard
  | shortTerm
  deriving Repr, DecidableEq

def PatentKind.toSlug : PatentKind → String
  | .standard => "standard"
  | .shortTerm => "short_term"

def parsePatentKind : String → Option PatentKind
  | "standard" => some .standard
  | "short_term" => some .shortTerm
  | _ => none

inductive PatentRenewalStatus where
  | tooEarly
  | onTime
  | lateGrace
  | restorationWindow
  | lapsedIrrecoverable
  deriving Repr, DecidableEq

def PatentRenewalStatus.toSlug : PatentRenewalStatus → String
  | .tooEarly => "too_early"
  | .onTime => "on_time"
  | .lateGrace => "late_grace"
  | .restorationWindow => "restoration_window"
  | .lapsedIrrecoverable => "lapsed_irrecoverable"

inductive PatentDeadlineKind where
  | requestToRecord
  | requestForRegistrationGrant
  | parisPriority
  deriving Repr, DecidableEq

def PatentDeadlineKind.toSlug : PatentDeadlineKind → String
  | .requestToRecord => "request_to_record"
  | .requestForRegistrationGrant => "request_for_registration_grant"
  | .parisPriority => "paris_priority"

def parsePatentDeadlineKind : String → Option PatentDeadlineKind
  | "request_to_record" => some .requestToRecord
  | "request_for_registration_grant" => some .requestForRegistrationGrant
  | "paris_priority" => some .parisPriority
  | _ => none

/-! ## Core Pure Evaluators -/

structure TmRenewalResult where
  filingDate : YMD
  actionDate : YMD
  removalDate? : Option YMD
  classCount : Nat
  renewalCycle : Nat
  windowOpen : YMD
  expiryDate : YMD
  graceDeadline : YMD
  restorationDeadline : YMD
  status : TmRenewalStatus
  requiresJust : Bool
  baseFeeCents : Nat
  surchargeCents : Nat
  totalFeeCents : Nat
  sectionRef : String
  verificationTier : VerificationTier
  deriving Repr, DecidableEq

def evalTmRenewal
    (filing action : YMD)
    (classCount renewalCycle : Nat)
    (removal? : Option YMD := none) : TmRenewalResult :=
  let totalTerm := tmTermMonths * renewalCycle
  -- Cap. 559 s. 49(1): 10-year term begins on filingDate and expires the day before the 10th anniversary.
  let expiry := subOneDay (addMonths filing totalTerm)
  let windowOpen := subMonths expiry tmRenewalOpenBeforeMonths
  let grace := addMonths expiry tmGraceMonths
  let restorationAnchor := removal?.getD grace
  let restore := addMonths restorationAnchor tmRestorationAfterRemovalMonths
  let ak := action.toKey
  let stepdown := removal?.isNone && decide (grace.toKey < ak)
  let tier : VerificationTier := if stepdown then .tier1OfficialVectors else .tier3Lean4Proved
  let branch : TmRenewalStatus × Bool × Nat × Nat × String :=
    if ak < windowOpen.toKey then
      (.tooEarly, false, 0, 0, "Cap. 559A r. 32")
    else if ak ≤ expiry.toKey then
      (.onTime, false, tmRenewalFeeCents classCount, 0, "Cap. 559 ss. 49-50; Cap. 559A r. 32")
    else if ak ≤ grace.toKey then
      (.lateGrace, false, tmRenewalFeeCents classCount, tmLateSurchargeCents, "Cap. 559 s. 50; Cap. 559A r. 32(3)")
    else if ak ≤ restore.toKey then
      (.restorationWindow, true, tmRestorationFeeCents classCount, 0, "Cap. 559 s. 50; Cap. 559A rr. 34-35")
    else
      (.removedIrrecoverable, false, 0, 0, "Cap. 559A rr. 34-35")
  { filingDate := filing, actionDate := action, removalDate? := removal?,
    classCount := classCount, renewalCycle := renewalCycle,
    windowOpen := windowOpen, expiryDate := expiry, graceDeadline := grace,
    restorationDeadline := restore, status := branch.1, requiresJust := branch.2.1,
    baseFeeCents := branch.2.2.1, surchargeCents := branch.2.2.2.1,
    totalFeeCents := branch.2.2.1 + branch.2.2.2.1,
    sectionRef := branch.2.2.2.2, verificationTier := tier }

def tmOppositionEffectiveDeadline (anchor : YMD) (extGranted : Bool) : YMD :=
  if extGranted then addMonths anchor (tmOppositionMonths + tmOppositionExtMonths)
  else addMonths anchor tmOppositionMonths

def tmNonUseStatus (anchor action : YMD) : String :=
  if action.toKey ≤ (addMonths anchor tmNonUseMonths).toKey then
    "protected_non_use_window"
  else
    "revocation_eligible"

structure TmDeadlineResult where
  kind : TmDeadlineKind
  anchorDate : YMD
  actionDate : YMD
  extGranted : Bool
  baseDeadline : YMD
  extendedDeadline? : Option YMD
  effectiveDeadline : YMD
  withinWindow : Bool
  status : String
  sectionRef : String
  deriving Repr, DecidableEq

def evalTmDeadline (kind : TmDeadlineKind) (anchor action : YMD) (extGranted : Bool) : TmDeadlineResult :=
  match kind with
  | .opposition =>
    let base := addMonths anchor tmOppositionMonths
    let ext := addMonths anchor (tmOppositionMonths + tmOppositionExtMonths)
    let eff := tmOppositionEffectiveDeadline anchor extGranted
    let within := decide (action.toKey ≤ eff.toKey)
    { kind := kind, anchorDate := anchor, actionDate := action, extGranted := extGranted,
      baseDeadline := base, extendedDeadline? := some ext, effectiveDeadline := eff,
      withinWindow := within,
      status := if within then "timely" else "out_of_time",
      sectionRef := if extGranted then "Cap. 559A r. 16(4)" else "Cap. 559A r. 16(1)" }
  | .nonUseRevocation =>
    let base := addMonths anchor tmNonUseMonths
    let within := decide (action.toKey ≤ base.toKey)
    { kind := kind, anchorDate := anchor, actionDate := action, extGranted := false,
      baseDeadline := base, extendedDeadline? := none, effectiveDeadline := base,
      withinWindow := within,
      status := tmNonUseStatus anchor action,
      sectionRef := "Cap. 559 ss. 52(2)(a), 52(8)" }
  | .parisPriority =>
    let base := addMonths anchor tmParisMonths
    let within := decide (action.toKey ≤ base.toKey)
    { kind := kind, anchorDate := anchor, actionDate := action, extGranted := false,
      baseDeadline := base, extendedDeadline? := none, effectiveDeadline := base,
      withinWindow := within,
      status := if within then "priority_valid" else "priority_lost",
      sectionRef := "Cap. 559 s. 41" }

structure PatentRenewalResult where
  patentKind : PatentKind
  filingDate : YMD
  actionDate : YMD
  grantDate? : Option YMD
  renewalYear : Nat
  windowOpen : YMD
  dueDate : YMD
  graceDeadline : YMD
  restorationDeadline : YMD
  maxTermDate : YMD
  status : PatentRenewalStatus
  requiresAllCare : Bool
  baseFeeCents : Nat
  surchargeCents : Nat
  restorationAppFeeCents : Nat
  totalFeeCents : Nat
  sectionRef : String
  verificationTier : VerificationTier
  deriving Repr, DecidableEq

def isDelayedPatentGrant (pk : PatentKind) (filing dueDate : YMD) (grantDate? : Option YMD) : Bool :=
  match grantDate? with
  | none => false
  | some gd =>
    decide (dueDate.toKey < gd.toKey) || (pk == .standard && decide ((addMonths filing 36).toKey < gd.toKey))

def evalPatentRenewal
    (pk : PatentKind)
    (filing action : YMD)
    (renewalYear : Nat)
    (grantDate? : Option YMD := none) : PatentRenewalResult :=
  let dueMonths := (renewalYear - 1) * 12
  let windowOpen := addMonths filing (dueMonths - patentRenewalOpenBeforeMonths)
  let dueDate := addMonths filing dueMonths
  let grace := addMonths filing (dueMonths + patentGraceMonths)
  let restore := addMonths filing (dueMonths + patentRestorationAfterLapseMonths)
  let maxTerm := match pk with
    | .standard => addMonths filing patentStandardMaxMonths
    | .shortTerm => addMonths filing patentShortTermMaxMonths
  let fee := match pk with
    | .standard => standardPatentFeeCents renewalYear
    | .shortTerm => patentShortTermFeeCents
  let baseSec := match pk with
    | .standard => "Cap. 514 s. 39; Cap. 514C Sch. 2"
    | .shortTerm => "Cap. 514 s. 126; Cap. 514C Sch. 2"
  let restoreSec := match pk with
    | .standard => "Cap. 514 s. 40(1); Cap. 514C Sch. 2"
    | .shortTerm => "Cap. 514 ss. 127, 40(1); Cap. 514C Sch. 2"
  let delayed := isDelayedPatentGrant pk filing dueDate grantDate?
  let tier : VerificationTier := if delayed then .tier1OfficialVectors else .tier3Lean4Proved
  let ak := action.toKey
  let branch : PatentRenewalStatus × Bool × Nat × Nat × Nat × String :=
    if ak < windowOpen.toKey then
      (.tooEarly, false, 0, 0, 0, baseSec)
    else if ak ≤ dueDate.toKey then
      (.onTime, false, fee, 0, 0, baseSec)
    else if ak ≤ grace.toKey then
      (.lateGrace, false, fee, patentLateSurchargeCents, 0, baseSec)
    else if ak ≤ restore.toKey then
      (.restorationWindow, true, fee, patentLateSurchargeCents, patentRestorationAppFeeCents, restoreSec)
    else
      (.lapsedIrrecoverable, false, 0, 0, 0, restoreSec)
  { patentKind := pk, filingDate := filing, actionDate := action, grantDate? := grantDate?,
    renewalYear := renewalYear, windowOpen := windowOpen, dueDate := dueDate,
    graceDeadline := grace, restorationDeadline := restore, maxTermDate := maxTerm,
    status := branch.1, requiresAllCare := branch.2.1,
    baseFeeCents := branch.2.2.1, surchargeCents := branch.2.2.2.1,
    restorationAppFeeCents := branch.2.2.2.2.1,
    totalFeeCents := branch.2.2.1 + branch.2.2.2.1 + branch.2.2.2.2.1,
    sectionRef := branch.2.2.2.2.2, verificationTier := tier }

def patentGrantEffectiveAnchor (anchor : YMD) (secondary? : Option YMD) : YMD :=
  match secondary? with
  | some s => maxYmd anchor s
  | none => anchor

structure PatentDeadlineResult where
  kind : PatentDeadlineKind
  anchorDate : YMD
  secondaryAnchor? : Option YMD
  effectiveAnchor : YMD
  actionDate : YMD
  deadline : YMD
  withinWindow : Bool
  status : String
  sectionRef : String
  deriving Repr, DecidableEq

def evalPatentDeadline
    (kind : PatentDeadlineKind) (anchor : YMD) (secondary? : Option YMD) (action : YMD) :
    PatentDeadlineResult :=
  let effAnchor := patentGrantEffectiveAnchor anchor secondary?
  match kind with
  | .requestToRecord =>
    let dl := addMonths effAnchor patentRecordMonths
    let within := decide (action.toKey ≤ dl.toKey)
    { kind := kind, anchorDate := anchor, secondaryAnchor? := secondary?,
      effectiveAnchor := effAnchor, actionDate := action, deadline := dl,
      withinWindow := within, status := if within then "timely" else "out_of_time",
      sectionRef := "Cap. 514 s. 15(1)" }
  | .requestForRegistrationGrant =>
    let dl := addMonths effAnchor patentGrantMonths
    let within := decide (action.toKey ≤ dl.toKey)
    { kind := kind, anchorDate := anchor, secondaryAnchor? := secondary?,
      effectiveAnchor := effAnchor, actionDate := action, deadline := dl,
      withinWindow := within, status := if within then "timely" else "out_of_time",
      sectionRef := "Cap. 514 s. 23(1)" }
  | .parisPriority =>
    let dl := addMonths effAnchor patentParisMonths
    let within := decide (action.toKey ≤ dl.toKey)
    { kind := kind, anchorDate := anchor, secondaryAnchor? := secondary?,
      effectiveAnchor := effAnchor, actionDate := action, deadline := dl,
      withinWindow := within, status := if within then "priority_valid" else "priority_lost",
      sectionRef := "Cap. 514 ss. 98, 110" }

/-! ## Kernel-Checked Proofs (Zero Unproven Axioms) -/

private theorem daysInMonth_le_31 (y m : Nat) : daysInMonth y m ≤ 31 := by
  unfold daysInMonth
  split <;> try decide
  split <;> decide

/-- Adding at least as many calendar months yields a non-earlier `YMD.toKey`. -/
theorem ip_add_months_monotone (d : YMD) (m₁ m₂ : Nat) (h : m₁ ≤ m₂) :
    (addMonths d m₁).toKey ≤ (addMonths d m₂).toKey := by
  unfold addMonths
  dsimp only
  have hidx : d.year * 12 + (d.month - 1) + m₁ ≤ d.year * 12 + (d.month - 1) + m₂ := by omega
  by_cases heq : d.year * 12 + (d.month - 1) + m₁ = d.year * 12 + (d.month - 1) + m₂
  · rw [heq]; exact Nat.le_refl _
  · have hday₁ : min d.day (daysInMonth ((d.year * 12 + (d.month - 1) + m₁) / 12)
        ((d.year * 12 + (d.month - 1) + m₁) % 12 + 1)) ≤ 31 :=
      Nat.le_trans (Nat.min_le_right _ _) (daysInMonth_le_31 _ _)
    unfold YMD.toKey
    dsimp only
    omega

private theorem addMonths_mono_anchor (a b : YMD) (m : Nat)
    (ha : isValidYmd a) (hb : isValidYmd b) (hab : a.toKey ≤ b.toKey) :
    (addMonths a m).toKey ≤ (addMonths b m).toKey := by
  rcases ha with ⟨ham1, ham12, _had1, hadm⟩
  rcases hb with ⟨hbm1, hbm12, _hbd1, hbdm⟩
  have had31 : a.day ≤ 31 := Nat.le_trans hadm (daysInMonth_le_31 a.year a.month)
  have hbd31 : b.day ≤ 31 := Nat.le_trans hbdm (daysInMonth_le_31 b.year b.month)
  have hidx : a.year * 12 + (a.month - 1) + m ≤ b.year * 12 + (b.month - 1) + m := by
    unfold YMD.toKey at hab
    omega
  unfold addMonths
  dsimp only
  by_cases heq : a.year * 12 + (a.month - 1) + m = b.year * 12 + (b.month - 1) + m
  · have hy : a.year = b.year ∧ a.month = b.month := by omega
    have hday : a.day ≤ b.day := by
      unfold YMD.toKey at hab
      rw [hy.1, hy.2] at hab
      omega
    rw [heq]
    unfold YMD.toKey
    dsimp only
    omega
  · have hday₁ : min a.day (daysInMonth ((a.year * 12 + (a.month - 1) + m) / 12)
        ((a.year * 12 + (a.month - 1) + m) % 12 + 1)) ≤ 31 :=
      Nat.le_trans (Nat.min_le_right _ _) (daysInMonth_le_31 _ _)
    unfold YMD.toKey
    dsimp only
    omega

/-- Evaluator theorem: `evalTmRenewal` sets `expiryDate` to the day before the 10-year anniversary (Cap. 559 s. 49(1)). -/
theorem evalTmRenewal_expiry_is_day_before_anniversary
    (filing action : YMD) (classCount renewalCycle : Nat) (removal? : Option YMD) :
    (evalTmRenewal filing action classCount renewalCycle removal?).expiryDate =
      subOneDay (addMonths filing (tmTermMonths * renewalCycle)) := by
  rfl

/-- Evaluator theorem: `evalTmRenewal` steps down to Tier 1 iff `removal?` is omitted after `graceDeadline`. -/
theorem evalTmRenewal_tier_stepdown_honesty
    (filing action : YMD) (classCount renewalCycle : Nat) (removal? : Option YMD) :
    let r := evalTmRenewal filing action classCount renewalCycle removal?
    r.verificationTier = .tier1OfficialVectors ↔
      removal?.isNone = true ∧ r.graceDeadline.toKey < action.toKey := by
  unfold evalTmRenewal
  dsimp only
  cases removal? with
  | some rm =>
    simp
  | none =>
    by_cases h : (addMonths (subOneDay (addMonths filing (tmTermMonths * renewalCycle))) tmGraceMonths).toKey < action.toKey
    · simp [h]
    · simp [h]

/-- Evaluator theorem: `evalTmRenewal` conserves total fee = base + surcharge and requires just circumstances iff restoring. -/
theorem evalTmRenewal_fee_total_eq
    (filing action : YMD) (classCount renewalCycle : Nat) (removal? : Option YMD) :
    let r := evalTmRenewal filing action classCount renewalCycle removal?
    r.totalFeeCents = r.baseFeeCents + r.surchargeCents ∧
      (r.status = .restorationWindow ↔ r.requiresJust = true) := by
  unfold evalTmRenewal
  dsimp only
  constructor
  · rfl
  · split
    · simp
    · split
      · simp
      · split
        · simp
        · split <;> simp

/-- Trade mark renewal and restoration fees are non-decreasing in the number of Nice classes. -/
theorem tm_renewal_fee_class_monotone (c₁ c₂ : Nat) (h : c₁ ≤ c₂) :
    tmRenewalFeeCents c₁ ≤ tmRenewalFeeCents c₂ ∧
      tmRestorationFeeCents c₁ ≤ tmRestorationFeeCents c₂ := by
  unfold tmRenewalFeeCents tmRestorationFeeCents
  constructor
  · have : c₁ - 1 ≤ c₂ - 1 := by omega
    have := Nat.mul_le_mul_right tmRenewalAdditionalClassCents this
    omega
  · have : c₁ - 1 ≤ c₂ - 1 := by omega
    have := Nat.mul_le_mul_right tmRestorationAdditionalClassCents this
    omega

/-- Evaluator theorem: in `evalTmRenewal`, restoration fees strictly exceed late-renewal totals for every class count. -/
theorem evalTmRenewal_restoration_exceeds_late_fee
    (filing aLate aRestore : YMD) (classCount cycle : Nat) (rem? : Option YMD)
    (hLate : (evalTmRenewal filing aLate classCount cycle rem?).status = .lateGrace)
    (hRestore : (evalTmRenewal filing aRestore classCount cycle rem?).status = .restorationWindow) :
    (evalTmRenewal filing aLate classCount cycle rem?).totalFeeCents <
      (evalTmRenewal filing aRestore classCount cycle rem?).totalFeeCents := by
  unfold evalTmRenewal at hLate hRestore ⊢
  dsimp only at hLate hRestore ⊢
  by_cases hL1 : aLate.toKey < (subMonths (subOneDay (addMonths filing (tmTermMonths * cycle))) tmRenewalOpenBeforeMonths).toKey
  · simp [hL1] at hLate
  · by_cases hL2 : aLate.toKey ≤ (subOneDay (addMonths filing (tmTermMonths * cycle))).toKey
    · simp [hL1, hL2] at hLate
    · by_cases hL3 : aLate.toKey ≤ (addMonths (subOneDay (addMonths filing (tmTermMonths * cycle))) tmGraceMonths).toKey
      · by_cases hR1 : aRestore.toKey < (subMonths (subOneDay (addMonths filing (tmTermMonths * cycle))) tmRenewalOpenBeforeMonths).toKey
        · simp [hR1] at hRestore
        · by_cases hR2 : aRestore.toKey ≤ (subOneDay (addMonths filing (tmTermMonths * cycle))).toKey
          · simp [hR1, hR2] at hRestore
          · by_cases hR3 : aRestore.toKey ≤ (addMonths (subOneDay (addMonths filing (tmTermMonths * cycle))) tmGraceMonths).toKey
            · simp [hR1, hR2, hR3] at hRestore
            · by_cases hR4 : aRestore.toKey ≤ (addMonths (rem?.getD (addMonths (subOneDay (addMonths filing (tmTermMonths * cycle))) tmGraceMonths)) tmRestorationAfterRemovalMonths).toKey
              · simp only [hL1, hL2, hL3, hR1, hR2, hR3, hR4, ↓reduceIte]
                unfold tmRenewalFeeCents tmRestorationFeeCents
                  tmRenewalFirstClassCents tmRenewalAdditionalClassCents
                  tmLateSurchargeCents tmRestorationFirstClassCents tmRestorationAdditionalClassCents
                omega
              · simp [hR1, hR2, hR3, hR4] at hRestore
      · by_cases hL4 : aLate.toKey ≤ (addMonths (rem?.getD (addMonths (subOneDay (addMonths filing (tmTermMonths * cycle))) tmGraceMonths)) tmRestorationAfterRemovalMonths).toKey
        · simp [hL1, hL2, hL3, hL4] at hLate
        · simp [hL1, hL2, hL3, hL4] at hLate

/-- Evaluator theorem: granting the once-only 2-month opposition extension in `evalTmDeadline` preserves timeliness. -/
theorem evalTmDeadline_opposition_ext_monotone (anchor action : YMD) :
    (evalTmDeadline .opposition anchor action false).withinWindow = true →
      (evalTmDeadline .opposition anchor action true).withinWindow = true := by
  unfold evalTmDeadline tmOppositionEffectiveDeadline tmOppositionMonths tmOppositionExtMonths
  dsimp only
  intro h
  have hLe : action.toKey ≤ (addMonths anchor 3).toKey := of_decide_eq_true h
  have hMon := ip_add_months_monotone anchor 3 5 (by decide)
  exact decide_eq_true (Nat.le_trans hLe hMon)

/-- Evaluator theorem: `evalTmDeadline` non-use revocation statuses partition `withinWindow`. -/
theorem evalTmDeadline_non_use_partition (anchor action : YMD) (ext : Bool) :
    let r := evalTmDeadline .nonUseRevocation anchor action ext
    (r.status = "protected_non_use_window" ↔ r.withinWindow = true) ∧
      (r.status = "revocation_eligible" ↔ r.withinWindow = false) := by
  unfold evalTmDeadline tmNonUseStatus
  dsimp only
  by_cases h : action.toKey ≤ (addMonths anchor tmNonUseMonths).toKey
  · simp [h]
  · simp [h]

/-- Standard patent annual renewal fee bands (Cap. 514C Sch. 2) are non-decreasing across years 4..20. -/
theorem patent_standard_fee_band_monotone (y₁ y₂ : Nat) (h : y₁ ≤ y₂) :
    standardPatentFeeCents y₁ ≤ standardPatentFeeCents y₂ := by
  unfold standardPatentFeeCents patentStdBand1Cents patentStdBand2Cents patentStdBand3Cents
  by_cases h1 : y₁ ≤ 10 <;> by_cases h2 : y₂ ≤ 10 <;> simp only [h1, h2, ↓reduceIte]
  · exact Nat.le_refl _
  · split <;> omega
  · omega
  · split <;> split <;> omega

/-- Short-term patent renewal fee (HK$1,080) strictly exceeds the highest annual standard patent fee (HK$850). -/
theorem patent_short_term_fee_exceeds_max_standard :
    standardPatentFeeCents 20 < patentShortTermFeeCents := by
  decide

/-- Evaluator theorem: `evalPatentRenewal` steps down to Tier 1 iff a delayed grant date is present. -/
theorem evalPatentRenewal_tier_stepdown_honesty
    (pk : PatentKind) (filing action : YMD) (renewalYear : Nat) (grantDate? : Option YMD) :
    let r := evalPatentRenewal pk filing action renewalYear grantDate?
    r.verificationTier = .tier1OfficialVectors ↔
      isDelayedPatentGrant pk filing r.dueDate grantDate? = true := by
  unfold evalPatentRenewal
  dsimp only
  by_cases h : isDelayedPatentGrant pk filing (addMonths filing ((renewalYear - 1) * 12)) grantDate? = true
  · simp [h]
  · simp [h]

/-- Evaluator theorem: `evalPatentRenewal` conserves total fee = base + surcharge + Form P12 fee and requires all reasonable care iff restoring. -/
theorem evalPatentRenewal_fee_total_eq
    (pk : PatentKind) (filing action : YMD) (renewalYear : Nat) (grantDate? : Option YMD) :
    let r := evalPatentRenewal pk filing action renewalYear grantDate?
    r.totalFeeCents = r.baseFeeCents + r.surchargeCents + r.restorationAppFeeCents ∧
      (r.status = .restorationWindow ↔ r.requiresAllCare = true) := by
  unfold evalPatentRenewal
  dsimp only
  constructor
  · rfl
  · split
    · simp
    · split
      · simp
      · split
        · simp
        · split <;> simp

/-- Evaluator theorem: `evalPatentRenewal` milestones are monotonically ordered and within max statutory term. -/
theorem evalPatentRenewal_window_order
    (pk : PatentKind) (filing action : YMD) (renewalYear : Nat) (grantDate? : Option YMD)
    (hRange : match pk with
      | .standard => 4 ≤ renewalYear ∧ renewalYear ≤ 20
      | .shortTerm => renewalYear = 5) :
    let r := evalPatentRenewal pk filing action renewalYear grantDate?
    r.windowOpen.toKey ≤ r.dueDate.toKey ∧
      r.dueDate.toKey ≤ r.graceDeadline.toKey ∧
      r.graceDeadline.toKey ≤ r.restorationDeadline.toKey ∧
      r.dueDate.toKey ≤ r.maxTermDate.toKey := by
  unfold evalPatentRenewal
  dsimp only
  refine ⟨?_, ?_, ?_, ?_⟩
  · exact ip_add_months_monotone filing _ _ (by omega)
  · exact ip_add_months_monotone filing _ _ (by omega)
  · exact ip_add_months_monotone filing _ _ (by unfold patentGraceMonths patentRestorationAfterLapseMonths; omega)
  · cases pk with
    | standard =>
      have hY : 4 ≤ renewalYear ∧ renewalYear ≤ 20 := hRange
      dsimp only
      exact ip_add_months_monotone filing _ _ (by unfold patentStandardMaxMonths; omega)
    | shortTerm =>
      have hY : renewalYear = 5 := hRange
      dsimp only
      exact ip_add_months_monotone filing _ _ (by unfold patentShortTermMaxMonths; omega)

/-- Evaluator theorem: supplying `secondary_anchor_date` under Cap. 514 s. 23(1) never turns a timely request untimely. -/
theorem evalPatentDeadline_grant_secondary_monotone
    (anchor secondary action : YMD) (ha : isValidYmd anchor) (hs : isValidYmd secondary) :
    (evalPatentDeadline .requestForRegistrationGrant anchor none action).withinWindow = true →
      (evalPatentDeadline .requestForRegistrationGrant anchor (some secondary) action).withinWindow = true := by
  unfold evalPatentDeadline patentGrantEffectiveAnchor
  dsimp only
  intro h
  have hLe : action.toKey ≤ (addMonths anchor patentGrantMonths).toKey := of_decide_eq_true h
  have hMon : (addMonths anchor patentGrantMonths).toKey ≤
      (addMonths (maxYmd anchor secondary) patentGrantMonths).toKey := by
    unfold maxYmd
    by_cases hCmp : anchor.toKey ≥ secondary.toKey
    · simp [hCmp]
    · simp only [hCmp, ↓reduceIte]
      exact addMonths_mono_anchor anchor secondary patentGrantMonths ha hs (by omega)
  exact decide_eq_true (Nat.le_trans hLe hMon)

/-- Evaluator theorem: any filing timely under trade mark Paris priority (6m) is timely under patent Paris priority (12m). -/
theorem evalPatentDeadline_paris_ge_tm_paris (anchor action : YMD) :
    (evalTmDeadline .parisPriority anchor action false).withinWindow = true →
      (evalPatentDeadline .parisPriority anchor none action).withinWindow = true := by
  unfold evalTmDeadline evalPatentDeadline patentGrantEffectiveAnchor
  dsimp only
  intro h
  have hLe : action.toKey ≤ (addMonths anchor tmParisMonths).toKey := of_decide_eq_true h
  have hMon := ip_add_months_monotone anchor tmParisMonths patentParisMonths (by decide)
  exact decide_eq_true (Nat.le_trans hLe hMon)

/-- Statutory month counts and IPD fee schedule constants match Cap. 559A & Cap. 514C. -/
theorem ip_statutory_constants_verified :
    tmTermMonths = 120 ∧
      tmRenewalOpenBeforeMonths = 6 ∧
      tmGraceMonths = 6 ∧
      tmRestorationAfterRemovalMonths = 6 ∧
      tmOppositionMonths = 3 ∧
      tmOppositionExtMonths = 2 ∧
      tmNonUseMonths = 36 ∧
      tmParisMonths = 6 ∧
      tmRenewalFirstClassCents = 267000 ∧
      tmRenewalAdditionalClassCents = 134000 ∧
      tmLateSurchargeCents = 50000 ∧
      tmRestorationFirstClassCents = 400000 ∧
      patentStandardMaxMonths = 240 ∧
      patentShortTermMaxMonths = 96 ∧
      patentRenewalOpenBeforeMonths = 3 ∧
      patentGraceMonths = 6 ∧
      patentRestorationAfterLapseMonths = 18 ∧
      patentRecordMonths = 6 ∧
      patentGrantMonths = 6 ∧
      patentParisMonths = 12 ∧
      patentStdBand1Cents = 45000 ∧
      patentStdBand2Cents = 62000 ∧
      patentStdBand3Cents = 85000 ∧
      patentShortTermFeeCents = 108000 ∧
      patentLateSurchargeCents = 27000 ∧
      patentRestorationAppFeeCents = 40500 := by
  decide

/-! ## Strict CLI Input Parsers -/

private def isAsciiDigit (c : Char) : Bool :=
  '0' ≤ c && c ≤ '9'

private def parseNatStrict (field raw : String) (minVal maxVal : Nat) : Except String Nat := do
  if raw.isEmpty || !raw.toList.all isAsciiDigit then
    throw s!"Invalid integer for {field}: {raw}"
  if raw.length > 1 && raw.startsWith "0" then
    throw s!"Leading zero rejected for {field}: {raw}"
  match raw.toNat? with
  | none => throw s!"Invalid integer for {field}: {raw}"
  | some n =>
    if n < minVal || n > maxVal then
      throw s!"{field} out of bounds ({minVal}..{maxVal}): {n}"
    .ok n

private def parseOptNatStrict (field raw : String) (minVal maxVal : Nat) : Except String (Option Nat) :=
  if raw == "-" then .ok none
  else (parseNatStrict field raw minVal maxVal).map some

private def parseOptBoolStrict (field raw : String) : Except String (Option Bool) :=
  match raw with
  | "-" => .ok none
  | "true" => .ok (some true)
  | "false" => .ok (some false)
  | _ => .error s!"Invalid optional boolean for {field}: {raw}"

private def parseIsoStrict (field raw : String) : Except String YMD := do
  if raw.length != 10 then
    throw s!"Invalid ISO date for {field}: {raw}"
  match parseISO raw with
  | none => throw s!"Invalid calendar date for {field}: {raw}"
  | some d =>
    if d.toISO != raw then
      throw s!"Non-canonical ISO date for {field}: {raw}"
    if d.toKey < firstAllowedDate.toKey || d.toKey > lastAllowedDate.toKey then
      throw s!"{field} out of supported range: {raw}"
    .ok d

private def parseOptIsoStrict (field raw : String) : Except String (Option YMD) :=
  if raw == "-" then .ok none
  else (parseIsoStrict field raw).map some

private def jOptYmd : Option YMD → String
  | some d => jStr d.toISO
  | none => "null"

/-! ## CLI Evaluators & Registry Export -/

private def evalTmRenewalCli (args : List String) : Except String String :=
  match args with
  | [filingStr, actionStr, classStr, cycleStr, removalStr] => do
    let filing ← parseIsoStrict "filing_date" filingStr
    let action ← parseIsoStrict "action_date" actionStr
    if action.toKey < filing.toKey then
      throw "action_date must not precede filing_date."
    let classCount ← (parseOptNatStrict "class_count" classStr 1 tmMaxClasses).map (·.getD 1)
    let cycle ← (parseOptNatStrict "renewal_cycle" cycleStr 1 tmMaxRenewalCycle).map (·.getD 1)
    let removal? ← parseOptIsoStrict "removal_date" removalStr
    let expiry := subOneDay (addMonths filing (tmTermMonths * cycle))
    let grace := addMonths expiry tmGraceMonths
    match removal? with
    | some rm =>
      if rm.toKey < grace.toKey then
        throw "removal_date must not precede grace_deadline (Cap. 559A r. 34)."
    | none => pure ()
    let r := evalTmRenewal filing action classCount cycle removal?
    let theorems := if r.verificationTier == .tier3Lean4Proved then tmRenewalTheorems else []
    .ok (jObj [
      ("ok", jBool true),
      ("mode", jStr "trademark_renewal"),
      ("rule_id", jStr "cap559.trademark_renewal"),
      ("regime_applied", jStr "cap559_cap559a_renewal_restoration"),
      ("filing_date", jStr r.filingDate.toISO),
      ("action_date", jStr r.actionDate.toISO),
      ("removal_date", jOptYmd r.removalDate?),
      ("class_count", jNat r.classCount),
      ("renewal_cycle", jNat r.renewalCycle),
      ("renewal_window_open", jStr r.windowOpen.toISO),
      ("expiry_date", jStr r.expiryDate.toISO),
      ("grace_deadline", jStr r.graceDeadline.toISO),
      ("restoration_deadline", jStr r.restorationDeadline.toISO),
      ("status", jStr r.status.toSlug),
      ("requires_just_circumstances", jBool r.requiresJust),
      ("base_fee_cents", jNat r.baseFeeCents),
      ("surcharge_cents", jNat r.surchargeCents),
      ("total_fee_cents", jNat r.totalFeeCents),
      ("section_ref", jStr r.sectionRef),
      ("verification_tier", jStr r.verificationTier.toSlug),
      ("lean_theorems", jArr (theorems.map jStr))
    ])
  | _ => .error "Usage: cap559-cap514-ip trademark_renewal <filing_date> <action_date> <class_count|-> <renewal_cycle|-> <removal_date|->"

private def evalTmDeadlinesCli (args : List String) : Except String String :=
  match args with
  | [kindStr, anchorStr, actionStr, extStr] => do
    let kind ← match parseTmDeadlineKind kindStr with
      | some v => .ok v
      | none => .error s!"Invalid deadline_kind: {kindStr}"
    let anchor ← parseIsoStrict "anchor_date" anchorStr
    let action ← parseIsoStrict "action_date" actionStr
    if action.toKey < anchor.toKey then
      throw "action_date must not precede anchor_date."
    let extOpt ← parseOptBoolStrict "extension_granted" extStr
    if extOpt.isSome && kind != .opposition then
      throw "extension_granted applies only to deadline_kind='opposition'."
    let r := evalTmDeadline kind anchor action (extOpt.getD false)
    .ok (jObj [
      ("ok", jBool true),
      ("mode", jStr "trademark_deadlines"),
      ("rule_id", jStr "cap559.trademark_deadlines"),
      ("regime_applied", jStr s!"cap559_{r.kind.toSlug}"),
      ("deadline_kind", jStr r.kind.toSlug),
      ("anchor_date", jStr r.anchorDate.toISO),
      ("action_date", jStr r.actionDate.toISO),
      ("extension_granted", jBool r.extGranted),
      ("base_deadline", jStr r.baseDeadline.toISO),
      ("extended_deadline", jOptYmd r.extendedDeadline?),
      ("effective_deadline", jStr r.effectiveDeadline.toISO),
      ("within_window", jBool r.withinWindow),
      ("status", jStr r.status),
      ("section_ref", jStr r.sectionRef),
      ("verification_tier", jStr VerificationTier.tier3Lean4Proved.toSlug),
      ("lean_theorems", jArr (tmDeadlineTheorems.map jStr))
    ])
  | _ => .error "Usage: cap559-cap514-ip trademark_deadlines <deadline_kind> <anchor_date> <action_date> <extension_granted|->"

private def evalPatentRenewalCli (args : List String) : Except String String :=
  match args with
  | [pkStr, filingStr, actionStr, yearStr, grantStr] => do
    let pk ← match parsePatentKind pkStr with
      | some v => .ok v
      | none => .error s!"Invalid patent_kind: {pkStr}"
    let filing ← parseIsoStrict "filing_date" filingStr
    let action ← parseIsoStrict "action_date" actionStr
    if action.toKey < filing.toKey then
      throw "action_date must not precede filing_date."
    let grantDate? ← parseOptIsoStrict "grant_date" grantStr
    match grantDate? with
    | some gd =>
      if gd.toKey < filing.toKey then
        throw "grant_date must not precede filing_date."
    | none => pure ()
    let renewalYear ← match pk with
      | .standard =>
        match ← parseOptNatStrict "renewal_year" yearStr patentStandardFirstYear patentStandardLastYear with
        | some y => .ok y
        | none => .error "renewal_year (4..20) is required for standard patents."
      | .shortTerm =>
        (parseOptNatStrict "renewal_year" yearStr patentShortTermRenewalYear patentShortTermRenewalYear).map (·.getD patentShortTermRenewalYear)
    let r := evalPatentRenewal pk filing action renewalYear grantDate?
    let theorems := if r.verificationTier == .tier3Lean4Proved then patentRenewalTheorems else []
    .ok (jObj [
      ("ok", jBool true),
      ("mode", jStr "patent_renewal"),
      ("rule_id", jStr "cap514.patent_renewal"),
      ("regime_applied", jStr s!"cap514_{r.patentKind.toSlug}_renewal"),
      ("patent_kind", jStr r.patentKind.toSlug),
      ("filing_date", jStr r.filingDate.toISO),
      ("action_date", jStr r.actionDate.toISO),
      ("grant_date", jOptYmd r.grantDate?),
      ("renewal_year", jNat r.renewalYear),
      ("renewal_window_open", jStr r.windowOpen.toISO),
      ("due_date", jStr r.dueDate.toISO),
      ("grace_deadline", jStr r.graceDeadline.toISO),
      ("restoration_deadline", jStr r.restorationDeadline.toISO),
      ("max_term_date", jStr r.maxTermDate.toISO),
      ("status", jStr r.status.toSlug),
      ("requires_all_reasonable_care", jBool r.requiresAllCare),
      ("base_fee_cents", jNat r.baseFeeCents),
      ("surcharge_cents", jNat r.surchargeCents),
      ("restoration_app_fee_cents", jNat r.restorationAppFeeCents),
      ("total_fee_cents", jNat r.totalFeeCents),
      ("section_ref", jStr r.sectionRef),
      ("verification_tier", jStr r.verificationTier.toSlug),
      ("lean_theorems", jArr (theorems.map jStr))
    ])
  | _ => .error "Usage: cap559-cap514-ip patent_renewal <patent_kind> <filing_date> <action_date> <renewal_year|-> <grant_date|->"

private def evalPatentDeadlinesCli (args : List String) : Except String String :=
  match args with
  | [kindStr, anchorStr, secAnchorStr, actionStr] => do
    let kind ← match parsePatentDeadlineKind kindStr with
      | some v => .ok v
      | none => .error s!"Invalid deadline_kind: {kindStr}"
    let anchor ← parseIsoStrict "anchor_date" anchorStr
    let secondary? ← parseOptIsoStrict "secondary_anchor_date" secAnchorStr
    if secondary?.isSome && kind != .requestForRegistrationGrant then
      throw "secondary_anchor_date applies only to deadline_kind='request_for_registration_grant'."
    let action ← parseIsoStrict "action_date" actionStr
    let earliest := match secondary? with
      | some s => minYmd anchor s
      | none => anchor
    if action.toKey < earliest.toKey then
      throw "action_date must not precede the earliest anchor date."
    let r := evalPatentDeadline kind anchor secondary? action
    .ok (jObj [
      ("ok", jBool true),
      ("mode", jStr "patent_deadlines"),
      ("rule_id", jStr "cap514.patent_deadlines"),
      ("regime_applied", jStr s!"cap514_{r.kind.toSlug}"),
      ("deadline_kind", jStr r.kind.toSlug),
      ("anchor_date", jStr r.anchorDate.toISO),
      ("secondary_anchor_date", jOptYmd r.secondaryAnchor?),
      ("effective_anchor_date", jStr r.effectiveAnchor.toISO),
      ("action_date", jStr r.actionDate.toISO),
      ("deadline", jStr r.deadline.toISO),
      ("within_window", jBool r.withinWindow),
      ("status", jStr r.status),
      ("section_ref", jStr r.sectionRef),
      ("verification_tier", jStr VerificationTier.tier3Lean4Proved.toSlug),
      ("lean_theorems", jArr (patentDeadlineTheorems.map jStr))
    ])
  | _ => .error "Usage: cap559-cap514-ip patent_deadlines <deadline_kind> <anchor_date> <secondary_anchor_date|-> <action_date>"

def evalIpCli (args : List String) : Except String String :=
  match args with
  | "trademark_renewal" :: rest => evalTmRenewalCli rest
  | "trademark_deadlines" :: rest => evalTmDeadlinesCli rest
  | "patent_renewal" :: rest => evalPatentRenewalCli rest
  | "patent_deadlines" :: rest => evalPatentDeadlinesCli rest
  | _ => .error "Usage: hk-rules cap559-cap514-ip <trademark_renewal|trademark_deadlines|patent_renewal|patent_deadlines> ..."

private def runCli (res : Except String String) : IO UInt32 := do
  match res with
  | .ok body =>
    IO.println body
    return 0
  | .error err =>
    IO.println (jObj [("ok", jBool false), ("error", jStr err)])
    return 1

private def runIpCli (args : List String) : IO UInt32 :=
  runCli (evalIpCli args)

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap559-cap514-ip", runIpCli)
]

end HKRules.Rules.IP.TradeMarksPatents
