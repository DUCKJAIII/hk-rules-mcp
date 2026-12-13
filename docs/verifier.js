const HOLIDAYS_1823 = /* BEGIN_HOLIDAYS_JSON */{"2025-01-01": "The first day of January", "2025-01-29": "Lunar New Year’s Day", "2025-01-30": "The second day of Lunar New Year", "2025-01-31": "The third day of Lunar New Year", "2025-04-04": "Ching Ming Festival", "2025-04-18": "Good Friday", "2025-04-19": "The day following Good Friday", "2025-04-21": "Easter Monday", "2025-05-01": "Labour Day", "2025-05-05": "The Birthday of the Buddha", "2025-05-31": "Tuen Ng Festival", "2025-07-01": "Hong Kong Special Administrative Region Establishment Day", "2025-10-01": "National Day", "2025-10-07": "The day following the Chinese Mid-Autumn Festival", "2025-10-29": "Chung Yeung Festival", "2025-12-25": "Christmas Day", "2025-12-26": "The first weekday after Christmas Day", "2026-01-01": "The first day of January", "2026-02-17": "Lunar New Year’s Day", "2026-02-18": "The second day of Lunar New Year", "2026-02-19": "The third day of Lunar New Year", "2026-04-03": "Good Friday", "2026-04-04": "The day following Good Friday", "2026-04-06": "The day following Ching Ming Festival", "2026-04-07": "The day following Easter Monday", "2026-05-01": "Labour Day", "2026-05-25": "The day following the Birthday of the Buddha", "2026-06-19": "Tuen Ng Festival", "2026-07-01": "Hong Kong Special Administrative Region Establishment Day", "2026-09-26": "The day following the Chinese Mid-Autumn Festival", "2026-10-01": "National Day", "2026-10-19": "The day following Chung Yeung Festival", "2026-12-25": "Christmas Day", "2026-12-26": "The first weekday after Christmas Day", "2027-01-01": "The first day of January", "2027-02-06": "Lunar New Year's Day", "2027-02-08": "The third day of Lunar New Year", "2027-02-09": "The fourth day of Lunar New Year", "2027-03-26": "Good Friday", "2027-03-27": "The day following Good Friday", "2027-03-29": "Easter Monday", "2027-04-05": "Ching Ming Festival", "2027-05-01": "Labour Day", "2027-05-13": "The Birthday of the Buddha", "2027-06-09": "Tuen Ng Festival", "2027-07-01": "Hong Kong Special Administrative Region Establishment Day", "2027-09-16": "The day following the Chinese Mid-Autumn Festival", "2027-10-01": "National Day", "2027-10-08": "Chung Yeung Festival", "2027-12-25": "Christmas Day", "2027-12-27": "The first weekday after Christmas Day"}/* END_HOLIDAYS_JSON */;

function parseHkdToCentsBig(rawStr) {
  const cleaned = String(rawStr || "0").trim().replace(/,/g, "");
  if (!cleaned || cleaned.startsWith("-")) return 0n;
  const parts = cleaned.split(".");
  const whole = BigInt(parts[0] || "0");
  const fracStr = ((parts[1] || "") + "00").slice(0, 2);
  const frac = BigInt(fracStr);
  return whole * 100n + frac;
}

function ceilDivDollarCents(num, den) {
  return ((num + den - 1n) / den) * 100n;
}

function formatHkdCents(centsBig) {
  const dollars = centsBig / 100n;
  const rem = centsBig % 100n;
  const dStr = dollars.toLocaleString("en-US");
  return rem === 0n ? "HK$" + dStr : "HK$" + dStr + "." + String(rem).padStart(2, "0");
}

function parseYmdKey(isoStr) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(isoStr || "").trim());
  if (!m) return [20260226, "2026-02-26"];
  return [Number(m[1]) * 10000 + Number(m[2]) * 100 + Number(m[3]), m[0]];
}

function evalScale2Post2026(p) {
  if (p <= 400000000n) return [10000n, "HK$4M 或以下定額 HK$100 · Up to HK$4,000,000: fixed HK$100"];
  if (p <= 432378000n) return [10000n + ceilDivDollarCents(p - 400000000n, 500n), "邊際寬減 HK$100 + 超逾400萬之20% · Marginal relief 20% over HK$4M"];
  if (p <= 450000000n) return [ceilDivDollarCents(p * 3n, 20000n), "1.5% 進位至 HK$1 · 1.5% rounded up to HK$1"];
  if (p <= 493548000n) return [6750000n + ceilDivDollarCents(p - 450000000n, 1000n), "邊際寬減 HK$67,500 + 超逾450萬之10% · Marginal relief 10% over HK$4.5M"];
  if (p <= 600000000n) return [ceilDivDollarCents(p * 9n, 40000n), "2.25% 進位至 HK$1 · 2.25% rounded up to HK$1"];
  if (p <= 664286000n) return [13500000n + ceilDivDollarCents(p - 600000000n, 1000n), "邊際寬減 HK$135,000 + 超逾600萬之10% · Marginal relief 10% over HK$6M"];
  if (p <= 900000000n) return [ceilDivDollarCents(p * 3n, 10000n), "3.0% 進位至 HK$1 · 3.0% rounded up to HK$1"];
  if (p <= 1008000000n) return [27000000n + ceilDivDollarCents(p - 900000000n, 1000n), "邊際寬減 HK$270,000 + 超逾900萬之10% · Marginal relief 10% over HK$9M"];
  if (p <= 2000000000n) return [ceilDivDollarCents(p * 3n, 8000n), "3.75% 進位至 HK$1 · 3.75% rounded up to HK$1"];
  if (p <= 2173912000n) return [75000000n + ceilDivDollarCents(p - 2000000000n, 1000n), "邊際寬減 HK$750,000 + 超逾2,000萬之10% · Marginal relief 10% over HK$20M"];
  if (p <= 10000000000n) return [ceilDivDollarCents(p * 17n, 40000n), "4.25% 進位至 HK$1 · 4.25% rounded up to HK$1"];
  if (p <= 10957447000n) return [425000000n + ceilDivDollarCents((p - 10000000000n) * 3n, 1000n), "2026豪宅邊際寬減 HK$4.25M + 超逾1億之30% · HK$4.25M + 30% over HK$100M"];
  return [ceilDivDollarCents(p * 13n, 20000n), "2026豪宅新稅率 6.5% 進位至 HK$1 · 6.5% rounded up to HK$1"];
}

function evalScale3Post2026(p) {
  if (p <= 2173912000n) return evalScale2Post2026(p);
  return [ceilDivDollarCents(p * 17n, 40000n), "非住宅第3標準 / 2026前上限 4.25% · Scale 3 / Pre-2026 4.25% cap"];
}

function evalStampReceipt(kind, priceStr, dateStr, extraStr) {
  const p = parseHkdToCentsBig(priceStr);
  const [dKey, dIso] = parseYmdKey(dateStr);
  const isPost2026 = dKey >= 20260226;
  if (kind === "residential") {
 const [duty, band] = isPost2026 ? evalScale2Post2026(p) : evalScale3Post2026(p);
 const [oldDuty] = evalScale3Post2026(p);
 return {
  tool: "hk_stamp_duty_eval",
  rule_id: "cap117.avd.residential",
  verification_tier: "tier3_lean4_proved",
  effective_date_used: dIso,
  consideration_cents: Number(p),
  duty_cents: Number(duty),
  duty_hkd: formatHkdCents(duty),
  pre_20260226_duty_cents: Number(oldDuty),
  band_explanation: band
 };
  }
  if (kind === "non_residential") {
 const [duty, band] = evalScale3Post2026(p);
 return {
  tool: "hk_stamp_duty_eval",
  rule_id: "cap117.avd.scale3_non_residential",
  verification_tier: "tier3_lean4_proved",
  effective_date_used: dIso,
  consideration_cents: Number(p),
  duty_cents: Number(duty),
  duty_hkd: formatHkdCents(duty),
  band_explanation: band
 };
  }
  if (kind === "stock") {
 const extraCents = parseHkdToCentsBig(extraStr);
 const base = p >= extraCents ? p : extraCents;
 const perSide = base === 0n ? 0n : ceilDivDollarCents(base, 100000n);
 const tot = perSide + perSide + 500n;
 return {
  tool: "hk_stamp_duty_eval",
  rule_id: "cap117.head2.stock_transfer",
  verification_tier: "tier3_lean4_proved",
  tax_base_cents: Number(base),
  buyer_note_cents: Number(perSide),
  seller_note_cents: Number(perSide),
  instrument_cents: 500,
  duty_cents: Number(tot),
  duty_hkd: formatHkdCents(tot),
  band_explanation: "港股買賣雙方各 0.1%（進位至 HK$1）+ HK$5 轉讓書"
 };
  }
  const bandNum = Number(extraStr || "0");
  const den = (bandNum === 0 || bandNum === 1) ? 40000n : (bandNum === 2 ? 20000n : 10000n);
  const duty = p === 0n ? 0n : ceilDivDollarCents(p, den);
  return {
 tool: "hk_stamp_duty_eval",
 rule_id: "cap117.head1.lease",
 verification_tier: "tier3_lean4_proved",
 rent_basis_cents: Number(p),
 lease_band: bandNum,
 duty_cents: Number(duty),
 duty_hkd: formatHkdCents(duty),
 band_explanation: "租約印花稅 0.25% / 0.5% / 1.0%（進位至 HK$1）"
  };
}

function addDaysIso(isoStr, days) {
  const [y, m, d] = isoStr.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + days));
  return dt.toISOString().slice(0, 10);
}

function dayOfWeekUtc(isoStr) {
  const [y, m, d] = isoStr.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).getUTCDay();
}

function addMonthsCalendarIso(isoStr, months) {
  const [y0, m0, d0] = isoStr.split("-").map(Number);
  const totalM = (m0 - 1) + months;
  const yr = y0 + Math.floor(totalM / 12);
  const mo = (totalM % 12) + 1;
  const isLeap = (yr % 4 === 0 && (yr % 100 !== 0 || yr % 400 === 0));
  const lengths = [31, isLeap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  const dy = Math.min(d0, lengths[mo - 1]);
  return String(yr) + "-" + String(mo).padStart(2, "0") + "-" + String(dy).padStart(2, "0");
}

function parseTenths(tok) {
  const s = String(tok || "0").trim();
  if (!s) return 0;
  const parts = s.split(".");
  const w = Number(parts[0] || "0");
  const f = Number(((parts[1] || "") + "0").slice(0, 1));
  return w * 10 + f;
}

function evalEmp468Receipt(weeksCsv, firstEndIso, priorWeeks) {
  const [, startIso] = parseYmdKey(firstEndIso);
  const tokens = String(weeksCsv || "").split(",").map(s => s.trim()).filter(Boolean);
  const parsed = tokens.map((tok, i) => {
 const endIso = addDaysIso(startIso, i * 7);
 const [k] = parseYmdKey(endIso);
 return { date: endIso, key: k, tenths: parseTenths(tok) };
  });
  const prior = Math.max(0, Number(priorWeeks || 0));
  const verdicts = parsed.map((item, idx) => {
 if (item.key < 20260118) return item.tenths >= 180;
 if (item.tenths >= 170) return true;
 if (prior + idx < 3 || idx < 3) return false;
 const sum4 = parsed[idx - 3].tenths + parsed[idx - 2].tenths + parsed[idx - 1].tenths + item.tenths;
 return sum4 >= 680;
  });
  let cur = 0, best = 0, legCur = 0, legBest = 0;
  verdicts.forEach(ok => { cur = ok ? cur + 1 : 0; if (cur > best) best = cur; });
  parsed.forEach(p => { legCur = p.tenths >= 180 ? legCur + 1 : 0; if (legCur > legBest) legBest = legCur; });
  return {
 tool: "hk_employment_eval",
 rule_id: "cap57.continuous_contract.468",
 verification_tier: "tier3_lean4_proved",
 prior_employment_weeks: prior,
 week_verdicts: verdicts,
 longest_consecutive_streak: best,
 is_continuous_contract: best >= 4,
 legacy_418_would_qualify: legBest >= 4
  };
}

function evalTaxReceipt(taxType, incomeStr, mpfStr, dedStr, allowStr, twoTierFlag) {
  const gross = parseHkdToCentsBig(incomeStr);
  if (taxType === "salaries") {
 const mpfRaw = parseHkdToCentsBig(mpfStr);
 const mpfDed = mpfRaw <= 1800000n ? mpfRaw : 1800000n;
 const ded = parseHkdToCentsBig(dedStr);
 const allow = parseHkdToCentsBig(allowStr);
 const netInc = gross > (mpfDed + ded) ? gross - (mpfDed + ded) : 0n;
 const nci = netInc > allow ? netInc - allow : 0n;
 let prog = 0n;
 if (nci <= 5000000n) prog = (nci * 2n) / 100n;
 else if (nci <= 10000000n) prog = 100000n + ((nci - 5000000n) * 6n) / 100n;
 else if (nci <= 15000000n) prog = 400000n + ((nci - 10000000n) * 10n) / 100n;
 else if (nci <= 20000000n) prog = 900000n + ((nci - 15000000n) * 14n) / 100n;
 else prog = 1600000n + ((nci - 20000000n) * 17n) / 100n;
 const std = netInc <= 500000000n ? (netInc * 15n) / 100n : 75000000n + ((netInc - 500000000n) * 16n) / 100n;
 const payable = prog <= std ? prog : std;
 return {
  tool: "hk_tax_eval",
  rule_id: "ird.salaries_tax.2026_27",
  verification_tier: "tier3_lean4_proved",
  tax_payable_cents: Number(payable),
  tax_payable_hkd: formatHkdCents(payable),
  progressive_cents: Number(prog),
  standard_rate_cents: Number(std),
  standard_rate_capped: std < prog
 };
  }
  const flatTax = (gross * 165n) / 1000n;
  const elected = String(twoTierFlag) !== "0";
  let tax = flatTax;
  if (elected) {
 tax = gross <= 200000000n ? (gross * 825n) / 10000n : 16500000n + ((gross - 200000000n) * 165n) / 1000n;
  }
  return {
 tool: "hk_tax_eval",
 rule_id: "ird.profits_tax.corp_two_tier",
 verification_tier: "tier3_lean4_proved",
 two_tier_elected: elected,
 tax_payable_cents: Number(tax),
 tax_payable_hkd: formatHkdCents(tax),
 two_tier_savings_cents: Number(flatTax - tax)
  };
}

function evalVisaReceipt(scheme, incomeStr, uniFlag, grad5Flag, expYears, prereqFlag, qmasVal) {
  if (scheme === "ttps") {
 const inc = parseHkdToCentsBig(incomeStr);
 const hasUni = String(uniFlag) === "1";
 const grad5 = String(grad5Flag) === "1";
 const exp = Math.max(0, Number(expYears || 0));
 let elig = false, cat = "Ineligible", months = 0;
 if (inc >= 250000000n) { elig = true; cat = "Category A"; months = 36; }
 else if (hasUni && exp >= 3) { elig = true; cat = "Category B"; months = 24; }
 else if (hasUni && grad5) { elig = true; cat = "Category C (annual quota applies)"; months = 24; }
 return {
  tool: "hk_visa_eval",
  rule_id: "immd.ttps.eligibility",
  verification_tier: "tier3_lean4_proved",
  eligible: elig,
  category: cat,
  initial_stay_months: months
 };
  }
  const score = Math.min(12, Math.max(0, Number(qmasVal || 0)));
  const prereq = String(prereqFlag) !== "0";
  return {
 tool: "hk_visa_eval",
 rule_id: "immd.qmas.gpt12",
 verification_tier: "tier3_lean4_proved",
 eligible: prereq && score >= 6,
 criteria_met: score,
 criteria_required: 6
  };
}

function evalDeadlineReceipt(regime, anchorRaw, subRaw, cat, weatherCsv) {
  const [, anchorIso] = parseYmdKey(anchorRaw);
  const [, subIso] = parseYmdKey(subRaw);
  const weatherSet = new Set(String(weatherCsv || "").split(",").map(s => s.trim()).filter(Boolean));
  if (regime === "cap622_nar1") {
 const rawDue = addDaysIso(anchorIso, 42);
 let effDue = rawDue;
 const notes = [];
 if (dayOfWeekUtc(effDue) === 6 && !(effDue in HOLIDAYS_1823) && !weatherSet.has(effDue)) {
  notes.push(effDue + " 為非假期星期六：NAR1 第 42 日限期不順延 (Saturday does NOT extend)");
 }
 while (dayOfWeekUtc(effDue) === 0 || (effDue in HOLIDAYS_1823) || weatherSet.has(effDue)) {
  const reason = HOLIDAYS_1823[effDue] || (weatherSet.has(effDue) ? "烈風/黑雨警告" : "星期日 Sunday");
  notes.push(effDue + " (" + reason + ") -> 順延");
  effDue = addDaysIso(effDue, 1);
 }
 const m3 = addMonthsCalendarIso(anchorIso, 3);
 const m6 = addMonthsCalendarIso(anchorIso, 6);
 const m9 = addMonthsCalendarIso(anchorIso, 9);
 let bandIdx = 4;
 if (subIso <= effDue) bandIdx = 0;
 else if (subIso <= m3) bandIdx = 1;
 else if (subIso <= m6) bandIdx = 2;
 else if (subIso <= m9) bandIdx = 3;
 const tiers = cat === "public" ? [14000, 120000, 240000, 360000, 480000] : [10500, 87000, 174000, 261000, 348000];
 const fee = tiers[bandIdx];
 return {
  tool: "hk_deadline_penalty_eval",
  rule_id: "cap622k.nar1.annual_return_fee",
  verification_tier: "tier3_lean4_proved",
  anchor_date: anchorIso,
  submission_date: subIso,
  raw_42d_due_date: rawDue,
  effective_on_time_due_date: effDue,
  is_on_time: subIso <= effDue,
  delay_band_index: bandIdx,
  fee_cents: fee,
  fee_hkd: formatHkdCents(BigInt(fee)),
  rollover_trace: notes
 };
  }
  const rawDue = addDaysIso(anchorIso, 30);
  let effDue = rawDue;
  const notes = [];
  while (dayOfWeekUtc(effDue) === 0 || (effDue in HOLIDAYS_1823) || weatherSet.has(effDue)) {
 const reason = HOLIDAYS_1823[effDue] || (weatherSet.has(effDue) ? "惡劣天氣日 Severe Weather" : "星期日 Sunday");
 notes.push(effDue + " (" + reason + ") -> 順延");
 effDue = addDaysIso(effDue, 1);
  }
  return {
 tool: "hk_deadline_penalty_eval",
 rule_id: "cap117.stamping.30d_time_limit",
 verification_tier: "tier2_boundary_swept",
 anchor_date: anchorIso,
 submission_date: subIso,
 raw_30d_due_date: rawDue,
 effective_due_date: effDue,
 is_on_time: subIso <= effDue,
 rollover_trace: notes
  };
}

let activeTool = "stamp";
const LIVE_MCP_URL = "https://hk-rules-mcp-2yj6tk5jxq-df.a.run.app/mcp";

const I18N = {
  en: {
 navArch: "Architecture", navCov: "Ordinances", navTools: "Tools", navVer: "Live Verifier", navMcp: "Integration", navProofs: "Proofs", navCta: "Verify live",
 heroEyebrow: "Proof-carrying statutory infrastructure · MIT Open Source",
 heroH1: "The verified statutory <em>decision layer</em> for Hong Kong AI.",
 heroSub: "Deterministic stamp duty, employment “468”, tax, talent visas, and filing deadlines — formally proved in Lean 4.36.0, cryptographically pinned to DATA.GOV.HK schedules, and delivered natively through the Model Context Protocol.",
 heroCtaPrimary: "Try live verifier", heroCtaSecondary: "Connect MCP endpoint",
 trust1Lbl: "2026 Trap Benchmark", trust1Val: "10 / 10 verified (vs. 1 / 10 raw LLMs)",
 trust2Lbl: "Statutory Kernel", trust2Val: "Lean 4.36.0 · 18 theorems in < 3s",
 trust3Lbl: "Live Cloud Run", trust3Val: "Hong Kong asia-east2 · zero PII",
 whyMeta: "Why this exists",
 whyH3: "Every Hong Kong agent hits the same <em>statutory trap.</em>",
 whyP1: "Existing Hong Kong open-data MCP servers are read-only dataset pipes — they fetch bus ETAs or raw ordinance text, leaving LLMs to perform fragile multi-bracket arithmetic from stale pretraining weights.",
 sec01Num: "01 / Architecture", sec01H2: "Two halves of <em>one</em> verified stack.",
 sec01Lede: "Raw legislation text is not an executable specification, and pure code without upstream provenance drifts when gazettes update. hk-rules-mcp ships both halves locked together in CI.",
 pil1Pill: "SHA-256 Government Facts", pil1H3: "Every gazetted schedule — <em>cryptographically</em> pinned.",
 pil1Desc: "Official thresholds, fee bands, and holiday calendars are snapshotted from primary Hong Kong government endpoints and hash-locked in facts/lock.json.",
 pil1Li1: "51 gazetted Hong Kong public holidays (2025–2027) locked from 1823.gov.hk / DATA.GOV.HK.",
 pil1Li2: "Published rate schedules pinned across GovHK, Inland Revenue Department, Labour Department, ImmD, and Companies Registry.",
 pil1Li3: "Explicit effective-date cutoffs route pre-cutoff and post-cutoff transactions deterministically.",
 pil1Link: "Inspect SHA-256 pins →",
 pil2Pill: "Lean 4.36.0 + Python Referee", pil2H3: "Zero floats. Machine-checked <em>invariants.</em>",
 pil2Desc: "A zero-dependency integer-cent Python runtime ships in milliseconds while differential-testing every rule against a 154 KB compiled Lean 4.36.0 kernel.",
 pil2Li1: "Zero Mathlib, zero floating-point rounding drift, and zero unproven axioms — full Lean compilation in under 3 seconds.",
 pil2Li2: "18 proved theorems guaranteeing bracket monotonicity, HK$1 statutory ceiling rounding, and zero cliff-drops across all 12 Scale 2 handoffs.",
 pil2Li4: "Dual distribution: remote Streamable HTTP MCP, local stdio, and static deep-linked HTML + llms.txt.",
 pil2Link: "Run live calculations →",
 sec02Num: "02 / Coverage", sec02H2: "What’s <em>in</em> the statutory kernel.",
 sec02Lede: "Five high-trap Hong Kong statutory domains are formally verified and live today at v0.1.0, alongside ten community contributor tracks covering MPF brackets, IRD deductions, and deposit protection.",
 covLeftTitle: "Verified Statutory Domains", covPinTitle: "Cryptographic Fact Lock · facts/lock.json",
 covTrapTitle: "Protected Post-2025/2026 Boundary Traps",
 covTrapBody: "Covers the HK$100M–HK$109,574,470 30% residential notch, Scale 3 commercial 4.25% separation, Cap. 117 HK$1 ceiling rounding, Cap. 57 Note 1 new-hire lookback exclusion, and Cap. 622 NAR1 Saturday non-extension.",
 num1Lbl: "Score on the 2026 Hong Kong Statutory Trap Benchmark, where unassisted frontier LLMs score 1/10.",
 num2Lbl: "End-to-end Lean 4.36.0 kernel build and differential parity verification across all 18 statutory theorems.",
 num3Lbl: "Gazetted 2025–2027 Hong Kong public holidays hash-locked from 1823.gov.hk for statutory deadline rollovers.",
 sec03Num: "03 / MCP Tools", sec03H2: "Deterministic evaluation, <em>callable</em> as tools.",
 sec03Lede: "Every tool accepts typed integer-cent or ISO-date inputs and returns both a human-formatted HKD verdict and the exact Lean 4.36.0 theorem list certifying the branch.",
 sec04Num: "04 / Live Verifier", sec04H2: "Verify every ordinance <em>in-browser.</em>",
 sec04Lede: "Runs the exact JavaScript BigInt mirror differential-tested against Python and Lean 4.36.0. Select any ordinance below or copy a deep link for browser agents.",
 sec05Num: "05 / Integration", sec05H2: "MCP-native. <em>One</em> endpoint, every model.",
 sec05Lede: "Connect directly to our zero-burn Hong Kong Cloud Run Streamable HTTP endpoint or run the zero-dependency Python stdio server locally in five seconds.",
 mcpSubH3: "Plug in once. <em>Verify</em> immediately.",
 mcpSubP: "Compatible out of the box with every MCP host over Streamable HTTP (POST /mcp) and local stdio, plus pre-solved bilingual tables in llms.txt and llms-full.txt.",
 installReady: "→ 6 tools registered · asia-east2 Hong Kong",
 sec06Num: "06 / Trust", sec06H2: "Proved by <em>construction.</em>",
 sec06Lede: "A statutory figure without an effective-date gate and boundary proof is a liability. Every evaluation returns the exact ordinance regime, SHA-256 fact pin, and Lean 4.36.0 theorem certifying the calculation.",
 proofSampleLbl: "Sample Grounded Agent Answer",
 prin1Title: "Integer-cent arithmetic", prin1Body: "Every rate and statutory HK$1 ceiling division runs in exact integer cents across Lean 4.36.0, Python, and BigInt JS — IEEE-754 floats are banned.",
 prin2Title: "Effective-date time travel", prin2Body: "An instrument dated 2026-02-25 automatically evaluates under the pre-budget 4.25% schedule; 2026-02-26 routes to the 6.5% marginal-notch regime.",
 prin3Title: "Differential CI parity gate", prin3Body: "Every pull request executes boundary sweeps verifying Python runtime receipts match the compiled Lean 4.36.0 referee binary byte-for-byte.",
 sec07Num: "07 / Open Infrastructure", sec07H2: "Free, auditable, and <em>MIT-licensed.</em>",
 sec07Lede: "Built as clean-room public statutory infrastructure for Hong Kong developers, legal engineers, and AI agents — zero paywalls, zero query retention.",
 secCard1H: "Hong Kong asia-east2 hosted", secCard1P: "Runs in a hardened non-root container strictly inside GCP Hong Kong (asia-east2) with sliding-window per-IP rate limiting (60 RPM).",
 secCard2H: "Zero payload logging", secCard2P: "PII-free telemetry records aggregate tool invocation counts only — property prices, salaries, dates, and arguments are never logged or stored.",
 secCard3H: "3-second local auditability", secCard3P: "Clone the MIT repository and run ./scripts/check.sh to compile the Lean 4.36.0 kernel and verify every official vector offline.",
 tier1Name: "Hosted Cloud Run MCP", tier1Sub: "/ public endpoint", tier1Desc: "Connect any MCP client immediately to the live Hong Kong Streamable HTTP endpoint.",
 tier1L1: "All 6 Lean-verified statutory MCP tools", tier1L2: "60 requests / min per IP · zero auth friction", tier1L3: "Live SHA-256 DATA.GOV.HK holiday & fee pins", tier1Btn: "Copy live MCP URL",
 tier2Name: "Self-Hosted Python / Docker", tier2Sub: "/ air-gapped ready", tier2Desc: "Run locally over stdio or deploy your own container with zero external runtime dependencies.",
 tier2L1: "Pure-Python integer-cent engine (no Lean install needed)", tier2L2: "Optional 154 KB compiled Lean 4.36.0 referee binary", tier2L3: "Static HTML + llms.txt emitter (scripts/emit_pages.py)", tier2Btn: "View GitHub Repository ↗",
 tier3Name: "Community Expansion", tier3Sub: "#2 – #11 open", tier3Desc: "Contribute bite-sized pure-Python statutory modules or async Lean 4.36.0 proofs under unpaid MIT terms.",
 tier3L1: "[Good First Issue]: Cap. 57 SP/LSP, Cap. 485 MPF, Cap. 584 DPS", tier3L2: "[Help Wanted]: Cap. 117 30-day stamping & IRD cap proofs", tier3L3: "Ship Tier 1 Python rules in 5 minutes without installing Lean", tier3Btn: "Browse Open Issues ↗",
 finalH2: "Build Hong Kong AI on rules that <em>actually</em> hold up.",
 finalP: "Connect the live asia-east2 MCP endpoint in thirty seconds or verify edge cases right in your browser.",
 finalBtn1: "Open live verifier", finalBtn2: "Star on GitHub ↗",
 footDesc: "Proof-carrying Hong Kong statutory rules and live government fact bridge in Lean 4.36.0 + Model Context Protocol.",
 footCol1: "Statutory Modules", footCol2: "Machine Indexes & Source",
 disclaimer: "Disclaimer: hk-rules-mcp is independent MIT open-source software and is not affiliated with or endorsed by the HKSAR Government. Calculations are deterministic formalizations of published ordinances for developer verification, not legal or tax advice."
  },
  zh: {
 navArch: "系統架構", navCov: "涵蓋法例", navTools: "MCP 工具", navVer: "即時驗證器", navMcp: "接駁設定", navProofs: "定理證明", navCta: "即時試算",
 heroEyebrow: "附帶形式化證明的香港法定規則基建 · MIT 開源授權",
 heroH1: "香港 AI 代理的法定規則<em>形式化驗證</em>決策層。",
 heroSub: "涵蓋從價印花稅、僱傭條例「468」連續性合約、薪俸稅及利得稅、人才簽證與週年申報表限期——經 Lean 4.36.0 數學定理證明、鎖定政府官方數據 SHA-256 雜湊，並透過 MCP 原生提供。",
 heroCtaPrimary: "打開互動驗證器", heroCtaSecondary: "接駁 MCP 伺服器",
 trust1Lbl: "2026 法定陷阱基準", trust1Val: "10 / 10 全數通過（通用大模型僅 1 / 10）",
 trust2Lbl: "形式化定理內核", trust2Val: "Lean 4.36.0 · 3 秒內編譯 18 條定理",
 trust3Lbl: "香港雲端端點", trust3Val: "GCP asia-east2 · 零個人資料紀錄",
 whyMeta: "設計初衷",
 whyH3: "每個香港法律與金融 AI 都會踩中同一個<em>法定陷阱。</em>",
 whyP1: "現有香港開放數據 MCP 伺服器多為唯讀數據管道——僅擷取原始條文或時刻表，卻把多級累進稅階運算與生效日期判斷交給大模型憑過時訓練權重猜測。",
 sec01Num: "01 / 系統架構", sec01H2: "一套驗證底座的<em>雙核心</em>設計。",
 sec01Lede: "單靠條文文字無法直接執行，而缺乏官方數據溯源的程式碼亦會隨憲報更新而失效。hk-rules-mcp 於 CI 將兩者嚴格綁定。",
 pil1Pill: "SHA-256 政府數據鎖定", pil1H3: "每份憲報稅表與假期——皆經<em>密碼學</em>鎖定。",
 pil1Desc: "所有免稅額、稅階門檻、費用級距及公眾假期均擷取自特區政府官方端點，並以 SHA-256 鎖定於 facts/lock.json。",
 pil1Li1: "鎖定 1823.gov.hk / DATA.GOV.HK 共 51 個香港憲報公眾假期（2025–2027）。",
 pil1Li2: "涵蓋 GovHK、稅務局、勞工處、入境處及公司註冊處官方公佈收費與稅率表。",
 pil1Li3: "明確生效日期分流閘口，自動區分修例前後之歷史與現行交易。",
 pil1Link: "檢視 SHA-256 雜湊清單 →",
 pil2Pill: "Lean 4.36.0 + Python 雙軌校驗", pil2H3: "零浮點誤差。機器證明<em>不變量。</em>",
 pil2Desc: "零外部依賴的純 Python 整數運算引擎提供毫秒級回應，並在 CI 與 154 KB Lean 4.36.0 編譯二進制內核逐仙對齊。",
 pil2Li1: "零 Mathlib 依賴、零浮點捨入誤差、零未證公理——3 秒內完成 Lean 內核完整編譯。",
 pil2Li2: "18 條形式化定理保證稅階單調遞增、法定「不足1元作1元計」進位及 12 個印花稅交接點零斷崖。",
 pil2Li4: "支援遠端 Streamable HTTP MCP、本機 stdio 及支援網址深層連結的靜態網頁與 llms.txt。",
 pil2Link: "立即試算法定案例 →",
 sec02Num: "02 / 涵蓋範圍", sec02H2: "法定內核<em>涵蓋</em>的條例模組。",
 sec02Lede: "v0.1.0 已正式上線 5 大高陷阱香港法例領域，並開放 10 項涵蓋強積金上下限、扣稅額上限及存款保障的開源社群擴充議題。",
 covLeftTitle: "已驗證香港法例領域", covPinTitle: "政府數據 SHA-256 鎖定快照 · facts/lock.json",
 covTrapTitle: "受保護的 2025/2026 修例邊界陷阱",
 covTrapBody: "全面覆蓋 1 億至 1.0957 億住宅 30% 邊際寬減帶、第 3 標準非住宅 4.25% 分流、第 117 章 1 元進位規則、第 57 章註 1 新入職首 3 週排除條款及第 622 章星期六不順延陷阱。",
 num1Lbl: "於 2026 香港法定陷阱基準測試取得滿分，而未接駁工具的前沿大模型僅得 1/10。",
 num2Lbl: "Lean 4.36.0 定理內核完整編譯及 18 條法定定理差分對齊測試總耗時。",
 num3Lbl: "鎖定自 1823.gov.hk 之 2025–2027 香港憲報公眾假期，用於法定限期順延計算。",
 sec03Num: "03 / MCP 工具集", sec03H2: "確定性法定運算，原生<em>工具化</em>調用。",
 sec03Lede: "每項工具皆接受嚴格型別的「仙」級整數或 ISO 日期參數，並同時回傳港元格式化結果與證明該分支的 Lean 4.36.0 定理名稱。",
 sec04Num: "04 / 即時驗證器", sec04H2: "於瀏覽器內<em>即時核實</em>每項條例。",
 sec04Lede: "內置與 Python 及 Lean 4.36.0 通過三方對齊測試的 JavaScript BigInt 引擎。點選下方條例試算，或複製深層連結供瀏覽器代理讀取。",
 sec05Num: "05 / 接駁設定", sec05H2: "原生 MCP 協定。<em>單一</em>端點，通行所有模型。",
 sec05Lede: "可直接連線至部署於香港 Cloud Run 的 Streamable HTTP 端點，或於五秒內在本機啟動零依賴 Python stdio 伺服器。",
 mcpSubH3: "一次設定，<em>即時</em>精確推理。",
 mcpSubP: "原生支援所有 MCP 客戶端（Streamable HTTP POST /mcp 及本機 stdio），並提供雙語預先驗算邊界表 llms.txt 及 llms-full.txt。",
 installReady: "→ 已註冊 6 項法定工具 · 香港 asia-east2 節點",
 sec06Num: "06 / 可信證明", sec06H2: "由建構層面<em>形式化證明。</em>",
 sec06Lede: "缺乏生效日期閘口與邊界證明的法律數字只屬猜測。每次評估均附帶適用條例版本、SHA-256 官方快照雜湊及 Lean 4.36.0 定理憑證。",
 proofSampleLbl: "AI 代理有據回答範例",
 prin1Title: "純整數「仙」級運算", prin1Body: "所有稅率乘除及法定「進位至最接近 HK$1」均於 Lean 4.36.0、Python 與 BigInt JS 以精確整數仙執行，徹底禁用浮點數。",
 prin2Title: "生效日期時光機", prin2Body: "簽立日期為 2026-02-25 自動套用預算案前 4.25% 舊制；2026-02-26 起自動切換至 6.5% 邊際寬減新制。",
 prin3Title: "CI 差分對齊閘口", prin3Body: "每個 Pull Request 均執行邊界掃描，確保 Python 執行期收據與 Lean 4.36.0 編譯二進制內核完全一致。",
 sec07Num: "07 / 開源公共基建", sec07H2: "免費、可審計、<em>MIT 開源授權。</em>",
 sec07Lede: "專為香港開發者、法律工程師與 AI 代理打造的潔淨室開源公共基建——零收費牆、零查詢內容留存。",
 secCard1H: "香港 asia-east2 本地部署", secCard1P: "以非 root 加固容器嚴格運行於 Google Cloud 香港區域（asia-east2），內置每 IP 每分鐘 60 次滑動速率限制。",
 secCard2H: "零參數內容紀錄", secCard2P: "無個人資料遙測僅統計工具呼叫次數——樓價、薪金、簽立日期及查詢參數絕不寫入日誌。",
 secCard3H: "3 秒本機離線審計", secCard3P: "複製 MIT 儲存庫並執行 ./scripts/check.sh，即可離線編譯 Lean 4.36.0 內核並核實所有官方測試向量。",
 tier1Name: "託管 Cloud Run MCP", tier1Sub: "/ 公開端點", tier1Desc: "無需註冊金鑰，即時將任何 MCP 客戶端連線至香港 Streamable HTTP 端點。",
 tier1L1: "完整提供 6 項 Lean 驗證法定工具", tier1L2: "每 IP 60 RPM 速率保護 · 免金鑰即連即用", tier1L3: "即時同步 DATA.GOV.HK 假期與費用雜湊", tier1Btn: "複製公開 MCP 網址",
 tier2Name: "自託管 Python / Docker", tier2Sub: "/ 支援內網隔離", tier2Desc: "透過 stdio 於本機執行或部署自有容器，執行期零外部套件依賴。",
 tier2L1: "純 Python 整數引擎（無需安裝 Lean 即可運行）", tier2L2: "可選 154 KB Lean 4.36.0 編譯裁判執行檔", tier2L3: "內置靜態網頁及 llms.txt 產生器", tier2Btn: "前往 GitHub 儲存庫 ↗",
 tier3Name: "開源社群貢獻", tier3Sub: "Issues #2 – #11", tier3Desc: "在無償 MIT 開源條款下貢獻純 Python 法定規則模組或 Lean 4.36.0 定理證明。",
 tier3L1: "[Good First Issue]：遣散費對沖取消、強積金、存款保障", tier3L2: "[Help Wanted]：印花稅30日順延及扣稅上限最優證明", tier3L3: "無需安裝 Lean，5 分鐘即可提交 Tier 1 Python 規則", tier3Btn: "瀏覽開放 Issues ↗",
 finalH2: "在<em>真正經得起考驗</em>的法定規則上建構香港 AI。",
 finalP: "三十秒內接駁香港 asia-east2 MCP 端點，或直接在瀏覽器驗算邊界案例。",
 finalBtn1: "打開即時驗證器", finalBtn2: "於 GitHub 按讚支持 ↗",
 footDesc: "以 Lean 4.36.0 與 Model Context Protocol 打造的香港法定規則形式化驗證引擎及政府數據橋接層。",
 footCol1: "法定計算模組", footCol2: "機器索引及原始碼",
 disclaimer: "免責聲明：hk-rules-mcp 為獨立 MIT 開源軟件，與香港特別行政區政府無任何關聯或獲其認可。所有運算均為已公佈法例附表之確定性形式化實作，僅供開發者驗證與 AI 代理接地參考，不構成法律或稅務意見。"
  }
};

const HERO_RPC_DEMOS = [
  {
 tabEn: "Cap. 117 · HK$105M", tabZh: "印花稅 · 1.05億", tool: "hk_stamp_duty_eval",
 args: { instrument_type: "residential", consideration_cents: 10500000000, execution_date: "2026-06-15" },
 resEn: "→ HK$5,750,000 · 30% marginal notch (stale LLM: HK$4,462,500)",
 resZh: "→ HK$5,750,000 · 30%邊際寬減帶（舊模型誤算：HK$4,462,500）"
  },
  {
 tabEn: "Cap. 57 · 468 Rule", tabZh: "第57章 · 468規則", tool: "hk_employment_eval",
 args: {
  prior_employment_weeks: 0,
  weekly_records: [
  { week_end_date: "2026-02-01", hours_tenths: 200 },
  { week_end_date: "2026-02-08", hours_tenths: 200 },
  { week_end_date: "2026-02-15", hours_tenths: 180 },
  { week_end_date: "2026-02-22", hours_tenths: 100 }
  ]
 },
 resEn: "→ is_continuous_contract: true · 68.0h 4-wk rescue (legacy 418: false)",
 resZh: "→ is_continuous_contract: true · 68小時滾動補救（舊制 418：false）"
  },
  {
 tabEn: "Cap. 622 · NAR1 Sat", tabZh: "第622章 · 星期六", tool: "hk_deadline_penalty_eval",
 args: { regime: "cap622_nar1", anchor_date: "2026-05-02", submission_date: "2026-06-15", company_category: "private" },
 resEn: "→ HK$870 late fee · non-holiday Saturday 2026-06-13 does NOT extend",
 resZh: "→ HK$870 逾期費 · 非假期星期六 2026-06-13 限期不順延"
  }
];

const ORDINANCES = [
  { nameEn: "Cap. 117 Stamp Duty Ordinance", nameZh: "第117章《印花稅條例》", subEn: "26 Feb 2026 6.5% residential (>HK$100M + 6 notches) · Scale 3 commercial 4.25% · Stock Head 2 · Lease", subZh: "2026年2月26日 1億以上住宅 6.5%（含6個邊際寬減帶）· 非住宅 4.25% · 股票 · 租約", live: true, cutoff: "2026-02-26" },
  { nameEn: "Cap. 57 Employment Ordinance (“468”)", nameZh: "第57章《僱傭條例》（468連續性合約）", subEn: "18 Jan 2026 17h/wk or 68h/4-wk rolling sum · Labour Dept Note 1 new-hire exclusion · 418 straddle", subZh: "2026年1月18日 每週17小時或4週68小時 · 勞工處註1新入職首3週排除條款", live: true, cutoff: "2026-01-18" },
  { nameEn: "Inland Revenue (Salaries & Profits Tax)", nameZh: "稅務局 薪俸稅及兩級制利得稅", subEn: "2025/26 & 2026/27 lower of 2%–17% progressive vs 15%/16% standard · HK$18k MPF cap · 8.25%/16.5% corp", subZh: "2%–17% 累進與 15%/16% 標準稅率取較低者 · HK$18,000 強積金上限 · 兩級制利得稅", live: true, cutoff: "2026/27" },
  { nameEn: "ImmD Talent Admission (TTPS & QMAS)", nameZh: "入境處 高才通及優才計劃", subEn: "TTPS Category A (HK$2.5M, 36-month stay without degree) vs B/C (24m) · Enhanced 12-criterion QMAS (6/12)", subZh: "高才通 A 類（250萬年薪獲 36 個月逗留）及 B/C 類 · 優才 12 項準則（6項門檻）", live: true, cutoff: "2026 Active" },
  { nameEn: "Cap. 622 Form NAR1 & 1823 Holiday Rollovers", nameZh: "第622章 NAR1 申報費用及假期順延", subEn: "5 escalating NAR1 fee tiers (HK$105–HK$4,800) · Saturday non-extension trap · 51 gazetted holidays", subZh: "5 級遞增申報費（HK$105–HK$4,800）· 星期六不順延陷阱 · 51 個憲報公眾假期", live: true, cutoff: "2025–2027" },
  { nameEn: "Community Tracks (Issues #2 – #11)", nameZh: "開源社群擴充議題 (Issues #2 – #11)", subEn: "[Good First Issue] & [Help Wanted]: Cap. 57 SP/LSP post-offset, Cap. 485 MPF, IRD shared caps, Cap. 584 DPS", subZh: "[Good First Issue] 及 [Help Wanted]：遣散費對沖取消、強積金上下限、扣稅額共用上限、存款保障", live: false, cutoff: "MIT Open" }
];

const TOOLS_META = [
  { fn: "hk_stamp_duty_eval", jump: "stamp", descEn: "Evaluate Cap. 117 residential Scale 1/2 (up to 6.5% + 6 marginal notches), non-residential Scale 3 (4.25%), stock transfers, and leases with HK$1 ceiling rounding.", descZh: "計算第117章住宅印花稅（最高 6.5% 及 6 個邊際寬減帶）、非住宅第3標準（4.25%）、股票轉讓及租約，嚴格執行進位至 HK$1。", sig: "({ instrument_type, consideration_cents, execution_date })" },
  { fn: "hk_employment_eval", jump: "emp468", descEn: "Evaluate Cap. 57 continuous contract qualification across weekly hour records under the 18 Jan 2026 “468” rule, Note 1 new-hire gate, and legacy “418” comparison.", descZh: "按 2026年1月18日「468」規則、勞工處註1首3週新入職限制及舊制「418」對照，評估每週工時紀錄是否構成連續性合約。", sig: "({ weekly_records, prior_employment_weeks? })" },
  { fn: "hk_tax_eval", jump: "tax", descEn: "Compute IRD 2025/26 & 2026/27 Salaries Tax (lower of 2%–17% progressive vs 15%/16% standard with HK$18k MPF cap) or Two-Tiered Profits Tax (8.25% / 16.5%).", descZh: "計算稅務局薪俸稅（2%–17% 累進與 15%/16% 標準稅率取較低者，含 HK$18,000 強積金上限）或企業兩級制利得稅（8.25% / 16.5%）。", sig: "({ tax_type, gross_or_profits_cents, mpf_paid_cents? })" },
  { fn: "hk_visa_eval", jump: "visa", descEn: "Verify ImmD Top Talent Pass Scheme (Cat A HK$2.5M → 36 months without degree; Cat B/C → 24 months) and Enhanced QMAS 12-criterion General Points Test (6/12 gate).", descZh: "核實入境處高才通（A類 250 萬年薪無須學位獲 36 個月；B/C類 24 個月）及優才計劃最新 12 項評核準則（6 項門檻）。", sig: "({ scheme, annual_income_cents?, qmas_criteria_flags? })" },
  { fn: "hk_deadline_penalty_eval", jump: "deadline", descEn: "Evaluate Cap. 622 Form NAR1 42-day filing deadlines (Saturday non-extension + 1823 holiday rollovers) and Cap. 117 30-day stamping time limits.", descZh: "計算第622章 NAR1 42 日申報限期（星期六不順延 + 1823 憲報假期順延）及第117章 30 日打釐印限期。", sig: "({ regime, anchor_date, submission_date, company_category? })" },
  { fn: "hk_rules_manifest", jump: "stamp", descEn: "Return active statutory effective-date cutoffs, all 18 compiled Lean 4.36.0 theorem identifiers, and SHA-256 digests from facts/lock.json.", descZh: "回傳所有現行法例生效分界日、18 條已編譯 Lean 4.36.0 定理清單及 facts/lock.json 內之 SHA-256 官方快照雜湊。", sig: "({})" }
];

let currentLang = "en";
let heroIdx = 0;
let installMode = "http";

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window.__toastT);
  window.__toastT = setTimeout(() => el.classList.remove("show"), 2400);
}

function copyText(str, msg) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
 navigator.clipboard.writeText(str).then(() => showToast(msg));
  }
}

function renderEditorialChrome() {
  const zh = currentLang === "zh";
  const dict = I18N[currentLang];
  document.getElementById("lang-en").classList.toggle("active", !zh);
  document.getElementById("lang-zh").classList.toggle("active", zh);

  document.querySelectorAll("[data-i18n]").forEach(el => {
 const k = el.getAttribute("data-i18n");
 if (dict[k]) el.textContent = dict[k];
  });

  document.getElementById("hero-h1").innerHTML = dict.heroH1;
  document.getElementById("why-h3").innerHTML = dict.whyH3;
  document.getElementById("sec01-h2").innerHTML = dict.sec01H2;
  document.getElementById("pil1-h3").innerHTML = dict.pil1H3;
  document.getElementById("pil2-h3").innerHTML = dict.pil2H3;
  document.getElementById("sec02-h2").innerHTML = dict.sec02H2;
  document.getElementById("sec03-h2").innerHTML = dict.sec03H2;
  document.getElementById("sec04-h2").innerHTML = dict.sec04H2;
  document.getElementById("sec05-h2").innerHTML = dict.sec05H2;
  document.getElementById("mcp-sub-h3").innerHTML = dict.mcpSubH3;
  document.getElementById("sec06-h2").innerHTML = dict.sec06H2;
  document.getElementById("sec07-h2").innerHTML = dict.sec07H2;
  document.getElementById("final-h2").innerHTML = dict.finalH2;

  document.getElementById("hero-rpc-tabs").innerHTML = HERO_RPC_DEMOS.map((d, i) =>
 `<button type="button" class="code-tab ${heroIdx === i ? "active" : ""}" data-hero-idx="${i}">${zh ? d.tabZh : d.tabEn}</button>`
  ).join("");

  const hd = HERO_RPC_DEMOS[heroIdx];
  const rpcBody = JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: hd.tool, arguments: hd.args } }, null, 2);
  document.getElementById("hero-rpc-pre").textContent = "POST " + LIVE_MCP_URL + "\n" + rpcBody;
  document.getElementById("hero-rpc-res").textContent = zh ? hd.resZh : hd.resEn;

  document.getElementById("ordinance-ledger").innerHTML = ORDINANCES.map(o =>
 `<div class="ord-row"><div><div class="ord-name">${zh ? o.nameZh : o.nameEn}</div><div class="ord-sub">${zh ? o.subZh : o.subEn}</div></div>` +
 `<div class="ord-right"><div class="status-tag ${o.live ? "" : "open"}"><span class="led"></span> ${o.live ? (zh ? "已上線" : "Live") : (zh ? "開放中" : "Open")}</div><div class="ord-cutoff">${o.cutoff}</div></div></div>`
  ).join("");

  document.getElementById("tools-catalog").innerHTML = TOOLS_META.map(tm =>
 `<div class="tool-cell"><div class="tool-head"><span class="tool-fn">${tm.fn}</span><span class="tool-badge">${zh ? "已驗證" : "Live"}</span></div>` +
 `<p class="tool-desc">${zh ? tm.descZh : tm.descEn}</p><div class="tool-foot"><span class="tool-sig">${tm.sig}</span>` +
 `<button type="button" class="tool-try" data-jump-tool="${tm.jump}">${zh ? "載入驗證器 →" : "Test in Verifier →"}</button></div></div>`
  ).join("");

  document.querySelectorAll("[data-install]").forEach(b => b.classList.toggle("active", b.getAttribute("data-install") === installMode));
  const installMap = {
 http: {
  tag: "mcp.json · Streamable HTTP (asia-east2)",
  code: JSON.stringify({ mcpServers: { "hk-rules": { type: "http", url: LIVE_MCP_URL } } }, null, 2)
 },
 stdio: {
  tag: "claude_desktop_config.json · Local Python stdio",
  code: JSON.stringify({ mcpServers: { "hk-rules": { command: "python3", args: ["-m", "server.mcp_server", "--stdio"] } } }, null, 2)
 },
 curl: {
  tag: "curl · JSON-RPC 2.0 over HTTPS",
  code: "curl -X POST \"" + LIVE_MCP_URL + "\" \\\n  -H \"Content-Type: application/json\" \\\n  -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"hk_stamp_duty_eval\",\"arguments\":{\"instrument_type\":\"residential\",\"consideration_cents\":10500000000,\"execution_date\":\"2026-06-15\"}}}'"
 }
  };
  document.getElementById("install-file-tag").textContent = installMap[installMode].tag;
  document.getElementById("install-code-pre").textContent = installMap[installMode].code;
}

function setActiveTab(tool) {
  activeTool = ["stamp", "emp468", "tax", "visa", "deadline"].includes(tool) ? tool : "stamp";
  document.querySelectorAll(".tab-btn").forEach(btn => {
 btn.classList.toggle("active", btn.dataset.tool === activeTool);
  });
  document.querySelectorAll(".tool-panel").forEach(panel => {
 panel.classList.toggle("active", panel.id === "panel-" + activeTool);
  });
}

function applyQueryParams() {
  const q = new URLSearchParams(window.location.search);
  if (q.get("lang") === "zh") currentLang = "zh";
  const t = q.get("tool");
  if (t) setActiveTab(t);
  if (q.has("kind")) document.getElementById("stKind").value = q.get("kind");
  if (q.has("instrument_type")) document.getElementById("stKind").value = q.get("instrument_type");
  if (q.has("price")) document.getElementById("stPrice").value = q.get("price");
  if (q.has("consideration_cents")) document.getElementById("stPrice").value = String(Math.floor(Number(q.get("consideration_cents")) / 100));
  if (q.has("date")) document.getElementById("stDate").value = q.get("date");
  if (q.has("execution_date")) document.getElementById("stDate").value = q.get("execution_date");
  if (q.has("extra")) document.getElementById("stExtra").value = q.get("extra");
  if (q.has("weeks")) document.getElementById("empWeeks").value = q.get("weeks");
  if (q.has("end")) document.getElementById("empEnd").value = q.get("end");
  if (q.has("prior")) document.getElementById("empPrior").value = q.get("prior");
  if (q.has("type")) document.getElementById("txType").value = q.get("type");
  if (q.has("income")) {
 document.getElementById("txIncome").value = q.get("income");
 document.getElementById("vsIncome").value = q.get("income");
  }
  if (q.has("mpf")) document.getElementById("txMpf").value = q.get("mpf");
  if (q.has("ded")) document.getElementById("txDed").value = q.get("ded");
  if (q.has("allow")) document.getElementById("txAllow").value = q.get("allow");
  if (q.has("twotier")) document.getElementById("txTwoTier").value = q.get("twotier");
  if (q.has("scheme")) document.getElementById("vsScheme").value = q.get("scheme");
  if (q.has("uni")) document.getElementById("vsUni").value = q.get("uni");
  if (q.has("grad5")) document.getElementById("vsGrad5").value = q.get("grad5");
  if (q.has("exp")) document.getElementById("vsExp").value = q.get("exp");
  if (q.has("qmas")) document.getElementById("vsQmas").value = q.get("qmas");
  if (q.has("regime")) document.getElementById("dlRegime").value = q.get("regime");
  if (q.has("anchor")) document.getElementById("dlAnchor").value = q.get("anchor");
  if (q.has("sub")) document.getElementById("dlSub").value = q.get("sub");
  if (q.has("cat")) document.getElementById("dlCat").value = q.get("cat");
  if (q.has("weather")) document.getElementById("dlWeather").value = q.get("weather");
}

function renderActiveTool(syncUrl) {
  let receipt = {};
  let primary = "";
  let secondary = "";
  const params = new URLSearchParams();
  params.set("tool", activeTool);

  if (activeTool === "stamp") {
 const kind = document.getElementById("stKind").value;
 const price = document.getElementById("stPrice").value;
 const date = document.getElementById("stDate").value;
 const extra = document.getElementById("stExtra").value;
 params.set("kind", kind); params.set("price", price); params.set("date", date);
 if (Number(extra) > 0) params.set("extra", extra);
 receipt = evalStampReceipt(kind, price, date, extra);
 primary = receipt.duty_hkd;
 secondary = receipt.band_explanation;
  } else if (activeTool === "emp468") {
 const weeks = document.getElementById("empWeeks").value;
 const end = document.getElementById("empEnd").value;
 const prior = document.getElementById("empPrior").value;
 params.set("weeks", weeks); params.set("end", end); params.set("prior", prior);
 receipt = evalEmp468Receipt(weeks, end, prior);
 primary = receipt.is_continuous_contract ? "Continuous Contract: TRUE · 符合 468" : "Continuous Contract: FALSE · 不符合 468";
 secondary = "Longest qualifying streak: " + receipt.longest_consecutive_streak + " wks · Legacy 418: " + receipt.legacy_418_would_qualify;
  } else if (activeTool === "tax") {
 const txType = document.getElementById("txType").value;
 const inc = document.getElementById("txIncome").value;
 const mpf = document.getElementById("txMpf").value;
 const ded = document.getElementById("txDed").value;
 const allow = document.getElementById("txAllow").value;
 const tt = document.getElementById("txTwoTier").value;
 params.set("type", txType); params.set("income", inc);
 if (txType === "salaries") {
  params.set("mpf", mpf); params.set("ded", ded); params.set("allow", allow);
 } else {
  params.set("twotier", tt);
 }
 receipt = evalTaxReceipt(txType, inc, mpf, ded, allow, tt);
 primary = receipt.tax_payable_hkd;
 secondary = txType === "salaries"
  ? (receipt.standard_rate_capped ? "Standard-rate cap triggered (15%/16%) · 標準稅率封頂" : "2%–17% progressive brackets applied · 按累進稅率計算")
  : ("Two-tier savings vs flat 16.5%: " + formatHkdCents(BigInt(receipt.two_tier_savings_cents)));
  } else if (activeTool === "visa") {
 const scheme = document.getElementById("vsScheme").value;
 const inc = document.getElementById("vsIncome").value;
 const uni = document.getElementById("vsUni").value;
 const grad5 = document.getElementById("vsGrad5").value;
 const exp = document.getElementById("vsExp").value;
 const qmas = document.getElementById("vsQmas").value;
 params.set("scheme", scheme);
 if (scheme === "ttps") {
  params.set("income", inc); params.set("uni", uni); params.set("grad5", grad5); params.set("exp", exp);
 } else {
  params.set("prereq", "1"); params.set("qmas", qmas);
 }
 receipt = evalVisaReceipt(scheme, inc, uni, grad5, exp, "1", qmas);
 primary = receipt.eligible ? "Eligible: TRUE · 符合資格" : "Eligible: FALSE · 不符合資格";
 secondary = scheme === "ttps"
  ? (receipt.category + " · Initial stay: " + receipt.initial_stay_months + " months")
  : ("QMAS 12-criterion score: " + receipt.criteria_met + " / 12 (minimum gate: 6)");
  } else {
 const regime = document.getElementById("dlRegime").value;
 const anchor = document.getElementById("dlAnchor").value;
 const sub = document.getElementById("dlSub").value;
 const cat = document.getElementById("dlCat").value;
 const weather = document.getElementById("dlWeather").value;
 params.set("regime", regime); params.set("anchor", anchor); params.set("sub", sub);
 if (regime === "cap622_nar1") params.set("cat", cat);
 if (weather.trim()) params.set("weather", weather.trim());
 receipt = evalDeadlineReceipt(regime, anchor, sub, cat, weather);
 const eff = receipt.effective_on_time_due_date || receipt.effective_due_date;
 primary = (receipt.is_on_time ? "On Time · 準時" : "LATE · 逾期") + (receipt.fee_hkd ? " (" + receipt.fee_hkd + ")" : "");
 secondary = "Effective due date: " + eff + (receipt.rollover_trace.length ? " · " + receipt.rollover_trace.join(" | ") : "");
  }

  const qs = "?" + params.toString();
  document.getElementById("primaryVerdict").textContent = primary;
  document.getElementById("secondaryVerdict").textContent = secondary;
  document.getElementById("agent-receipt-json").textContent = JSON.stringify(receipt, null, 2);
  const linkEl = document.getElementById("deepLinkAnchor");
  linkEl.href = qs + "#verifier";
  linkEl.querySelector("code").textContent = qs;
  if (syncUrl && window.history && window.history.replaceState) {
 try { window.history.replaceState(null, "", qs + window.location.hash); } catch (e) {}
  }
}

document.getElementById("lang-en").addEventListener("click", () => { currentLang = "en"; renderEditorialChrome(); });
document.getElementById("lang-zh").addEventListener("click", () => { currentLang = "zh"; renderEditorialChrome(); });

const menuBtn = document.getElementById("btn-mobile-menu");
const mobileDrawer = document.getElementById("mobile-drawer");
menuBtn.addEventListener("click", () => {
  const open = mobileDrawer.classList.toggle("open");
  menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
  menuBtn.textContent = open ? "✕" : "☰";
});
document.querySelectorAll(".m-nav-link").forEach(a => a.addEventListener("click", () => {
  mobileDrawer.classList.remove("open");
  menuBtn.textContent = "☰";
}));

document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.addEventListener("click", () => { setActiveTab(btn.dataset.tool); renderActiveTool(true); });
});

document.querySelectorAll("input, select").forEach(el => {
  el.addEventListener("input", () => renderActiveTool(true));
  el.addEventListener("change", () => renderActiveTool(true));
});

document.addEventListener("click", (e) => {
  const hBtn = e.target.closest("[data-hero-idx]");
  if (hBtn) { heroIdx = Number(hBtn.getAttribute("data-hero-idx")) || 0; renderEditorialChrome(); return; }
  const iBtn = e.target.closest("[data-install]");
  if (iBtn) { installMode = iBtn.getAttribute("data-install"); renderEditorialChrome(); return; }
  const jBtn = e.target.closest("[data-jump-tool]");
  if (jBtn) {
 setActiveTab(jBtn.getAttribute("data-jump-tool"));
 renderActiveTool(true);
 document.getElementById("verifier").scrollIntoView({ behavior: "smooth" });
 return;
  }
  const stP = e.target.closest("[data-st-preset]");
  if (stP) {
 const [p, k, d] = stP.getAttribute("data-st-preset").split(",");
 document.getElementById("stPrice").value = p;
 document.getElementById("stKind").value = k;
 document.getElementById("stDate").value = d;
 renderActiveTool(true);
 return;
  }
  const empP = e.target.closest("[data-emp-preset]");
  if (empP) {
 const [w, d, pr] = empP.getAttribute("data-emp-preset").split("|");
 document.getElementById("empWeeks").value = w;
 document.getElementById("empEnd").value = d;
 document.getElementById("empPrior").value = pr;
 renderActiveTool(true);
 return;
  }
  const txP = e.target.closest("[data-tx-preset]");
  if (txP) {
 const [tp, inc, mpf, ded, al, tt] = txP.getAttribute("data-tx-preset").split("|");
 document.getElementById("txType").value = tp;
 document.getElementById("txIncome").value = inc;
 document.getElementById("txMpf").value = mpf;
 document.getElementById("txDed").value = ded;
 document.getElementById("txAllow").value = al;
 document.getElementById("txTwoTier").value = tt;
 renderActiveTool(true);
 return;
  }
  const vsP = e.target.closest("[data-vs-preset]");
  if (vsP) {
 const [sc, inc, u, g5, ex, qm] = vsP.getAttribute("data-vs-preset").split("|");
 document.getElementById("vsScheme").value = sc;
 document.getElementById("vsIncome").value = inc;
 document.getElementById("vsUni").value = u;
 document.getElementById("vsGrad5").value = g5;
 document.getElementById("vsExp").value = ex;
 document.getElementById("vsQmas").value = qm;
 renderActiveTool(true);
 return;
  }
  const dlP = e.target.closest("[data-dl-preset]");
  if (dlP) {
 const [rg, an, sb, ct] = dlP.getAttribute("data-dl-preset").split("|");
 document.getElementById("dlRegime").value = rg;
 document.getElementById("dlAnchor").value = an;
 document.getElementById("dlSub").value = sb;
 document.getElementById("dlCat").value = ct;
 renderActiveTool(true);
  }
});

document.getElementById("btn-copy-hero-curl").addEventListener("click", () => {
  const hd = HERO_RPC_DEMOS[heroIdx];
  const payload = JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: hd.tool, arguments: hd.args } });
  copyText("curl -X POST \"" + LIVE_MCP_URL + "\" -H \"Content-Type: application/json\" -d '" + payload + "'", "Copied live Cloud Run curl command");
});
document.getElementById("btn-copy-install").addEventListener("click", () => {
  copyText(document.getElementById("install-code-pre").textContent, "Copied MCP snippet");
});
document.getElementById("copyLinkBtn").addEventListener("click", () => {
  const url = window.location.origin + window.location.pathname + document.getElementById("deepLinkAnchor").getAttribute("href");
  copyText(url, "Copied deep-link URL");
});
document.getElementById("copyJsonBtn").addEventListener("click", () => {
  copyText(document.getElementById("agent-receipt-json").textContent, "Copied verified JSON receipt");
});
document.getElementById("btn-tier-copy-url").addEventListener("click", () => {
  copyText(LIVE_MCP_URL, "Copied live MCP endpoint URL");
});

applyQueryParams();
renderEditorialChrome();
renderActiveTool(false);
