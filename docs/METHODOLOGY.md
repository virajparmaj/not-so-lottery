# Methodology & Research Safeguards

## 1. Ingestion & Memory Strategy

Because the development machine has **8 GB RAM** and LCA Excel workbooks range from 56 MB to 122 MB, the pipeline avoids loading multiple workbooks simultaneously:

1. `src/ingest.py` reads each `.xlsx` file one at a time using **`fastexcel`** (Rust calamine backend) with **`dtypes="string"`**, writes a compact ZSTD staging Parquet file, and explicitly releases memory (`del`, `gc.collect()`).
   - Reading as strings avoids two known hazards: (a) DuckDB `read_xlsx(all_varchar=true)` returning raw Excel date serial integers (`45931`) that silently cast to `NULL`, and (b) mixed-type inference crashing on BLS suppression symbols (`*`, `**`, `#`, `~`).
2. `src/transform.py` uses **DuckDB** (`SET memory_limit = '2GB'`, disk spill enabled) to harmonize schemas, parse types, apply window functions, join crosswalks, and export ZSTD Parquet files.
3. Temporary staging directories (`_stage/`, `_duckdb_tmp/`) are removed after completion so `data/processed/` holds only the 5 core tables.

## 2. Schema & Encoding Normalization Decisions

- **Legacy OFLC CSV encodings & unescaped quotes:** Five OFLC lookup CSVs use `latin-1` / `cp1252` rather than UTF-8 (`2021-22/Geography.csv`, `2023-24/Geography.csv`, `2021-22/oes_soc_occs.csv`, `2022-23/oes_soc_occs.csv`, `2023-24/oes_soc_occs.csv`). In addition, `2021-22/oes_soc_occs.csv` contains 55 rows with unescaped double quotes inside the final `socdefinition` column. `_read_csv_safe()` decodes strictly (`utf-8-sig` → `cp1252` → `latin-1`) and merges overflow tokens back into the last column without dropping rows.
- **OFLC `ALC_Export` / `EDC_Export` unit detection (critical):** Contrary to casual assumptions, **~31,400–33,000 rows per year** in `ALC_Export.csv` are **annual wages** (teachers, legislators, postsecondary faculty, athletes, pilots), not hourly wages.
  - `2023-24`–`2026-27` provide an explicit `Label` column (`Annual Wage`, `High Wage`, `No Leveled Wage`, or blank for hourly).
  - `2021-22` and `2022-23` omit `Label`, and `High Wage` rows can be either hourly (e.g., anesthesiologists `$184.42/hr`) or annual (e.g., pilots `$229,120/yr`).
  - Verified empirically: zero rows fall between `$600` and `$10,000` in 5 of the 6 wage years (and only 3 high-wage hourly rows appear in `2023-24`, which carries an explicit `Label`). Therefore `wage_unit_source = 'Year'` when `Label = 'Annual Wage'` or `max(Level1..4, Average) >= 1000`, and `'Hour'` otherwise. `unit_detection_method` records which rule fired.
- **OFLC `Average` column:** Retained for completeness (`average_hourly`, `average_annual`) and documented explicitly as an **H-2 program figure**, not a valid H-1B/PERM prevailing wage level.
- **LCA schema drift (`FY2022`–`FY2026`):** `FY2022_Q4`–`FY2023_Q4` contain 96 columns; `FY2024_Q4` adds `EMPLOYER_FEIN` (97); `FY2025_Q4`–`FY2026_Q4` add `LAWFIRM_BUSINESS_FEIN` (98). Sheet names vary (`LCA_Disclosure_Data_FY20XX_Q4`, `Q4`, `Sheet1`). Missing earlier-era columns are filled with `NULL`.
- **O*NET 31.1 renames & null flags:** `Software Skills.xlsx` uses `Workplace Example` (not `Example`); `Education.xlsx` mixes scales `RL` (legacy/refreshed occupations) and `RQ` (newer occupations such as `15-2051.00 Data Scientists`) and stores `NULL` rather than `'N'` in `Recommend Suppress` for non-suppressed rows. We prefer `RL`, fall back to `RQ`, preserve `onet_education_scale`, and filter with `.fill_null("N") != "Y"`.

## 3. Deduplication & Overlap Rules

- **Pairwise quarter overlap verified empirically:** All 6 pairs among `FY2026_Q1`, `Q2`, `Q3`, and `Q4` share **0 `case_number`s**, and each file's `decision_date` spans exactly one disjoint calendar quarter. Likewise, `FY2022_Q4`–`FY2025_Q4` span **Jul 1 – Sep 30 only** (NOT full fiscal years!).
- **No silent row drops:** All `1,039,920` LCA disclosure appearances are retained so status revisions (e.g., `CERTIFIED` in `FY2022 Q4` → `CERTIFIED - WITHDRAWN` in `FY2024 Q4`) remain auditable. `8,701` `case_number`s appear in more than one fiscal year; `0` exact duplicate content rows were found.
- **One-row-per-case flag:** Filter `WHERE is_latest_appearance = TRUE` (yields `1,031,219` unique cases), ordered by `decision_date DESC, source_fiscal_year DESC, source_quarter DESC, received_date DESC, source_file DESC`.
- **Raw duplicate hashes:** SHA-256 verification across all 115 raw files detected 3 cross-year identical OFLC lookup file groups (no `(1)` duplicate LCA downloads remained in `~/Downloads`).

## 4. Annualization Assumptions & Suspect-Wage Guard

Standard full-time conversion factors (`wage_annualization_factor` / `pw_annualization_factor`):
- `Year` / `Annual`: `× 1`
- `Month` / `Monthly`: `× 12`
- `Bi-Weekly` / `Biweekly`: `× 26`
- `Week` / `Weekly`: `× 52`
- `Hour` / `Hourly`: `× 2,080` (40 hrs/week × 52 weeks/year)

Caveats:
1. Hourly annualization assumes full-time year-round employment (`2,080 hrs/yr`); filter `full_time_position = TRUE` when comparing annualized wages across occupations or geographies.
2. **Suspect wage-unit guard:** Raw values and units are **never overwritten**. Annualized fields are set to `NULL` and flagged (`wage_from_suspect_flag`, `wage_to_suspect_flag`, `pw_suspect_flag`) when raw wage `<= 0`, or when unit/amount combinations are implausible (`Hour >= $1,000`, `Week >= $50,000`, `Bi-Weekly >= $100,000`, `Month >= $200,000`, `Year < $1,000`). Across 1,039,920 LCA rows, `1,021` `wage_rate_of_pay_from` values and `82` `prevailing_wage` values are flagged.

## 5. Occupational & Geographic Mapping

- **SOC taxonomy shift (`2021-22` → `2022-23`):** `2021-22` used **2010 SOC** with OEWS 2019 Hybrid wages (mapping hybrid `15-2098` Data Scientists & Math Science estimates onto `15-2099`). `2022-23+` uses **2018 SOC**, where Data Scientists are `15-2051`. Both taxonomies are preserved and tagged in `soc_taxonomy`.
- **Ambiguous titles are never auto-mapped to SOC codes:** Only official `SOC_CODE` values provided on LCA filings (standardized from `XX-XXXX.XX` or `XXXXXX` to `XX-XXXX`) are joined to `occupations`. `90` malformed/unparseable codes (e.g., `3021-11-01 00:00:00`, caused by Excel auto-parsing `11-3021` as a date) are left `NULL` in `soc_code` while preserving `soc_code_raw`.
- **Geographic regime shift (`2024-25` → `2025-26`):** Beginning May 2024 OEWS / Wage Year `2025-26`, BLS adopted 2020 Census MSA delineations and **discontinued New England NECTAs** (`Geography.csv` drops from `4,991` to `3,275` rows). Joins from `prevailing_wages` and `lca_cases` to `geography_crosswalk` **always include `wage_series`**.
- **Conservative county normalization:** Uppercase, strip punctuation and trailing entity suffixes (`COUNTY`, `PARISH`, `BOROUGH`, `CITY`, etc.), normalize `ST ` → `SAINT `, `DU PAGE` → `DUPAGE`, `DE KALB` → `DEKALB`, `LA SALLE` → `LASALLE`, `LA PORTE` → `LAPORTE`. Excluding upstream `FY2025_Q4` null counties (`98,769`), `99.77%` of latest LCAs map to an OFLC area and `97.69%` match an exact `(wage_year, area_code, soc_code)` prevailing wage record. Residual misses are mostly New England legacy city/county filings (`BOSTON CITY`, `CAMBRIDGE CITY`, `FAIRFIELD`) and `MIAMI-DADE (OLD DEF)`.
- **Employer normalization:** `employer_name_normalized` strips punctuation and common trailing legal suffixes (`INC`, `LLC`, `CORP`, etc.) while keeping `employer_name` intact. It does not perform corporate parent/subsidiary entity resolution.

## 6. Research Integrity & Policy Versioning

- **No equation of LCA certifications with H-1B approvals or unique workers.**
- **Policy separation:** `reported_pw_wage_level` reflects the prevailing wage level reported on Form ETA-9035 (I–IV). Any future **salary-based H-1B lottery wage-level** simulation must live in a separate, explicitly versioned policy module (naming rule text, effective date, wage-year baseline, and SOC/MSA mapping) — never conflated with `reported_pw_wage_level` or published as official future thresholds.
- **No fabricated values:** Missing observations, BLS suppression/top-codes (`*`, `**`, `#`, `~`), and missing FY2022–FY2025 Q1–Q3 quarters are left explicitly absent/null.
- **No unmodeled lottery probabilities:** Selection odds cannot be inferred from LCA disclosures alone without registration-level USCIS evidence and a documented statistical model.

---

## 7. Phase 3 Research & New-Rule Estimation Methodology (`src/phase3_analyze.py`, `src/phase3_score.py`)

- **Two non-overlapping employment pools:**
  - **Pool 1 (Quant, Investment & Portfolio):** Finance/investment/quant/prop/PE/PC/advisory-valuation employers and titles. Non-finance tech economists (e.g., Amazon's 61 Seattle `19-3011` marketplace economists) are explicitly excluded.
  - **Pool 2 (Risk, Fraud, Lending, Data Science & Applied ML):** Split strictly into **Tier 2A** (Risk/Fraud/Lending/Underwriting/Model Risk + Finance/Fintech/Payments/Bureau/P&C DS & ML; health insurers/PBMs excluded) and **Tier 2B** (broader non-finance tech DS/Decision Science/OR/Stats/Applied ML only — generic SWE, Data Engineers, and unrelated Business Analysts excluded).
- **Entity consolidation:** Verified corporate mappings (FEIN, HQ, modal law firm, documented M&A) extend Phase 2's [`employer_entity_mapping.csv`](../reports/phase2/employer_entity_mapping.csv) with Phase 3 finance/quant/fintech entities (`Capital One + Discover/DFS`, `Visa + CyberSource`, `IMC + Polar Operations`, `Millennium/MPG Operations`, `UBS + UBS Securities`, `Citadel`, `StepStone`, `Axos`, `Ares`, `PEAK6`, `William Blair`, `Wellington`). Unrelated lookalikes and IT staffing firms are explicitly excluded.
- **New-rule prevailing wage estimation (`20 CFR 656.40(b)(2)(i)`, `91 FR 82032`):** Clearly labelled **estimates** (not official DOL tables) derived from BLS OEWS May 2025 annual percentiles `[P10, P25, P50, P75, P90]`:
  - `Level I = P34` (piecewise linear interpolation inside `[P25, P50]`)
  - `Level IV = P88` (piecewise linear interpolation inside `[P75, P90]`; top-coded fallback `max(top interval, mean)` — 0 target cells top-coded in May 2025)
  - `Level II = L1 + (L4 - L1)/3` and `Level III = L4 - (L4 - L1)/3` (exact codified INA § 212(p)(4) equal-dollar steps; sensitivity columns also report log-linear `P34`/`P88` and direct `P52`/`P70`).
  - Missing MSA cells follow OFLC `geo_level` strictly (`3` = state fallback, `4` = national fallback, `2` = left `NULL`, never fabricated).
- **US Remote rule:** No national prevailing wage threshold exists; `US_NATIONAL_REFERENCE_ONLY` rows are context only, and remote LCAs anchor to the worker's physical worksite MSA/county (with lowest equivalent level governing split/hybrid worksites under `90 FR 60864`).
- **Separate city scoring:** Weighted `0–100` rubrics (`25%` early-career availability, `20%` historical sponsorship, `20%` salary competitiveness, `20%` new-rule attainability, `10%` employer concentration, `5%` geographic flexibility) are computed **separately** for Pool 1 and Pool 2, with tiny-N (`n < 10`) blending against OEWS medians and explicit confidence ratings.
