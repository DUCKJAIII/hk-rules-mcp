#!/usr/bin/env python3
"""Compile bilingual (Traditional Chinese + English) static GitHub Pages (`docs/`) and `/llms.txt`.

Designed for zero-install discovery by consumer & SME cloud-browser agents (Meta Muse,
Google Gemini Search/Browse, Perplexity) and human Hong Kong users:
- Pre-renders bilingual (`繁體中文 / 廣東話關鍵字 + English`) boundary & trap tables across ALL 5
  verified statutory engines directly into static HTML (`docs/index.html`) and Markdown
  (`docs/llms.txt`, `docs/llms-full.txt`) so non-JS crawlers read exact verified numbers.
- Supports deterministic URL query-parameter deep links (`?tool=stamp|emp468|tax|visa|deadline&...`)
   across all 5 calculators and writes a machine-readable JSON receipt into `#agent-receipt-json`.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from server import engine  # noqa: E402
from server.mcp_server import execute_tool, load_holidays, load_lock  # noqa: E402

DOCS_DIR = REPO_ROOT / "docs"

BAND_ZH_MAP: dict[str, str] = {
    "Up to HK$4,000,000: fixed HK$100": "HK$4,000,000 或以下：定額 HK$100",
    "Marginal relief HK$4,000,001 to HK$4,323,780: HK$100 + 20% of excess over HK$4,000,000": "邊際寬減（HK$4M–HK$4,323,780）：HK$100 + 超逾 400 萬部分的 20%",
    "HK$4,323,781 to HK$4,500,000: 1.5% rounded up to nearest HK$1": "HK$4,323,781–HK$4,500,000：1.5%（進位至最接近 HK$1）",
    "Marginal relief HK$4,500,001 to HK$4,935,480: HK$67,500 + 10% of excess over HK$4,500,000": "邊際寬減（HK$4.5M–HK$4,935,480）：HK$67,500 + 超逾 450 萬部分的 10%",
    "HK$4,935,481 to HK$6,000,000: 2.25% rounded up to nearest HK$1": "HK$4,935,481–HK$6,000,000：2.25%（進位至最接近 HK$1）",
    "Marginal relief HK$6,000,001 to HK$6,642,860: HK$135,000 + 10% of excess over HK$6,000,000": "邊際寬減（HK$6M–HK$6,642,860）：HK$135,000 + 超逾 600 萬部分的 10%",
    "HK$6,642,861 to HK$9,000,000: 3.0% rounded up to nearest HK$1": "HK$6,642,861–HK$9,000,000：3.0%（進位至最接近 HK$1）",
    "Marginal relief HK$9,000,001 to HK$10,080,000: HK$270,000 + 10% of excess over HK$9,000,000": "邊際寬減（HK$9M–HK$10,080,000）：HK$270,000 + 超逾 900 萬部分的 10%",
    "HK$10,080,001 to HK$20,000,000: 3.75% rounded up to nearest HK$1": "HK$10,080,001–HK$20,000,000：3.75%（進位至最接近 HK$1）",
    "Marginal relief HK$20,000,001 to HK$21,739,120: HK$750,000 + 10% of excess over HK$20,000,000": "邊際寬減（HK$20M–HK$21,739,120）：HK$750,000 + 超逾 2,000 萬部分的 10%",
    "HK$21,739,121 to HK$100,000,000: 4.25% rounded up to nearest HK$1": "HK$21,739,121–HK$100,000,000：4.25%（進位至最接近 HK$1）",
    "Marginal relief HK$100,000,001 to HK$109,574,470: HK$4,250,000 + 30% of excess over HK$100,000,000": "2026豪宅邊際寬減（HK$100M–HK$109,574,470）：HK$4,250,000 + 超逾 1 億部分的 30%",
    "Above HK$109,574,470: 6.5% rounded up to nearest HK$1": "HK$109,574,470 以上：2026新制 6.5%（進位至最接近 HK$1）",
}


def build_emp468_scenarios() -> list[dict[str, Any]]:
    specs = [
        {
            "title_zh": "第 4 週工時跌至 10h（4 週共 68h 成功補救）",
            "title_en": "Week-4 dip to 10h rescued by 68.0h 4-week sum",
            "hours_label": "20h, 20h, 18h, 10h (>= 2026-02-01)",
            "deep_link": "?tool=emp468&weeks=20,20,18,10&end=2026-02-01&prior=0",
            "args": {
                "weekly_records": [
                    {"week_end_date": "2026-02-01", "hours_tenths": 200},
                    {"week_end_date": "2026-02-08", "hours_tenths": 200},
                    {"week_end_date": "2026-02-15", "hours_tenths": 180},
                    {"week_end_date": "2026-02-22", "hours_tenths": 100},
                ],
                "prior_employment_weeks": 0,
            },
        },
        {
            "title_zh": "新入職首 3 週「註 1」陷阱（共 90h 仍不獲追溯）",
            "title_en": "Note 1 first-3-weeks new-hire trap (90h total still fails)",
            "hours_label": "10h, 10h, 50h, 20h (prior=0)",
            "deep_link": "?tool=emp468&weeks=10,10,50,20&end=2026-02-01&prior=0",
            "args": {
                "weekly_records": [
                    {"week_end_date": "2026-02-01", "hours_tenths": 100},
                    {"week_end_date": "2026-02-08", "hours_tenths": 100},
                    {"week_end_date": "2026-02-15", "hours_tenths": 500},
                    {"week_end_date": "2026-02-22", "hours_tenths": 200},
                ],
                "prior_employment_weeks": 0,
            },
        },
        {
            "title_zh": "跨 2026-01-18 生效日過渡（舊週仍受 18h 限制）",
            "title_en": "Non-retrospective 18 Jan 2026 straddle (pre-cutoff week needs 18h)",
            "hours_label": "17.5h x 4 (2026-01-17..02-07)",
            "deep_link": "?tool=emp468&weeks=17.5,17.5,17.5,17.5&end=2026-01-17&prior=0",
            "args": {
                "weekly_records": [
                    {"week_end_date": "2026-01-17", "hours_tenths": 175},
                    {"week_end_date": "2026-01-24", "hours_tenths": 175},
                    {"week_end_date": "2026-01-31", "hours_tenths": 175},
                    {"week_end_date": "2026-02-07", "hours_tenths": 175},
                ],
                "prior_employment_weeks": 0,
            },
        },
        {
            "title_zh": "新制每週穩定 17.0 小時（舊 418 不合資格，新 468 合資格）",
            "title_en": "Steady 17.0h/wk post-cutoff (fails old 418, passes 468)",
            "hours_label": "17h, 17h, 17h, 17h (>= 2026-02-01)",
            "deep_link": "?tool=emp468&weeks=17,17,17,17&end=2026-02-01&prior=0",
            "args": {
                "weekly_records": [
                    {"week_end_date": "2026-02-01", "hours_tenths": 170},
                    {"week_end_date": "2026-02-08", "hours_tenths": 170},
                    {"week_end_date": "2026-02-15", "hours_tenths": 170},
                    {"week_end_date": "2026-02-22", "hours_tenths": 170},
                ],
                "prior_employment_weeks": 0,
            },
        },
    ]
    rows = []
    for sp in specs:
        res = execute_tool("hk_employment_eval", sp["args"])
        rows.append({**sp, "res": res})
    return rows


def build_tax_scenarios() -> list[dict[str, Any]]:
    specs = [
        {
            "label_zh": "薪俸稅：年薪 HK$300,000（單身基本免稅額 13.2 萬 + MPF 1.5 萬）",
            "label_en": "Salaries: HK$300k gross (Basic HK$132k + HK$15k MPF)",
            "deep_link": "?tool=tax&type=salaries&income=300000&mpf=15000&ded=0&allow=132000",
            "args": {
                "tax_type": "salaries",
                "gross_or_profits_cents": 30_000_000,
                "mpf_paid_cents": 1_500_000,
                "other_deductions_cents": 0,
                "allowances_cents": 13_200_000,
            },
        },
        {
            "label_zh": "薪俸稅：年薪 HK$600,000（MPF 封頂扣減 HK$18,000）",
            "label_en": "Salaries: HK$600k gross (MPF capped at HK$18,000)",
            "deep_link": "?tool=tax&type=salaries&income=600000&mpf=30000&ded=0&allow=132000",
            "args": {
                "tax_type": "salaries",
                "gross_or_profits_cents": 60_000_000,
                "mpf_paid_cents": 3_000_000,
                "other_deductions_cents": 0,
                "allowances_cents": 13_200_000,
            },
        },
        {
            "label_zh": "薪俸稅：年薪 HK$2,500,000（轉用 15% 標準稅率封頂）",
            "label_en": "Salaries: HK$2.5M gross (15% standard rate cap kicks in)",
            "deep_link": "?tool=tax&type=salaries&income=2500000&mpf=18000&ded=0&allow=132000",
            "args": {
                "tax_type": "salaries",
                "gross_or_profits_cents": 250_000_000,
                "mpf_paid_cents": 1_800_000,
                "other_deductions_cents": 0,
                "allowances_cents": 13_200_000,
            },
        },
        {
            "label_zh": "薪俸稅：年薪 HK$6,000,000（兩級制標準稅率：首 500 萬 15% / 餘額 16%）",
            "label_en": "Salaries: HK$6.0M gross (Two-tier 15% / 16% standard rate)",
            "deep_link": "?tool=tax&type=salaries&income=6000000&mpf=18000&ded=0&allow=132000",
            "args": {
                "tax_type": "salaries",
                "gross_or_profits_cents": 600_000_000,
                "mpf_paid_cents": 1_800_000,
                "other_deductions_cents": 0,
                "allowances_cents": 13_200_000,
            },
        },
        {
            "label_zh": "有限公司兩級制利得稅：應評稅利潤 HK$3,000,000（首 200 萬 8.25% + 餘額 16.5%）",
            "label_en": "Corp Profits Tax: HK$3.0M profits (8.25% first HK$2M / 16.5% excess)",
            "deep_link": "?tool=tax&type=profits_corp&income=3000000&twotier=1",
            "args": {
                "tax_type": "profits_corp",
                "gross_or_profits_cents": 300_000_000,
                "two_tier_elected": True,
            },
        },
    ]
    return [{**sp, "res": execute_tool("hk_tax_eval", sp["args"])} for sp in specs]


def build_visa_scenarios() -> list[dict[str, Any]]:
    specs = [
        {
            "label_zh": "高才通 TTPS A 類：年薪 >= HK$250 萬（免大學學位，首簽 36 個月）",
            "label_en": "TTPS Cat A: >= HK$2.5M annual income (no degree req, 36-month initial stay)",
            "deep_link": "?tool=visa&scheme=ttps&income=2800000&uni=0&grad5=0&exp=0",
            "args": {
                "scheme": "ttps",
                "annual_income_cents": 280_000_000,
                "has_eligible_uni_bachelor": False,
                "graduated_within_5_years": False,
                "work_experience_years": 0,
            },
        },
        {
            "label_zh": "高才通 TTPS B 類：百強合資格大學學士 + >= 3 年工作經驗（首簽 24 個月）",
            "label_en": "TTPS Cat B: Eligible top-uni bachelor + >= 3 yrs experience (24-month stay)",
            "deep_link": "?tool=visa&scheme=ttps&income=900000&uni=1&grad5=0&exp=4",
            "args": {
                "scheme": "ttps",
                "annual_income_cents": 90_000_000,
                "has_eligible_uni_bachelor": True,
                "graduated_within_5_years": False,
                "work_experience_years": 4,
            },
        },
        {
            "label_zh": "高才通 TTPS C 類：近 5 年內百強大學畢業但少於 3 年經驗（24 個月，受年度配額限制）",
            "label_en": "TTPS Cat C: Eligible uni grad within 5 yrs, < 3 yrs exp (24m, quota-subject)",
            "deep_link": "?tool=visa&scheme=ttps&income=360000&uni=1&grad5=1&exp=1",
            "args": {
                "scheme": "ttps",
                "annual_income_cents": 36_000_000,
                "has_eligible_uni_bachelor": True,
                "graduated_within_5_years": True,
                "work_experience_years": 1,
            },
        },
        {
            "label_zh": "優才計劃 QMAS 新制綜合計分制：12 項評核準則達 6 項最低門檻",
            "label_en": "Enhanced QMAS 12-criterion GPT: 6 of 12 criteria met (minimum gate)",
            "deep_link": "?tool=visa&scheme=qmas&prereq=1&qmas=6",
            "args": {
                "scheme": "qmas",
                "qmas_prerequisites_all_met": True,
                "qmas_criteria_flags": [True] * 6 + [False] * 6,
            },
        },
    ]
    return [{**sp, "res": execute_tool("hk_visa_eval", sp["args"])} for sp in specs]


def build_deadline_scenarios() -> list[dict[str, Any]]:
    specs = [
        {
            "label_zh": "NAR1 星期六不順延陷阱：第 42 日為非假期星期六（2026-06-13），星期一交表即屬逾期！",
            "label_en": "NAR1 Saturday Trap: 42nd day is non-holiday Sat 2026-06-13; Mon 2026-06-15 is LATE",
            "deep_link": "?tool=deadline&regime=cap622_nar1&anchor=2026-05-02&sub=2026-06-15&cat=private",
            "args": {
                "regime": "cap622_nar1",
                "anchor_date": "2026-05-02",
                "submission_date": "2026-06-15",
                "company_category": "private",
            },
        },
        {
            "label_zh": "NAR1 聖誕公眾假期 + 星期日順延（1823 憲報假期：12月25–27日順延至 12月28日準時）",
            "label_en": "NAR1 Christmas + Boxing Day + Sunday 1823 rollover (due 2026-12-28 on time)",
            "deep_link": "?tool=deadline&regime=cap622_nar1&anchor=2026-11-13&sub=2026-12-28&cat=private",
            "args": {
                "regime": "cap622_nar1",
                "anchor_date": "2026-11-13",
                "submission_date": "2026-12-28",
                "company_category": "private",
            },
        },
        {
            "label_zh": "NAR1 私人公司逾期 >3 個月至 <=6 個月（三級遞增註冊費）",
            "label_en": "NAR1 Private Company late >3 months to <=6 months escalating fee",
            "deep_link": "?tool=deadline&regime=cap622_nar1&anchor=2026-03-01&sub=2026-08-01&cat=private",
            "args": {
                "regime": "cap622_nar1",
                "anchor_date": "2026-03-01",
                "submission_date": "2026-08-01",
                "company_category": "private",
            },
        },
        {
            "label_zh": "NAR1 私人公司嚴重逾期 >9 個月（最高註冊費級別）",
            "label_en": "NAR1 Private Company >9 months late (maximum statutory registration fee)",
            "deep_link": "?tool=deadline&regime=cap622_nar1&anchor=2026-01-10&sub=2026-11-15&cat=private",
            "args": {
                "regime": "cap622_nar1",
                "anchor_date": "2026-01-10",
                "submission_date": "2026-11-15",
                "company_category": "private",
            },
        },
        {
            "label_zh": "Cap. 117 買賣合約 30 日打釐印限期（遇公眾假期 / 八號風球黑雨順延）",
            "label_en": "Cap. 117 30-day stamping time limit (holiday + T8/Black Rainstorm rollover)",
            "deep_link": "?tool=deadline&regime=cap117_stamping_30d&anchor=2026-11-25&sub=2026-12-28",
            "args": {
                "regime": "cap117_stamping_30d",
                "anchor_date": "2026-11-25",
                "submission_date": "2026-12-28",
            },
        },
    ]
    return [{**sp, "res": execute_tool("hk_deadline_penalty_eval", sp["args"])} for sp in specs]


def build_outputs() -> dict[str, str]:
    grid = engine.emit_boundary_grid()
    lock = load_lock()
    holidays = load_holidays()
    holiday_pin = next(p for p in lock["pins"] if p["file"] == "facts/hk_public_holidays.json")
    stamp_pin = next(p for p in lock["pins"] if p["file"] == "facts/cap117_stamp_duty_20260226.json")

    emp_rows = build_emp468_scenarios()
    tax_rows = build_tax_scenarios()
    visa_rows = build_visa_scenarios()
    deadline_rows = build_deadline_scenarios()

    llms_txt = f"""# hk-rules-mcp · 香港法定規則與政府數據驗證引擎 (Verifiable HK Statutory Rules & Govt Fact Bridge)

> Open-source Lean 4.36.0 (`0` unproven assumptions) + pure-Python integer-cent MCP server + zero-backend bilingual (`繁體中文 / English`) browser verifier for post-2025/2026 Hong Kong ordinances and live `DATA.GOV.HK` (`1823`) public holidays.

## Bilingual Search Index · 中英夾雜搜尋關鍵字 (For Meta Muse, Google Gemini, Perplexity & Web Agents)
1. **香港印花稅計算機 2026 (`Cap. 117` Stamp Duty, effective `2026-02-26`)**: 買樓從價印花稅第1標準第1部及第2標準 (`Scale 1 Part 1 / Scale 2`), 1億以上豪宅新稅率 `6.5%` (HK$100M–HK$109,574,470 邊際寬減 `HK$4,250,000 + 30%`), 400萬或以下細價樓定額 `HK$100`, 非住宅工商舖第3標準 (`Scale 3` 上限 `4.25%`), 租約釐印費 (`0.25% / 0.5% / 1%`), 港股股票印花稅 (`0.1% x 2 + HK$5`), 不足 HK$1 進位至最接近 HK$1.
2. **僱傭條例「468」連續性合約計算機 (`Cap. 57` Continuous Contract `"468"`, effective `2026-01-18`)**: 兼職工時門檻由每週 18 小時降至 `17.0` 小時，或連續 4 週合計 `68.0` 小時；嚴格執行勞工處《僱傭條例》第一附表**註 1（新入職首 3 星期不適用 68 小時合計補救）**及 `2026-01-18` 不具追溯力過渡條款。
3. **香港薪俸稅及兩級制利得稅計算機 (`IRD` 2025/26 & 2026/27 Salaries & Profits Tax)**: 累進稅率 (`2% / 6% / 10% / 14% / 17%`) 與兩級制標準稅率 (首 HK$500萬 `15%` / 餘額 `16%`) 取較低者，強積金強制性供款扣稅上限 `HK$18,000`，有限公司兩級制利得稅 (首 HK$200萬 `8.25%` / 餘額 `16.5%`，最高慳稅 `HK$165,000`)。
4. **入境處高才通及優才計劃資格評估 (`ImmD` Enhanced `TTPS` & `QMAS`)**: 高才通 A 類年薪 `>= HK$2,500,000` 免學位首簽 **36 個月**（B / C 類 24 個月）；優才計劃新制綜合計分制 **12 項評核準則須達至少 6 項**。
5. **公司註冊處週年申報表 `NAR1` 限期及逾期罰款 + `1823` 公眾假期順延 (`Cap. 622` & `Cap. 117` Deadlines)**: 私人公司 `NAR1` 遞增註冊費 (`HK$105 / HK$870 / HK$1,740 / HK$2,610 / HK$3,480`)，**第 42 日如遇非公眾假期星期六絕不順延**（星期一交表即罰 `HK$870`），星期日、憲報公眾假期（已鎖定 `{len(holidays)}` 個 `2025–2027` 政府 `1823` 假期，SHA-256 `{holiday_pin['sha256'][:16]}...`）及八號風球 / 黑雨順延。

## Deterministic Browser URL Deep Links (Zero-Install DOM JSON Extraction via `#agent-receipt-json`)
Cloud browser agents (Muse VM, Gemini Browse) can open `index.html` with query parameters to pre-compute any scenario and read the canonical JSON receipt straight from `<pre id="agent-receipt-json">`:
- **Stamp Duty (`Cap. 117`)**: `./index.html?tool=stamp&kind=residential&price=105000000&date=2026-06-15` (`kind`: `residential` | `non_residential` | `stock` | `lease`, `extra`: stock NAV or lease band `0..3`)
- **Employment `"468"` (`Cap. 57`)**: `./index.html?tool=emp468&weeks=20,20,18,10&end=2026-02-01&prior=0`
- **Salaries & Profits Tax (`IRD`)**: `./index.html?tool=tax&type=salaries&income=600000&mpf=30000&ded=0&allow=132000` (or `type=profits_corp&income=3000000&twotier=1`)
- **Talent Visas (`ImmD`)**: `./index.html?tool=visa&scheme=ttps&income=2800000&uni=0&grad5=0&exp=0` (or `scheme=qmas&prereq=1&qmas=6`)
- **Filing Deadlines & Holiday Rollover (`NAR1` / `Cap. 117`)**: `./index.html?tool=deadline&regime=cap622_nar1&anchor=2026-05-02&sub=2026-06-15&cat=private`

## Machine-Readable Endpoints & Source
- Full pre-solved bilingual tables (all 5 ordinances): `./llms-full.txt`
- MCP Tools (`POST /mcp` or `--stdio`): `hk_stamp_duty_eval`, `hk_employment_eval`, `hk_tax_eval`, `hk_visa_eval`, `hk_deadline_penalty_eval`, `hk_rules_manifest`
- Source & Lean 4.36.0 proofs: https://github.com/DUCKJAIII/hk-rules-mcp
"""

    stamp_md = [
        "| 樓價 / Consideration | 住宅 Scale 2 (>=2026-02-26) | 非住宅 Scale 3 / 舊制 | 2026 差額 | 法定稅階及邊際寬減 / Statutory Formula Band |",
        "| ---: | ---: | ---: | ---: | :--- |",
    ]
    stamp_html = []
    for r in grid:
        p = r["price_hkd"]
        s2 = r["scale2_2026_hkd"]
        s3 = r["scale3_or_pre2026_hkd"]
        delta = r["delta_2026_hkd"]
        band_en = r["band"]
        band_zh = BAND_ZH_MAP.get(band_en, band_en)
        link = f"?tool=stamp&amp;kind=residential&amp;price={p}&amp;date=2026-06-15"
        stamp_md.append(
            f"| HK${p:,} | HK${s2:,} | HK${s3:,} | +HK${delta:,} | {band_zh} · {band_en} |"
        )
        stamp_html.append(
            f"<tr><td class='num'><a href='{link}'>HK${p:,}</a></td>"
            f"<td class='num strong'>HK${s2:,}</td>"
            f"<td class='num'>HK${s3:,}</td>"
            f"<td class='num'>+HK${delta:,}</td>"
            f"<td><div>{html.escape(band_zh)}</div><div class='subcell'>{html.escape(band_en)}</div></td></tr>"
        )

    emp_md = [
        "| 情境 / Scenario | 4 週工時 / Weekly Hours | 新制 468 連續性合約 | 舊制 418 | 每週判定 / Verdicts |",
        "| :--- | :--- | :---: | :---: | :--- |",
    ]
    emp_html = []
    for row in emp_rows:
        res = row["res"]
        ok468 = "符合 (True)" if res["is_continuous_contract"] else "不符合 (False)"
        ok418 = "符合 (True)" if res["legacy_418_would_qualify"] else "不符合 (False)"
        v_str = json.dumps(res["week_verdicts"])
        emp_md.append(
            f"| {row['title_zh']} / {row['title_en']} | `{row['hours_label']}` | **{ok468}** | {ok418} | `{v_str}` |"
        )
        emp_html.append(
            f"<tr><td><div><strong>{html.escape(row['title_zh'])}</strong></div>"
            f"<div class='subcell'>{html.escape(row['title_en'])}</div></td>"
            f"<td><a href='{html.escape(row['deep_link'])}'><code>{html.escape(row['hours_label'])}</code></a></td>"
            f"<td class='strong'>{html.escape(ok468)}</td>"
            f"<td>{html.escape(ok418)}</td>"
            f"<td><code>{html.escape(v_str)}</code></td></tr>"
        )

    tax_md = [
        "| 稅項情境 / Tax Scenario | 應繳稅款 / Tax Payable | 稅制說明 / Applied Rate |",
        "| :--- | ---: | :--- |",
    ]
    tax_html = []
    for row in tax_rows:
        res = row["res"]
        payable_hkd = res["tax_payable_cents"] // 100
        if "standard_rate_capped" in res:
            note = (
                "標準稅率封頂 (Standard rate capped)"
                if res["standard_rate_capped"]
                else "累進稅率較低 (Progressive 2%–17% lower)"
            )
        else:
            sav = res["two_tier_savings_cents"] // 100
            note = f"兩級制慳稅 HK${sav:,} (Two-tier saves HK${sav:,})"
        tax_md.append(
            f"| {row['label_zh']} / {row['label_en']} | HK${payable_hkd:,} | {note} |"
        )
        tax_html.append(
            f"<tr><td><div><a href='{html.escape(row['deep_link'])}'><strong>{html.escape(row['label_zh'])}</strong></a></div>"
            f"<div class='subcell'>{html.escape(row['label_en'])}</div></td>"
            f"<td class='num strong'>HK${payable_hkd:,}</td>"
            f"<td>{html.escape(note)}</td></tr>"
        )

    visa_md = [
        "| 簽證計劃情境 / Talent Visa Scenario | 資格 / Eligible | 類別或分數 / Category or Score | 首簽逗留期 / Initial Stay |",
        "| :--- | :---: | :--- | :---: |",
    ]
    visa_html = []
    for row in visa_rows:
        res = row["res"]
        elig_txt = "合資格 (True)" if res["eligible"] else "不合資格 (False)"
        if "category" in res:
            cat_txt = res["category"]
            stay_txt = f"{res['initial_stay_months']} 個月 (months)"
        else:
            cat_txt = f"QMAS {res['criteria_met']}/12 項達標 (req 6)"
            stay_txt = "24–36 個月 (scheme rules)"
        visa_md.append(
            f"| {row['label_zh']} / {row['label_en']} | **{elig_txt}** | `{cat_txt}` | {stay_txt} |"
        )
        visa_html.append(
            f"<tr><td><div><a href='{html.escape(row['deep_link'])}'><strong>{html.escape(row['label_zh'])}</strong></a></div>"
            f"<div class='subcell'>{html.escape(row['label_en'])}</div></td>"
            f"<td class='strong'>{html.escape(elig_txt)}</td>"
            f"<td><code>{html.escape(cat_txt)}</code></td>"
            f"<td class='num'>{html.escape(stay_txt)}</td></tr>"
        )

    dl_md = [
        "| 申報或打釐印限期情境 / Filing Deadline Scenario | 原定限期 / Raw Due | 有效限期 / Effective Due | 準時 / On Time | 費用 / Fee |",
        "| :--- | :---: | :---: | :---: | ---: |",
    ]
    dl_html = []
    for row in deadline_rows:
        res = row["res"]
        raw_d = res.get("raw_42d_due_date") or res.get("raw_30d_due_date", "")
        eff_d = res.get("effective_on_time_due_date") or res.get("effective_due_date", "")
        ontime_txt = "準時 (True)" if res["is_on_time"] else "逾期 (False)"
        fee_txt = f"HK${res['fee_cents'] // 100:,}" if "fee_cents" in res else "免逾期罰款 (0 penalty)"
        dl_md.append(
            f"| {row['label_zh']} / {row['label_en']} | `{raw_d}` | `{eff_d}` | **{ontime_txt}** | {fee_txt} |"
        )
        dl_html.append(
            f"<tr><td><div><a href='{html.escape(row['deep_link'])}'><strong>{html.escape(row['label_zh'])}</strong></a></div>"
            f"<div class='subcell'>{html.escape(row['label_en'])}</div></td>"
            f"<td class='num'><code>{html.escape(raw_d)}</code></td>"
            f"<td class='num'><code>{html.escape(eff_d)}</code></td>"
            f"<td class='strong'>{html.escape(ontime_txt)}</td>"
            f"<td class='num strong'>{html.escape(fee_txt)}</td></tr>"
        )

    llms_full = (
        llms_txt
        + "\n## 1. Cap. 117 香港印花稅邊界對照表 · Pre-Solved Stamp Duty Boundary Grid (>= 2026-02-26)\n\n"
        + "\n".join(stamp_md)
        + "\n\n## 2. Cap. 57 僱傭條例「468」連續性合約基準案例 · Continuous Contract '468' Reference Table\n\n"
        + "\n".join(emp_md)
        + "\n\n## 3. IRD 2025/26 & 2026/27 薪俸稅及兩級制利得稅基準表 · Salaries & Profits Tax Reference Table\n\n"
        + "\n".join(tax_md)
        + "\n\n## 4. ImmD 高才通 (TTPS) 及優才計劃 (QMAS 12選6) 基準表 · Talent Visas Reference Table\n\n"
        + "\n".join(visa_md)
        + "\n\n## 5. Cap. 622 週年申報表 NAR1 星期六陷阱及 1823 公眾假期順延表 · Deadlines & Rollovers\n\n"
        + "\n".join(dl_md)
        + "\n"
    )

    holidays_json_literal = json.dumps(holidays, ensure_ascii=False, sort_keys=True)

    index_html = f"""<!DOCTYPE html>
<html lang="zh-HK">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>hk-rules-mcp · 香港法定規則及政府數據驗證引擎 (2026 印花稅 6.5% · 468 連續性合約 · 薪俸稅 · 高才通 · NAR1 限期)</title>
  <meta name="description" content="Lean 4.36.0 形式化驗證香港法例計算機及 MCP 伺服器：2026年2月26日豪宅印花稅 6.5% 邊際寬減、1月18日 468 連續性合約首3週註1陷阱、薪俸稅及兩級制利得稅、高才通 A 類 36 個月、公司註冊處 NAR1 星期六不順延及 1823 公眾假期順延。">
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "hk-rules-mcp",
    "applicationCategory": "FinanceApplication",
    "operatingSystem": "Web, Linux, macOS, Windows",
    "inLanguage": ["zh-HK", "en"],
    "description": "Lean 4.36.0 verified Hong Kong statutory calculators and DATA.GOV.HK fact bridge for Cap. 117 Stamp Duty (2026 6.5%), Cap. 57 468 Continuous Contract, IRD Tax, ImmD TTPS/QMAS, and Cap. 622 NAR1 deadlines.",
    "offers": {{ "@type": "Offer", "price": "0", "priceCurrency": "HKD" }}
  }}
  </script>
  <style>
    :root {{
      color-scheme: light dark;
      --bg: #f8fafc;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #475569;
      --border: #cbd5e1;
      --accent: #1d4ed8;
      --accent-bg: #eff6ff;
      --code-bg: #f1f5f9;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #0b1120;
        --card: #111827;
        --text: #f1f5f9;
        --muted: #94a3b8;
        --border: #334155;
        --accent: #60a5fa;
        --accent-bg: #172554;
        --code-bg: #1e293b;
      }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang HK", "Noto Sans TC", "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }}
    main {{ max-width: 980px; margin: 0 auto; padding: 22px 16px 60px; }}
    .badge {{
      display: inline-block;
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--accent-bg);
      color: var(--accent);
      font-size: 12.5px;
      font-weight: 600;
      margin-bottom: 10px;
    }}
    h1 {{ font-size: 1.65rem; margin: 0 0 8px; line-height: 1.28; }}
    h2 {{ font-size: 1.15rem; margin: 0 0 12px; line-height: 1.35; }}
    p.sub {{ color: var(--muted); margin: 0 0 18px; font-size: 0.94rem; }}
    .tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 16px;
    }}
    .tab-btn {{
      padding: 8px 13px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--text);
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
    }}
    .tab-btn.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #ffffff;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px;
      margin-bottom: 18px;
    }}
    .tool-panel {{ display: none; }}
    .tool-panel.active {{ display: block; }}
    .grid-2 {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
    }}
    label {{ display: block; font-size: 0.84rem; color: var(--muted); margin-bottom: 5px; }}
    input, select {{
      width: 100%;
      padding: 8px 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
      font-size: 0.93rem;
    }}
    .result-box {{
      margin-top: 14px;
      padding: 14px;
      border-radius: 10px;
      background: var(--accent-bg);
      border: 1px solid var(--accent);
    }}
    .result-big {{ font-size: 1.32rem; font-weight: 700; color: var(--accent); }}
    .share-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-top: 10px;
    }}
    .btn-sm {{
      padding: 5px 11px;
      border-radius: 7px;
      border: 1px solid var(--accent);
      background: transparent;
      color: var(--accent);
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
    }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.86rem; }}
    th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
    th {{ color: var(--muted); font-weight: 600; background: var(--code-bg); white-space: nowrap; }}
    td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
    td.strong {{ font-weight: 600; color: var(--accent); }}
    .subcell {{ font-size: 0.78rem; color: var(--muted); margin-top: 2px; }}
    pre {{
      background: var(--code-bg);
      padding: 12px;
      border-radius: 10px;
      overflow-x: auto;
      font-size: 0.8rem;
      margin: 8px 0 0;
    }}
    .meta {{ font-size: 0.81rem; color: var(--muted); margin-top: 6px; }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
<main>
  <span class="badge">Lean 4.36.0 形式化驗證 · 繁中 / English · Deep-Link + MCP + llms.txt</span>
  <h1>hk-rules-mcp · 香港法定規則及政府數據驗證引擎</h1>
  <p class="sub">
    連接香港政府公開數據（<code>DATA.GOV.HK</code> / <code>1823</code> 憲報公眾假期）與 Lean 4 數學證明法例引擎（<code>Cap. 117</code> 印花稅、<code>Cap. 57</code> 468 連續性合約、<code>IRD</code> 薪俸及利得稅、<code>ImmD</code> 高才通 / 優才、<code>Cap. 622</code> NAR1 限期）。支援 URL 參數直連（方便 Muse、Gemini 等瀏覽器 AI 代理直接讀取 <code>#agent-receipt-json</code>）。<br>
    Independent open-source software; not an official HKSAR Government service.
  </p>

  <nav class="tabs" aria-label="Statutory Calculators">
    <button class="tab-btn active" data-tool="stamp" type="button">1. 印花稅 Cap. 117 (2026 6.5%)</button>
    <button class="tab-btn" data-tool="emp468" type="button">2. 468 連續性合約 Cap. 57</button>
    <button class="tab-btn" data-tool="tax" type="button">3. 薪俸稅 / 利得稅 IRD</button>
    <button class="tab-btn" data-tool="visa" type="button">4. 高才通 / 優才 ImmD</button>
    <button class="tab-btn" data-tool="deadline" type="button">5. NAR1 星期六及假期順延</button>
  </nav>

  <section id="panel-stamp" class="card tool-panel active">
    <h2>1. 香港印花稅計算機 · Cap. 117 Stamp Duty Verifier (26 Feb 2026 6.5% Luxury Scale &amp; Scale 3)</h2>
    <div class="grid-2">
      <div>
        <label for="stKind">文書類別 / Instrument Type</label>
        <select id="stKind">
          <option value="residential">住宅物業 Scale 1/2 (Residential)</option>
          <option value="non_residential">非住宅工商舖 Scale 3 (Non-Residential 4.25% cap)</option>
          <option value="stock">港股轉讓 Stock Transfer (0.1% x 2 + HK$5)</option>
          <option value="lease">租約釐印 Lease Duty (0.25% / 0.5% / 1%)</option>
        </select>
      </div>
      <div>
        <label for="stPrice">樓價、代價或年租 (HKD) / Consideration</label>
        <input id="stPrice" type="number" min="0" step="10000" value="105000000">
      </div>
      <div>
        <label for="stDate">簽立日期 / Execution Date (YYYY-MM-DD)</label>
        <input id="stDate" type="text" value="2026-06-15">
      </div>
      <div>
        <label for="stExtra">股票資產淨值 HKD 或租期級別 (0=不定期,1=&le;1年,2=1-3年,3=&gt;3年)</label>
        <input id="stExtra" type="number" min="0" step="1" value="0">
      </div>
    </div>
  </section>

  <section id="panel-emp468" class="card tool-panel">
    <h2>2. 僱傭條例「468」連續性合約評估 · Cap. 57 Continuous Contract (&ge; 2026-01-18)</h2>
    <div class="grid-2">
      <div>
        <label for="empWeeks">各週工時（逗號分隔）/ Weekly Hours (comma-separated)</label>
        <input id="empWeeks" type="text" value="20,20,18,10">
      </div>
      <div>
        <label for="empEnd">第 1 週完結日 / Week 1 End Date (YYYY-MM-DD)</label>
        <input id="empEnd" type="text" value="2026-02-01">
      </div>
      <div>
        <label for="empPrior">此前已受僱週數（測試首 3 週註 1 陷阱）/ Prior Weeks</label>
        <input id="empPrior" type="number" min="0" step="1" value="0">
      </div>
    </div>
  </section>

  <section id="panel-tax" class="card tool-panel">
    <h2>3. 薪俸稅及有限公司兩級制利得稅 · IRD 2025/26 &amp; 2026/27 Tax Calculator</h2>
    <div class="grid-2">
      <div>
        <label for="txType">稅種 / Tax Type</label>
        <select id="txType">
          <option value="salaries">薪俸稅 Salaries Tax (2%–17% vs 15%/16% 標準稅率)</option>
          <option value="profits_corp">有限公司利得稅 Corporate Profits Tax (8.25% / 16.5%)</option>
        </select>
      </div>
      <div>
        <label for="txIncome">年度總入息或應評稅利潤 (HKD) / Gross Income or Profits</label>
        <input id="txIncome" type="number" min="0" step="10000" value="600000">
      </div>
      <div>
        <label for="txMpf">強制性強積金供款 (HKD，上限 18,000) / Mandatory MPF</label>
        <input id="txMpf" type="number" min="0" step="1000" value="30000">
      </div>
      <div>
        <label for="txDed">其他合資格扣除額 (HKD) / Other Deductions</label>
        <input id="txDed" type="number" min="0" step="1000" value="0">
      </div>
      <div>
        <label for="txAllow">免稅額總額 (HKD，單身基本 132,000) / Allowances</label>
        <input id="txAllow" type="number" min="0" step="1000" value="132000">
      </div>
      <div>
        <label for="txTwoTier">選用兩級制利得稅 / Two-Tier Profits Tax Elected</label>
        <select id="txTwoTier">
          <option value="1">是 Yes (首 HK$2M 8.25%)</option>
          <option value="0">否 No (劃一 16.5%)</option>
        </select>
      </div>
    </div>
  </section>

  <section id="panel-visa" class="card tool-panel">
    <h2>4. 入境處高才通 (TTPS) 及優才計劃 (QMAS 12選6) 資格評估 · ImmD Talent Visas</h2>
    <div class="grid-2">
      <div>
        <label for="vsScheme">入境計劃 / Scheme</label>
        <select id="vsScheme">
          <option value="ttps">高端人才通行證計劃 (高才通 TTPS A/B/C 類)</option>
          <option value="qmas">優秀人才入境計劃 (優才 QMAS 12 項評核準則)</option>
        </select>
      </div>
      <div>
        <label for="vsIncome">申請前 12 個月課稅入息 (HKD，A 類門檻 250 萬)</label>
        <input id="vsIncome" type="number" min="0" step="50000" value="2800000">
      </div>
      <div>
        <label for="vsUni">持有合資格百強大學學士學位 / Eligible Top-Uni Bachelor</label>
        <select id="vsUni">
          <option value="0">否 No</option>
          <option value="1">是 Yes</option>
        </select>
      </div>
      <div>
        <label for="vsGrad5">畢業於近 5 年內 / Graduated Within 5 Years (Cat C)</label>
        <select id="vsGrad5">
          <option value="0">否 No</option>
          <option value="1">是 Yes</option>
        </select>
      </div>
      <div>
        <label for="vsExp">全職工作經驗年數 / Work Experience (Years)</label>
        <input id="vsExp" type="number" min="0" step="1" value="0">
      </div>
      <div>
        <label for="vsQmas">QMAS 12 項準則達標數目 (0–12，門檻 6) / QMAS Criteria Met</label>
        <input id="vsQmas" type="number" min="0" max="12" step="1" value="6">
      </div>
    </div>
  </section>

  <section id="panel-deadline" class="card tool-panel">
    <h2>5. 公司註冊處 NAR1 限期（星期六陷阱）及 30 日打釐印假期順延 · Deadlines &amp; 1823 Holidays</h2>
    <div class="grid-2">
      <div>
        <label for="dlRegime">法例限期制度 / Statutory Regime</label>
        <select id="dlRegime">
          <option value="cap622_nar1">Cap. 622 週年申報表 Form NAR1 (42日限期，星期六不順延)</option>
          <option value="cap117_stamping_30d">Cap. 117 物業合約 30 日打釐印限期 (公眾假期及黑雨風球順延)</option>
        </select>
      </div>
      <div>
        <label for="dlAnchor">申報表日期或簽約日期 / Anchor Date (YYYY-MM-DD)</label>
        <input id="dlAnchor" type="text" value="2026-05-02">
      </div>
      <div>
        <label for="dlSub">實際或預計交表日期 / Submission Date (YYYY-MM-DD)</label>
        <input id="dlSub" type="text" value="2026-06-15">
      </div>
      <div>
        <label for="dlCat">公司類別 / Company Category (NAR1)</label>
        <select id="dlCat">
          <option value="private">本地私人公司 Private Company (HK$105–HK$3,480)</option>
          <option value="guarantee">擔保有限公司 Company Limited by Guarantee</option>
          <option value="public">本地公眾公司 Public Company (HK$140–HK$4,800)</option>
        </select>
      </div>
      <div>
        <label for="dlWeather">八號風球 / 黑雨 / 極端情況日期（逗號分隔 YYYY-MM-DD）</label>
        <input id="dlWeather" type="text" placeholder="e.g. 2026-09-14" value="">
      </div>
    </div>
  </section>

  <div class="card">
    <div class="result-box" style="margin-top:0">
      <div class="result-big" id="primaryVerdict">HK$5,750,000</div>
      <div class="meta" id="secondaryVerdict">2026豪宅邊際寬減（HK$100M–HK$109,574,470）：HK$4,250,000 + 超逾 1 億部分的 30%</div>
      <div class="share-row">
        <span class="meta">Deep-Link URL: <a id="deepLinkAnchor" href="?tool=stamp&amp;kind=residential&amp;price=105000000&amp;date=2026-06-15"><code>?tool=stamp&amp;kind=residential&amp;price=105000000&amp;date=2026-06-15</code></a></span>
        <button class="btn-sm" id="copyLinkBtn" type="button">複製直連網址 Copy Deep Link</button>
      </div>
    </div>
    <div class="meta" style="margin-top:12px">Machine-Readable Receipt for Browser Agents (<code>#agent-receipt-json</code>) · GovHK SHA-256: <code>{stamp_pin['sha256'][:16]}…</code> · 1823 Holidays (<code>{len(holidays)}</code> pinned): <code>{holiday_pin['sha256'][:16]}…</code></div>
    <pre id="agent-receipt-json"></pre>
  </div>

  <div class="card">
    <h2>預先核實對照表 1 · Cap. 117 香港印花稅邊界表 (2026年2月26日生效 · Residential 6.5% vs Scale 3 4.25%)</h2>
    <p class="meta">點擊任何樓價可直接載入上方計算機及生成 Deep Link · Click any consideration to load its deep link.</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="num">樓價 Price (HKD)</th>
            <th class="num">住宅 (&ge;2026-02-26)</th>
            <th class="num">非住宅 Scale 3 / 舊制</th>
            <th class="num">2026 加幅 Delta</th>
            <th>法定稅階及邊際寬減 Statutory Formula Band</th>
          </tr>
        </thead>
        <tbody>
          {"".join(stamp_html)}
        </tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h2>預先核實對照表 2 · Cap. 57 僱傭條例「468」連續性合約基準案例 (2026年1月18日生效)</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>情境 Scenario (含首 3 週註 1 陷阱)</th>
            <th>4 週工時 Weekly Hours</th>
            <th>新制 468 判定</th>
            <th>舊制 418 判定</th>
            <th>逐週結果 Verdicts</th>
          </tr>
        </thead>
        <tbody>
          {"".join(emp_html)}
        </tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h2>預先核實對照表 3 · IRD 薪俸稅（強積金上限 HK$18,000）及兩級制利得稅基準表</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>稅務情境 Tax Scenario</th>
            <th class="num">應繳稅款 Payable</th>
            <th>適用稅率機制 Applied Mechanism</th>
          </tr>
        </thead>
        <tbody>
          {"".join(tax_html)}
        </tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h2>預先核實對照表 4 · 入境處高才通 (TTPS A/B/C) 及優才計劃 (QMAS 12選6) 基準表</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>簽證情境 Talent Visa Scenario</th>
            <th>資格判定 Eligible</th>
            <th>獲批類別 / 達標數</th>
            <th class="num">首簽逗留期 Initial Stay</th>
          </tr>
        </thead>
        <tbody>
          {"".join(visa_html)}
        </tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h2>預先核實對照表 5 · 公司註冊處 NAR1 星期六不順延陷阱及 1823 公眾假期順延表</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>限期情境 Filing Deadline Scenario</th>
            <th class="num">原定限期 Raw Due</th>
            <th class="num">有效限期 Effective</th>
            <th>狀態 Status</th>
            <th class="num">法定費用 Fee</th>
          </tr>
        </thead>
        <tbody>
          {"".join(dl_html)}
        </tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h2>連接 AI 代理 · Connect MCP Agents &amp; Machine Indexes</h2>
    <p class="meta">Machine indexes: <a href="./llms.txt">llms.txt</a> · <a href="./llms-full.txt">llms-full.txt</a> · Source &amp; Lean 4.36.0 proofs: <a href="https://github.com/DUCKJAIII/hk-rules-mcp">github.com/DUCKJAIII/hk-rules-mcp</a></p>
    <pre>{{
  "mcpServers": {{
    "hk-rules": {{
      "command": "python3",
      "args": ["-m", "server.mcp_server", "--stdio"]
    }}
  }}
}}</pre>
  </div>
</main>
<script>
const HOLIDAYS_1823 = {holidays_json_literal};

function parseHkdToCentsBig(rawStr) {{
  const cleaned = String(rawStr || "0").trim().replace(/,/g, "");
  if (!cleaned || cleaned.startsWith("-")) return 0n;
  const parts = cleaned.split(".");
  const whole = BigInt(parts[0] || "0");
  const fracStr = ((parts[1] || "") + "00").slice(0, 2);
  const frac = BigInt(fracStr);
  return whole * 100n + frac;
}}

function ceilDivDollarCents(num, den) {{
  return ((num + den - 1n) / den) * 100n;
}}

function formatHkdCents(centsBig) {{
  const dollars = centsBig / 100n;
  const rem = centsBig % 100n;
  const dStr = dollars.toLocaleString("en-US");
  return rem === 0n ? "HK$" + dStr : "HK$" + dStr + "." + String(rem).padStart(2, "0");
}}

function parseYmdKey(isoStr) {{
  const m = /^(\\d{{4}})-(\\d{{2}})-(\\d{{2}})$/.exec(String(isoStr || "").trim());
  if (!m) return [20260226, "2026-02-26"];
  return [Number(m[1]) * 10000 + Number(m[2]) * 100 + Number(m[3]), m[0]];
}}

function evalScale2Post2026(p) {{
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
}}

function evalScale3Post2026(p) {{
  if (p <= 2173912000n) return evalScale2Post2026(p);
  return [ceilDivDollarCents(p * 17n, 40000n), "非住宅第3標準 / 2026前上限 4.25% · Scale 3 / Pre-2026 4.25% cap"];
}}

function evalStampReceipt(kind, priceStr, dateStr, extraStr) {{
  const p = parseHkdToCentsBig(priceStr);
  const [dKey, dIso] = parseYmdKey(dateStr);
  const isPost2026 = dKey >= 20260226;
  if (kind === "residential") {{
    const [duty, band] = isPost2026 ? evalScale2Post2026(p) : evalScale3Post2026(p);
    const [oldDuty] = evalScale3Post2026(p);
    return {{
      tool: "hk_stamp_duty_eval",
      rule_id: "cap117.avd.residential",
      verification_tier: "tier3_lean4_proved",
      effective_date_used: dIso,
      consideration_cents: Number(p),
      duty_cents: Number(duty),
      duty_hkd: formatHkdCents(duty),
      pre_20260226_duty_cents: Number(oldDuty),
      band_explanation: band
    }};
  }}
  if (kind === "non_residential") {{
    const [duty, band] = evalScale3Post2026(p);
    return {{
      tool: "hk_stamp_duty_eval",
      rule_id: "cap117.avd.scale3_non_residential",
      verification_tier: "tier3_lean4_proved",
      effective_date_used: dIso,
      consideration_cents: Number(p),
      duty_cents: Number(duty),
      duty_hkd: formatHkdCents(duty),
      band_explanation: band
    }};
  }}
  if (kind === "stock") {{
    const extraCents = parseHkdToCentsBig(extraStr);
    const base = p >= extraCents ? p : extraCents;
    const perSide = base === 0n ? 0n : ceilDivDollarCents(base, 100000n);
    const tot = perSide + perSide + 500n;
    return {{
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
    }};
  }}
  const bandNum = Number(extraStr || "0");
  const den = (bandNum === 0 || bandNum === 1) ? 40000n : (bandNum === 2 ? 20000n : 10000n);
  const duty = p === 0n ? 0n : ceilDivDollarCents(p, den);
  return {{
    tool: "hk_stamp_duty_eval",
    rule_id: "cap117.head1.lease",
    verification_tier: "tier3_lean4_proved",
    rent_basis_cents: Number(p),
    lease_band: bandNum,
    duty_cents: Number(duty),
    duty_hkd: formatHkdCents(duty),
    band_explanation: "租約印花稅 0.25% / 0.5% / 1.0%（進位至 HK$1）"
  }};
}}

function addDaysIso(isoStr, days) {{
  const [y, m, d] = isoStr.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + days));
  return dt.toISOString().slice(0, 10);
}}

function dayOfWeekUtc(isoStr) {{
  const [y, m, d] = isoStr.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).getUTCDay(); // 0=Sun, 6=Sat
}}

function addMonthsCalendarIso(isoStr, months) {{
  const [y0, m0, d0] = isoStr.split("-").map(Number);
  const totalM = (m0 - 1) + months;
  const yr = y0 + Math.floor(totalM / 12);
  const mo = (totalM % 12) + 1;
  const isLeap = (yr % 4 === 0 && (yr % 100 !== 0 || yr % 400 === 0));
  const lengths = [31, isLeap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  const dy = Math.min(d0, lengths[mo - 1]);
  return String(yr) + "-" + String(mo).padStart(2, "0") + "-" + String(dy).padStart(2, "0");
}}

function parseTenths(tok) {{
  const s = String(tok || "0").trim();
  if (!s) return 0;
  const parts = s.split(".");
  const w = Number(parts[0] || "0");
  const f = Number(((parts[1] || "") + "0").slice(0, 1));
  return w * 10 + f;
}}

function evalEmp468Receipt(weeksCsv, firstEndIso, priorWeeks) {{
  const [, startIso] = parseYmdKey(firstEndIso);
  const tokens = String(weeksCsv || "").split(",").map(s => s.trim()).filter(Boolean);
  const parsed = tokens.map((tok, i) => {{
    const endIso = addDaysIso(startIso, i * 7);
    const [k] = parseYmdKey(endIso);
    return {{ date: endIso, key: k, tenths: parseTenths(tok) }};
  }});
  const prior = Math.max(0, Number(priorWeeks || 0));
  const verdicts = parsed.map((item, idx) => {{
    if (item.key < 20260118) return item.tenths >= 180;
    if (item.tenths >= 170) return true;
    if (prior + idx < 3 || idx < 3) return false;
    const sum4 = parsed[idx - 3].tenths + parsed[idx - 2].tenths + parsed[idx - 1].tenths + item.tenths;
    return sum4 >= 680;
  }});
  let cur = 0, best = 0, legCur = 0, legBest = 0;
  verdicts.forEach(ok => {{ cur = ok ? cur + 1 : 0; if (cur > best) best = cur; }});
  parsed.forEach(p => {{ legCur = p.tenths >= 180 ? legCur + 1 : 0; if (legCur > legBest) legBest = legCur; }});
  return {{
    tool: "hk_employment_eval",
    rule_id: "cap57.continuous_contract.468",
    verification_tier: "tier3_lean4_proved",
    prior_employment_weeks: prior,
    week_verdicts: verdicts,
    longest_consecutive_streak: best,
    is_continuous_contract: best >= 4,
    legacy_418_would_qualify: legBest >= 4
  }};
}}

function evalTaxReceipt(taxType, incomeStr, mpfStr, dedStr, allowStr, twoTierFlag) {{
  const gross = parseHkdToCentsBig(incomeStr);
  if (taxType === "salaries") {{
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
    return {{
      tool: "hk_tax_eval",
      rule_id: "ird.salaries_tax.2026_27",
      verification_tier: "tier3_lean4_proved",
      tax_payable_cents: Number(payable),
      tax_payable_hkd: formatHkdCents(payable),
      progressive_cents: Number(prog),
      standard_rate_cents: Number(std),
      standard_rate_capped: std < prog
    }};
  }}
  const flatTax = (gross * 165n) / 1000n;
  const elected = String(twoTierFlag) !== "0";
  let tax = flatTax;
  if (elected) {{
    tax = gross <= 200000000n ? (gross * 825n) / 10000n : 16500000n + ((gross - 200000000n) * 165n) / 1000n;
  }}
  return {{
    tool: "hk_tax_eval",
    rule_id: "ird.profits_tax.corp_two_tier",
    verification_tier: "tier3_lean4_proved",
    two_tier_elected: elected,
    tax_payable_cents: Number(tax),
    tax_payable_hkd: formatHkdCents(tax),
    two_tier_savings_cents: Number(flatTax - tax)
  }};
}}

function evalVisaReceipt(scheme, incomeStr, uniFlag, grad5Flag, expYears, prereqFlag, qmasVal) {{
  if (scheme === "ttps") {{
    const inc = parseHkdToCentsBig(incomeStr);
    const hasUni = String(uniFlag) === "1";
    const grad5 = String(grad5Flag) === "1";
    const exp = Math.max(0, Number(expYears || 0));
    let elig = false, cat = "Ineligible", months = 0;
    if (inc >= 250000000n) {{ elig = true; cat = "Category A"; months = 36; }}
    else if (hasUni && exp >= 3) {{ elig = true; cat = "Category B"; months = 24; }}
    else if (hasUni && grad5) {{ elig = true; cat = "Category C (annual quota applies)"; months = 24; }}
    return {{
      tool: "hk_visa_eval",
      rule_id: "immd.ttps.eligibility",
      verification_tier: "tier3_lean4_proved",
      eligible: elig,
      category: cat,
      initial_stay_months: months
    }};
  }}
  const score = Math.min(12, Math.max(0, Number(qmasVal || 0)));
  const prereq = String(prereqFlag) !== "0";
  return {{
    tool: "hk_visa_eval",
    rule_id: "immd.qmas.gpt12",
    verification_tier: "tier3_lean4_proved",
    eligible: prereq && score >= 6,
    criteria_met: score,
    criteria_required: 6
  }};
}}

function evalDeadlineReceipt(regime, anchorRaw, subRaw, cat, weatherCsv) {{
  const [, anchorIso] = parseYmdKey(anchorRaw);
  const [, subIso] = parseYmdKey(subRaw);
  const weatherSet = new Set(String(weatherCsv || "").split(",").map(s => s.trim()).filter(Boolean));
  if (regime === "cap622_nar1") {{
    const rawDue = addDaysIso(anchorIso, 42);
    let effDue = rawDue;
    const notes = [];
    if (dayOfWeekUtc(effDue) === 6 && !(effDue in HOLIDAYS_1823) && !weatherSet.has(effDue)) {{
      notes.push(effDue + " 為非假期星期六：NAR1 第 42 日限期不順延 (Saturday does NOT extend)");
    }}
    while (dayOfWeekUtc(effDue) === 0 || (effDue in HOLIDAYS_1823) || weatherSet.has(effDue)) {{
      const reason = HOLIDAYS_1823[effDue] || (weatherSet.has(effDue) ? "烈風/黑雨警告" : "星期日 Sunday");
      notes.push(effDue + " (" + reason + ") -> 順延");
      effDue = addDaysIso(effDue, 1);
    }}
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
    return {{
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
    }};
  }}
  const rawDue = addDaysIso(anchorIso, 30);
  let effDue = rawDue;
  const notes = [];
  while (dayOfWeekUtc(effDue) === 0 || (effDue in HOLIDAYS_1823) || weatherSet.has(effDue)) {{
    const reason = HOLIDAYS_1823[effDue] || (weatherSet.has(effDue) ? "惡劣天氣日 Severe Weather" : "星期日 Sunday");
    notes.push(effDue + " (" + reason + ") -> 順延");
    effDue = addDaysIso(effDue, 1);
  }}
  return {{
    tool: "hk_deadline_penalty_eval",
    rule_id: "cap117.stamping.30d_time_limit",
    verification_tier: "tier2_boundary_swept",
    anchor_date: anchorIso,
    submission_date: subIso,
    raw_30d_due_date: rawDue,
    effective_due_date: effDue,
    is_on_time: subIso <= effDue,
    rollover_trace: notes
  }};
}}

let activeTool = "stamp";

function setActiveTab(tool) {{
  activeTool = ["stamp", "emp468", "tax", "visa", "deadline"].includes(tool) ? tool : "stamp";
  document.querySelectorAll(".tab-btn").forEach(btn => {{
    btn.classList.toggle("active", btn.dataset.tool === activeTool);
  }});
  document.querySelectorAll(".tool-panel").forEach(panel => {{
    panel.classList.toggle("active", panel.id === "panel-" + activeTool);
  }});
}}

function applyQueryParams() {{
  const q = new URLSearchParams(window.location.search);
  const t = q.get("tool");
  if (t) setActiveTab(t);
  if (q.has("kind")) document.getElementById("stKind").value = q.get("kind");
  if (q.has("price")) document.getElementById("stPrice").value = q.get("price");
  if (q.has("date")) document.getElementById("stDate").value = q.get("date");
  if (q.has("extra")) document.getElementById("stExtra").value = q.get("extra");
  if (q.has("weeks")) document.getElementById("empWeeks").value = q.get("weeks");
  if (q.has("end")) document.getElementById("empEnd").value = q.get("end");
  if (q.has("prior")) document.getElementById("empPrior").value = q.get("prior");
  if (q.has("type")) document.getElementById("txType").value = q.get("type");
  if (q.has("income")) {{
    document.getElementById("txIncome").value = q.get("income");
    document.getElementById("vsIncome").value = q.get("income");
  }}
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
}}

function renderActiveTool(syncUrl) {{
  let receipt = {{}};
  let primary = "";
  let secondary = "";
  const params = new URLSearchParams();
  params.set("tool", activeTool);

  if (activeTool === "stamp") {{
    const kind = document.getElementById("stKind").value;
    const price = document.getElementById("stPrice").value;
    const date = document.getElementById("stDate").value;
    const extra = document.getElementById("stExtra").value;
    params.set("kind", kind); params.set("price", price); params.set("date", date);
    if (Number(extra) > 0) params.set("extra", extra);
    receipt = evalStampReceipt(kind, price, date, extra);
    primary = "應繳印花稅 Stamp Duty: " + receipt.duty_hkd;
    secondary = receipt.band_explanation;
  }} else if (activeTool === "emp468") {{
    const weeks = document.getElementById("empWeeks").value;
    const end = document.getElementById("empEnd").value;
    const prior = document.getElementById("empPrior").value;
    params.set("weeks", weeks); params.set("end", end); params.set("prior", prior);
    receipt = evalEmp468Receipt(weeks, end, prior);
    primary = receipt.is_continuous_contract
      ? "符合 468 連續性合約 · Continuous Contract: TRUE"
      : "不符合 468 連續性合約 · Continuous Contract: FALSE";
    secondary = "最長連續達標週數 Streak: " + receipt.longest_consecutive_streak + " 週 · 舊制 418: " + receipt.legacy_418_would_qualify;
  }} else if (activeTool === "tax") {{
    const txType = document.getElementById("txType").value;
    const inc = document.getElementById("txIncome").value;
    const mpf = document.getElementById("txMpf").value;
    const ded = document.getElementById("txDed").value;
    const allow = document.getElementById("txAllow").value;
    const tt = document.getElementById("txTwoTier").value;
    params.set("type", txType); params.set("income", inc);
    if (txType === "salaries") {{
      params.set("mpf", mpf); params.set("ded", ded); params.set("allow", allow);
    }} else {{
      params.set("twotier", tt);
    }}
    receipt = evalTaxReceipt(txType, inc, mpf, ded, allow, tt);
    primary = "應繳稅款 Tax Payable: " + receipt.tax_payable_hkd;
    secondary = txType === "salaries"
      ? (receipt.standard_rate_capped ? "已由標準稅率封頂 · Capped at Standard Rate" : "按 2%–17% 累進稅率計算 · Progressive Rate Applied")
      : ("兩級制節省稅款 Two-Tier Savings: " + formatHkdCents(BigInt(receipt.two_tier_savings_cents)));
  }} else if (activeTool === "visa") {{
    const scheme = document.getElementById("vsScheme").value;
    const inc = document.getElementById("vsIncome").value;
    const uni = document.getElementById("vsUni").value;
    const grad5 = document.getElementById("vsGrad5").value;
    const exp = document.getElementById("vsExp").value;
    const qmas = document.getElementById("vsQmas").value;
    params.set("scheme", scheme);
    if (scheme === "ttps") {{
      params.set("income", inc); params.set("uni", uni); params.set("grad5", grad5); params.set("exp", exp);
    }} else {{
      params.set("prereq", "1"); params.set("qmas", qmas);
    }}
    receipt = evalVisaReceipt(scheme, inc, uni, grad5, exp, "1", qmas);
    primary = receipt.eligible ? "符合資格 · Eligible: TRUE" : "不符合資格 · Eligible: FALSE";
    secondary = scheme === "ttps"
      ? (receipt.category + " · 首簽逗留期 Initial Stay: " + receipt.initial_stay_months + " 個月")
      : ("QMAS 綜合計分制達標: " + receipt.criteria_met + " / 12 項（最低門檻 6 項）");
  }} else {{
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
    primary = (receipt.is_on_time ? "準時交表 On Time" : "逾期交表 LATE") + (receipt.fee_hkd ? " · 費用 " + receipt.fee_hkd : "");
    secondary = "有效限期 Effective Due Date: " + eff + (receipt.rollover_trace.length ? " · " + receipt.rollover_trace.join(" | ") : "");
  }}

  const qs = "?" + params.toString();
  document.getElementById("primaryVerdict").textContent = primary;
  document.getElementById("secondaryVerdict").textContent = secondary;
  document.getElementById("agent-receipt-json").textContent = JSON.stringify(receipt, null, 2);
  const linkEl = document.getElementById("deepLinkAnchor");
  linkEl.href = qs;
  linkEl.querySelector("code").textContent = qs;
  if (syncUrl && window.history && window.history.replaceState) {{
    window.history.replaceState(null, "", qs);
  }}
}}

document.querySelectorAll(".tab-btn").forEach(btn => {{
  btn.addEventListener("click", () => {{
    setActiveTab(btn.dataset.tool);
    renderActiveTool(true);
  }});
}});

document.querySelectorAll("input, select").forEach(el => {{
  el.addEventListener("input", () => renderActiveTool(true));
  el.addEventListener("change", () => renderActiveTool(true));
}});

document.getElementById("copyLinkBtn").addEventListener("click", () => {{
  const url = window.location.origin + window.location.pathname + document.getElementById("deepLinkAnchor").getAttribute("href");
  if (navigator.clipboard) navigator.clipboard.writeText(url);
}});

applyQueryParams();
renderActiveTool(false);
</script>
</body>
</html>
"""
    return {
        ".nojekyll": "",
        "llms.txt": llms_txt,
        "llms-full.txt": llms_full,
        "index.html": index_html,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify docs/ has zero drift.")
    args = parser.parse_args()

    outputs = build_outputs()
    if args.check:
        drifted = []
        for rel, expected in outputs.items():
            target = DOCS_DIR / rel
            if not target.is_file() or target.read_text(encoding="utf-8") != expected:
                drifted.append(rel)
        if drifted:
            print(f"FAIL: docs/ drift detected in {drifted}. Run `python3 scripts/emit_pages.py`.", file=sys.stderr)
            return 1
        print(f"PASS: docs/ ({len(outputs)} bilingual files) matches compiled engine output.")
        return 0

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for rel, content in outputs.items():
        (DOCS_DIR / rel).write_text(content, encoding="utf-8")
    print(f"Wrote {len(outputs)} bilingual static GitHub Pages & llms.txt files to {DOCS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
