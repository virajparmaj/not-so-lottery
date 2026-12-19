# Geographic Accuracy, Multi-Worksite & Prevailing-Wage Source Audit

**Scope:** Verified against repository raw directories, `data/metadata/manifest.csv`, and scoped `lca_cases.parquet` (`FY2022 Q4`, `FY2024 Q4`, `FY2026 Q1–Q4`) joined to `prevailing_wages.parquet` (`all_industries` + `acwia_higher_ed`) and `geography_crosswalk.parquet`.

---

## 1. Raw Data Audit: No Worksite Appendix Exists Locally

Inspection of `data/raw/lca/` and `data/metadata/manifest.csv` confirms:
- Only the **8 main disclosure workbooks** exist (`FY2022_Q4`–`FY2026_Q4`).
- **No `LCA_Worksites_Appendix`**, PERM, or PWD files are present in the repository.
- Therefore, **only the primary worksite** (`worksite_city`, `worksite_county`, `worksite_state`, `worksite_postal_code`) is observable for every multi-worksite LCA.

---

## 2. How Large Is the Multiple-Worksite Exposure?

### Overall (`FY2026` Certified H-1B LCAs, `n = 492,941`)

| Worksite Locations on LCA | LCAs | Share of LCAs | `total_worker_positions` | `worksite_workers` (primary) | Secondary Entity (`Yes`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `1` (single worksite) | 290,753 | **59.0%** | 624,468 | 624,498 | 16.3% |
| `2` worksites | 175,635 | **35.6%** | 248,179 | 247,613 | 21.9% |
| `3` worksites | 17,760 | **3.6%** | 43,559 | 43,544 | 24.5% |
| `4+` worksites | 8,793 | **1.8%** | 42,982 | 42,573 | 9.8% |

- **41.0%** of all `FY2026` certified H-1B LCAs (`202,188`) list **2 or more worksites** (comparable across time: `45.3%` in `FY2022 Q4`, `44.1%` in `FY2024 Q4`, `41.6%` in `FY2026 Q4`).
- **Secondary-entity / third-party client placement (`secondary_entity = 'Yes'`)** holds steady at **~20–21%** (`21.3%` `FY22 Q4`, `21.4%` `FY24 Q4`, `20.0%` `FY26 Q4`).
- **HQ ≠ Worksite:** **48.2%** of `FY2026` certified H-1B LCAs list a primary worksite in a **different state** than the employer's HQ (`237,747 / 492,941`).

### By Core Occupation (`FY2026`)

| SOC | Occupation | LCAs | `% Multi-Worksite` | `% Secondary Entity` | `% 2-Locs with HQ = Primary` |
| --- | --- | ---: | ---: | ---: | ---: |
| `13-2054` | Financial Risk Specialists | 1,428 | **57.5%** | 4.3% | 20.9% |
| `15-1252` | Software Developers | 151,275 | **49.2%** | **21.3%** | 15.0% |
| `15-2041` | Statisticians | 2,837 | **48.8%** | 3.0% | 25.0% |
| `15-2031` | Operations Research Analysts | 6,262 | **46.8%** | 5.8% | 17.6% |
| `15-2051` | Data Scientists | 32,923 | **46.3%** | 13.6% | 16.7% |
| `13-1111` | Management Analysts | 6,004 | **34.4%** | 14.8% | 9.8% |

### Two Very Different Reasons LCAs Have 2+ Worksites
1. **Remote/hybrid office + home-office pattern (direct employers):** `Meta Platforms` (**90.2%** multi-ws, **87.7%** exact 2, **0.0%** secondary entity), `JPMorgan Chase` (**88.4%**, **87.7%** exact 2, **0.0%** secondary), `NVIDIA` (**73.8%**, **73.5%** exact 2, **0.0%** secondary), `Microsoft` (**60.6%**, **59.7%** exact 2, **0.0%** secondary), `Google` (**58.0%**, **57.8%** exact 2, **0.0%** secondary), `Fidelity Investments` (**99.7%** multi-ws, **0.0%** secondary). Many secondary sites are likely employee residences in the same MSA or a nearby commuter suburb — *unverified* without the appendix.
2. **Client-site staffing / IT consulting pattern:** `TCS` (**90.5%** secondary entity), `Infosys` (**63.9%** secondary), `Cognizant` (**37.1%** secondary, `0.0%` multi-ws — files separate LCAs per site), `Compunnel` (**98.8%** secondary, `85.8%` multi-ws).

### Impact on the 12-City Geographic Analysis (`FY2026`, 6 Core SOCs)

| MSA | Core-6 LCAs | `% Multi-Worksite` | `% Secondary Entity` | `% Private Survey` | `% HQ Diff. State` |
| --- | ---: | ---: | ---: | ---: | ---: |
| San Francisco-Oakland-Fremont, CA | 13,405 | **57.5%** | 3.6% | **16.1%** | 24.1% |
| New York-Newark-Jersey City, NY-NJ | 20,455 | **56.8%** | 13.0% | 10.2% | 61.5% |
| Boston-Cambridge-Newton, MA-NH | 5,138 | **55.2%** | 8.6% | 12.5% | 50.4% |
| Chicago-Naperville-Elgin, IL-IN | 6,600 | **54.2%** | 19.9% | 10.4% | 57.8% |
| Atlanta-Sandy Springs-Roswell, GA | 7,500 | **50.1%** | **28.9%** | 6.5% | 68.7% |
| Portland-Vancouver-Hillsboro, OR-WA | 862 | **49.7%** | 13.5% | 14.5% | **75.9%** |
| Dallas-Fort Worth-Arlington, TX | 22,089 | **49.2%** | **32.5%** | 7.3% | 67.1% |
| Los Angeles-Long Beach-Anaheim, CA | 3,783 | 43.5% | 12.5% | 7.1% | 38.2% |
| Seattle-Tacoma-Bellevue, WA | 20,318 | 36.3% | 2.2% | **16.4%** | 35.3% |
| Austin-Round Rock-San Marcos, TX | 7,519 | 34.8% | 16.8% | 5.8% | **76.0%** |
| Denver-Aurora-Centennial, CO | 1,320 | 34.5% | 19.8% | 12.5% | 72.2% |
| San Diego-Chula Vista-Carlsbad, CA | 1,578 | 29.0% | 7.7% | 14.1% | 30.5% |

**Interpretation:** City-level **OFLC Level I–IV thresholds and BLS OEWS May 2025 salaries are unaffected** by missing secondary worksites. However, **city-level LCA counts** carry meaningful bias — especially **Dallas (`32.5%` secondary entity)** and **Atlanta (`28.9%` secondary entity)**, where HQ/branch hubs inflate primary-worksite counts, and **SF/NYC/Boston/Chicago (`54%–58%` multi-worksite)**, where workers split time between office and unobserved secondary locations.

---

## 3. Prevailing-Wage Source Audit (`FY2026`, 6 Core SOCs)

| Reported PW Source (`pw_oes_year` vs. `pw_other_source`) | LCAs | Share | Null `reported_pw_wage_level` |
| --- | ---: | ---: | ---: |
| **OFLC / OEWS** (`pw_oes_year` populated) | 172,868 | **86.12%** | 0 |
| **Private Wage Survey** (`pw_other_source = 'SURVEY'`) | 27,636 | **13.77%** | **27,636 (100%)** |
| Collective Bargaining Agreement (`CBA`) | 192 | 0.10% | 192 |
| Missing source | 26 | 0.01% | 26 |
| `DBA` / `SCA` | 7 | <0.01% | 7 |

Top survey publishers: **Willis Towers Watson / Towers Watson** (`8,197` combined), **AON / Radford / Radford McLagan** (`13,176` across naming variants), and **Mercer LLC** (`1,101`).

**Private-survey usage varies dramatically by occupation:**
- High: **Software Developers (`15-1252`, `15.5%`)**, **Data Scientists (`15-2051`, `11.7%`)**, **Computer & Info Research Scientists (`15-1221`, `11.5%`)**, **Financial Risk Specialists (`13-2054`, `9.8%`)**, **Database Architects (`15-1243`, `9.6%`)**.
- Low: **Management Analysts (`13-1111`, `2.1%`)**, **Operations Research Analysts (`15-2031`, `1.3%`)**, **Statisticians (`15-2041`, `1.2%`)**.
- Compensation gap: For `15-1252`, survey-backed LCAs offer a **\$159,222** median vs. **\$141,221** for OEWS-backed LCAs; for `15-2051`, **\$143,592** vs. **\$125,091** (reflecting employer selection — major tech/finance firms rely heavily on Radford/WTW surveys!).

---

## 4. Why 2,767 Level I LCAs Fell Below the `All Industries` Benchmark

Forensic decomposition of **all `2,767`** `FY2026` core-6 certified full-time H-1B LCAs with `reported_pw_wage_level = 'I'` and `wage_from_annualized < all_industries_L1`:

| Explanation | LCAs | Share | `offered < own reported PW` | Median Gap Below `all_industries` L1 |
| --- | ---: | ---: | ---: | ---: |
| **Hourly/annual rounding within 1% of `all_industries` L1** | 2,221 | **80.3%** | **0** | \$0 |
| **Matches `acwia_higher_ed` (`EDC_Export`) L1 (within 1%)** | 298 | **10.8%** | **0** | \$6,864 |
| **Prior OFLC wage-year timing (`pw_oes_year` rollover)** | 194 | **7.0%** | **0** | \$4,418 |
| **Residual** (`pw_oes_year` = `2025-26` or `2026-27`, incl. boundary/county cases) | 54 | **2.0%** | **0** | \$6,407 |
| **Total** | **2,767** | **100.0%** | **0** | — |

**Bottom line:** **ZERO (`0 / 2,767`)** offered below the employer's own Form ETA-9035 reported prevailing wage. Treating offers slightly below `all_industries` Level I as "data errors" or "wage violations" would be statistically wrong — over **98%** are explained cleanly by rounding (`hourly × 2,080` vs. BLS annual), legitimate **ACWIA higher-ed/affiliated-hospital schedules** (e.g., Harvard, Tufts, Brigham and Women's, Mass General, UPenn, CHOP, UMich, USC, Cedars-Sinai), or valid prior wage-year timing!

---

## 5. Additional Geographic Caveats
- **Boston CBSA shift (`2024-25` → `2025-26`):** `71650` (NECTA) → `14460` (2020 Census MSA); historical Boston growth is **not** strictly boundary-constant.
- **`FY2025 Q4` excluded:** Not used in Phase 1 or Phase 2 research tables (and carries 83.3% upstream NULL counties).
- **Cost of living & state/local tax:** Not adjusted here; nominal thresholds and salaries are compared directly in USD.
