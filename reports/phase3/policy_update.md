# Immigration Policy Update: H-1B Weighted Selection & DOL Prevailing Wage Rule

**Verification Date:** December 18, 2026  
**Scope:** Primary U.S. government sources (`federalregister.gov`, `govinfo.gov`, `uscis.gov`, `flag.dol.gov`, `bls.gov`) verified directly via API and full-text inspection.  
**Repository Integrity Notice:** This memo strictly separates **(1) proposed rules**, **(2) published final rules**, **(3) rules currently in effect**, **(4) future effective rules**, and **(5) rules subject to litigation/injunctions**. Never treat announced or scheduled rules as retroactively applied or assume historical LCA practices match future compliance.

---

## 1. Executive Regulatory Status Table (As of December 18, 2026)

| Policy / Rule | Agency & Citation | Publication Date | Effective Date | Status Category (Dec 18, 2026) | Applies To |
| --- | --- | --- | --- | --- | --- |
| **Improving Wage Protections (NPRM)** | DOL/ETA, `91 FR 15454` (Docket `ETA-2026-0001`, RIN `1205-AC30`) | March 27, 2026 | — | **1. Proposed Rule** *(superseded by Final Rule below)* | H-1B, H-1B1, E-3, PERM (EB-2/EB-3) |
| **Improving Wage Protections (Final Rule)** | DOL/ETA, [`91 FR 82032–82098`](https://www.federalregister.gov/documents/2026/12/11/2026-25225/improving-wage-protections-for-the-temporary-and-permanent-employment-of-certain-foreign-nationals) ([PDF](https://www.govinfo.gov/content/pkg/FR-2026-12-11/pdf/2026-25225.pdf), FR Doc. `2026-25225`) | December 11, 2026 *(filed Dec 10)* | **February 9, 2027** | **2. Published Final Rule & 4. Future Effective Rule** *(NOT yet in effect; prospective only; no injunction entered as of Dec 18, 2026)* | New PWDs & LCAs filed on/after Feb 9, 2027 (H-1B, H-1B1, E-3, PERM) |
| **Weighted Selection Process for Cap-Subject H-1B Petitions** | DHS/USCIS, [`90 FR 60864–60967`](https://www.federalregister.gov/documents/2025/12/29/2025-23853/weighted-selection-process-for-registrants-and-petitioners-seeking-to-file-cap-subject-h-1b) ([PDF](https://www.govinfo.gov/content/pkg/FR-2025-12-29/pdf/2025-23853.pdf), FR Doc. `2025-23853`, Docket `USCIS-2025-0040`, RIN `1615-AD01`) | December 29, 2025 | **February 27, 2026** | **3. Currently In Effect** *(applied to FY 2027 cap; no injunction/vacatur)* | Cap-subject H-1B registrations (65k regular + 20k master's cap) |
| **Current OFLC Wage Tables (`2026-27`)** | DOL/ETA OFLC ([`flag.dol.gov`](https://flag.dol.gov/wage-data/wage-data-downloads)) | July 1, 2026 | July 1, 2026 – June 30, 2027 | **3. Currently In Effect** *(no revised Feb 2027 tables posted yet on FLAG as of Dec 18, 2026)* | Active LCAs/PWDs filed prior to Feb 9, 2027 |
| **\$100,000 Supplemental H-1B Entry Fee Proclamation** | Presidential Proclamations (`90 FR 46027`, Sept 19, 2025; extended Sept 18, 2026 through Sept 21, 2027) | Sept 2025 / Sept 2026 | — | **5. Subject to Litigation — Vacated / Enjoined (NOT Currently Collected)** | Primarily consular/new entry H-1B petitions (not F-1→H-1B COS or extensions) |

---

## 2. DOL Prevailing Wage Final Rule (`91 FR 82032`, FR Doc. `2026-25225`)

### A. Verified Codified Formula vs. Preamble Summary (Critical Methodological Finding)

The preamble of `91 FR 82032` summarizes the four OEWS tiers as shifting to the **34th, 52nd, 70th, and 88th percentiles**. **However, inspection of the actual codified amendment to `20 CFR 656.40(b)(2)(i)(A)–(D)` (`91 FR 82097–82098`) confirms the exact statutory INA § 212(p)(4) computation:**

| Wage Level | Existing Methodology (thru Feb 8, 2027) | Codified New Rule (`20 CFR 656.40(b)(2)(i)`, eff. Feb 9, 2027) | Empirical Implication |
| --- | --- | --- | --- |
| **Level I (Entry)** | ~17th percentile *(mean of lower 1/3)* | **34th percentile (`P34`)** of OEWS distribution | Strictly higher floor across all 126 complete target MSA×SOC cells (**+6.2% to +58.3%**, median **+24.7%**) |
| **Level II (Qualified)** | `L1 + (L4 - L1)/3` *(~34th pct)* | **`Level I + (Level IV - Level I) / 3`** *(equal-dollar step, NOT empirical P52!)* | Because finance/tech wages are right-skewed, statutory L2 exceeds empirical P52 by a median of **7.7%** — and **34%–63%** for `13-2052` Personal Financial Advisors! |
| **Level III (Experienced)** | `L4 - (L4 - L1)/3` *(~50th pct)* | **`Level IV - (Level IV - Level I) / 3`** *(equal-dollar step, NOT empirical P70!)* | Statutory L3 exceeds empirical P70 by a median of **9.8%** (up to **78.9%** for `13-2052`) |
| **Level IV (Fully Competent)** | ~67th percentile *(mean of upper 2/3)* | **88th percentile (`P88`)** of OEWS distribution | Where `P88` exceeds the uppermost OEWS interval (`#`), fallback is **`max(highest OEWS interval, arithmetic mean)`** |

**Important verification against BLS OEWS May 2025:** None of the 16 target SOC codes across our 9 target MSAs contain `#` top-coding in May 2025 OEWS (BLS May 2025 publishes `a_pct90` up to `$972,450` in the processed table). Therefore, both `P34` (bracketed inside `[P25, P50]`) and `P88` (bracketed inside `[P75, P90]`) are estimated by **piecewise linear interpolation strictly inside observed BLS percentile brackets** — zero tail extrapolation. Log-linear sensitivity differs from linear interpolation by only **0.68% median** at `P34` and **0.30% median** at `P88` (both sensitivity columns are preserved in [`reports/phase3/wage_thresholds_existing_vs_new.csv`](wage_thresholds_existing_vs_new.csv)).

### B. What Did *NOT* Change Under `2026-25225`
1. **Wage-level assignment criteria (duties, education, experience, supervision):** **Unchanged.** The DOL did not replace the longstanding November 2009 *Prevailing Wage Determination Policy Guidance* (NPWHC framework). An offered salary alone does **not** automatically justify a lower or higher wage level if job requirements dictate otherwise.
2. **Independent authoritative / private wage surveys:** **Still permitted** under `20 CFR 655.731(a)(2)(ii)(B)–(C)` and `20 CFR 656.40(b)(3), (g)`, using the survey's arithmetic mean (or median if no mean is reported). Major sponsors (e.g., Capital One `57.9%`, Intuit `44.5%`, PayPal `35.7%` in Pool 2A) already rely heavily on Radford/WTW/Mercer surveys.
3. **ACWIA higher-education / affiliated nonprofit research schedules:** Separate statutory treatment under `INA § 212(p)(1)` (`EDC_Export`) remains intact.
4. **Prospective application only:** Certified LCAs, approved PWDs, and pending-to-approved filings submitted **before February 9, 2027** are not retroactively reopened or invalidated.
5. **Revised FLAG tables:** Direct check of [`flag.dol.gov/wage-data/wage-data-downloads`](https://flag.dol.gov/wage-data/wage-data-downloads) on December 18, 2026 confirms **no revised February 2027 wage tables have been published yet**. All new-rule dollar figures in this repository are **clearly labelled estimates**, not official DOL published rates.

### C. Litigation Outlook on `2026-25225`
- **As of December 18, 2026:** No federal court injunction, stay, or vacatur has been entered against `FR Doc. 2026-25225`.
- Because of the 60-day effective window (**Feb 9, 2027**), APA and statutory-authority challenges from employer coalitions/associations are widely anticipated prior to implementation (mirroring litigation over the 2020/2021 prevailing wage rules), so stakeholders must monitor federal court dockets between now and February 9, 2027.

---

## 3. DHS H-1B Weighted Selection Final Rule (`90 FR 60864`, FR Doc. `2025-23853`)

### A. Verified Selection Mechanics (**Currently In Effect** Since February 27, 2026)
- **Weighting Matrix:** Each unique beneficiary receives weighted entries in both the **65,000 regular cap** and the **20,000 U.S. advanced-degree (Master's+) exemption**:
  - **Wage Level IV:** **4 entries**
  - **Wage Level III:** **3 entries**
  - **Wage Level II:** **2 entries**
  - **Wage Level I:** **1 entry**
- **Anti-Gaming "Lowest Common Denominator" Rules:**
  - **Multiple employers:** If two employers register the same unique beneficiary at different levels (e.g., Level III and Level I), the beneficiary is assigned the **lowest** wage level (`Level I = 1 entry`).
  - **Multiple worksites / hybrid / split locations:** Registrants must declare the **lowest equivalent OEWS wage level** across **all** intended work locations. (E.g., hybrid role splitting time between Chicago and San Francisco is weighted at the **lower** SF level!)
  - **Salary ranges:** The lowest wage in the proffered salary range governs the wage level.
  - **Private wage survey / CBA below OEWS Level I:** A registration using a valid non-OEWS prevailing wage source below OEWS Level I must select **Wage Level I (1 entry)**. If using an OEWS-based LCA, an offer below OEWS Level I is **legally ineligible** to file.
- **Post-selection enforcement (`8 CFR 214.2(h)(10)(iii)`):** USCIS may deny a subsequent new or amended petition attempting to downgrade the wage level after selection.
- **Remote work clarification:** DHS explicitly confirmed in `90 FR 60864` that **this rule does not change how DOL defines wages for remote work or split worksites** — `20 CFR 655.731(c)(2)` continues to anchor prevailing wages to the **actual physical area of intended employment**.

### B. Verified FY 2027 Cap Season Timeline & FY 2028 Convergence
Per official [`uscis.gov`](https://www.uscis.gov/) announcements:
- **FY 2027 Initial Registration Window:** **March 4, 2026 (noon ET) – March 19, 2026 (noon ET)**.
- **Selection Notifications:** Issued by **March 31, 2026** (first cycle under `90 FR 60864` weighted selection).
- **Petition Filing Window:** Opened **April 1, 2026**; USCIS announced both the 65,000 regular cap and 20,000 master's cap were reached (no second lottery).
- *(Note on registration volume figures circulating in legal/press summaries: third-party reports cite ~211,600 FY 2027 registrations vs. 343,981 in FY 2026 and lower Level I selection share; because those exact counts were not retrieved from a primary `uscis.gov` statistics PDF in this session, they are treated as secondary context only and NOT used to model individual selection probabilities.)*
- **FY 2028 Cap Season (Expected March 2027):** Official dates have **not yet been announced** by USCIS as of December 18, 2026. If DOL's `2026-25225` rule takes effect as scheduled on **February 9, 2027** (prior to March 2027 registration), **FY 2028 registrants face the compounded impact of BOTH the 4-3-2-1 weighted lottery AND the raised 34th/52nd/70th/88th percentile dollar floors.**

---

## 4. Separate H-1B Fee Proclamation Litigation (`$100,000` Fee)

- **September 19, 2025:** Presidential Proclamation (`90 FR 46027`) imposed a supplemental `$100,000` payment on certain new H-1B petitions (primarily consular processing for beneficiaries outside the U.S., not in-country F-1/OPT changes of status or extensions). Extended on **September 18, 2026** through September 21, 2027.
- **Conflicting Litigation History:**
  - *Chamber of Commerce v. DHS* (D.D.C., Dec 2025): Initially upheld proclamation authority.
  - *State of California v. Mullin* (D. Mass., June 8, 2026): **Vacated and set aside** implementing fee guidance; **First Circuit denied stay** (July 24, 2026).
  - *Global Nurse Force v. Trump* (N.D. Cal., Sept 30, 2026): Issued **preliminary injunction and vacatur** covering both original and extended proclamations.
- **Current Enforcement Status (Dec 18, 2026):** **NOT currently collected by USCIS**, though government appeals remain active.

---

## 5. Primary Government Source URLs

- DOL Final Rule (`91 FR 82032`, FR Doc. `2026-25225`): https://www.federalregister.gov/documents/2026/12/11/2026-25225/improving-wage-protections-for-the-temporary-and-permanent-employment-of-certain-foreign-nationals
- DOL Final Rule PDF (`govinfo.gov`): https://www.govinfo.gov/content/pkg/FR-2026-12-11/pdf/2026-25225.pdf
- DOL OFLC Wage Data Downloads (`flag.dol.gov`): https://flag.dol.gov/wage-data/wage-data-downloads
- DHS Weighted Selection Final Rule (`90 FR 60864`, FR Doc. `2025-23853`): https://www.federalregister.gov/documents/2025/12/29/2025-23853/weighted-selection-process-for-registrants-and-petitioners-seeking-to-file-cap-subject-h-1b
- DHS Final Rule PDF (`govinfo.gov`): https://www.govinfo.gov/content/pkg/FR-2025-12-29/pdf/2025-23853.pdf
- USCIS Portal: https://www.uscis.gov/
- BLS OEWS Program: https://www.bls.gov/oes/tables.htm
