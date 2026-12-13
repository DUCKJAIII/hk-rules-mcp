#!/usr/bin/env python3
"""Compile bilingual (Traditional Chinese + English) editorial GitHub Pages (`docs/`) and `/llms.txt`.

Combines an editorial legal-infrastructure front page (warm ivory canvas, paper cards,
serif display typography, and dark-ink JSON-RPC receipts) with:
- Pre-rendered bilingual (`繁體中文 + English`) boundary & trap tables across all 5
  verified statutory engines in both static HTML (`docs/index.html`) and Markdown
  (`docs/llms.txt`, `docs/llms-full.txt`) so non-JS crawlers read exact verified figures.
- Deterministic URL query-parameter deep links (`?tool=stamp|emp468|tax|visa|deadline&...`)
  and a machine-readable JSON receipt in `#agent-receipt-json` backed by a pure-JS `BigInt`
  mirror differential-tested against Python and Lean 4.36.0.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from server import engine  # noqa: E402
from server.mcp_server import execute_tool, load_holidays, load_lock  # noqa: E402

DOCS_DIR = REPO_ROOT / "docs"
PUBLIC_MCP_URL = "https://hk-rules-mcp-2yj6tk5jxq-df.a.run.app/mcp"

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
            "deep_link": "?tool=emp468&weeks=20,20,18,10&end=2026-02-01&prior=0#verifier",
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
            "deep_link": "?tool=emp468&weeks=10,10,50,20&end=2026-02-01&prior=0#verifier",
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
            "deep_link": "?tool=emp468&weeks=17.5,17.5,17.5,17.5&end=2026-01-17&prior=0#verifier",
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
            "deep_link": "?tool=emp468&weeks=17,17,17,17&end=2026-02-01&prior=0#verifier",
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
    return [{**sp, "res": execute_tool("hk_employment_eval", sp["args"])} for sp in specs]


def build_tax_scenarios() -> list[dict[str, Any]]:
    specs = [
        {
            "label_zh": "薪俸稅：年薪 HK$300,000（單身基本免稅額 13.2 萬 + MPF 1.5 萬）",
            "label_en": "Salaries: HK$300k gross (Basic HK$132k + HK$15k MPF)",
            "deep_link": "?tool=tax&type=salaries&income=300000&mpf=15000&ded=0&allow=132000#verifier",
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
            "deep_link": "?tool=tax&type=salaries&income=600000&mpf=30000&ded=0&allow=132000#verifier",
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
            "deep_link": "?tool=tax&type=salaries&income=2500000&mpf=18000&ded=0&allow=132000#verifier",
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
            "deep_link": "?tool=tax&type=salaries&income=6000000&mpf=18000&ded=0&allow=132000#verifier",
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
            "deep_link": "?tool=tax&type=profits_corp&income=3000000&twotier=1#verifier",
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
            "deep_link": "?tool=visa&scheme=ttps&income=2800000&uni=0&grad5=0&exp=0#verifier",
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
            "deep_link": "?tool=visa&scheme=ttps&income=900000&uni=1&grad5=0&exp=4#verifier",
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
            "deep_link": "?tool=visa&scheme=ttps&income=360000&uni=1&grad5=1&exp=1#verifier",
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
            "deep_link": "?tool=visa&scheme=qmas&prereq=1&qmas=6#verifier",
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
            "deep_link": "?tool=deadline&regime=cap622_nar1&anchor=2026-05-02&sub=2026-06-15&cat=private#verifier",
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
            "deep_link": "?tool=deadline&regime=cap622_nar1&anchor=2026-11-13&sub=2026-12-28&cat=private#verifier",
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
            "deep_link": "?tool=deadline&regime=cap622_nar1&anchor=2026-03-01&sub=2026-08-01&cat=private#verifier",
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
            "deep_link": "?tool=deadline&regime=cap622_nar1&anchor=2026-01-10&sub=2026-11-15&cat=private#verifier",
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
            "deep_link": "?tool=deadline&regime=cap117_stamping_30d&anchor=2026-11-25&sub=2026-12-28#verifier",
            "args": {
                "regime": "cap117_stamping_30d",
                "anchor_date": "2026-11-25",
                "submission_date": "2026-12-28",
            },
        },
    ]
    return [{**sp, "res": execute_tool("hk_deadline_penalty_eval", sp["args"])} for sp in specs]



def _replace_marker(doc: str, start_tag: str, end_tag: str, payload: str) -> str:
    pattern = re.compile(re.escape(start_tag) + r".*?" + re.escape(end_tag), re.DOTALL)
    replacement = f"{start_tag}{payload}{end_tag}"
    updated, count = pattern.subn(lambda _: replacement, doc, count=1)
    if count != 1:
        raise RuntimeError(f"Expected marker pair {start_tag} .. {end_tag} in docs/ asset (found {count})")
    return updated


def build_outputs() -> dict[str, str]:
    grid = engine.emit_boundary_grid()
    lock = load_lock()
    holidays = load_holidays()
    holiday_pin = next(p for p in lock["pins"] if p["file"] == "facts/hk_public_holidays.json")

    emp_rows = build_emp468_scenarios()
    tax_rows = build_tax_scenarios()
    visa_rows = build_visa_scenarios()
    deadline_rows = build_deadline_scenarios()

    llms_txt = f"""# hk-rules-mcp · 香港法定規則與政府數據驗證引擎 (Verifiable HK Statutory Rules & Govt Fact Bridge)

> MIT open-source Lean 4.36.0 (`0` unproven assumptions) + pure-Python integer-cent MCP server (`{PUBLIC_MCP_URL}`) + zero-backend bilingual (`繁體中文 / English`) browser verifier for post-2025/2026 Hong Kong ordinances and live `DATA.GOV.HK` (`1823`) public holidays.

## Bilingual Search Index · 中英搜尋關鍵字
1. **香港印花稅計算機 2026 (`Cap. 117` Stamp Duty, effective `2026-02-26`)**: 買樓從價印花稅第1標準第1部及第2標準 (`Scale 1 Part 1 / Scale 2`), 1億以上豪宅新稅率 `6.5%` (HK$100M–HK$109,574,470 邊際寬減 `HK$4,250,000 + 30%`), 400萬或以下細價樓定額 `HK$100`, 非住宅工商舖第3標準 (`Scale 3` 上限 `4.25%`), 租約釐印費 (`0.25% / 0.5% / 1%`), 港股股票印花稅 (`0.1% x 2 + HK$5`), 不足 HK$1 進位至最接近 HK$1.
2. **僱傭條例「468」連續性合約計算機 (`Cap. 57` Continuous Contract `"468"`, effective `2026-01-18`)**: 兼職工時門檻由每週 18 小時降至 `17.0` 小時，或連續 4 週合計 `68.0` 小時；嚴格執行勞工處《僱傭條例》第一附表**註 1（新入職首 3 星期不適用 68 小時合計補救）**及 `2026-01-18` 不具追溯力過渡條款。
3. **香港薪俸稅及兩級制利得稅計算機 (`IRD` 2025/26 & 2026/27 Salaries & Profits Tax)**: 累進稅率 (`2% / 6% / 10% / 14% / 17%`) 與兩級制標準稅率 (首 HK$500萬 `15%` / 餘額 `16%`) 取較低者，強積金強制性供款扣稅上限 `HK$18,000`，有限公司兩級制利得稅 (首 HK$200萬 `8.25%` / 餘額 `16.5%`，最高慳稅 `HK$165,000`)。
4. **入境處高才通及優才計劃資格評估 (`ImmD` Enhanced `TTPS` & `QMAS`)**: 高才通 A 類年薪 `>= HK$2,500,000` 免學位首簽 **36 個月**（B / C 類 24 個月）；優才計劃新制綜合計分制 **12 項評核準則須達至少 6 項**。
5. **公司註冊處週年申報表 `NAR1` 限期及逾期費用 + `1823` 公眾假期順延 (`Cap. 622` & `Cap. 117` Deadlines)**: 私人公司 `NAR1` 遞增註冊費 (`HK$105 / HK$870 / HK$1,740 / HK$2,610 / HK$3,480`)，**第 42 日如遇非公眾假期星期六絕不順延**（星期一交表即收 `HK$870`），星期日、憲報公眾假期（已鎖定 `{len(holidays)}` 個 `2025–2027` 政府 `1823` 假期，SHA-256 `{holiday_pin['sha256'][:16]}...`）及八號風球 / 黑雨順延。

## Deterministic Browser URL Deep Links (DOM JSON Extraction via `#agent-receipt-json`)
Browser agents can open `index.html` with query parameters to pre-compute any scenario and read the canonical JSON receipt from `<pre id="agent-receipt-json">`:
- **Stamp Duty (`Cap. 117`)**: `./index.html?tool=stamp&kind=residential&price=105000000&date=2026-06-15`
- **Employment `"468"` (`Cap. 57`)**: `./index.html?tool=emp468&weeks=20,20,18,10&end=2026-02-01&prior=0`
- **Salaries & Profits Tax (`IRD`)**: `./index.html?tool=tax&type=salaries&income=600000&mpf=30000&ded=0&allow=132000`
- **Talent Visas (`ImmD`)**: `./index.html?tool=visa&scheme=ttps&income=2800000&uni=0&grad5=0&exp=0`
- **Filing Deadlines & Holiday Rollover (`NAR1` / `Cap. 117`)**: `./index.html?tool=deadline&regime=cap622_nar1&anchor=2026-05-02&sub=2026-06-15&cat=private`

## Machine-Readable Endpoints & Source
- Live Streamable HTTP MCP (`asia-east2` Hong Kong): `{PUBLIC_MCP_URL}`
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
        link = f"?tool=stamp&amp;kind=residential&amp;price={p}&amp;date=2026-06-15#verifier"
        stamp_md.append(
            f"| HK${p:,} | HK${s2:,} | HK${s3:,} | +HK${delta:,} | {band_zh} · {band_en} |"
        )
        stamp_html.append(
            f"<tr><td class='num'><a href='{link}' class='gold-link'>HK${p:,}</a></td>"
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
            f"<td><a href='{html.escape(row['deep_link'])}' class='gold-link'><code class='inline-code'>{html.escape(row['hours_label'])}</code></a></td>"
            f"<td class='strong'>{html.escape(ok468)}</td>"
            f"<td>{html.escape(ok418)}</td>"
            f"<td><code class='inline-code'>{html.escape(v_str)}</code></td></tr>"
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
            f"<tr><td><div><a href='{html.escape(row['deep_link'])}' class='gold-link'><strong>{html.escape(row['label_zh'])}</strong></a></div>"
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
            f"<tr><td><div><a href='{html.escape(row['deep_link'])}' class='gold-link'><strong>{html.escape(row['label_zh'])}</strong></a></div>"
            f"<div class='subcell'>{html.escape(row['label_en'])}</div></td>"
            f"<td class='strong'>{html.escape(elig_txt)}</td>"
            f"<td><code class='inline-code'>{html.escape(cat_txt)}</code></td>"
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
            f"<tr><td><div><a href='{html.escape(row['deep_link'])}' class='gold-link'><strong>{html.escape(row['label_zh'])}</strong></a></div>"
            f"<div class='subcell'>{html.escape(row['label_en'])}</div></td>"
            f"<td class='num'><code class='inline-code'>{html.escape(raw_d)}</code></td>"
            f"<td class='num'><code class='inline-code'>{html.escape(eff_d)}</code></td>"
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

    fact_pins_html = []
    for p in lock["pins"]:
        host = p["upstream_url"].split("/")[2]
        fact_pins_html.append(
            f"<div class='pin-row'>"
            f"<div class='pin-top'><span class='mono' style='font-size:12px'>{html.escape(p['file'])}</span>"
            f"<span style='color:var(--gold-deep);font-size:12px'>{html.escape(host)} ({p['bytes']:,} B)</span></div>"
            f"<div class='pin-sha'>sha256:{html.escape(p['sha256'])}</div>"
            f"</div>"
        )

    base_html = (DOCS_DIR / "index.html").read_text(encoding="utf-8")
    index_html = base_html
    index_html = _replace_marker(index_html, "<!-- BEGIN_HOLIDAY_COUNT -->", "<!-- END_HOLIDAY_COUNT -->", str(len(holidays)))
    index_html = _replace_marker(index_html, "<!-- BEGIN_FACT_PINS -->", "<!-- END_FACT_PINS -->", "\n" + "\n".join(fact_pins_html) + "\n")
    index_html = _replace_marker(index_html, "<!-- BEGIN_STAMP_ROWS -->", "<!-- END_STAMP_ROWS -->", "\n" + "\n".join(stamp_html) + "\n")
    index_html = _replace_marker(index_html, "<!-- BEGIN_EMP_ROWS -->", "<!-- END_EMP_ROWS -->", "\n" + "\n".join(emp_html) + "\n")
    index_html = _replace_marker(index_html, "<!-- BEGIN_TAX_ROWS -->", "<!-- END_TAX_ROWS -->", "\n" + "\n".join(tax_html) + "\n")
    index_html = _replace_marker(index_html, "<!-- BEGIN_VISA_ROWS -->", "<!-- END_VISA_ROWS -->", "\n" + "\n".join(visa_html) + "\n")
    index_html = _replace_marker(index_html, "<!-- BEGIN_DL_ROWS -->", "<!-- END_DL_ROWS -->", "\n" + "\n".join(dl_html) + "\n")

    base_js = (DOCS_DIR / "verifier.js").read_text(encoding="utf-8")
    verifier_js = _replace_marker(
        base_js,
        "/* BEGIN_HOLIDAYS_JSON */",
        "/* END_HOLIDAYS_JSON */",
        json.dumps(holidays, ensure_ascii=False, sort_keys=True),
    )
    site_css = (DOCS_DIR / "site.css").read_text(encoding="utf-8")

    return {
        ".nojekyll": "",
        "llms.txt": llms_txt,
        "llms-full.txt": llms_full,
        "site.css": site_css,
        "verifier.js": verifier_js,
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
        print(f"PASS: docs/ ({len(outputs)} bilingual editorial files) matches compiled engine output.")
        return 0

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for rel, content in outputs.items():
        (DOCS_DIR / rel).write_text(content, encoding="utf-8")
    print(f"Wrote {len(outputs)} bilingual editorial GitHub Pages & llms.txt files to {DOCS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
