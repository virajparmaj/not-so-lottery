# Data Sources

Authoritative source catalog and reference repository acknowledgements for `not-so-lottery`.

## 1. Official Source Datasets Imported

All raw source files are stored unmodified under `data/raw/` and hashed in [`data/metadata/manifest.csv`](../data/metadata/manifest.csv) (115 files, 1.17 GB).

| Dataset | Source Organization | Release / Coverage Imported | Raw Path | Official URL |
| --- | --- | --- | --- | --- |
| OFLC Prevailing Wage Data | U.S. DOL (ETA / OFLC) | Wage Years `2021-22` through `2026-27` (`2025-26` uses `OFLC_Wages_2025-26_Updated`, revised effective `2025-08-01`) | `data/raw/oflc_wages/{year}/` | https://flag.dol.gov/wage-data/wage-data-downloads |
| DOL LCA Disclosure Data | U.S. DOL (ETA / OFLC) | `FY2022_Q4`–`FY2025_Q4` (**Q4 only: Jul–Sep**), plus `FY2026_Q1`–`FY2026_Q4` (complete disjoint 4 quarters) | `data/raw/lca/fy{yyyy}/` | https://www.dol.gov/agencies/eta/foreign-labor/performance |
| BLS OEWS | U.S. Bureau of Labor Statistics | May 2025 (`all_data_M_2025.xlsx`) | `data/raw/bls_oews/2025/` | https://www.bls.gov/oes/tables.htm |
| O*NET Database | U.S. DOL / O*NET Resource Center | Release 31.1 (December 2026, CC BY 4.0) | `data/raw/onet/31.1/` | https://www.onetcenter.org/database.html |
| USCIS H-1B Employer Data Hub | USCIS | `Employer Information.csv` (`FY2022`–`FY2026`, 307,198 rows, UTF-16LE TSV — **cataloged in raw only; not yet transformed**) | `data/raw/uscis_employer_hub/` | https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub/h-1b-employer-data-hub-files |

Additional official lookup reference:
- OFLC Wage Search (interactive verification): https://flag.dol.gov/wage-data/wage-search
- OPT / STEM OPT (SEVP / ICE — **not yet downloaded**): https://www.ice.gov/sevis/whats-new#sevpData

## 2. Additional Relevant Downloads Found Locally

When inspecting `~/Downloads` alongside the user's initial list, three additional relevant files were discovered and copied into `data/raw/`:
1. `LCA_Disclosure_Data_FY2023_Q4.xlsx` → `data/raw/lca/fy2023/` (127,939 rows; Q4 only: `2023-07-01` to `2023-09-30`)
2. `LCA_Disclosure_Data_FY2025_Q4.xlsx` → `data/raw/lca/fy2025/` (118,580 rows; Q4 only: `2025-07-01` to `2025-09-30`; 98,769 rows have `WORKSITE_COUNTY = NULL`)
3. `Employer Information.csv` → `data/raw/uscis_employer_hub/` (307,198 rows, `FY2022`–`FY2026` USCIS H-1B petition approval/denial summary)

No `(1)` duplicate LCA downloads were present in `~/Downloads` at ingestion time. Unrelated personal files in `~/Downloads` were ignored.

## 3. Missing / Incomplete Datasets

| Dataset | Status | Why It Matters |
| --- | --- | --- |
| LCA `FY2022`–`FY2025` Q1–Q3 | Missing | Each `*_Q4.xlsx` file covers **Jul 1 – Sep 30 only** (not cumulative). Without Q1–Q3, multi-year volume comparisons against full-year FY2026 are invalid (Q3 alone accounts for ~42% of FY2026 LCAs due to cap-season filings). |
| LCA `FY2021` and earlier | Missing | Needed only if longer pre-2022 historical trends are required. |
| `LCA_Worksites_Appendix` (`FY2020+`) | Missing | Main LCA disclosure files report only the primary worksite (428,220 rows in the imported sample have `total_worksite_locations > 1`). |
| USCIS `Employer Information.csv` transform | Raw only | Needed in a supplementary table to compare **actual H-1B petition approvals/denials** against LCA certifications by employer and fiscal year. |
| BLS OEWS `2020`–`2024` | Missing | Only May 2025 market percentiles are imported; multi-year BLS market wage series requires prior OEWS releases. |
| PERM Disclosure Data | Missing | Needed only when extending research from H-1B sponsorship to green-card sponsorship pipelines. |
| OFLC Prevailing Wage Determinations (PWD) | Missing | Separate from LCA disclosures and OFLC wage-level tables. |
| ICE SEVP OPT / STEM OPT Data | Missing | Required before empirically analyzing OPT / STEM OPT employer pipelines or transitions to H-1B. |

## 4. Reference GitHub Repositories Reviewed

Documentation and methodological notes from the following repositories were reviewed (none were cloned, installed, or introduced as dependencies; because none declare an OSI license in GitHub metadata at inspection time, **no code was copied**):

- [`ian-nason/dol-visas-database`](https://github.com/ian-nason/dol-visas-database) — Informed our Excel date-serial caution, FY2026 disjoint-quarter verification, `is_latest` disclosure-appearance design, and cross-FY `case_number` overlap awareness. (License: none declared.)
- [`rocklion200-spec/oflc-data-explorer`](https://github.com/rocklion200-spec/oflc-data-explorer) — Informed our schema-era detection, suspect wage-unit guarding (preserving raw values while nulling implausible annualized rates), and state/status normalization patterns. (License: none declared.)
- [`Institute-for-Progress/OPT-observatory`](https://github.com/Institute-for-Progress/OPT-observatory) — Noted as the primary methodological reference if SEVIS OPT / STEM OPT microdata is added later (including its documented post-FY2015 employer-period FOIA query limitation). (License: none declared.)
- [`UHQ-Actual/DOL_MCP`](https://github.com/UHQ-Actual/DOL_MCP) — Reviewed scope only (TypeScript MCP server; out of scope for this research-only repository). (License: none declared.)

## 5. Exact Cross-Release Duplicate Files in Raw Storage

SHA-256 hashing across all 115 raw files found **3 exact duplicate groups** where DOL redistributed identical lookup files across wage years. Copies are retained inside each raw release directory so each wage-year snapshot stays complete and unmodified, and duplicates are annotated in `data/metadata/manifest.csv`:

1. `8905efbf4f10e38c...`: `2023-24/Wage Year 2023-24 ACWIA Crosswalks.xlsx` = `2024-25/Wage Year 2024-25 ACWIA Crosswalks as of July 2024.xlsx`
2. `a9649fff59841443...`: `2024-25/xwalk_plus.csv` = `2025-26/xwalk_plus.csv`
3. `ff67ac086e73dc39...`: `2024-25/oes_soc_occs.csv` = `2025-26/oes_soc_occs.csv` = `2026-27/oes_soc_occs.csv`

---

## 6. Primary Government Policy Sources Verified (Phase 3, December 18, 2026)

- **DOL Final Rule (`91 FR 82032–82098`, FR Doc. `2026-25225`, Docket `ETA-2026-0001`, RIN `1205-AC30`):** *Improving Wage Protections for the Temporary and Permanent Employment of Certain Foreign Nationals in the United States*, published Dec 11, 2026, scheduled effective Feb 9, 2027. https://www.federalregister.gov/documents/2026/12/11/2026-25225/improving-wage-protections-for-the-temporary-and-permanent-employment-of-certain-foreign-nationals ([PDF](https://www.govinfo.gov/content/pkg/FR-2026-12-11/pdf/2026-25225.pdf))
- **DOL NPRM (`91 FR 15454`):** Published Mar 27, 2026 (superseded by Final Rule above).
- **DHS/USCIS Final Rule (`90 FR 60864–60967`, FR Doc. `2025-23853`, Docket `USCIS-2025-0040`, RIN `1615-AD01`):** *Weighted Selection Process for Registrants and Petitioners Seeking To File Cap-Subject H-1B Petitions*, published Dec 29, 2025, **in effect since Feb 27, 2026**. https://www.federalregister.gov/documents/2025/12/29/2025-23853/weighted-selection-process-for-registrants-and-petitioners-seeking-to-file-cap-subject-h-1b ([PDF](https://www.govinfo.gov/content/pkg/FR-2025-12-29/pdf/2025-23853.pdf))
- **USCIS H-1B Cap Notices:** https://www.uscis.gov/
- **OFLC Wage Data Downloads:** https://flag.dol.gov/wage-data/wage-data-downloads
- **Live Employer Career Portals & Postings (Phase 3):** Cataloged individually with retrieval dates (`2026-12-18`) and confidence ratings in [`reports/phase3/current_job_opportunities.csv`](../reports/phase3/current_job_opportunities.csv).
