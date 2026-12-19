# Data Dictionary

Processed analytical tables live in `data/processed/` (ZSTD-compressed Parquet, 161 MB total).

| Table | Rows | Size | Grain | Primary / Natural Key |
| --- | ---: | ---: | --- | --- |
| `prevailing_wages.parquet` | 4,610,787 | 74 MB | One row per `(wage_series, industry_collection, area_code, soc_code)` | `(wage_series, industry_collection, area_code, soc_code)` (0 duplicates verified) |
| `lca_cases.parquet` | 1,039,920 | 72 MB | One row per disclosed LCA appearance | `(source_file, case_number)` (`is_latest_appearance = TRUE` yields 1,031,219 unique `case_number`s) |
| `occupational_wages.parquet` | 413,527 | 14 MB | One row per BLS OEWS May 2025 `(area_code, naics_code, ownership_code, soc_code, occ_group, industry_group)` | Composite key above (note aggregated broad/3-digit rows appear twice!) |
| `occupations.parquet` | 1,145 | 442 KB | One row per `onet_soc_code` (`1,016` O*NET 31.1 + `129` legacy 2010 SOC / 2019 Hybrid) | `onet_soc_code` (join to 6-digit tables on `soc_code`) |
| `geography_crosswalk.parquet` | 26,505 | 198 KB | One row per `(wage_series, area_code, state_abbr, county_town_name)` | `(wage_series, area_code, state_abbr, county_town_name)` |

---

## 1. `prevailing_wages.parquet`

Official OFLC Level I–IV prevailing wage thresholds across Wage Years `2021-22` through `2026-27`, combining `ALC_Export.csv` (`all_industries`) and `EDC_Export.csv` (`acwia_higher_ed`).

| Column | Type | Description / Units |
| --- | --- | --- |
| `wage_series` | `VARCHAR` | OFLC wage year (`2021-22` .. `2026-27`). Join key to `geography_crosswalk`. |
| `effective_start_date`, `effective_end_date` | `DATE` | Official validity window (`2025-26` starts `2025-08-01` per revised release notes; others start `July 1`). |
| `bls_oews_vintage` | `VARCHAR` | Underlying BLS OEWS survey vintage (`May 2020 (2019 Hybrid)` .. `May 2025`). |
| `soc_taxonomy` | `VARCHAR` | `2010_SOC` for `2021-22`; `2018_SOC` for `2022-23`–`2026-27`. |
| `industry_collection` | `VARCHAR` | `all_industries` (`ALC_Export.csv`, standard employers) or `acwia_higher_ed` (`EDC_Export.csv`, ACWIA-covered higher-ed/research institutions only). |
| `area_code` | `VARCHAR` | BLS/OFLC area code (string, preserves leading zeros). Join key to `geography_crosswalk`. |
| `soc_code` | `VARCHAR` | 6-digit SOC code (`XX-XXXX`). Join key to `occupations`. |
| `geo_level` | `TINYINT` | OFLC geographic wage-source level (`1`–`4`). |
| `wage_label` | `VARCHAR` | Source `Label` column (`2023-24+` only: `Annual Wage`, `High Wage`, `No Leveled Wage`, or `NULL` for normal hourly). |
| `wage_unit_source` | `VARCHAR` | Original unit of source CSV values (`Hour`, `Year`, or `NULL` if all wage columns are null). |
| `unit_detection_method` | `VARCHAR` | `oflc_label`, `oflc_label_blank_hourly`, `value_magnitude_inference`, or `missing_wage_values`. |
| `level1_hourly` .. `level4_hourly` | `DOUBLE` | USD/hour thresholds (populated only when `wage_unit_source = 'Hour'`). |
| `average_hourly` | `DOUBLE` | USD/hour OFLC `Average` wage (**H-2 programs only; NOT a valid H-1B/PERM wage level**). |
| `level1_annual` .. `level4_annual` | `DOUBLE` | USD/year thresholds (`hourly * 2080` when hourly; raw value when `wage_unit_source = 'Year'`). |
| `average_annual` | `DOUBLE` | USD/year OFLC `Average` wage (**H-2 programs only; NOT valid for H-1B/PERM**). |
| `annualization_factor` | `SMALLINT` | `2080` (hourly → annual), `1` (already annual), or `NULL`. |
| `source_file` | `VARCHAR` | Relative raw source CSV path. |

---

## 2. `lca_cases.parquet`

Harmonized DOL ETA Form 9035 Labor Condition Application disclosures from `FY2022_Q4`–`FY2025_Q4` (Q4 only!) and `FY2026_Q1`–`FY2026_Q4` (complete disjoint 4 quarters). Contact PII (attorney/POC addresses, phones, emails) is excluded from the processed table while remaining untouched in `data/raw/`.

| Column(s) | Type | Description / Units |
| --- | --- | --- |
| `case_number` | `VARCHAR` | DOL LCA case identifier. One case may appear across multiple fiscal years if updated/withdrawn later. |
| `case_status`, `case_status_normalized` | `VARCHAR` | Raw and upper-trimmed status (`CERTIFIED`, `CERTIFIED - WITHDRAWN`, `WITHDRAWN`, `DENIED`). **Certified ≠ H-1B approval.** |
| `received_date`, `decision_date`, `original_cert_date`, `begin_date`, `end_date` | `DATE` | Parsed dates (ISO strings from `fastexcel`, with Excel serial fallback). Zero NULL `decision_date`/`received_date` verified. |
| `source_fiscal_year`, `source_quarter` | `SMALLINT`, `VARCHAR` | Disclosure file fiscal year (`2022`–`2026`) and quarter (`Q1`–`Q4`). |
| `decision_date_wage_year` | `VARCHAR` | OFLC wage year active on `decision_date` (`Jul 1 – Jun 30`). Distinct from filer-reported `pw_oes_year`. |
| `case_appearance_count` | `SMALLINT` | Number of disclosure rows sharing `case_number` across imported files. |
| `is_latest_appearance` | `BOOLEAN` | `TRUE` for the most recent appearance of each `case_number` (`decision_date DESC, source_fiscal_year DESC, source_quarter DESC, received_date DESC, source_file DESC`). |
| `is_duplicate_content_row` | `BOOLEAN` | `TRUE` when a row matches an earlier row on core case/worksite/wage fields (0 detected). |
| `visa_class`, `is_h1b` | `VARCHAR`, `BOOLEAN` | Raw class (`H-1B`, `E-3 Australian`, `H-1B1 Chile`, `H-1B1 Singapore`). Always filter `is_h1b = TRUE` for H-1B-only analysis. |
| `job_title`, `job_title_normalized` | `VARCHAR` | Raw and upper/whitespace-collapsed job title. **Title alone ≠ unique SOC.** |
| `soc_code_raw`, `soc_code`, `soc_code_onet_raw`, `soc_title` | `VARCHAR` | Raw SOC, normalized 6-digit `XX-XXXX` join key, optional `.XX` suffix, and raw title. |
| `full_time_position` | `BOOLEAN` | `TRUE` full-time, `FALSE` part-time (2,080-hr annualization applies primarily to full-time offers). |
| `total_worker_positions`, `new_employment`, `continued_employment`, `change_previous_employment`, `new_concurrent_employment`, `change_employer`, `amended_petition` | `INTEGER` | Position counts on the LCA (**not unique employees**; one LCA can request multiple positions). |
| `employer_name`, `employer_name_normalized`, `trade_name_dba`, `employer_fein` | `VARCHAR` | Raw employer name, punctuation/suffix-stripped join helper, DBA name, and FEIN (`FY2024+` only). Normalization does not merge parent/subsidiary entities. |
| `employer_city`, `employer_state`, `employer_postal_code`, `employer_country`, `naics_code` | `VARCHAR` | **Employer HQ location** — may differ from worksite location! |
| `worksite_workers`, `secondary_entity`, `secondary_entity_business_name` | `INTEGER`, `VARCHAR` | Primary-worksite worker count and client/secondary-entity placement flag. |
| `worksite_city`, `worksite_county`, `worksite_county_normalized`, `worksite_state`, `worksite_postal_code`, `total_worksite_locations` | `VARCHAR`, `INTEGER` | **Primary intended worksite only** (`FY2025_Q4` has 98,769 NULL counties!). Secondary worksites require `LCA_Worksites_Appendix`. |
| `wage_rate_of_pay_from`, `wage_rate_of_pay_to`, `wage_unit_of_pay`, `wage_unit_normalized` | `DOUBLE`, `VARCHAR` | Raw offered wage range and raw/standardized unit (`Year`, `Hour`, `Week`, `Bi-Weekly`, `Month`, or `UNRECOGNIZED`). |
| `wage_annualization_factor`, `wage_from_annualized`, `wage_to_annualized` | `SMALLINT`, `DOUBLE` | USD/year using documented factors (`1, 12, 26, 52, 2080`). Set to `NULL` if suspect or unrecognized. |
| `wage_from_suspect_flag`, `wage_to_suspect_flag`, `wage_unit_unrecognized_flag` | `BOOLEAN` | Flags implausible unit/amount pairs (e.g., `$450,000 / Hour`) without modifying raw fields. |
| `prevailing_wage`, `pw_unit_of_pay`, `pw_unit_normalized`, `pw_annualization_factor`, `pw_annualized`, `pw_suspect_flag` | `DOUBLE`, `VARCHAR`, `SMALLINT`, `BOOLEAN` | Employer-reported LCA prevailing wage and annualized equivalent (separate from offered wage and official `prevailing_wages` table). |
| `reported_pw_wage_level` | `VARCHAR` | LCA reported wage level (`I`–`IV` or `NULL`). **NOT the salary-based H-1B lottery wage level.** |
| `pw_oes_year`, `pw_tracking_number`, `pw_other_source`, `pw_other_year`, `pw_survey_publisher`, `pw_survey_name` | `VARCHAR` | Prevailing-wage source provenance (OFLC OEWS year vs. independent survey/CBA). |
| `h_1b_dependent`, `willful_violator`, `support_h1b`, `statutory_basis`, `appendix_a_attached`, `public_disclosure`, `lawfirm_name`, `lawfirm_business_fein`, `source_file` | `VARCHAR` | Compliance flags, law firm (`LAWFIRM_BUSINESS_FEIN` `FY2025+` only), and raw source path. |

---

## 3. `occupational_wages.parquet`

Full BLS OEWS **May 2025** release (`all_data_M_2025.xlsx`, sheet `All May 2025 data`).

| Column(s) | Type | Description / Units |
| --- | --- | --- |
| `release_vintage` | `VARCHAR` | Always `'May 2025'`. |
| `area_code`, `area_title`, `area_type`, `area_type_label`, `primary_state` | `VARCHAR`, `TINYINT` | `area_type`: `1=national`, `2=state`, `3=territory`, `4=metropolitan`, `6=nonmetropolitan`. |
| `naics_code`, `naics_title`, `industry_group`, `ownership_code` | `VARCHAR` | Use `naics_code = '000000'` for cross-industry totals to avoid double-counting! |
| `soc_code`, `occ_title`, `occ_group` | `VARCHAR` | Use `occ_group = 'detailed'` for non-overlapping detailed occupations. |
| `tot_emp`, `tot_emp_status`, `emp_prse`, `jobs_1000`, `loc_quotient`, `pct_total`, `pct_rpt`, `pct_rpt_lt_0_5_flag` | `DOUBLE`, `VARCHAR`, `BOOLEAN` | Employment estimates and precision/concentration stats. `tot_emp_status` preserves `**`; `pct_rpt_lt_0_5_flag` preserves `~` (`<0.5%`). |
| `h_mean`, `a_mean`, `mean_prse`, `h_pct10..90`, `a_pct10..90` | `DOUBLE` | Hourly (USD/hr) and annual (USD/yr) mean and percentile wages (`NULL` when suppressed/top-coded). |
| `*_status` (companion to every numeric wage & `tot_emp` column) | `VARCHAR` | Preserves raw BLS codes: `*` (wage unavailable), `**` (emp unavailable), `#` (top-coded `>= $115.00/hr` or `>= $239,200/yr` — present on 380 rows in May 2025, while other detailed cells publish modeled estimates up to `$946,560`), `~` (`<0.5%`). |
| `annual_only_flag`, `hourly_only_flag` | `BOOLEAN` | `TRUE` when BLS publishes only annual (e.g., teachers, pilots) or only hourly wages. |
| `source_file` | `VARCHAR` | `data/raw/bls_oews/2025/all_data_M_2025.xlsx`. |

---

## 4. `occupations.parquet`

Documented occupation reference table built from **O*NET 31.1** (December 2026), OFLC 2026-27 `Appendix A` / `xwalk_plus.csv`, and legacy OFLC 2021-22 `oes_soc_occs.csv`.

| Column(s) | Type | Description |
| --- | --- | --- |
| `onet_soc_code` | `VARCHAR` | Primary key (`XX-XXXX.XX` for O*NET 31.1; `XX-XXXX` for legacy 2010 SOC supplement rows). |
| `soc_code` | `VARCHAR` | 6-digit SOC code (`XX-XXXX`). Join key to `prevailing_wages`, `lca_cases`, and `occupational_wages`. |
| `title`, `description` | `VARCHAR` | Official occupation title and definition. (When collapsing 6-digit SOC titles, prefer `onet_soc_code = soc_code || '.00'`!) |
| `job_zone`, `job_zone_date`, `job_zone_name` | `TINYINT`, `VARCHAR` | O*NET 31.1 Job Zone (1–5) and metadata. |
| `onet_education_scale`, `onet_modal_education`, `onet_modal_education_pct`, `onet_bachelors_plus_pct` | `VARCHAR`, `DOUBLE` | From O*NET `Education.xlsx` (`RL` preferred; falls back to `RQ` for newer occupations like `15-2051.00`, suppressing only `'Y'` rows). |
| `alternate_titles_count`, `alternate_titles_sample`, `reported_titles_sample` | `INTEGER`, `VARCHAR` | Pipe-delimited samples from O*NET `Job Titles.xlsx` and `Sample of Reported Titles.xlsx`. |
| `core_tasks_count`, `top_core_tasks`, `top_essential_skills`, `hot_tech_software_count`, `hot_tech_software_sample` | `INTEGER`, `VARCHAR` | Top incumbent-rated Core Tasks, IM-rated Essential Skills, and `Hot Technology = 'Y'` software (`Workplace Example`). |
| `oflc_2026_27_education`, `oflc_2026_27_job_zone` | `VARCHAR`, `TINYINT` | OFLC 2026-27 Appendix A education and Job Zone values. |
| `oflc_oes_soc_code`, `oflc_oes_soc_title` | `VARCHAR` | Mapped OES/SOC code from OFLC `xwalk_plus.csv` (captures broad aggregations). |
| `is_onet_detailed`, `soc_taxonomy`, `record_source`, `in_oflc_2026_27_xwalk`, `in_oews_2025`, `release_version`, `source_file`, `mapping_notes` | `BOOLEAN`, `VARCHAR` | Provenance, taxonomy (`2018_SOC` vs. `2010_SOC_or_2019_Hybrid`), and explicit SOC-transition notes (e.g., `15-2051` vs. `15-2099`). |

---

## 5. `geography_crosswalk.parquet`

Unified county/town-to-MSA/nonmetro crosswalk across all 6 OFLC wage years (`2021-22`–`2026-27`), preserving the 2025 New England / 2020 Census regime shift.

| Column | Type | Description |
| --- | --- | --- |
| `wage_series` | `VARCHAR` | OFLC wage year (`2021-22` .. `2026-27`). Always join on `wage_series` because area codes change in `2025-26`! |
| `geo_regime` | `VARCHAR` | `pre_2020_census_necta` (`2021-22`–`2024-25`, ~4,988–4,991 rows/yr) or `2020_census_msa_county` (`2025-26`–`2026-27`, 3,275 rows/yr). |
| `area_code`, `area_name` | `VARCHAR` | OFLC/BLS area code and display name. |
| `state_abbr`, `state_name` | `VARCHAR` | 2-letter USPS code and full state/territory name. |
| `county_town_name`, `county_name_normalized` | `VARCHAR` | Raw county/parish/borough/city/town name and normalized join key (`ST` → `SAINT`, `DU PAGE` → `DUPAGE`, trailing `COUNTY`/`PARISH`/`CITY` stripped). |
| `area_type_oflc` | `VARCHAR` | `metropolitan_or_necta` or `nonmetropolitan`. |
| `in_bls_oews_2025`, `bls_oews_area_title`, `bls_oews_area_type` | `BOOLEAN`, `VARCHAR`, `TINYINT` | Crosswalk match indicator to BLS OEWS May 2025 (`513 / 530` distinct `2026-27` areas match). |
| `source_file` | `VARCHAR` | Raw `Geography.csv` path. |

---

## 6. Key Join Relationships

- `prevailing_wages` ↔ `geography_crosswalk`: `(wage_series, area_code)` (**100.0%** match)
- `lca_cases` → `geography_crosswalk`: `(decision_date_wage_year, worksite_state, worksite_county_normalized)` (**99.77%** excl. `FY2025_Q4`; **90.33%** overall)
- `lca_cases` → `prevailing_wages` (via `geography_crosswalk`): `(decision_date_wage_year, area_code, soc_code)` with `industry_collection = 'all_industries'` (**97.69%** excl. `FY2025_Q4`)
- `lca_cases` / `prevailing_wages` / `occupational_wages` → `occupations`: `soc_code` (filter `soc_taxonomy = '2018_SOC'` for 2022+; deduplicate `onet_soc_code = soc_code || '.00'` for 1-to-1 title joins)
- `geography_crosswalk` (`2025-26` / `2026-27`) → `occupational_wages`: `area_code` (`96.79%` of `2026-27` areas)

---

## 7. Derived Report Outputs (`reports/`)

Organized into `validation/`, `phase1/`, `phase2/`, and `phase3/` — see [`reports/INDEX.md`](../reports/INDEX.md) for the complete catalog, status flags, and generator script mapping.
