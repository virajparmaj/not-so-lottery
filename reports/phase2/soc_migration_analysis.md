# SOC Migration and Job-Title Reclassification Analysis

**Scope:** Certified, latest-appearance, H-1B-only LCAs (`is_h1b = TRUE`, `is_latest_appearance = TRUE`, `case_status_normalized = 'CERTIFIED'`) in the scoped same-quarter comparison (`FY2022 Q4`, `FY2024 Q4`, `FY2026 Q4`), plus `FY2026 Q1–Q4` seasonality checks. `FY2022 Q4` (`2022-07-01` to `2022-09-30`) was the **first quarter after OFLC switched from 2010 SOC to 2018 SOC**, introducing `15-2051` (*Data Scientists*).

---

## Key Finding

**Neither extreme narrative holds:** Phase 1's headline `Q4`-to-`Q4` changes — **Data Scientists (`15-2051`) +137.7%**, **Statisticians (`15-2041`) -51.8%**, and **Operations Research Analysts (`15-2031`) -33.0%** — reflect a **mix of genuine expansion, substantial SOC reclassification/migration into `15-2051`, and genuine employer-level contraction** in parts of `15-2041` and `15-2031`.

---

## 1. Pool-Level Conservation Test (`Q4` vs. `Q4`)

| SOC Code | Occupation | `FY2022 Q4` | `FY2024 Q4` | `FY2026 Q4` | Net Change | % Change |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `15-2051` | Data Scientists | 2,680 | 4,601 | 6,371 | +3,691 | +137.7% |
| `15-1251` | Computer Programmers | 1,233 | 2,425 | 3,629 | +2,396 | +194.3% |
| `15-1299` | Computer Occupations, All Other | 7,414 | 12,283 | 8,034 | +620 | +8.4% |
| `15-1243` | Database Architects | 794 | 833 | 1,335 | +541 | +68.1% |
| `15-1221` | Computer & Info Research Scientists | 480 | 462 | 736 | +256 | +53.3% |
| `13-2051` | Financial & Investment Analysts | 1,015 | 1,121 | 1,263 | +248 | +24.4% |
| `13-2054` | Financial Risk Specialists | 144 | 233 | 225 | +81 | +56.3% |
| `13-1111` | Management Analysts | 939 | 953 | 986 | +47 | +5.0% |
| `15-2099` | Math Science Occupations, All Other | 15 | 18 | 22 | +7 | +46.7% |
| `15-2011` | Actuaries | 84 | 66 | 88 | +4 | +4.8% |
| `15-2021` | Mathematicians | 62 | 38 | 22 | -40 | -64.5% |
| `15-2031` | Operations Research Analysts | 1,587 | 1,538 | 1,064 | -523 | -33.0% |
| `15-1252` | Software Developers | 33,586 | 35,729 | 33,041 | -545 | -1.6% |
| `15-2041` | Statisticians | 1,194 | 941 | 576 | -618 | -51.8% |
| `15-1211` | Computer Systems Analysts | 5,929 | 3,251 | 3,303 | -2,626 | -44.3% |

- Combined **4-SOC analytical cluster** (`15-2051` + `15-2041` + `15-2031` + `15-1221`): **5,941** (`FY2022 Q4`) → **7,542** (`FY2024 Q4`) → **8,747** (`FY2026 Q4`), a **+2,806 (+47.2%) net expansion**.
- Even if **100%** of the combined losses in `15-2041` (`-618`) and `15-2031` (`-523`) had migrated directly into `15-2051`, that would account for **at most 1,141 / 3,691 (30.9%)** of `15-2051`'s gain. The remaining **69.1%+** reflects a combination of net cluster growth and reclassification from engineering/IT/analytics titles previously filed under `15-1252`, `15-1211`, and other codes.

---

## 2. Direct Evidence of Job-Title Reclassification

Share of **identical normalized job titles** assigned to each SOC code in `Q4`:

| Exact Normalized Job Title | `FY` (`Q4`) | `n` | `% 15-2051` (DS) | `% 15-2041` (Stat) | `% 15-2031` (OR) | `% 15-1221` (AI/CS Res.) | `% 15-1252` (SWE) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `DATA SCIENTIST` | 2022 | 379 | **51.2%** | **20.3%** | **11.6%** | 4.5% | 4.2% |
| `DATA SCIENTIST` | 2024 | 427 | **84.1%** | 7.5% | 2.6% | 0.9% | 0.7% |
| `DATA SCIENTIST` | 2026 | 548 | **91.4%** | 4.6% | 1.3% | 0.0% | 0.5% |
| `DATA ENGINEER` | 2022 | 378 | **9.8%** | 3.2% | 0.3% | 0.0% | **44.4%** |
| `DATA ENGINEER` | 2024 | 653 | **26.3%** | 0.6% | 0.8% | 0.0% | 38.7% |
| `DATA ENGINEER` | 2026 | 934 | **41.9%** | 0.4% | 0.5% | 0.0% | **26.6%** |
| `DATA ANALYST` | 2022 | 166 | **32.5%** | 8.4% | 10.2% | 0.6% | 10.2% |
| `DATA ANALYST` | 2026 | 249 | **69.1%** | 0.8% | 5.2% | 0.0% | 2.0% |
| `MACHINE LEARNING ENGINEER` | 2022 | 90 | **4.4%** | 5.6% | 4.4% | 3.3% | **60.0%** |
| `MACHINE LEARNING ENGINEER` | 2026 | 136 | **38.2%** | 0.0% | 0.7% | 4.4% | **50.0%** |
| `BUSINESS ANALYST` | 2022 | 298 | **10.4%** | 0.3% | 5.4% | 0.0% | 6.7% |
| `BUSINESS ANALYST` | 2026 | 364 | **30.8%** | 0.5% | 3.8% | 0.0% | 2.7% |
| `APPLIED SCIENTIST` | 2022 | 14 | **21.4%** | **35.7%** | 0.0% | **35.7%** | 0.0% |
| `APPLIED SCIENTIST` | 2026 | 20 | **45.0%** | **0.0%** | 0.0% | **40.0%** | 5.0% |
| `BUSINESS INTELLIGENCE ANALYST` | 2022 | 96 | 80.2% | 3.1% | 1.0% | 0.0% | 1.0% |
| `BUSINESS INTELLIGENCE ANALYST` | 2026 | 140 | 96.4% | 0.0% | 1.4% | 0.0% | 0.0% |
| `RESEARCH SCIENTIST` | 2022 | 222 | 0.9% | 1.4% | 0.0% | **16.7%** | 0.5% |
| `RESEARCH SCIENTIST` | 2026 | 314 | 1.0% | 0.6% | 0.0% | **31.5%** | 0.0% |
| `BIOSTATISTICIAN` | 2022–26 | 13–17 | 0.0% | **100.0%** | 0.0% | 0.0% | 0.0% |
| `STATISTICIAN` | 2022–26 | 2–15 | 0.0% | **93–100%** | 0.0% | 0.0% | 0.0% |
| `OPERATIONS RESEARCH ANALYST` | 2022–26 | 30–47 | 0.0% | 0.0% | **97.9–100%** | 0.0% | 0.0% |

**Three key mechanisms stand out:**
1. **Delayed adoption of `15-2051` after July 2022:** Nearly half (`48.8%`) of exact `DATA SCIENTIST` filings in `FY2022 Q4` were still coded outside `15-2051` (primarily `15-2041` at `20.3%` and `15-2031` at `11.6%`). By `FY2026 Q4`, **91.4%** consolidated into `15-2051`.
2. **Data Engineering & ML migration into `15-2051`:** The **single largest title-level driver** of `15-2051`'s `+3,691` Q4 gain was **`DATA ENGINEER` (+354 exact title, plus `DATA ENGINEER II` +130, `III` +85, `SENIOR DATA ENGINEER` +47)** — shifting from `44.4%` SWE (`15-1252`) in `FY2022 Q4` to `41.9%` DS (`15-2051`) in `FY2026 Q4`. `MACHINE LEARNING ENGINEER` similarly shifted from `4.4%` to `38.2%` `15-2051`.
3. **Pure titles stayed anchored:** Exact `BIOSTATISTICIAN`, `STATISTICIAN`, and `OPERATIONS RESEARCH ANALYST` titles did **not** migrate into `15-2051` (`0.0%` in all three years).

---

## 3. Within-Employer Panel Test (Same Legal Entity, `FY2022 Q4` → `FY2026 Q4`)

### Notable Switching Employers
- **Amazon.com Services:** `15-2041` `87 → 10` (`-77`), `15-2031` `163 → 4` (`-159`), while **`15-2051` rose `300 → 478` (`+178`)** (plus `15-1252` `1,161 → 1,739`).
- **Amazon Web Services:** `15-2041` `15 → 0`, `15-2031` `78 → 3`, while **`15-2051` rose `39 → 61` (`+22`)**.
- **Capital One Services:** `15-2041` `24 → 0`, `15-2031` `22 → 0`, while **`15-2051` jumped `0 → 70`**.
- **Capital One National Association:** `15-2041` `9 → 0`, `15-2031` `3 → 0`, while **`15-2051` jumped `0 → 87`**.
- **Apple:** `15-2041` `8 → 1`, `15-2031` `27 → 4`, while **`15-2051` rose `17 → 49` (`+32`)**.
- **Uber Technologies:** `15-2041` `13 → 0`, while **`15-2051` jumped `0 → 28`**.
- **EXLService.com:** `15-2041` `11 → 0`, while **`15-2051` jumped `1 → 33`**.

### Non-Switching Contractions (Evidence Against "100% Migration")

| SOC | Employer Cohort (`FY2022 Q4` → `FY2026 Q4`) | Employers | `FY22 Q4` | `FY26 Q4` | Net Change | Same Cohort `Δ 15-2051` |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `15-2041` | Declined **and** grew `15-2051` (likely switchers) | 120 | 506 | 86 | **-420** | +904 |
| `15-2041` | Declined **without** growing `15-2051` | 366 | 585 | 40 | **-545** | -251 |
| `15-2041` | Flat/grew or new `FY2026` entrant | 239 | 103 | 450 | +347 | +323 |
| `15-2031` | Declined **and** grew `15-2051` (likely switchers) | 128 | 756 | 115 | **-641** | +792 |
| `15-2031` | Declined **without** growing `15-2051` | 352 | 546 | 25 | **-521** | -220 |
| `15-2031` | Flat/grew or new `FY2026` entrant | 495 | 285 | 924 | +639 | +505 |

Examples of **non-migration contractions**:
- **Ernst & Young U.S. LLP:** `15-2031` dropped `125 → 10` (`-115`), `15-2051` stayed `0 → 1` (while `13-1111` rose `22 → 65`, `15-1211` fell `244 → 78`, and `15-1252` fell `295 → 172` — overall advisory/consulting filing contraction with partial shift toward `13-1111`).
- **Bank of America N.A.:** `15-2031` fell `22 → 6`, `15-2041` fell `9 → 4`, `15-1252` fell `112 → 79`, `15-2051` only `1 → 3`.
- **Gilead Sciences:** `15-2041` fell `11 → 2`, `15-2051` flat `2 → 2`. **WorldQuant:** `15-2041` `7 → 0`, `15-2051` `0 → 0`. **FedEx Corporate Services:** `15-2041` `17 → 0`, `15-2051` `8 → 0`.

### `15-2051` Cohort Decomposition (`+3,691` Net `Q4` Gain)
- `2,045` employers with neither `15-2051` nor `15-2041/31` in `FY2022 Q4`: **+3,045** DS LCAs (mixture of genuine new demand, newly sponsoring firms, and firms shifting from `15-1252`/`15-1211`).
- `165` pure switchers (no `15-2051` in 2022, had `15-2041/31`): **+536** DS vs. **-375** in `15-2041/31`.
- `263` dual-filing incumbents: **+503** DS vs. **-887** in `15-2041/31`.
- `806` DS-only incumbents: **-393** DS (`1,165 → 772`).

---

## 4. Uncertainty & What This Means for Early-Career Decisions

- **Do not treat `+137.7%` as pure demand boom or `-51.8%` as pure collapse.** A more defensible reading is **+47.2% Q4 expansion across the combined 4-SOC data/stats/OR/AI cluster (`5,941 → 8,747`)**, alongside real contraction at specific traditional `15-2041`/`15-2031` employers (biopharma, EY, BofA).
- **Unresolved uncertainty:** Because `FY2022` and `FY2024` lack `Q1–Q3` filings, seasonal timing changes cannot be ruled out; and without employee IDs or job descriptions, we cannot directly observe whether a given `15-2051` role replaced a former `15-2041` role on the exact same team.
- **Practical takeaway:** When researching employers and salaries, evaluate **the analytical cluster (`15-2051`, `15-2041`, `15-2031`, `15-1221`, and `15-1252` for ML/data engineering)** together rather than anchoring on a single SOC code or job title.
