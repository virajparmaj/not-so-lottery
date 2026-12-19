# Initial Research Findings

> **Status — Historical Baseline (Partially Superseded):** Several headline Phase 1 findings below (e.g., `15-2051` +137.7% Q4 surge, unconsolidated Fidelity/LTM trends, private-survey omissions, and `Est_Below_I` framing) were audited and corrected in [`reports/phase2/revised_findings.md`](../phase2/revised_findings.md). This file is preserved intact for traceability.

**Scope:** Existing repository datasets only — OFLC prevailing wages (`2021-22`–`2026-27`), DOL LCA disclosures (**`FY2022 Q4`, `FY2024 Q4`, `FY2026 Q1–Q4`**), BLS OEWS (**May 2025**), and O*NET **31.1**. `FY2023 Q4`, `FY2025 Q4`, and USCIS `Employer Information.csv` were excluded. Reproducible code lives in [`src/phase1_analyze.py`](../../src/phase1_analyze.py) and [`notebooks/02_initial_research.ipynb`](../../notebooks/02_initial_research.ipynb); supporting tables are in [`reports/phase1/`](.).

> **Mandatory caveats:** LCA filings are **not** unique employees, LCA certifications are **not** H-1B petition approvals, historical sponsorship does **not** guarantee future sponsorship, job titles do **not** uniquely determine SOC codes, and retrospective salary-to-OFLC-tier mappings are **not** official prevailing-wage determinations or future lottery rules.

---

## 1. Occupations Appearing Most Favourable (and Why)

Comparing **6 core occupations** (plus 7 domain-adjacent SOCs in [`occupation_comparison.csv`](occupation_comparison.csv)):

- **Data Scientists (`15-2051`) — strongest combination of growth and manageable thresholds among high-volume roles:**
  - `FY2026`: **32,923** certified H-1B LCAs (57,332 worker positions, 8,570 distinct normalized employers), median full-time offered base **\$128,758** (IQR: \$100k–\$163k).
  - Same-quarter `Q4` certified H-1B LCAs rose **+137.7%** (`2,680` in `FY2022 Q4` → `6,371` in `FY2026 Q4`), while 11-MSA median OFLC Level I/II thresholds rose more modestly (**+12.2% / +13.3%** from `2022-23` to `2026-27`).
  - **59.0%** of FY2026 LCAs with a reported level were filed at Level I (`17.8%`) or Level II (`41.2%`), relevant for early-career entry.
- **Software Developers (`15-1252`) — largest sponsorship pool, fastest threshold inflation:**
  - `FY2026`: **151,275** certified H-1B LCAs (15,923 employers), median offered base **\$146,125** (May 2025 OEWS national median: \$135,980).
  - **Highest threshold inflation** among the 6 core roles: 11-MSA Level I **+25.45%** and Level II **+24.28%** (`2022-23` → `2026-27`), while same-quarter `Q4` LCAs were essentially flat (**-1.6%**).
- **Computer & Info Research Scientists (`15-1221`, AI/ML proxy) — highest pay, smallest pool:**
  - Small market (`37,200` May 2025 OEWS jobs; `5,181` FY2026 LCAs across `873` employers), but highest median offered base (**\$191,000**), **+53.3% Q4-to-Q4** LCA growth, and lowest threshold growth (**+5.4% L1 / +5.0% L2**). Typically graduate-oriented (Job Zone 5, Master's baseline).
- **Financial Risk Specialists (`13-2054`) — smaller but growing, strong pay:**
  - `1,428` FY2026 LCAs (only `334` employers, **+56.3% Q4-to-Q4**), median offered base **\$138,748**, moderate threshold growth (**+14.9% L1 / +14.7% L2**).
- **Management Analysts (`13-1111`) — widest offered-to-threshold cushion:**
  - `6,004` FY2026 LCAs (**+5.0% Q4-to-Q4**), median offered base **\$132,000** vs. 12-MSA median `2026-27` Level II of **\$95,711** (wide cushion, especially in consulting hubs).
- **Statisticians (`15-2041`) — sharp Q4 filing contraction:**
  - `2,837` FY2026 LCAs (**-51.8% Q4-to-Q4**, `1,194` → `576`) alongside **+22.6% L1** threshold growth. This warrants testing whether employers reclassified statistical roles into `15-2051` (*Data Scientists*) after the 2018 SOC rollout.
- **Operations Research Analysts (`15-2031`)** also contracted (**-33.0% Q4-to-Q4**), though it remains a large analytics entry channel (`6,262` FY2026 LCAs; 55.7% at Level I/II).

---

## 2. Locations With Attractive Salary-to-Threshold Relationships

Across **12 major markets** ([`geographic_comparison.csv`](geographic_comparison.csv), [`salary_analysis.csv`](salary_analysis.csv)):

- **Cost-vs.-threshold advantage for early-career pay (retrospective `2026-27` OFLC benchmarks for `Data Scientists`, `15-2051`):**
  - The same **\$120,000** annual base salary maps to **Level III** in **Chicago** (`L2 = \$97,490`), **Level II** in 9 other markets (Atlanta, Austin, Boston, Dallas, Denver, Los Angeles, New York, Portland, San Diego), and only **Level I** in **San Francisco** and **Seattle**.
  - A **\$140,000** base salary maps to **Level IV** in **Chicago**, **Level III** in 8 markets, **Level II** in **New York** and **Seattle**, and only **Level I** in **San Francisco**.
  - Note: these comparisons use published `2026-27` OFLC `all_industries` thresholds; **higher nominal pay in SF/Seattle/NYC partially or fully offsets higher thresholds**, and cost of living / state income tax are not yet modeled here.
- **Tightest actual-vs.-threshold gaps (`FY2026` offered median minus `2026-27` OFLC Level II, cells with `n ≥ 50`):**
  - `Data Scientists` in **Denver** (`\$103,854` vs. `\$103,854`, **\$0 cushion**) and **Dallas** (**+\$5,980**); `Software Developers` in **Dallas** (**+\$6,584**) and **Denver** (**+\$10,161**); `Data Scientists` in **San Diego** (**+\$13,042**); `Software Developers` in **Chicago** (**+\$13,624**).
- **Volume and momentum (6 core SOCs combined, same-quarter `Q4`):**
  - **Highest FY2026 core-6 LCA volume:** Dallas (`22,089`), New York (`20,455`), Seattle (`20,318`), San Francisco (`13,405`), Austin (`7,519`), Atlanta (`7,500`), Chicago (`6,600`).
  - **Q4-to-Q4 gainers (`FY2022 Q4` → `FY2026 Q4`):** San Francisco (**+19.5%**), Austin (**+18.9%**), Seattle (**+17.7%**), Dallas (**+16.2%**), New York (**+5.6%**), Atlanta (**+2.0%**).
  - **Q4-to-Q4 decliners:** San Diego (**-41.2%**), Portland (**-23.7%**), Denver (**-20.4%**), Chicago (**-12.0%**), Boston (**-8.8%** — caveat: `71650 → 14460` boundary change), Los Angeles (**-8.0%**).

---

## 3. Recurring Employers & Sponsorship Structure

From the top 100 normalized legal filing entities in the 13 target-domain SOCs ([`employer_sponsorship.csv`](employer_sponsorship.csv)):

- **Product / tech employers vs. IT services/staffing vendors show diverging `Q4` trends and pay bands:**
  - *Growing/resilient product, semiconductor, finance & select consulting entities:* `AMAZONCOM SERVICES` (12,761 FY26 domain LCAs, med \$166.5k, **+34.3%** Q4), `GOOGLE` (7,389, \$200k, **+31.0%**), `META PLATFORMS` (5,014, \$214k, **+47.4%**), `APPLE` (3,332, \$181k, **+73.9%**), `DELOITTE CONSULTING` (3,043, \$141.5k, **+86.1%**), `SALESFORCE` (1,592, \$206k, **+51.8%**), `NVIDIA` (1,515, \$187.6k, **+519.6%**), `CAPITAL ONE SERVICES` (1,082, \$149k, **+66.3%**), `CITIBANK NA` (1,218, \$158.9k, **+35.1%**).
  - *Declining IT services/staffing & select large filers:* `COGNIZANT TECHNOLOGY SOLUTIONS US` (5,536, \$117.3k, **-61.7%**), `INFOSYS` (4,831, \$92.6k, **-37.0%**), `TATA CONSULTANCY SERVICES` (2,312, \$94.9k, **-35.7%**), `CAPGEMINI AMERICA` (1,294, \$136.3k, **-42.1%**), `MICROSOFT` (5,279, \$177.5k, **-50.2%** Q4), `ERNST & YOUNG US` (2,313, \$175k, **-48.4%**).
- **Entity-split illustration:** `AMAZONCOM SERVICES` (`12,761`), `AMAZON DEVELOPMENT CENTER US` (`2,720`), and `AMAZON WEB SERVICES` (`2,517`) appear separately; `CAPITAL ONE NATIONAL ASSOCIATION` and `CAPITAL ONE SERVICES` both appear in the top Data Scientist filers; `FIDELITY TECHNOLOGY GROUP` jumped from `0` (`FY2022 Q4`) to `112` (`FY2026 Q4`), likely reflecting entity reorganization rather than sudden hiring from zero.
- **Data note on `H_1B_DEPENDENT`:** `META PLATFORMS` and `NVIDIA` both report `Yes` on `H_1B_DEPENDENT` across their FY2026 filings (confirmed directly in raw source data; statutory Master's/\$60k exemptions still apply separately).

---

## 4. Reported Wage Level vs. Offered Salary Tier

Cross-tabulating `170,199` matched FY2026 certified full-time H-1B LCAs across the 6 core SOCs (`notebooks/02_initial_research.ipynb`, Section D1):

- **Personal offered salary does not equal official `reported_pw_wage_level`:**
  - Of `24,672` LCAs reported at **Level I**, **26.3%** (`6,479`) offered base pay at or above the `all_industries` Level II–IV thresholds, while **11.2%** (`2,767`) fell below `all_industries` Level I (reflecting ACWIA higher-ed/research schedules, private wage surveys, or wage-year timing differences).
  - Of `73,994` LCAs reported at **Level II**, **19.6%** (`14,514`) offered base pay at or above Level III–IV, and **14.8%** (`10,947`) fell below Level II.
- **Job-title ambiguity is pervasive:** In O*NET 31.1 `Job Titles.xlsx`, `Data Analyst` maps to **8** distinct occupations, while `Machine Learning Engineer`, `Business Analyst`, `Risk Analyst`, and `Financial Analyst` each map to **3**. In actual FY2026 LCAs, `DATA ENGINEER`, `DATA SCIENTIST`, `BUSINESS ANALYST`, and `DATA ANALYST` each appear across **11** different target SOC codes.

---

## 5. Limitations & Claims Not Made

- **Only FY2026 has complete 4-quarter LCA coverage.** `FY2022` and `FY2024` contain Q4 only (`Jul–Sep`), so seasonality and cap-season `Q3` filings are unobserved for prior years.
- **No H-1B approval rates or lottery odds** are estimated (no USCIS approval counts or registration-level microdata are used here).
- **No total compensation** (bonuses, RSUs, sign-on) appears in LCAs — base wage only (`wage_rate_of_pay_from` is the conservative lower bound of any range).
- **No post-tax cost-of-living adjustment** is applied across cities.
- **No corporate parent-subsidiary rollup** is applied to employers.
- **No future regulatory wage-level thresholds** are fabricated or forecasted.

---

## 6. Findings Warranting Further Investigation

1. **SOC migration hypothesis:** Test whether `Statisticians` (`15-2041`, `-51.8%` Q4) and `Operations Research Analysts` (`15-2031`, `-33.0%` Q4) declined partly because employers shifted filings into `Data Scientists` (`15-2051`, `+137.7%` Q4).
2. **ACWIA vs. `all_industries` & private-survey decomposition:** Separate the `2,767` Level I LCAs offering below `all_industries` Level I by `pw_other_source` / `pw_survey_name` vs. ACWIA higher-ed employers (`EDC_Export.csv`).
3. **Employer-level `Q4` anomalies:** Investigate `MICROSOFT` (`-50.2%` Q4) and `NVIDIA` (`+519.6%` Q4) by quarter and `SOC_CODE` within FY2026 to distinguish genuine hiring shifts from filing-timing changes or entity changes.
4. **After-tax, cost-of-living-adjusted salary-to-threshold analysis** once reliable regional price parity / tax assumptions are explicitly added as versioned parameters.
