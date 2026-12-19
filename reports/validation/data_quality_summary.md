# Data Quality Summary

Data directory validated: `data/processed`

## 1. Core Processed Tables

| Table | Rows |
| --- | ---: |
| `prevailing_wages.parquet` | 4,610,787 |
| `lca_cases.parquet` | 1,039,920 |
| `occupational_wages.parquet` | 413,527 |
| `occupations.parquet` | 1,145 |
| `geography_crosswalk.parquet` | 26,505 |

## 2. Dataset Coverage & Missing Years / Files

- **OFLC Prevailing Wages**: Continuous coverage for **6 wage years** (`2021-22` through `2026-27`), both `all_industries` (`ALC_Export.csv`) and `acwia_higher_ed` (`EDC_Export.csv`).
  - `2021-22` uses **2010 SOC / OEWS 2019 Hybrid** codes (mapping hybrid `15-2098` wages onto `15-2099` rather than `15-2051`).
  - `2025-26` comes from `OFLC_Wages_2025-26_Updated` (revised effective **August 1, 2025**; adopts 2020 Census MSA delineations and discontinues New England NECTAs).
- **DOL LCA Disclosure Data (IMPORTANT — Q1–Q4 Files Are Disjoint, NOT Cumulative)**:
  - **FY2022–FY2025 are INCOMPLETE fiscal years**: each `*_Q4.xlsx` file contains **Q4 only (`Jul 1 – Sep 30`)**, NOT the full fiscal year! (`FY2023_Q4` and `FY2025_Q4` were present in `~/Downloads` in addition to the initial prompt list.)
  - **FY2026 is COMPLETE**: Q1 (`Oct–Dec 2025`), Q2 (`Jan–Mar 2026`), Q3 (`Apr–Jun 2026`), and Q4 (`Jul–Sep 2026`) have **0 overlapping `case_number`s** across all 6 pairs.
  - **Missing**: FY2022–FY2025 Q1–Q3 workbooks; FY2021 and earlier LCA workbooks; `LCA_Worksites_Appendix` secondary-worksite files (FY2020+ main disclosure files show only primary worksite); PERM disclosures; OFLC Prevailing Wage Determinations (PWD).
  - **Upstream FY2025_Q4 data quirk**: `98,769 / 118,580` rows (**83.3%**) in `LCA_Disclosure_Data_FY2025_Q4.xlsx` have `WORKSITE_COUNTY = NULL` while `WORKSITE_CITY` and `WORKSITE_POSTAL_CODE` remain populated.
- **BLS OEWS**: May 2025 only (`all_data_M_2025.xlsx`). Prior OEWS vintages (2020–2024) are not downloaded.
- **O*NET**: Version 31.1 (December 2026 release, CC BY 4.0).
- **USCIS H-1B Employer Data Hub**: Raw `Employer Information.csv` (FY2022–FY2026, 307,198 rows, UTF-16LE TSV) is staged in `data/raw/uscis_employer_hub/` and hashed in `manifest.csv`; not yet transformed into a core processed table.
- **OPT / STEM OPT (SEVP / ICE)**: Not downloaded yet.

## 3. LCA Per-File Row Counts & Date Ranges

| FY | Quarter | Source File | Rows | Unique Cases | Min Decision Date | Max Decision Date | Null Decision Date | Null Received Date | Null County | H-1B Rows |
| ---: | --- | --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| 2022 | Q4 | `data/raw/lca/fy2022/LCA_Disclosure_Data_FY2022_Q4.xlsx` | 118,645 | 118,645 | 2022-07-01 | 2022-09-30 | 0 | 0 | 1 | 115,008 |
| 2023 | Q4 | `data/raw/lca/fy2023/LCA_Disclosure_Data_FY2023_Q4.xlsx` | 127,939 | 127,939 | 2023-07-01 | 2023-09-30 | 0 | 0 | 0 | 124,376 |
| 2024 | Q4 | `data/raw/lca/fy2024/LCA_Disclosure_Data_FY2024_Q4.xlsx` | 120,897 | 120,897 | 2024-07-01 | 2024-09-30 | 0 | 0 | 0 | 117,339 |
| 2025 | Q4 | `data/raw/lca/fy2025/LCA_Disclosure_Data_FY2025_Q4.xlsx` | 118,580 | 118,580 | 2025-07-01 | 2025-09-30 | 0 | 0 | 98,769 | 114,826 |
| 2026 | Q1 | `data/raw/lca/fy2026/LCA_Disclosure_Data_FY2026_Q1.xlsx` | 82,477 | 82,477 | 2025-10-01 | 2025-12-31 | 0 | 0 | 0 | 79,253 |
| 2026 | Q2 | `data/raw/lca/fy2026/LCA_Disclosure_Data_FY2026_Q2.xlsx` | 121,912 | 121,912 | 2026-01-01 | 2026-03-31 | 0 | 0 | 0 | 118,365 |
| 2026 | Q3 | `data/raw/lca/fy2026/LCA_Disclosure_Data_FY2026_Q3.xlsx` | 230,263 | 230,263 | 2026-04-01 | 2026-06-30 | 0 | 0 | 0 | 226,600 |
| 2026 | Q4 | `data/raw/lca/fy2026/LCA_Disclosure_Data_FY2026_Q4.xlsx` | 119,207 | 119,207 | 2026-07-01 | 2026-09-30 | 0 | 0 | 0 | 115,452 |

## 4. LCA Deduplication & FY2026 Quarter Overlap

- Total disclosure rows retained: **1,039,920**
- Unique `case_number` values: **1,031,219**
- Latest appearance per case (`is_latest_appearance = TRUE`): **1,031,219**
- Non-latest disclosure appearances preserved (status revisions/re-appearances): **8,701**
- Exact duplicate content rows across/within files (`is_duplicate_content_row = TRUE`): **0**
- Cases spanning multiple fiscal years: **8,701**

### FY2026 Pairwise `case_number` Overlap

| Pair | Shared `case_number` Count |
| --- | ---: |
| `Q1_vs_Q2` | 0 |
| `Q1_vs_Q3` | 0 |
| `Q1_vs_Q4` | 0 |
| `Q2_vs_Q3` | 0 |
| `Q2_vs_Q4` | 0 |
| `Q3_vs_Q4` | 0 |

### LCA Visa Class Distribution (All Rows)

| Visa Class | Rows |
| --- | ---: |
| `H-1B` | 1,011,219 |
| `E-3 Australian` | 21,064 |
| `H-1B1 Chile` | 4,536 |
| `H-1B1 Singapore` | 3,101 |

### LCA Case Status Distribution (All Rows)

| Case Status | Rows |
| --- | ---: |
| `CERTIFIED` | 943,148 |
| `CERTIFIED - WITHDRAWN` | 73,996 |
| `WITHDRAWN` | 17,237 |
| `DENIED` | 5,539 |

## 5. LCA Missing Values, Wage Quality & Unrecognized Units

| Check | Count |
| --- | ---: |
| `null_wage_from` | 0 |
| `non_positive_wage_from` | 0 |
| `null_wage_unit` | 0 |
| `unrecognized_wage_unit` | 0 |
| `suspect_wage_from` | 1,021 |
| `suspect_wage_to` | 464 |
| `null_prevailing_wage` | 0 |
| `non_positive_prevailing_wage` | 0 |
| `suspect_prevailing_wage` | 82 |
| `null_reported_pw_wage_level` | 88,094 |
| `unparsed_or_null_soc_code` | 90 |
| `null_employer_name` | 0 |
| `null_worksite_county` | 98,770 |
| `null_worksite_state` | 0 |
| `multi_worksite_applications` | 428,220 |

Unrecognized wage units: **0**

### Top Suspect Offered Wages (Raw Preserved; Annualized Set to NULL)

| Case | FY | Job Title | Wage From | Unit | PW | PW Unit |
| --- | ---: | --- | ---: | --- | ---: | --- |
| `I-200-26097-767658` | 2026 | Lead Scientist | 666667.0 | Month | 20864.09 | Month |
| `I-200-25191-165663` | 2025 | Associate Professor of Clinical | 650000.0 | Bi-Weekly | 115128.0 | Year |
| `I-200-25352-495106` | 2026 | Associate Professor | 575000.0 | Week | 210475.0 | Year |
| `I-200-25183-147691` | 2025 | Physician | 481121.0 | Hour | 239200.0 | Year |
| `I-200-25233-259480` | 2025 | Interventional Cardiologist | 450000.0 | Week | 239200.0 | Year |
| `I-203-24192-187176` | 2024 | Vice President, Capital & Partner Solutions | 450000.0 | Hour | 292427.0 | Year |
| `I-203-25340-462958` | 2026 | PRESIDENT & CEO VOITH HYDRO NA | 440000.0 | Week | 317741.0 | Year |
| `I-200-26002-528686` | 2026 | Critical Care Physician | 425000.0 | Month | 112320.0 | Year |

## 6. OFLC Prevailing Wages Summary

- Duplicate `(wage_series, industry_collection, area_code, soc_code)` keys: **0**
- OFLC -> `geography_crosswalk` match: **4,610,787 / 4,610,787 (100.0%)**
- OFLC -> `occupations` match: **4,584,197 / 4,610,787 (99.423%)**

| Wage Series | Collection | SOC Taxonomy | Rows | Hourly | Annual | High Wage Label | All-Null Wages | Negative Wages |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2021-22 | acwia_higher_ed | 2010_SOC | 307,008 | 269,165 | 27,716 | 0 | 10,127 | 0 |
| 2021-22 | all_industries | 2010_SOC | 437,593 | 405,569 | 31,447 | 0 | 577 | 0 |
| 2022-23 | acwia_higher_ed | 2018_SOC | 322,998 | 278,759 | 28,782 | 0 | 15,457 | 0 |
| 2022-23 | all_industries | 2018_SOC | 451,984 | 418,232 | 33,046 | 0 | 706 | 0 |
| 2023-24 | acwia_higher_ed | 2018_SOC | 322,998 | 277,175 | 28,782 | 525 | 17,041 | 0 |
| 2023-24 | all_industries | 2018_SOC | 451,984 | 417,849 | 33,046 | 5,899 | 1,089 | 0 |
| 2024-25 | acwia_higher_ed | 2018_SOC | 322,998 | 276,619 | 28,782 | 404 | 17,597 | 0 |
| 2024-25 | all_industries | 2018_SOC | 451,984 | 417,993 | 33,046 | 5,594 | 945 | 0 |
| 2025-26 | acwia_higher_ed | 2018_SOC | 321,180 | 275,591 | 28,620 | 392 | 16,969 | 0 |
| 2025-26 | all_industries | 2018_SOC | 449,440 | 415,544 | 32,860 | 5,829 | 1,036 | 0 |
| 2026-27 | acwia_higher_ed | 2018_SOC | 321,180 | 272,842 | 28,620 | 1,651 | 19,718 | 0 |
| 2026-27 | all_industries | 2018_SOC | 449,440 | 415,351 | 32,330 | 5,866 | 1,759 | 0 |

## 7. Cross-Dataset Mapping Success Rates (Latest LCA Appearances)

- LCA `soc_code` -> `occupations`: **1,029,716 / 1,031,219 (99.854%)**
- LCA `(decision_date_wage_year, state, county)` -> `geography_crosswalk` (**all latest**): **931,511 / 1,031,219 (90.331%)**
- LCA `(decision_date_wage_year, state, county)` -> `geography_crosswalk` (**excluding FY2025_Q4**): **913,054 / 915,190 (99.767%)**
- LCA -> `prevailing_wages` (`all_industries`, **all latest**): **912,194 / 1,031,219 (88.458%)**
- LCA -> `prevailing_wages` (`all_industries`, **excluding FY2025_Q4**): **894,018 / 915,190 (97.687%)**
- `geography_crosswalk` 2026-27 areas in BLS OEWS May 2025: **513 / 530 (96.792%)**

### Top Unmatched LCA Counties (Diagnostic)

| State | County | Wage Year | Rows |
| --- | --- | --- | ---: |
| CA | None | 2025-26 | 17,111 |
| TX | None | 2025-26 | 15,856 |
| NY | None | 2025-26 | 7,710 |
| WA | None | 2025-26 | 6,064 |
| NJ | None | 2025-26 | 4,840 |
| NC | None | 2025-26 | 3,998 |
| IL | None | 2025-26 | 3,837 |
| GA | None | 2025-26 | 3,597 |
| FL | None | 2025-26 | 3,311 |
| MA | None | 2025-26 | 3,147 |
| VA | None | 2025-26 | 2,591 |
| PA | None | 2025-26 | 2,451 |

### Top Unmatched Non-Null LCA Counties (Diagnostic)

| State | County | Wage Year | Rows |
| --- | --- | --- | ---: |
| MA | BOSTON CITY | 2025-26 | 568 |
| MA | CAMBRIDGE CITY | 2025-26 | 325 |
| FL | MIAMI-DADE  (OLD DEF) | 2023-24 | 139 |
| CT | NEW HAVEN CITY | 2025-26 | 133 |
| FL | MIAMI-DADE  (OLD DEF) | 2022-23 | 114 |
| CT | FAIRFIELD | 2026-27 | 105 |
| MA | BOSTON CITY | 2026-27 | 103 |
| CT | HARTFORD CITY | 2025-26 | 101 |
| MA | WALTHAM CITY | 2025-26 | 83 |
| GU | UNKOWN NAME | 2024-25 | 77 |
| CT | FAIRFIELD | 2025-26 | 73 |
| GU | UNKOWN NAME | 2023-24 | 63 |

### Top Unmatched LCA SOC Codes (Diagnostic)

| Raw SOC Code | SOC Title | Rows |
| --- | --- | ---: |
| `15-1295.00` | Software Developers, Non R&D | 692 |
| `15-1296.00` | Software Developers, R&D | 263 |
| `15-1217.00` | Computer Systems Analysts, Non R&D | 147 |
| `15-1218.00` | Computer Systems Analysts, R&D | 48 |
| `15-1293.00` | Computer Programmers, Non R&D | 48 |
| `15-1295` | Software Developers, Non R&D | 48 |
| `15-1297.00` | Software Quality Assurance Analysts and Testers, Non R&D | 35 |
| `3021-11-01 00:00:00` | Computer and Information Systems Managers | 29 |
| `15-1296` | Software Developers, R&D | 23 |
| `15-1217` | Computer Systems Analysts, Non R&D | 19 |
| `15-1247.00` | Computer Network Architects, Non R&D | 14 |
| `15-1248.00` | Computer Network Architects, R&D | 11 |

## 8. BLS OEWS May 2025 Suppression & Coverage

- Total rows: **413,527** (`830` distinct detailed SOC codes)
- Suppressed employment (`tot_emp_status` not null): **16,060**
- Mean annual wage unavailable (`*`): **5,073**
- Mean annual wage top-coded (`#`, >= $239,200/yr): **362**
- 90th pct annual wage top-coded (`#`, >= $239,200/yr): **380**
- Annual-only occupations: **16,206** | Hourly-only occupations: **768**

| Area Type | Label | Rows | Distinct Areas |
| ---: | --- | ---: | ---: |
| 1 | national | 177,407 | 1 |
| 2 | state | 36,396 | 51 |
| 3 | territory | 1,012 | 3 |
| 4 | metropolitan | 150,023 | 393 |
| 6 | nonmetropolitan | 48,689 | 137 |

## 9. Detected Schema Changes Across Years

- **OFLC Wage Exports (`ALC_Export.csv`, `EDC_Export.csv`)**: `2021-22` and `2022-23` have 8 columns; `2023-24`–`2026-27` add `Label` (`Annual Wage`, `High Wage`, `No Leveled Wage`, or blank for hourly).
- **OFLC `Geography.csv`**: `2021-22`–`2024-25` have ~4,988–4,991 rows (including New England NECTAs); `2025-26`–`2026-27` drop to 3,275 rows after BLS adopted 2020 Census MSAs and discontinued NECTAs.
- **OFLC `oes_soc_occs.csv`**: `2021-22`–`2023-24` use `soccode, soctitle, socdefinition`; `2024-25`–`2026-27` rename to `soccode, Title, Description`.
- **OFLC `Onet_Occs.csv`**: Present in `2021-22`–`2024-25` (5 cols in 2021-24, 3 cols in 2024-25); removed in `2025-26`–`2026-27` in favor of `Appendix A, Job Zone, and Education.xlsx`.
- **DOL LCA Disclosure Workbooks**: `FY2022_Q4`–`FY2023_Q4` have 96 columns; `FY2024_Q4` adds `EMPLOYER_FEIN` (97 cols); `FY2025_Q4`–`FY2026_Q4` add `LAWFIRM_BUSINESS_FEIN` (98 cols). Sheet names vary (`LCA_Disclosure_Data_FY20XX_Q4`, `Q4`, `Sheet1`).

## 10. Exact SHA-256 Duplicate Files in Raw Storage

No `(1)` duplicate LCA downloads were present in `~/Downloads` at ingestion time. Cross-year identical lookup files redistributed by DOL:

- `8905efbf4f10e38c...`: `data/raw/oflc_wages/2023-24/Wage Year 2023-24 ACWIA Crosswalks.xlsx`, `data/raw/oflc_wages/2024-25/Wage Year 2024-25 ACWIA Crosswalks as of July 2024.xlsx`
- `a9649fff59841443...`: `data/raw/oflc_wages/2024-25/xwalk_plus.csv`, `data/raw/oflc_wages/2025-26/xwalk_plus.csv`
- `ff67ac086e73dc39...`: `data/raw/oflc_wages/2024-25/oes_soc_occs.csv`, `data/raw/oflc_wages/2025-26/oes_soc_occs.csv`, `data/raw/oflc_wages/2026-27/oes_soc_occs.csv`
