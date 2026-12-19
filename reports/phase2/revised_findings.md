# Revised Research Findings (Phase 2)

> **Preservation notice:** [`reports/phase1/initial_findings.md`](../phase1/initial_findings.md) is preserved untouched as the Phase 1 record. This document records corrections, refinements, and higher-confidence conclusions produced by Phase 2 audits: [`soc_migration_analysis.md`](soc_migration_analysis.md), [`employer_entity_analysis.md`](employer_entity_analysis.md), and [`geographic_accuracy_analysis.md`](geographic_accuracy_analysis.md).

**Scope:** Existing repository data only — OFLC prevailing wages (`2021-22`–`2026-27`), DOL LCA disclosures (`FY2022 Q4`, `FY2024 Q4`, `FY2026 Q1–Q4`), BLS OEWS (`May 2025`), and O*NET `31.1`. No new downloads, no USCIS/OPT linkage, no H-1B approval or lottery-selection predictions.

---

## 1. Corrections to Phase 1 Headline Interpretations

| Phase 1 Finding | Phase 2 Correction / Refinement | Confidence |
| --- | --- | --- |
| *"Data Scientists (`15-2051`) surged +137.7% Q4-to-Q4; Statisticians (`15-2041`) fell -51.8%"* | **Substantially overstated as pure demand shifts.** `FY2022 Q4` was the first quarter after `15-2051` launched; 48.8% of `DATA SCIENTIST` titles were still filed outside `15-2051` (20.3% `15-2041`, 11.6% `15-2031`). `DATA ENGINEER` also shifted from 9.8% → 41.9% `15-2051`. Combined 4-SOC cluster (`15-2051 + 2041 + 2031 + 1221`) grew **+47.2%** (`5,941 → 8,747`) — real expansion, plus genuine non-migration contraction at select `15-2041`/`15-2031` employers (e.g., EY, BofA, Gilead). | **High** |
| *"Fidelity Technology Group appeared as a brand-new 0 → 112 Q4 filer"* | **Reversed by consolidation.** Combining 7 Boston/BAL Fidelity entities (incl. `FMR LLC` and duplicate `FEIN 20-8636067`) yields **333 (`FY22 Q4`) → 172 (`FY26 Q4`), -48.3%**. | **High** |
| *"LTIMindtree/LTM looked like separate #29 and #80 entities with 0 FY22 Q4 baseline"* | **Same FEIN (`22-3524303`), legally renamed March 17, 2026.** Consolidated `FY26` rank #22 (`1,243` domain LCAs). Pre-merger `FY2022 Q4` (`LTI` 343 + `Mindtree` 161 = `504` all-SOC) vs. `FY2026 Q4` (`437`) is **-13.3%**, not growth from zero. | **High** |
| *"Employer Level I/II shares computed across non-null levels"* | **Omitted heavy private-survey usage** (`13.8%` of `FY2026` core-6 LCAs; **40%–67%** at Google, Apple, NVIDIA, Capital One Services, and LinkedIn, vs. **0.0%** at IT staffing firms). Wage-level shares must be paired with `fy26_oews_source_pct`. | **High** |
| *"2,767 Level I LCAs offered below `all_industries` Level I"* | **0 of 2,767 offered below their own reported prevailing wage.** 80.3% are within 1% rounding of `all_industries` L1, 10.8% match `acwia_higher_ed` (`EDC_Export`), 7.0% reflect prior wage-year rollover, and 2.0% are residual (all ≥ own reported PW). | **High** |
| *"City LCA counts treated at face value"* | **41.0% of FY2026 LCAs have 2+ worksites** (appendix absent) and **20.0% involve secondary entities** — highest client-placement exposure in **Dallas (`32.5%`)** and **Atlanta (`28.9%`)**; highest multi-worksite share in **SF (`57.5%`)**, **NYC (`56.8%`)**, **Boston (`55.2%`)**, and **Chicago (`54.2%`)**. | **High** |

---

## 2. Final Answers to the Core Research Questions (0–3 Years Experience)

### A. Which occupations have the strongest early-career sponsorship activity?
- **Software Developers (`15-1252`)** remain the largest absolute pool (`151,275` `FY2026` certified H-1B LCAs; `84.5%` OEWS-based; `13.4%` Level I / `45.0%` Level II *of OEWS rows*), **but** experienced the **fastest threshold inflation** (`+25.5%` L1 / `+24.3%` L2 over `2022-23`→`2026-27`) and flat `Q4` volume (`-1.6%`).
- **Data Scientists (`15-2051`)** offer the strongest **balance of scale, growth, and entry-level threshold stability**: `32,923` `FY2026` LCAs across `8,570` entities (growing cluster `+47.2%` Q4-to-Q4; moderate `+12.2%` L1 / `+13.3%` L2 threshold growth; `17.8%` L1 / `41.2%` L2 *of OEWS rows*). Note that `15-2051` now absorbs many `Data Engineer`, `Data Analyst`, `BI Analyst`, and `ML Engineer` filings!
- **Operations Research Analysts (`15-2031`, `6,262` LCAs)** and **Management Analysts (`13-1111`, `6,004` LCAs)** remain substantial early-career analytics/consulting channels with wide cushions above OEWS thresholds (`13-1111` especially, `+5.0%` Q4).
- **Computer & Info Research Scientists (`15-1221`, `5,181` LCAs, \$191k med.)** and **Financial Risk Specialists (`13-2054`, `1,428` LCAs, \$138.7k med., `+56.3%` Q4)** offer strong pay and rising volume, though narrower employer pools (`873` and `334` entities respectively; `15-1221` skews graduate/PhD).

### B. Which consolidated employers repeatedly sponsor these occupations?
*(Normalized parent groups from [`consolidated_employer_rankings.csv`](consolidated_employer_rankings.csv); certified LCAs ≠ unique workers or USCIS approvals.)*
- **Direct tech / product leaders (high pay, 0% secondary-entity staffing, heavier private-survey use):** **Amazon** (`19,228` domain / `2,459` DS, \$166.1k med., `+18.3%` Q4), **Alphabet/Google** (`7,714` / `551` DS, \$200k, `+35.0%`), **Microsoft** (`6,329` / `874` DS, \$178k, `-46.5%` Q4 — warrants investigation), **Meta** (`5,014` / `472` DS, \$214k, `+47.4%`), **Apple** (`3,332` / `236` DS, \$181.1k, `+73.9%`), **Walmart** (`2,530` / `675` DS, \$150.1k), **Salesforce** (`1,592`, \$206k, `+51.8%`), **NVIDIA** (`1,515`, \$187.6k, `+519.6%` Q4).
- **Major finance / fintech / consulting sponsors:** **Deloitte** (`3,509`, \$140.1k, `+60.7%` Q4), **JPMorgan Chase** (`2,825` / `429` DS, \$160k, `-35.7%` Q4), **Fidelity Investments** (`2,422`, \$126.8k, `-48.3%` Q4), **Ernst & Young US** (`2,313`, \$175k, `-48.4%` Q4), **Goldman Sachs** (`1,715` / `148` DS, \$140k, `+0.9%`), **Capital One** (`1,706` / **`1,024` DS — #2 overall**, \$137.6k, `+69.6%` Q4 incl. Discover), **Accenture** (`1,519`, \$150k, `+35.8%`), **Citigroup** (`1,360` / `175` DS, \$160k, `+37.7%`).
- **IT services / staffing firms (high secondary-entity placement, 0% private survey, declining/mixed Q4):** **Cognizant** (`5,558`, \$117.6k, `-61.6%`), **Infosys** (`4,831`, \$92.6k, `-37.0%`), **TCS** (`2,312`, \$94.9k, `-35.7%`), **Compunnel** (`1,863`, \$116.7k, `+7.2%`), **Capgemini** (`1,294`, \$136.3k, `-42.1%`), **LTM (LTIMindtree)** (`1,243`, \$109.5k, `-13.3%` vs. pre-merger `FY22 Q4`), **HCL** (`1,116`, \$125.3k, `-15.5%`).

### C. Which cities offer favourable salary-to-prevailing-wage relationships?
- **Strongest salary-tier leverage at early-career salaries (pre-tax, pre-COL, official `2026-27` `all_industries` `15-2051`):**
  - **Chicago** (`L2 = \$97,490`, `L3 = \$118,664`): `\$120k` clears **Level III** (`\$140k` clears **Level IV**), with `6,600` core-6 LCAs — though `54.2%` multi-ws and `19.9%` secondary entity.
  - **Mid-cost high-volume hubs** (**Atlanta**, **Austin**, **Dallas**): `\$120k` clears **Level II** in all three; however, actual `FY2026` offered medians sit **tight** against `2026-27` Level II in **Dallas** (`+\$5,980` DS, `+\$6,584` SWE) and carry **high client-placement shares** (`32.5%` Dallas, `28.9%` Atlanta).
  - **High-pay, high-threshold coastal hubs** (**San Francisco**, **Seattle**, **New York**, **Boston**): `\$120k` reaches only **Level I** in SF and Seattle (Level II in NYC/Boston), **but** median offered base pay is substantially higher (`SF` SWE **\$199.2k**, `Seattle` **\$175k**, `NYC` **\$161.1k**), keeping `OEWS median / L2` ratios competitive (`1.13–1.21`).
- **Smaller / tighter markets** (`Denver`, `San Diego`, `Portland`): lower core-6 volume (`862–1,578` FY26 LCAs), notable `Q4` declines (`-20%` to `-41%`), and tight `DS` gap in Denver (`\$0` above `2026-27` L2).

### D. Which employers and cities deserve further investigation?
1. **Employers:** `Microsoft` (`-46.5%` consolidated `Q4` despite `#3` annual scale), `NVIDIA` (`+519.6%` `Q4`), `JPMorgan Chase` (`-35.7%`), `Fidelity` (`-48.3%`), and `EY` (`-48.4%`) — check `FY2026 Q1–Q4` internal filing cadence to distinguish hiring shifts from quarterly filing-calendar shifts.
2. **Cities:** **Dallas** and **Atlanta** (separating direct employers from `29%–33%` secondary-entity client placement) and **Chicago** (confirming post-tax, COL-adjusted net pay relative to `Austin`/`Seattle`/`Dallas`).

### E. Robust vs. Uncertain Findings

| Robust (High Confidence) | Uncertain (Requires More Data or Verification) |
| --- | --- |
| Exact `FY2026` disjoint quarter counts & `15-2051` title-migration shift (`DATA SCIENTIST`, `DATA ENGINEER`, `ML ENGINEER`) | Exact split between genuine demand growth vs. reclassification for `15-2051`'s `+3,045` non-incumbent `Q4` gain |
| `0 / 2,767` `Est_Below_I` LCAs underpaid relative to employer's own reported PW | Whether multi-worksite secondary locations sit inside or outside the primary MSA (no `LCA_Worksites_Appendix`) |
| Fidelity reversal (`-48.3%` consolidated), LTM/LTIMindtree same-FEIN rebrand, Capital One + Discover consolidation | Smaller unmapped affiliates (<15 FY2026 LCAs) and pre-FY2024 name changes lacking FEIN |
| Private-survey share gap (`40–67%` Big Tech/Finance vs. `0%` IT staffing) & `OFLC` `2022-23→2026-27` threshold inflation (`+25%` SWE vs. `+12%` DS) | True H-1B **approval rates**, unique **headcount**, **total compensation** (bonus/RSU), **cost of living / taxes**, and **future regulatory wage-lottery rules** |
