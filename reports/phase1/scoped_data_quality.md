# Data Quality Report (Initial Research Scope)

This report documents data quality and research-scope caveats for the **requested dataset subset** used in `src/phase1_analyze.py` and `notebooks/02_initial_research.ipynb`. For full raw-file hashing and repository-wide ingestion diagnostics (all 115 raw files), see [`reports/validation/data_quality_summary.md`](../validation/data_quality_summary.md) and [`data/metadata/manifest.csv`](../../data/metadata/manifest.csv).

## 1. Requested Data Scope & Exclusions

- **Included:**
  - OFLC prevailing wages: `2021-22` through `2026-27` (`prevailing_wages.parquet`, 4,610,787 rows).
  - DOL LCA disclosures: **`FY2022 Q4`, `FY2024 Q4`, and `FY2026 Q1–Q4`** (filtered from `lca_cases.parquet`).
  - BLS OEWS: **May 2025** (`occupational_wages.parquet`, 413,527 rows).
  - O*NET: **31.1** (December 2026, `occupations.parquet`, 1,145 rows + raw `Job Titles.xlsx` for title-ambiguity verification).
- **Excluded per requested scope (untouched on disk):**
  - `FY2023 Q4` (127,939 rows) and `FY2025 Q4` (118,580 rows; also suffers **83.3% upstream NULL `WORKSITE_COUNTY`**) exist in `lca_cases.parquet` from earlier repository setup and are excluded here.
  - `data/raw/uscis_employer_hub/Employer Information.csv` is untouched and unused in this analysis.

## 2. Scoped LCA Disclosure Coverage & Overlap

- Scoped total rows: **793,401** | Unique `case_number`s: **791,128** | Latest rows: **789,763** | Exact duplicate content rows: **0**
- Unrecognized wage units: **0** | Unparsed/null SOC codes: **84**
- FY2026 pairwise `case_number` overlap across all 6 quarter pairs: `Q1 vs Q2`: 0, `Q1 vs Q3`: 0, `Q1 vs Q4`: 0, `Q2 vs Q3`: 0, `Q2 vs Q4`: 0, `Q3 vs Q4`: 0 (**completely disjoint quarterly files**).

| FY | Quarter | Rows | Unique Cases | Min Decision Date | Max Decision Date | H-1B | H-1B1/E-3 | Null County | Suspect Wage | Multi-Worksite (>1) |
| ---: | --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2022 | Q4 | 118,645 | 118,645 | 2022-07-01 | 2022-09-30 | 115,008 | 3,637 | 1 | 35 | 52,719 |
| 2024 | Q4 | 120,897 | 120,897 | 2024-07-01 | 2024-09-30 | 117,339 | 3,558 | 0 | 266 | 52,166 |
| 2026 | Q1 | 82,477 | 82,477 | 2025-10-01 | 2025-12-31 | 79,253 | 3,224 | 0 | 172 | 34,799 |
| 2026 | Q2 | 121,912 | 121,912 | 2026-01-01 | 2026-03-31 | 118,365 | 3,547 | 0 | 168 | 51,784 |
| 2026 | Q3 | 230,263 | 230,263 | 2026-04-01 | 2026-06-30 | 226,600 | 3,663 | 0 | 91 | 88,479 |
| 2026 | Q4 | 119,207 | 119,207 | 2026-07-01 | 2026-09-30 | 115,452 | 3,755 | 0 | 50 | 49,238 |

> **Critical Coverage Caveat:** `FY2022 Q4` and `FY2024 Q4` contain **July 1 – September 30 only** (NOT full fiscal years). Historical LCA volume comparisons in this analysis therefore strictly compare **Q4-to-Q4** (`FY2022 Q4` vs `FY2024 Q4` vs `FY2026 Q4`). Full-year counts are reported **only for FY2026**.

## 3. Mapping Success Rates (Scoped Latest LCAs)

- `soc_code` → `occupations`: **788,665 / 789,763 (99.861%)**
- `(decision_date_wage_year, state, county)` → `geography_crosswalk`: **787,872 / 789,763 (99.761%)**
- Exact `(wage_year, area_code, soc_code)` → `prevailing_wages` (`all_industries`): **772,354 / 789,763 (97.796%)**

Residual non-matches (~0.23% county misses) stem mainly from employers filing legacy New England city/county names (e.g., `BOSTON CITY`, `CAMBRIDGE CITY`, `FAIRFIELD`) after BLS replaced NECTAs with 2020 Census MSAs/planning regions in `2025-26`, plus `MIAMI-DADE (OLD DEF)`. Residual PW misses (~2% of mapped counties) are predominantly ACWIA R&D/Non-R&D specialty SOC codes.

## 4. Taxonomy & Geographic Regime Discontinuities

1. **SOC 2010 → 2018 transition (`2021-22` → `2022-23`):** Eight of our 13 target-domain SOC codes (`15-2051`, `15-1252`, `13-2054`, `15-1221`, `15-1211`, `15-1243`, `15-1251`, `15-1299`) have `0` rows in `2021-22` `prevailing_wages` because they did not exist in 2010 SOC. Multi-occupation growth comparisons therefore anchor cleanly on **`2022-23` → `2026-27`** (5 wage years, uniform 2018 SOC).
2. **Boston NECTA → MSA transition (`2024-25` → `2025-26`):** Boston changed CBSA code from `71650` (*Boston-Cambridge-Nashua, MA-NH*) to `14460` (*Boston-Cambridge-Newton, MA-NH*). The other 11 target MSAs retain identical 5-digit codes across all 6 years; aggregate 11-MSA growth statistics exclude Boston to prevent mixing boundary definitions.
3. **BLS OEWS May 2025 suppression & top-coding:** Suppressed employment (`**`) and unavailable wages (`*`) remain `NULL` with codes preserved in `*_status`; top-coded wages (`#`, ≥ `$115.00/hr` or `$239,200/yr`) remain `NULL` with `#` preserved rather than imputed.
4. **OFLC `Average` column & annual-only rows:** `Average` applies to H-2 programs (excluded from all H-1B thresholds). Annual-only OFLC occupations (~31k–33k rows/yr) are never multiplied by `2,080`.
5. **Secondary worksites absent:** FY2020+ main LCA disclosure files list only the primary worksite; `LCA_Worksites_Appendix` is not in the dataset.
6. **Employer entity resolution:** `employer_name_normalized` strips punctuation/legal suffixes (`INC`, `LLC`, `CORP`, etc.) only — parent-subsidiary affiliates remain separate legal filing entities.
7. **O*NET Education suppression:** `15-1211.00` (*Computer Systems Analysts*) and `15-1221.00` (*Computer & Info Research Scientists*) carry `Recommend Suppress = 'Y'` on the Bachelor's degree category (cat 6) in O*NET 31.1 `Education.xlsx`; partial sums (`1.42%`, `55.43%`) are withheld as `NULL` in `occupation_comparison.csv` rather than reported as misleading totals.

## 5. O*NET 31.1 Job-Title-to-SOC Ambiguity Evidence

Exact case-insensitive matches in `data/raw/onet/31.1/Job Titles.xlsx` demonstrate empirically why job titles must never be forced blindly into a single SOC code:

| Job Title | Distinct O*NET-SOC Matches | Example Matched Occupations |
| --- | ---: | --- |
| `Data Analyst` | 8 | `13-2099.01` (Financial Quantitative Analysts), `15-1243.00` (Database Architects), `15-2041.00` (Statisticians), `15-2051.00` (Data Scientists) ... |
| `Business Analyst` | 3 | `13-1111.00` (Management Analysts), `15-2031.00` (Operations Research Analysts), `15-2051.01` (Business Intelligence Analysts) |
| `Machine Learning Engineer` | 3 | `15-1221.00` (Computer and Information Research Scientists), `15-1299.08` (Computer Systems Engineers/Architects), `15-2051.00` (Data Scientists) |
| `Risk Analyst` | 3 | `13-2054.00` (Financial Risk Specialists), `15-2031.00` (Operations Research Analysts), `19-5011.00` (Occupational Health and Safety Specialists) |
| `Financial Analyst` | 3 | `13-2051.00` (Financial and Investment Analysts), `13-2099.01` (Financial Quantitative Analysts), `15-2041.00` (Statisticians) |
| `Quantitative Analyst` | 1 | `13-2099.01` (Financial Quantitative Analysts) |
| `Software Engineer` | 1 | `15-1252.00` (Software Developers) |

> `Data Scientist` does not appear as an alternate title in `Job Titles.xlsx` because it is the canonical occupation title for `15-2051.00` in `Occupation Data.xlsx`.
