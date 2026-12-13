/-
  HKRules.Rules.Cap584.DepositProtection
  Deposit Protection Scheme Ordinance (Cap. 584) per-depositor, per-Scheme-member
  protection ceiling (HK$800,000, effective 1 Oct 2024), with equal-share joint-account
  aggregation and exclusion of structured deposits / deposits with an originally agreed
  term exceeding 5 years.
-/

import HKRules.Kernel.Money

namespace HKRules.Rules.Cap584.DepositProtection

open HKRules.Kernel.Money

/-- Cap. 584 Sch. 1 protection ceiling: HK$800,000 per depositor, per Scheme member bank. -/
def protectionCapCents : Cents := hkd 800000

/--
  A single deposit account held at one Scheme member bank.
  `eligible` is `false` for Scheme-excluded holdings (structured deposits, or time deposits
  whose most recently agreed term exceeds 5 years, regardless of remaining maturity).
  `holderCount` is the number of joint holders (`1` for a sole account).
-/
structure Account where
  principalCents : Nat
  holderCount : Nat
  eligible : Bool
  deriving Repr, DecidableEq

/-- Cap. 584 Sch. 2 equal-share rule: a joint account's principal is split evenly among its holders. -/
def Account.shareCents (a : Account) : Nat :=
  if a.eligible then a.principalCents / a.holderCount else 0

/-- An account's own eligible principal, ignoring any joint-holder split. -/
def Account.eligiblePrincipalCents (a : Account) : Nat :=
  if a.eligible then a.principalCents else 0

/-- A depositor's pre-cap aggregate: the sum of their equal shares across every account they hold at one bank. -/
def aggregateEligibleCents (accounts : List Account) : Nat :=
  (accounts.map Account.shareCents).foldl (· + ·) 0

/-- Total eligible principal actually sitting in a depositor's accounts at one bank (pre-split). -/
def totalEligiblePrincipalCents (accounts : List Account) : Nat :=
  (accounts.map Account.eligiblePrincipalCents).foldl (· + ·) 0

/-- Cap. 584 s. 8 compensation: a depositor's aggregate eligible holding at one bank, capped at HK$800,000. -/
def protectedPayoutCents (accounts : List Account) : Nat :=
  min (aggregateEligibleCents accounts) protectionCapCents

/-- A single account's equal share never exceeds that account's own principal (holder-level conservation). -/
theorem Account.shareCents_le_principal (a : Account) :
    a.shareCents ≤ a.principalCents := by
  unfold Account.shareCents
  split
  · exact Nat.div_le_self _ _
  · exact Nat.zero_le _

/-- A single account's equal share never exceeds that account's own eligible principal (joint-account conservation). -/
theorem Account.shareCents_le_eligiblePrincipal (a : Account) :
    a.shareCents ≤ a.eligiblePrincipalCents := by
  unfold Account.shareCents Account.eligiblePrincipalCents
  split
  · exact Nat.div_le_self _ _
  · exact Nat.le_refl 0

/-- Pointwise `≤` between two account-indexed sums lifts to `≤` between the `List.foldl (· + ·) 0` totals. -/
theorem sum_le_sum_of_pointwise_le (accounts : List Account) (f g : Account → Nat)
    (h : ∀ a, f a ≤ g a) :
    (accounts.map f).foldl (· + ·) 0 ≤ (accounts.map g).foldl (· + ·) 0 := by
  suffices hgen : ∀ (l : List Account) (s t : Nat), s ≤ t →
      (l.map f).foldl (· + ·) s ≤ (l.map g).foldl (· + ·) t by
    exact hgen accounts 0 0 (Nat.le_refl 0)
  intro l
  induction l with
  | nil => intro s t hst; simpa using hst
  | cons a tl ih =>
    intro s t hst
    simp only [List.map_cons, List.foldl_cons]
    exact ih (s + f a) (t + g a) (Nat.add_le_add hst (h a))

/-- Joint-account conservation theorem: aggregating equal shares across all of a depositor's
    accounts at one bank never manufactures money beyond what is actually eligible there. -/
theorem aggregate_le_totalEligiblePrincipal (accounts : List Account) :
    aggregateEligibleCents accounts ≤ totalEligiblePrincipalCents accounts :=
  sum_le_sum_of_pointwise_le accounts Account.shareCents Account.eligiblePrincipalCents
    Account.shareCents_le_eligiblePrincipal

/-- The per-depositor, per-Scheme-member protected payout never exceeds the HK$800,000 statutory ceiling. -/
theorem protectedPayout_le_cap (accounts : List Account) :
    protectedPayoutCents accounts ≤ protectionCapCents :=
  Nat.min_le_right _ _

/-- The protected payout never exceeds the depositor's actual total eligible deposit principal at that bank. -/
theorem protectedPayout_le_totalEligiblePrincipal (accounts : List Account) :
    protectedPayoutCents accounts ≤ totalEligiblePrincipalCents accounts :=
  Nat.le_trans (Nat.min_le_left _ _) (aggregate_le_totalEligiblePrincipal accounts)

/-- Combined statutory invariant: the protected payout is bounded both by the HK$800,000 ceiling
    and by the depositor's actual eligible deposit principal at that Scheme member bank. -/
theorem protectedPayout_bounded (accounts : List Account) :
    protectedPayoutCents accounts ≤ protectionCapCents ∧
      protectedPayoutCents accounts ≤ totalEligiblePrincipalCents accounts :=
  ⟨protectedPayout_le_cap accounts, protectedPayout_le_totalEligiblePrincipal accounts⟩

/--
  Deposit Protection Board FAQ worked example: at one bank, depositor A holds HK$700,000 solely
  and shares a HK$400,000 joint account equally with depositor B; B additionally holds an excluded
  structured deposit and an excluded 6-year term deposit there. A's aggregate (HK$900,000) is capped
  to HK$800,000; B's aggregate (HK$200,000, since the excluded holdings contribute nothing) stays
  uncapped. A's separate HK$150,000 at a different bank is evaluated independently and is unaffected.
-/
theorem deposit_board_faq_worked_example :
    let aSolo : Account := { principalCents := hkd 700000, holderCount := 1, eligible := true }
    let abJoint : Account := { principalCents := hkd 400000, holderCount := 2, eligible := true }
    let bStructured : Account := { principalCents := hkd 500000, holderCount := 1, eligible := false }
    let bSixYearTerm : Account := { principalCents := hkd 300000, holderCount := 1, eligible := false }
    let depositorA : List Account := [aSolo, abJoint]
    let depositorB : List Account := [abJoint, bStructured, bSixYearTerm]
    let aAtBank2 : List Account := [{ principalCents := hkd 150000, holderCount := 1, eligible := true }]
    protectedPayoutCents depositorA = hkd 800000 ∧
      protectedPayoutCents depositorB = hkd 200000 ∧
      protectedPayoutCents aAtBank2 = hkd 150000 := by
  decide

end HKRules.Rules.Cap584.DepositProtection
