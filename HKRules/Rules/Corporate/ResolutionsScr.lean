/-
  HKRules.Rules.Corporate.ResolutionsScr
  Clean-room formalization of Hong Kong Companies Ordinance (Cap. 622) Parts 9 & 12:
  - Ordinary resolutions (s. 563: strictly > 50% of votes cast)
  - Special resolutions (s. 564: >= 75% of votes cast + s. 564(4) notice intent; s. 622: 15-day filing + Level 3 / HK$300 daily fine)
  - Written resolutions (ss. 548(6), 556, 558, 559: all eligible members, 28-day inclusive lapse,
    15-day post-passage notice, bar on resolutions requiring special notice)
  - General meeting notice & short-notice consent (s. 571(1)-(3): 21d AGM / 14d limited GM / 7d unlimited GM,
    100% AGM vs. majority-in-number & >= 95% voting rights GM; s. 578(1)-(3) special notice: 28d company,
    simultaneous with meeting notice under s. 578(2) or >= 14d notice/advertisement under s. 578(3))
  - Significant Controllers Register (Part 12 Div. 2A ss. 653A-653ZC, Sch. 5A; eff. 2018-03-01):
    listed exemption (s. 653A), > 25% control test, 7-day entry/notice windows, 1-month response window,
    6-year retention floor, Level 4 HK$25,000 + HK$700/day continuing default fine ceiling.

  Exact integer arithmetic; pure Lean 4.36.0 formalization with zero external dependencies.
-/

import HKRules.Kernel.EffectiveDate
import HKRules.Kernel.Json
import HKRules.Rules.Cap117.StampingRollover
import HKRules.Rules.Cap622.AgmDeadline

namespace HKRules.Rules.Corporate.ResolutionsScr

open HKRules.Kernel.EffectiveDate
open HKRules.Kernel.Json
open HKRules.Rules.Cap117.StampingRollover (toDayNum fromDayNum)
open HKRules.Rules.Cap622.AgmDeadline (addCalendarMonthsClamped)

def resScrRuleId : String :=
  "companies.cap622.resolutions_scr_gates"

def resScrVerificationTier : String :=
  "tier3_lean4_proved"

def cap622Part12Commencement : YMD := { year := 2014, month := 3, day := 3 }
def cap622ScrCommencement : YMD := { year := 2018, month := 3, day := 1 }

def srFilingMaxDays : Nat := 15
def srLevel3FineCents : Nat := 1000000
def srDailyDefaultFineCents : Nat := 30000
def wrPostNoticeMaxDays : Nat := 15
def wrDefaultPeriodDays : Nat := 28

def agmMinNoticeDays : Nat := 21
def gmLimitedMinNoticeDays : Nat := 14
def gmUnlimitedMinNoticeDays : Nat := 7
def specialNoticeCompanyMinDays : Nat := 28
def specialNoticeMembersMinDays : Nat := 14

def scrEntryMaxDays : Nat := 7
def scrNoticeMaxDays : Nat := 7
def scrResponseMaxMonths : Nat := 1
def scrRetentionMonths : Nat := 72
def scrLevel4FineCents : Nat := 2500000
def scrDailyDefaultFineCents : Nat := 70000

def maxCountBound : Nat := 1000000000000
def maxDaysBound : Nat := 36500

def resScrLeanTheorems : List String := [
  "HKRules.Rules.Corporate.ResolutionsScr.ordinary_majority_strict_50pct",
  "HKRules.Rules.Corporate.ResolutionsScr.special_majority_75pct",
  "HKRules.Rules.Corporate.ResolutionsScr.short_notice_agm_requires_unanimity",
  "HKRules.Rules.Corporate.ResolutionsScr.short_notice_gm_95pct_and_headcount",
  "HKRules.Rules.Corporate.ResolutionsScr.written_resolution_28day_lapse_inclusive",
  "HKRules.Rules.Corporate.ResolutionsScr.sr_filing_15day_and_level3_penalty",
  "HKRules.Rules.Corporate.ResolutionsScr.special_notice_28d_company_14d_member",
  "HKRules.Rules.Corporate.ResolutionsScr.scr_25pct_strict_boundary",
  "HKRules.Rules.Corporate.ResolutionsScr.scr_7day_and_1month_windows",
  "HKRules.Rules.Corporate.ResolutionsScr.scr_level4_penalty_monotone"
]

inductive Mode where
  | ordinaryResolution
  | specialResolution
  | writtenResolution
  | meetingNotice
  | scrGate
  deriving Repr, DecidableEq

def Mode.toSlug : Mode → String
  | .ordinaryResolution => "ordinary_resolution"
  | .specialResolution => "special_resolution"
  | .writtenResolution => "written_resolution"
  | .meetingNotice => "meeting_notice"
  | .scrGate => "scr_gate"

def parseMode (s : String) : Option Mode :=
  match s with
  | "ordinary_resolution" => some .ordinaryResolution
  | "special_resolution" => some .specialResolution
  | "written_resolution" => some .writtenResolution
  | "meeting_notice" => some .meetingNotice
  | "scr_gate" => some .scrGate
  | _ => none

inductive MeetingType where
  | agm
  | gmLimited
  | gmUnlimited
  deriving Repr, DecidableEq

def MeetingType.toSlug : MeetingType → String
  | .agm => "agm"
  | .gmLimited => "gm_limited"
  | .gmUnlimited => "gm_unlimited"

def parseMeetingType (s : String) : Option MeetingType :=
  match s with
  | "agm" => some .agm
  | "gm_limited" => some .gmLimited
  | "gm_unlimited" => some .gmUnlimited
  | _ => none

inductive ScrNoticeType where
  | none
  | companyRegister
  | companyInvestigation
  | addresseeS653za
  deriving Repr, DecidableEq

def parseScrNoticeType (s : String) : Option ScrNoticeType :=
  match s with
  | "none" => some .none
  | "company_scr_register" => some .companyRegister
  | "company_scr_investigation" => some .companyInvestigation
  | "addressee_s653za" => some .addresseeS653za
  | _ => none

/-- Exact Cap. 622 s. 563 ordinary majority: strictly > 50% of votes cast. -/
def ordinaryMajorityOk (votesFor totalVotesCast : Nat) : Bool :=
  decide (0 < totalVotesCast ∧ 2 * votesFor > totalVotesCast)

/-- Exact Cap. 622 s. 564 special majority: >= 75% of votes cast. -/
def specialMajorityOk (votesFor totalVotesCast : Nat) : Bool :=
  decide (0 < totalVotesCast ∧ 4 * votesFor ≥ 3 * totalVotesCast)

/-- Statutory minimum notice period (before articles override) under s. 571(1). -/
def statutoryMinNoticeDays : MeetingType → Nat
  | .agm => agmMinNoticeDays
  | .gmLimited => gmLimitedMinNoticeDays
  | .gmUnlimited => gmUnlimitedMinNoticeDays

/-- Required notice period incorporating articles override under s. 571(2). -/
def requiredNoticeDaysFor (mt : MeetingType) (articlesDays : Nat) : Nat :=
  Nat.max (statutoryMinNoticeDays mt) articlesDays

/-- Cap. 622 s. 571(3) short-notice consent check. -/
def shortNoticeConsentOk
    (mt : MeetingType)
    (totalMembers consentingMembers totalVotes consentingVotes : Nat) : Bool :=
  match mt with
  | .agm =>
    decide (0 < totalMembers ∧ consentingMembers = totalMembers ∧
      0 < totalVotes ∧ consentingVotes = totalVotes)
  | .gmLimited | .gmUnlimited =>
    decide (0 < totalMembers ∧ 2 * consentingMembers > totalMembers ∧
      0 < totalVotes ∧ 20 * consentingVotes ≥ 19 * totalVotes)

/-- Cap. 622 s. 578(1)-(3) special notice check:
    `toCompanyDays ≥ 28`, plus either simultaneous notice with meeting notice (`s. 578(2)`)
    or `≥ 14` days' separate notice/advertisement (`s. 578(3)`). -/
def specialNoticeCheck (toCompanyDays toMembersDays : Nat) (withMeetingNotice : Bool := false) : Bool :=
  decide (toCompanyDays ≥ specialNoticeCompanyMinDays ∧
    (withMeetingNotice = true ∨ toMembersDays ≥ specialNoticeMembersMinDays))

/-- Cap. 622 s. 558 inclusive written-resolution window: Day 1 = `circDay`, period `periodDays ≥ 1`. -/
def writtenResWithinPeriod (circDay passedDay periodDays : Nat) : Bool :=
  decide (1 ≤ periodDays ∧ circDay ≤ passedDay ∧ passedDay ≤ circDay + (periodDays - 1))

/-- Inclusive day window check: `anchor ≤ actual ∧ actual ≤ anchor + maxDays`. -/
def withinDays (anchor actual maxDays : Nat) : Bool :=
  decide (anchor ≤ actual ∧ actual ≤ anchor + maxDays)

/-- Cap. 622 s. 622 Level 3 fine + HK$300/day default fine ceiling in HKD cents. -/
def srLateFineCents (overdueDays : Nat) : Nat :=
  if overdueDays = 0 then 0 else srLevel3FineCents + overdueDays * srDailyDefaultFineCents

/-- Cap. 622 Sch. 5A >25% significant control check. -/
def controlGt25Pct (held total : Nat) : Bool :=
  decide (0 < total ∧ 4 * held > total)

/-- Cap. 622 SCR Level 4 fine + HK$700/day continuing default fine ceiling in HKD cents. -/
def scrCompanyFineCents (breach : Bool) (defaultDays : Nat) : Nat :=
  if breach || defaultDays > 0 then scrLevel4FineCents + defaultDays * scrDailyDefaultFineCents else 0

-- ============================================================================
-- Theorems (all 10 are universally quantified general properties)
-- ============================================================================

theorem ordinary_majority_strict_50pct (votesFor total : Nat) :
    ordinaryMajorityOk votesFor total = true ↔ (0 < total ∧ 2 * votesFor > total) := by
  simp [ordinaryMajorityOk]

theorem special_majority_75pct (votesFor total : Nat) :
    (specialMajorityOk votesFor total = true ↔ (0 < total ∧ 4 * votesFor ≥ 3 * total)) ∧
      (specialMajorityOk votesFor total = true → ordinaryMajorityOk votesFor total = true) := by
  constructor
  · simp [specialMajorityOk]
  · intro h
    simp [specialMajorityOk] at h
    simp [ordinaryMajorityOk]
    omega

theorem short_notice_agm_requires_unanimity
    (totM conM totV conV : Nat) :
    shortNoticeConsentOk .agm totM conM totV conV = true ↔
      (0 < totM ∧ conM = totM ∧ 0 < totV ∧ conV = totV) := by
  simp [shortNoticeConsentOk]

theorem short_notice_gm_95pct_and_headcount
    (totM conM totV conV : Nat) :
    (shortNoticeConsentOk .gmLimited totM conM totV conV = true ↔
      (0 < totM ∧ 2 * conM > totM ∧ 0 < totV ∧ 20 * conV ≥ 19 * totV)) ∧
    (shortNoticeConsentOk .gmUnlimited totM conM totV conV =
      shortNoticeConsentOk .gmLimited totM conM totV conV) := by
  constructor
  · simp [shortNoticeConsentOk]
  · rfl

theorem written_resolution_28day_lapse_inclusive (circDay passedDay : Nat) :
    (writtenResWithinPeriod circDay passedDay wrDefaultPeriodDays = true ↔
      (circDay ≤ passedDay ∧ passedDay ≤ circDay + 27)) ∧
    writtenResWithinPeriod circDay (circDay + 27) wrDefaultPeriodDays = true ∧
    writtenResWithinPeriod circDay (circDay + 28) wrDefaultPeriodDays = false := by
  refine ⟨?_, ?_, ?_⟩
  · simp [writtenResWithinPeriod, wrDefaultPeriodDays]
  · simp [writtenResWithinPeriod, wrDefaultPeriodDays]
  · simp [writtenResWithinPeriod, wrDefaultPeriodDays]

theorem sr_filing_15day_and_level3_penalty (passedDay filingDay d1 d2 : Nat) :
    (withinDays passedDay filingDay srFilingMaxDays = true ↔
      (passedDay ≤ filingDay ∧ filingDay ≤ passedDay + 15)) ∧
    (1 ≤ d1 → d1 < d2 → srLateFineCents d1 < srLateFineCents d2) := by
  constructor
  · simp only [withinDays, srFilingMaxDays]
    exact ⟨fun h => of_decide_eq_true h, fun h => decide_eq_true h⟩
  · intro h1 hlt
    have hd1 : d1 ≠ 0 := by omega
    have hd2 : d2 ≠ 0 := by omega
    simp [srLateFineCents, hd1, hd2, srDailyDefaultFineCents]
    omega

theorem special_notice_28d_company_14d_member (toCo toMem : Nat) :
    (specialNoticeCheck toCo toMem false = true ↔ (28 ≤ toCo ∧ 14 ≤ toMem)) ∧
    (specialNoticeCheck toCo toMem true = true ↔ 28 ≤ toCo) := by
  constructor
  · simp [specialNoticeCheck, specialNoticeCompanyMinDays, specialNoticeMembersMinDays]
  · simp [specialNoticeCheck, specialNoticeCompanyMinDays]

theorem scr_25pct_strict_boundary (held total : Nat) :
    (controlGt25Pct held total = true ↔ (0 < total ∧ 4 * held > total)) ∧
    (4 * held = total → controlGt25Pct held total = false) := by
  constructor
  · simp [controlGt25Pct]
  · intro heq
    simp [controlGt25Pct]
    omega

theorem scr_7day_and_1month_windows (anchor actual year : Nat) :
    (withinDays anchor actual scrEntryMaxDays = true ↔
      (anchor ≤ actual ∧ actual ≤ anchor + 7)) ∧
    (addCalendarMonthsClamped { year := year, month := 1, day := 31 } 1).month = 2 ∧
    (addCalendarMonthsClamped { year := year, month := 1, day := 31 } 1).day =
      daysInMonth year 2 := by
  refine ⟨?_, ?_, ?_⟩
  · simp only [withinDays, scrEntryMaxDays]
    exact ⟨fun h => of_decide_eq_true h, fun h => decide_eq_true h⟩
  · simp [addCalendarMonthsClamped]
  · simp only [addCalendarMonthsClamped]
    have h2 : daysInMonth year 2 ≤ 29 := by
      simp only [daysInMonth]
      split <;> omega
    exact Nat.min_eq_right (Nat.le_trans h2 (by decide))

theorem scr_level4_penalty_monotone (d1 d2 : Nat) :
    scrCompanyFineCents false 0 = 0 ∧
    (d1 < d2 → scrCompanyFineCents true d1 < scrCompanyFineCents true d2) ∧
    (0 < d1 → scrCompanyFineCents false d1 = scrLevel4FineCents + d1 * scrDailyDefaultFineCents) := by
  refine ⟨?_, ?_, ?_⟩
  · simp [scrCompanyFineCents]
  · intro hlt
    simp [scrCompanyFineCents, scrDailyDefaultFineCents]
    omega
  · intro hpos
    have hgt : (0 < d1) := hpos
    simp [scrCompanyFineCents, hgt]

-- ============================================================================
-- Full evaluator + strict CLI matching Python handler 1:1
-- ============================================================================

private def jOptStr : Option String → String
  | some s => jStr s
  | none => "null"

private def jOptBool : Option Bool → String
  | some b => jBool b
  | none => "null"

private def jOptNat : Option Nat → String
  | some n => jNat n
  | none => "null"

private def jOptYmd : Option YMD → String
  | some d => jStr d.toISO
  | none => "null"

private def parseNatCli (field s : String) : Except String Nat :=
  match s.toNat? with
  | some n => .ok n
  | none => .error s!"Invalid integer for {field}: {s}"

private def parseBoolCli (field s : String) : Except String Bool :=
  match s with
  | "true" => .ok true
  | "false" => .ok false
  | _ => .error s!"Invalid boolean for {field}: {s}"

private def parseIsoReq (field s : String) : Except String YMD :=
  match parseISO s with
  | some d =>
    if d.toISO == s then .ok d
    else .error s!"Invalid canonical ISO date for {field}: {s}"
  | none => .error s!"Invalid ISO date for {field}: {s}"

private def parseIsoOpt (field s : String) : Except String (Option YMD) :=
  if s == "-" || s == "null" || s == "" then
    .ok none
  else
    match parseISO s with
    | some d =>
      if d.toISO == s then .ok (some d)
      else .error s!"Invalid canonical ISO date for {field}: {s}"
    | none => .error s!"Invalid optional ISO date for {field}: {s}"

structure EvalInput where
  mode : Mode
  governingDate : YMD
  meetingType : MeetingType
  articlesNoticeDays : Nat
  noticeDaysGiven : Nat
  totalMembers : Nat
  consentingMembers : Nat
  totalVotingRights : Nat
  consentingVotingRights : Nat
  votesFor : Nat
  votesAgainst : Nat
  srNoticeSpecified : Bool
  requiresSpecialNotice : Bool
  snWithMeetingNotice : Bool
  snToCompanyDays : Nat
  snToMembersDays : Nat
  circulationDate? : Option YMD
  articlesWrittenPeriodDays : Nat
  eligibleMembersTotal : Nat
  eligibleMembersAgreed : Nat
  passedDate? : Option YMD
  postPassageNoticeDate? : Option YMD
  isSpecialResType : Bool
  srFilingDate? : Option YMD
  isListedCompany : Bool
  sharesHeld : Nat
  totalShares : Nat
  votingRightsHeld : Nat
  hasBoardMajorityRight : Bool
  hasSignificantInfluence : Bool
  scrTriggerDate? : Option YMD
  scrEntryDate? : Option YMD
  scrNoticeDate? : Option YMD
  scrResponseDate? : Option YMD
  scrCeasedDate? : Option YMD
  scrNoticeType : ScrNoticeType
  scrDefaultDays : Nat

structure EvalOutput where
  regimeApplied : String
  mode : Mode
  governingDate : YMD
  meetingType : MeetingType
  requiredNoticeDays? : Option Nat
  isShortNotice? : Option Bool
  shortNoticeConsentOk? : Option Bool
  noticeOk? : Option Bool
  specialNoticeOk? : Option Bool
  totalVotesCast? : Option Nat
  votesForBps? : Option Nat
  resolutionPassed? : Option Bool
  writtenResLapseDate? : Option YMD
  writtenResWithinPeriod? : Option Bool
  postPassageNoticeDeadline? : Option YMD
  postPassageNoticeOk? : Option Bool
  srFilingDeadline? : Option YMD
  srFilingOk? : Option Bool
  srOverdueDays : Nat
  srMaxFineCents : Nat
  scrRegimeActive? : Option Bool
  scrRequired? : Option Bool
  sharesBps? : Option Nat
  votingRightsBps? : Option Nat
  isSignificantController? : Option Bool
  scrEntryDeadline? : Option YMD
  scrEntryOk? : Option Bool
  scrNoticeDeadline? : Option YMD
  scrNoticeOk? : Option Bool
  scrResponseDeadline? : Option YMD
  scrResponseOk? : Option Bool
  scrEarliestDestructionDate? : Option YMD
  scrDefaultDays : Nat
  scrMaxFineCents : Nat
  allGatesPassed : Bool
  staleWeightWarning? : Option String

private def evalMeetingNotice (inp : EvalInput) : Nat × Bool × Bool × Bool × Option Bool :=
  let reqDays := requiredNoticeDaysFor inp.meetingType inp.articlesNoticeDays
  let short := decide (inp.noticeDaysGiven < reqDays)
  let consentOk :=
    if !short then true
    else shortNoticeConsentOk inp.meetingType inp.totalMembers inp.consentingMembers
      inp.totalVotingRights inp.consentingVotingRights
  let nOk := (!short) || consentOk
  let snOk :=
    if inp.requiresSpecialNotice then
      some (specialNoticeCheck inp.snToCompanyDays inp.snToMembersDays inp.snWithMeetingNotice)
    else none
  (reqDays, short, consentOk, nOk, snOk)

private def evalSrFiling (anchor : YMD) (filing? : Option YMD) :
    YMD × Option Bool × Nat × Nat × Option String :=
  let anchorDay := toDayNum anchor
  let deadline := fromDayNum (anchorDay + srFilingMaxDays)
  match filing? with
  | none => (deadline, none, 0, 0, none)
  | some fd =>
    let fDay := toDayNum fd
    if fDay < anchorDay then
      (deadline, some false, 0, 0, some "sr_filing_date precedes resolution passed_date.")
    else if fDay ≤ anchorDay + srFilingMaxDays then
      (deadline, some true, 0, 0, none)
    else
      let overdue := fDay - (anchorDay + srFilingMaxDays)
      (deadline, some false, overdue, srLateFineCents overdue,
        some "Cap. 622 s. 622 late special-resolution filing (>15d): Level 3 HK$10,000 + HK$300/day ceiling.")

private def joinWarnings (ws : List String) : Option String :=
  match ws with
  | [] => none
  | xs => some (String.intercalate " | " xs)

def evalResScr (inp : EvalInput) : EvalOutput :=
  let base : EvalOutput := {
    regimeApplied := "cap622_part12_commenced_2014_03_03"
    mode := inp.mode
    governingDate := inp.governingDate
    meetingType := inp.meetingType
    requiredNoticeDays? := none
    isShortNotice? := none
    shortNoticeConsentOk? := none
    noticeOk? := none
    specialNoticeOk? := none
    totalVotesCast? := none
    votesForBps? := none
    resolutionPassed? := none
    writtenResLapseDate? := none
    writtenResWithinPeriod? := none
    postPassageNoticeDeadline? := none
    postPassageNoticeOk? := none
    srFilingDeadline? := none
    srFilingOk? := none
    srOverdueDays := 0
    srMaxFineCents := 0
    scrRegimeActive? := none
    scrRequired? := none
    sharesBps? := none
    votingRightsBps? := none
    isSignificantController? := none
    scrEntryDeadline? := none
    scrEntryOk? := none
    scrNoticeDeadline? := none
    scrNoticeOk? := none
    scrResponseDeadline? := none
    scrResponseOk? := none
    scrEarliestDestructionDate? := none
    scrDefaultDays := 0
    scrMaxFineCents := 0
    allGatesPassed := false
    staleWeightWarning? := none
  }
  match inp.mode with
  | .meetingNotice =>
    let (reqDays, short, consentOk, nOk, snOk) := evalMeetingNotice inp
    let ws :=
      (if short && !consentOk then
        ["Cap. 622 s. 571(3) short-notice consent not met (100% for AGM; majority in number and >=95% voting rights for GM)."]
       else []) ++
      (if inp.requiresSpecialNotice && snOk == some false then
        ["Cap. 622 s. 578(1)-(3) special notice requires >=28 days to company and either simultaneous notice (s. 578(2)) or >=14 days notice (s. 578(3))."]
       else [])
    { base with
      requiredNoticeDays? := some reqDays
      isShortNotice? := some short
      shortNoticeConsentOk? := some consentOk
      noticeOk? := some nOk
      specialNoticeOk? := snOk
      allGatesPassed := nOk && (snOk != some false)
      staleWeightWarning? := joinWarnings ws }

  | .ordinaryResolution =>
    let (reqDays, short, consentOk, nOk, snOk) := evalMeetingNotice inp
    let totalCast := inp.votesFor + inp.votesAgainst
    let bps := if totalCast > 0 then (inp.votesFor * 10000) / totalCast else 0
    let passed := ordinaryMajorityOk inp.votesFor totalCast
    let ws :=
      (if !passed then ["Cap. 622 s. 563 ordinary resolution requires strictly >50% of votes cast."] else []) ++
      (if short && !consentOk then ["Cap. 622 s. 571(3) short-notice consent not met."] else []) ++
      (if inp.requiresSpecialNotice && snOk == some false then ["Cap. 622 s. 578(1)-(3) special notice requirement not met."] else [])
    { base with
      requiredNoticeDays? := some reqDays
      isShortNotice? := some short
      shortNoticeConsentOk? := some consentOk
      noticeOk? := some nOk
      specialNoticeOk? := snOk
      totalVotesCast? := some totalCast
      votesForBps? := some bps
      resolutionPassed? := some passed
      allGatesPassed := nOk && (snOk != some false) && passed
      staleWeightWarning? := joinWarnings ws }

  | .specialResolution =>
    let (reqDays, short, consentOk, nOk, snOk) := evalMeetingNotice inp
    let totalCast := inp.votesFor + inp.votesAgainst
    let bps := if totalCast > 0 then (inp.votesFor * 10000) / totalCast else 0
    let majOk := specialMajorityOk inp.votesFor totalCast
    let passed := majOk && inp.srNoticeSpecified
    let anchor := inp.passedDate?.getD inp.governingDate
    let (srDeadline, srOk, srOverdue, srFine, srWarn?) := evalSrFiling anchor inp.srFilingDate?
    let ws :=
      (if !inp.srNoticeSpecified then
        ["Cap. 622 s. 564(4) notice must specify intention to propose resolution as a special resolution."] else []) ++
      (if !majOk then ["Cap. 622 s. 564 special resolution requires >=75% of votes cast."] else []) ++
      (match srWarn? with | some w => [w] | none => []) ++
      (if short && !consentOk then ["Cap. 622 s. 571(3) short-notice consent not met."] else []) ++
      (if inp.requiresSpecialNotice && snOk == some false then ["Cap. 622 s. 578(1)-(3) special notice requirement not met."] else [])
    { base with
      requiredNoticeDays? := some reqDays
      isShortNotice? := some short
      shortNoticeConsentOk? := some consentOk
      noticeOk? := some nOk
      specialNoticeOk? := snOk
      totalVotesCast? := some totalCast
      votesForBps? := some bps
      resolutionPassed? := some passed
      srFilingDeadline? := some srDeadline
      srFilingOk? := srOk
      srOverdueDays := srOverdue
      srMaxFineCents := srFine
      allGatesPassed := nOk && (snOk != some false) && passed && (srOk != some false)
      staleWeightWarning? := joinWarnings ws }

  | .writtenResolution =>
    let circDt := inp.circulationDate?.getD inp.governingDate
    let effPassed := inp.passedDate?.getD inp.governingDate
    let circDay := toDayNum circDt
    let passDay := toDayNum effPassed
    let lapseDt := fromDayNum (circDay + (inp.articlesWrittenPeriodDays - 1))
    let passedBeforeCirc := decide (passDay < circDay)
    let withinPeriod := writtenResWithinPeriod circDay passDay inp.articlesWrittenPeriodDays
    let unanOk := decide (inp.eligibleMembersTotal > 0 ∧ inp.eligibleMembersAgreed = inp.eligibleMembersTotal)
    let snBarOk := !inp.requiresSpecialNotice
    let passed := unanOk && withinPeriod && snBarOk
    let postDeadline := fromDayNum (passDay + wrPostNoticeMaxDays)
    let (postOk, postReversed) :=
      match inp.postPassageNoticeDate? with
      | none => (none, false)
      | some nd =>
        let nDay := toDayNum nd
        (some (withinDays passDay nDay wrPostNoticeMaxDays), decide (nDay < passDay))
    let (srDeadline?, srOk, srOverdue, srFine, srWarn?) :=
      if inp.isSpecialResType then
        let (dl, ok, ov, fn, wn) := evalSrFiling effPassed inp.srFilingDate?
        (some dl, ok, ov, fn, wn)
      else
        (none, none, 0, 0, none)
    let ws :=
      (if inp.requiresSpecialNotice then ["Cap. 622 s. 548(6) bars written resolutions where special notice is required."] else []) ++
      (if !unanOk then ["Cap. 622 s. 556 statutory written resolution requires agreement by all eligible members."] else []) ++
      (if passedBeforeCirc then ["passed_date precedes circulation_date."]
       else if !withinPeriod then ["Cap. 622 s. 558 written resolution lapsed outside the agreement period (Day 1 = circulation_date)."]
       else []) ++
      (if postReversed then ["post_passage_notice_date precedes passed_date."]
       else if postOk == some false then ["Cap. 622 s. 559 notice to members and auditor due within 15 days after passing."]
       else []) ++
      (match srWarn? with | some w => [w] | none => [])
    { base with
      resolutionPassed? := some passed
      writtenResLapseDate? := some lapseDt
      writtenResWithinPeriod? := some withinPeriod
      postPassageNoticeDeadline? := some postDeadline
      postPassageNoticeOk? := postOk
      srFilingDeadline? := srDeadline?
      srFilingOk? := srOk
      srOverdueDays := srOverdue
      srMaxFineCents := srFine
      allGatesPassed := passed && (postOk != some false) && (srOk != some false)
      staleWeightWarning? := joinWarnings ws }

  | .scrGate =>
    let active := decide (inp.governingDate.toKey ≥ cap622ScrCommencement.toKey)
    let regime := if active then "cap622_div2a_scr_commenced_2018_03_01" else "pre_scr_commencement_2018_03_01"
    let shBps := if inp.totalShares > 0 then (inp.sharesHeld * 10000) / inp.totalShares else 0
    let vrBps := if inp.totalVotingRights > 0 then (inp.votingRightsHeld * 10000) / inp.totalVotingRights else 0
    let isSc := controlGt25Pct inp.sharesHeld inp.totalShares ||
      controlGt25Pct inp.votingRightsHeld inp.totalVotingRights ||
      inp.hasBoardMajorityRight || inp.hasSignificantInfluence
    if !active then
      { base with
        regimeApplied := regime
        scrRegimeActive? := some false
        scrRequired? := some false
        sharesBps? := some shBps
        votingRightsBps? := some vrBps
        isSignificantController? := some isSc
        allGatesPassed := true
        staleWeightWarning? := some "Cap. 622 Part 12 Div. 2A SCR regime commenced on 2018-03-01." }
    else if inp.isListedCompany then
      { base with
        regimeApplied := regime
        scrRegimeActive? := some true
        scrRequired? := some false
        sharesBps? := some shBps
        votingRightsBps? := some vrBps
        isSignificantController? := some isSc
        allGatesPassed := true }
    else
      let (entryDl?, entryOk, entryLate, entryReversed) :=
        match inp.scrTriggerDate? with
        | none => (none, none, 0, false)
        | some td =>
          let tDay := toDayNum td
          let dl := fromDayNum (tDay + scrEntryMaxDays)
          match inp.scrEntryDate? with
          | none => (some dl, none, 0, false)
          | some ed =>
            let eDay := toDayNum ed
            let ok := withinDays tDay eDay scrEntryMaxDays
            let late := if eDay > tDay + scrEntryMaxDays then eDay - (tDay + scrEntryMaxDays) else 0
            (some dl, some ok, late, decide (eDay < tDay))
      let (noticeDl?, noticeOk, noticeLate, noticeReversed) :=
        match inp.scrTriggerDate? with
        | none => (none, none, 0, false)
        | some td =>
          let tDay := toDayNum td
          let dl := fromDayNum (tDay + scrNoticeMaxDays)
          match inp.scrNoticeDate? with
          | none => (some dl, none, 0, false)
          | some nd =>
            let nDay := toDayNum nd
            let ok := withinDays tDay nDay scrNoticeMaxDays
            let late := if nDay > tDay + scrNoticeMaxDays then nDay - (tDay + scrNoticeMaxDays) else 0
            (some dl, some ok, late, decide (nDay < tDay))
      let (respDl?, respOk, respLate, respReversed) :=
        match inp.scrNoticeDate? with
        | none => (none, none, 0, false)
        | some nd =>
          let dl := addCalendarMonthsClamped nd scrResponseMaxMonths
          let nDay := toDayNum nd
          let dlDay := toDayNum dl
          match inp.scrResponseDate? with
          | none => (some dl, none, 0, false)
          | some rd =>
            let rDay := toDayNum rd
            let ok := decide (nDay ≤ rDay ∧ rDay ≤ dlDay)
            let late := if rDay > dlDay then rDay - dlDay else 0
            (some dl, some ok, late, decide (rDay < nDay))
      let destrDl? :=
        match inp.scrCeasedDate? with
        | none => none
        | some cd => some (addCalendarMonthsClamped cd scrRetentionMonths)
      let derivedLate := Nat.max entryLate noticeLate
      let (effDefaultDays, maxFine, allPassed) :=
        match inp.scrNoticeType with
        | .addresseeS653za =>
          let breach := (respLate > 0) || (inp.scrDefaultDays > 0)
          (0, if breach then scrLevel4FineCents else 0,
            !breach && !respReversed && (entryOk != some false) && (noticeOk != some false))
        | .none =>
          (0, 0, (entryOk != some false) && (noticeOk != some false) && (respOk != some false) && (inp.scrDefaultDays == 0))
        | .companyRegister | .companyInvestigation =>
          let eff := Nat.max inp.scrDefaultDays derivedLate
          let breach := eff > 0
          (eff, scrCompanyFineCents breach eff,
            (entryOk != some false) && (noticeOk != some false) && (respOk != some false) && (eff == 0))
      let ws :=
        (if entryReversed then ["scr_entry_date precedes scr_trigger_date."]
         else if entryLate > 0 then ["Cap. 622 ss. 653J/653K SCR entry exceeds 7-day window."]
         else []) ++
        (if noticeReversed then ["scr_notice_date precedes scr_trigger_date."]
         else if noticeLate > 0 then ["Cap. 622 ss. 653P/653T SCR notice issuance exceeds 7-day window."]
         else []) ++
        (if respReversed then ["scr_response_date precedes scr_notice_date."]
         else if respLate > 0 then ["Cap. 622 ss. 653Q/653R/653U SCR notice response exceeds 1-month window (s. 653ZA Level 4)."]
         else []) ++
        (if respLate > 0 && inp.scrNoticeType == .companyRegister then
          ["Addressee response overdue (>1 month): separate s. 653ZA Level 4 fine applies to addressee."] else [])
      { base with
        regimeApplied := regime
        scrRegimeActive? := some true
        scrRequired? := some true
        sharesBps? := some shBps
        votingRightsBps? := some vrBps
        isSignificantController? := some isSc
        scrEntryDeadline? := entryDl?
        scrEntryOk? := entryOk
        scrNoticeDeadline? := noticeDl?
        scrNoticeOk? := noticeOk
        scrResponseDeadline? := respDl?
        scrResponseOk? := respOk
        scrEarliestDestructionDate? := destrDl?
        scrDefaultDays := effDefaultDays
        scrMaxFineCents := maxFine
        allGatesPassed := allPassed
        staleWeightWarning? := joinWarnings ws }

private def renderResScrJson (r : EvalOutput) : String :=
  let base : List (String × String) := [
    ("ok", jBool true),
    ("rule_id", jStr resScrRuleId),
    ("verification_tier", jStr resScrVerificationTier),
    ("regime_applied", jStr r.regimeApplied),
    ("mode", jStr r.mode.toSlug),
    ("governing_date", jStr r.governingDate.toISO),
    ("meeting_type", jStr r.meetingType.toSlug),
    ("required_notice_days", jOptNat r.requiredNoticeDays?),
    ("is_short_notice", jOptBool r.isShortNotice?),
    ("short_notice_consent_ok", jOptBool r.shortNoticeConsentOk?),
    ("notice_ok", jOptBool r.noticeOk?),
    ("special_notice_ok", jOptBool r.specialNoticeOk?),
    ("total_votes_cast", jOptNat r.totalVotesCast?),
    ("votes_for_bps", jOptNat r.votesForBps?),
    ("resolution_passed", jOptBool r.resolutionPassed?),
    ("written_resolution_lapse_date", jOptYmd r.writtenResLapseDate?),
    ("written_resolution_within_period", jOptBool r.writtenResWithinPeriod?),
    ("post_passage_notice_deadline", jOptYmd r.postPassageNoticeDeadline?),
    ("post_passage_notice_ok", jOptBool r.postPassageNoticeOk?),
    ("sr_filing_deadline", jOptYmd r.srFilingDeadline?),
    ("sr_filing_ok", jOptBool r.srFilingOk?),
    ("sr_overdue_days", jNat r.srOverdueDays),
    ("sr_max_fine_cents", jNat r.srMaxFineCents),
    ("scr_regime_active", jOptBool r.scrRegimeActive?),
    ("scr_required", jOptBool r.scrRequired?),
    ("shares_bps", jOptNat r.sharesBps?),
    ("voting_rights_bps", jOptNat r.votingRightsBps?),
    ("is_significant_controller", jOptBool r.isSignificantController?),
    ("scr_entry_deadline", jOptYmd r.scrEntryDeadline?),
    ("scr_entry_ok", jOptBool r.scrEntryOk?),
    ("scr_notice_deadline", jOptYmd r.scrNoticeDeadline?),
    ("scr_notice_ok", jOptBool r.scrNoticeOk?),
    ("scr_response_deadline", jOptYmd r.scrResponseDeadline?),
    ("scr_response_ok", jOptBool r.scrResponseOk?),
    ("scr_earliest_destruction_date", jOptYmd r.scrEarliestDestructionDate?),
    ("scr_default_days", jNat r.scrDefaultDays),
    ("scr_max_fine_cents", jNat r.scrMaxFineCents),
    ("all_gates_passed", jBool r.allGatesPassed),
    ("lean_theorems", jArr (resScrLeanTheorems.map jStr))
  ]
  match r.staleWeightWarning? with
  | some w => jObj (base ++ [("stale_weight_warning", jStr w)])
  | none => jObj base

private def runResScrCli (args : List String) : IO UInt32 := do
  let arr := args.toArray
  if h : arr.size = 37 then
    let modeStr := arr[0]'(by omega)
    let govStr := arr[1]'(by omega)
    let mtStr := arr[2]'(by omega)
    let artNotStr := arr[3]'(by omega)
    let givenNotStr := arr[4]'(by omega)
    let totMStr := arr[5]'(by omega)
    let conMStr := arr[6]'(by omega)
    let totVStr := arr[7]'(by omega)
    let conVStr := arr[8]'(by omega)
    let vForStr := arr[9]'(by omega)
    let vAgStr := arr[10]'(by omega)
    let srSpecStr := arr[11]'(by omega)
    let reqSnStr := arr[12]'(by omega)
    let snWithMtStr := arr[13]'(by omega)
    let snCoStr := arr[14]'(by omega)
    let snMemStr := arr[15]'(by omega)
    let circStr := arr[16]'(by omega)
    let artWrStr := arr[17]'(by omega)
    let eligTotStr := arr[18]'(by omega)
    let eligAgrStr := arr[19]'(by omega)
    let passStr := arr[20]'(by omega)
    let postNotStr := arr[21]'(by omega)
    let isSrStr := arr[22]'(by omega)
    let srFileStr := arr[23]'(by omega)
    let listedStr := arr[24]'(by omega)
    let shHeldStr := arr[25]'(by omega)
    let totShStr := arr[26]'(by omega)
    let vrHeldStr := arr[27]'(by omega)
    let boardStr := arr[28]'(by omega)
    let sigInfStr := arr[29]'(by omega)
    let trigStr := arr[30]'(by omega)
    let entryStr := arr[31]'(by omega)
    let scrNotStr := arr[32]'(by omega)
    let scrRespStr := arr[33]'(by omega)
    let ceasedStr := arr[34]'(by omega)
    let scrNtStr := arr[35]'(by omega)
    let scrDefStr := arr[36]'(by omega)
    let res : Except String String := do
      let mode ← match parseMode modeStr with
        | some m => .ok m
        | none => .error s!"Invalid mode: {modeStr}"
      let govDt ← parseIsoReq "governing_date" govStr
      if govDt.toKey < cap622Part12Commencement.toKey then
        .error s!"governing_date precedes {cap622Part12Commencement.toISO}"
      let mt ← match parseMeetingType mtStr with
        | some m => .ok m
        | none => .error s!"Invalid meeting_type: {mtStr}"
      let artNot ← parseNatCli "articles_notice_days" artNotStr
      let givenNot ← parseNatCli "notice_days_given" givenNotStr
      if artNot > maxDaysBound || givenNot > maxDaysBound then .error "notice days out of range"
      let totM ← parseNatCli "total_members" totMStr
      let conM ← parseNatCli "consenting_members" conMStr
      let totV ← parseNatCli "total_voting_rights" totVStr
      let conV ← parseNatCli "consenting_voting_rights" conVStr
      if totM > maxCountBound || conM > totM then .error "members out of range"
      if totV > maxCountBound || conV > totV then .error "voting rights out of range"
      let vFor ← parseNatCli "votes_for" vForStr
      let vAg ← parseNatCli "votes_against" vAgStr
      if vFor > maxCountBound || vAg > maxCountBound then .error "votes out of range"
      let srSpec ← parseBoolCli "special_resolution_notice_specified" srSpecStr
      let reqSn ← parseBoolCli "requires_special_notice" reqSnStr
      let snWithMt ← parseBoolCli "special_notice_with_meeting_notice" snWithMtStr
      let snCo ← parseNatCli "special_notice_to_company_days" snCoStr
      let snMem ← parseNatCli "special_notice_to_members_days" snMemStr
      if snCo > maxDaysBound || snMem > maxDaysBound then .error "special notice days out of range"
      let circDt? ← parseIsoOpt "circulation_date" circStr
      let artWr ← parseNatCli "articles_written_period_days" artWrStr
      if artWr < 1 || artWr > maxDaysBound then .error "articles_written_period_days out of range"
      let eligTot ← parseNatCli "eligible_members_total" eligTotStr
      let eligAgr ← parseNatCli "eligible_members_agreed" eligAgrStr
      if eligTot > maxCountBound || eligAgr > eligTot then .error "eligible members out of range"
      let passDt? ← parseIsoOpt "passed_date" passStr
      let postNotDt? ← parseIsoOpt "post_passage_notice_date" postNotStr
      let isSr ← parseBoolCli "is_special_resolution_type" isSrStr
      let srFileDt? ← parseIsoOpt "sr_filing_date" srFileStr
      let listed ← parseBoolCli "is_listed_company" listedStr
      let shHeld ← parseNatCli "shares_held" shHeldStr
      let totSh ← parseNatCli "total_shares" totShStr
      let vrHeld ← parseNatCli "voting_rights_held" vrHeldStr
      if totSh > maxCountBound || shHeld > totSh then .error "shares out of range"
      if vrHeld > totV then .error "voting_rights_held exceeds total_voting_rights"
      let board ← parseBoolCli "has_board_majority_right" boardStr
      let sigInf ← parseBoolCli "has_significant_influence" sigInfStr
      let trigDt? ← parseIsoOpt "scr_trigger_date" trigStr
      let entryDt? ← parseIsoOpt "scr_entry_date" entryStr
      let scrNotDt? ← parseIsoOpt "scr_notice_date" scrNotStr
      let scrRespDt? ← parseIsoOpt "scr_response_date" scrRespStr
      let ceasedDt? ← parseIsoOpt "scr_ceased_date" ceasedStr
      let scrNt ← match parseScrNoticeType scrNtStr with
        | some t => .ok t
        | none => .error s!"Invalid scr_notice_type: {scrNtStr}"
      let scrDef ← parseNatCli "scr_default_days" scrDefStr
      if scrDef > maxDaysBound then .error "scr_default_days out of range"
      if mode == .writtenResolution && circDt?.isNone then
        .error "circulation_date is required for mode='written_resolution'"
      .ok (renderResScrJson (evalResScr {
        mode := mode
        governingDate := govDt
        meetingType := mt
        articlesNoticeDays := artNot
        noticeDaysGiven := givenNot
        totalMembers := totM
        consentingMembers := conM
        totalVotingRights := totV
        consentingVotingRights := conV
        votesFor := vFor
        votesAgainst := vAg
        srNoticeSpecified := srSpec
        requiresSpecialNotice := reqSn
        snWithMeetingNotice := snWithMt
        snToCompanyDays := snCo
        snToMembersDays := snMem
        circulationDate? := circDt?
        articlesWrittenPeriodDays := artWr
        eligibleMembersTotal := eligTot
        eligibleMembersAgreed := eligAgr
        passedDate? := passDt?
        postPassageNoticeDate? := postNotDt?
        isSpecialResType := isSr
        srFilingDate? := srFileDt?
        isListedCompany := listed
        sharesHeld := shHeld
        totalShares := totSh
        votingRightsHeld := vrHeld
        hasBoardMajorityRight := board
        hasSignificantInfluence := sigInf
        scrTriggerDate? := trigDt?
        scrEntryDate? := entryDt?
        scrNoticeDate? := scrNotDt?
        scrResponseDate? := scrRespDt?
        scrCeasedDate? := ceasedDt?
        scrNoticeType := scrNt
        scrDefaultDays := scrDef
      }))
    match res with
    | .ok out =>
      IO.println out
      return 0
    | .error err =>
      IO.println (jObj [("ok", jBool false), ("error", jStr err)])
      return 1
  else
    IO.eprintln "Usage: hk-rules cap622-res-scr <37 positional args>"
    return 1

/-- Drop-in CLI command table auto-registered by `HKRulesRegistry`. -/
def cliCommands : List (String × (List String → IO UInt32)) := [
  ("cap622-res-scr", runResScrCli)
]

end HKRules.Rules.Corporate.ResolutionsScr
