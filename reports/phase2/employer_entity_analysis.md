# Employer Entity Consolidation Analysis

**Artifacts produced:**
- [`reports/phase2/employer_entity_mapping.csv`](employer_entity_mapping.csv) — **140** legal filing entities (all Phase 1 Top 100 entities + verified affiliates/rebrands + 4 explicitly excluded lookalikes) with FEIN, HQ city/state, modal immigration law firm, grouping status, and evidence basis.
- [`reports/phase2/consolidated_employer_rankings.csv`](consolidated_employer_rankings.csv) — **Top 50** consolidated corporate groups ranked by `FY2026` certified H-1B LCAs across the 13 target-domain SOC codes.

---

## 1. Consolidation Rules (Strict — Zero Fuzzy Name-Only Merging)

Every multi-entity group was verified using **at least two corroborating signals**:
1. **Identical `employer_fein`** (`FY2024+` disclosure field) — exact legal rebrand or `d/b/a` duplicate.
2. **Verified corporate ownership/acquisition** (publicly documented subsidiary or completed M&A), corroborated by **shared HQ city/state** and/or **shared modal immigration law firm** (`lawfirm_name`).

**Explicitly excluded lookalikes (`excluded_lookalike_not_merged`):**
- `Bean Infosystems LLC` (McKinney, TX), `KI Infosystems LLC` (Chesterfield, MO), `Platinum Infosys Inc` (Irving, TX) — independent staffing firms, **NOT** `Infosys Limited`.
- `IGATE Solutions LLC` (Frisco, TX, missing law firm) — **NOT** merged into `Capgemini America Inc` (Chicago, IL) without corporate-filing proof.
- `The Options Clearing Corporation`, `DTCC`, and `Schweitzer Engineering Laboratories` (substring regex hits only) — **NOT** Amazon.

---

## 2. Major Corrections to Phase 1 Unconsolidated Rankings

| Consolidated Rank | Corporate Group | Entities Grouped | `FY26` Domain LCAs (Consolidated) | Phase 1 Primary Entity Only | Key Consolidation Finding |
| ---: | --- | ---: | ---: | ---: | --- |
| 1 | **Amazon** | 9 | **19,228** | 12,761 (+50.7%) | Combines Retail/Services, Dev Center, AWS, Data Services, Zoox, Audible, Advertising, Annapurna Labs, Twitch. **2,459** DS LCAs (#1). |
| 2 | **Alphabet (Google)** | 3 | **7,714** | 7,389 (+4.4%) | Adds Waymo (`310`) and Verily Health (`15`); all share BAL law firm. |
| 3 | **Microsoft** | 3 | **6,329** | 5,279 (+19.9%) | Adds LinkedIn (`1,028`) and Activision Publishing (`22`). |
| 4 | **Cognizant** | 2 | **5,558** | 5,536 (+0.4%) | Adds Cognizant TriZetto Software Group (`22`). Q4 trend: **-61.6%**. |
| 7 | **Deloitte** | 6 | **3,509** | 3,043 (+15.3%) | Combines Consulting, & Touche, Tax, Services LP, Tohmatsu Services, Transactions & Business Analytics. Q4 trend: **+60.7%**. |
| 11 | **Fidelity Investments** | 7 | **2,422** | 2,144 (+13.0%) | **Reverses Phase 1 trend!** Phase 1 showed `0 → 112` Q4 (`Fidelity Tech Group d/b/a` only). Consolidating all 7 Boston/BAL entities (incl. `FMR LLC` and duplicate `FEIN 20-8636067`) shows **333 (`FY22 Q4`) → 172 (`FY26 Q4`), -48.3%**. |
| 15 | **Goldman Sachs** | 4 | **1,715** | 893 (+92.1%) | **Jumps +13 ranks** (from #28) by combining `& Co. LLC`, `Services LLC`, `Bank USA`, and `Wealth Services`. Q4 trend: **+0.9%**. |
| 16 | **Capital One** | 3 | **1,706** | 1,082 (+57.7%) | Combines `Services LLC`, `National Association`, and **`Discover Products Inc.`** (acquisition closed May 18, 2025; HQ relocated to Richmond, VA; shares Fragomen). **1,024 DS LCAs (#2 overall!)**. |
| 18 | **Accenture** | 2 | **1,519** | 1,490 (+1.9%) | Includes majority-owned JV `Avanade Inc.` (`29`, flagged `joint_venture_majority_owned`). |
| 20 | **Citigroup** | 2 | **1,360** | 1,218 (+11.7%) | Combines `Citibank, N.A.` and `Citigroup Global Markets Inc.`. Q4 trend: **+37.7%**. |
| 22 | **LTM (formerly LTIMindtree)** | 2 | **1,243** | 891 (LTIMindtree) | **Exact same `FEIN 22-3524303`**, Edison NJ; legally renamed to `LTM Limited` effective **March 17, 2026**. *(Pre-merger `FY2022 Q4` note below!)* |
| 23 | **CVS Health** | 3 | **1,166** | ~569 (`CVS Shared`) | Combines `CVS Shared Services`, `Caremark LLC`, and `Aetna Resources` (all Woonsocket, RI; Ogletree). |

*(Additional verified multi-entity groups in `employer_entity_mapping.csv`: **ByteDance + TikTok**, **Morgan Stanley** [4 entities], **Bank of America** [3 entities], **Wells Fargo** [2 entities], **BlackRock** [4 entities], **UnitedHealth Group / Optum** [2 entities], **Visa** [2 entities], **PayPal** [2 entities], **PwC** [2 entities].)*

---

## 3. Historical Pre-Merger Caveat: LTM / LTIMindtree

In `consolidated_employer_rankings.csv`, `LTM (formerly LTIMindtree)` shows `fy22_q4_domain_lcas = 0` only because `FY2022 Q4` predates the late-2022 merger of **Larsen & Toubro Infotech** (`343` certified H-1B LCAs across all SOCs in `FY2022 Q4`, FEIN absent in FY2022 files) and **Mindtree** (`161`). Comparing the combined predecessor total (`504` all-SOC Q4) to `FY2024 Q4` (`550` as `LTIMINDTREE`) and `FY2026 Q4` (`363` as `LTM` + `74` as `LTIMINDTREE` = `437`) indicates a **-13.3% decline**, **not** rapid growth from zero. Because FY2022 lacks FEINs, pre-merger entities are documented here rather than force-merged in the FY2026 table.

---

## 4. Private-Survey Distortion in Phase 1 Employer Wage-Level Shares

Phase 1's `pw_lvl_i_pct` and `pw_lvl_ii_pct` divided only by non-null `reported_pw_wage_level` rows — silently **excluding private wage survey filings** (which have `NULL` level). In Phase 2, we expose `fy26_oews_source_pct` and `fy26_private_survey_pct` explicitly:

- **Heavy private-survey users (FY2026 core-6 SOCs):** `LINKEDIN` (**66.5%**), `APPLE` (**57.8%**), `NVIDIA` (**56.4%**), `CAPITAL ONE SERVICES` (**49.3%**), `GOOGLE` (**40.6%**), `JPMORGAN CHASE` (**38.3%**), `FIDELITY` (**36.8%**), `WAL-MART` (**35.3%**).
- **Zero private-survey use (100% OFLC OEWS):** `Cognizant`, `Infosys`, `TCS`, `Compunnel`, `Accenture`, `Capgemini`, `LTM`, `HCL America`, `Wipro` (**0.0%**).

**Implication:** Unqualified "Level I share" comparisons across employers compare Apple's *remaining 42% OEWS filings* against Infosys's *100% OEWS filings*. Always pair wage-level shares with `fy26_oews_source_pct`.

---

## 5. Limitations & Remaining Uncertainty

- **Unmapped smaller affiliates (<15 FY2026 domain LCAs)** and entities with missing/changed legal names before FY2024 (no FEIN column in `FY2022 Q4`) may still cause minor undercounting (e.g., `JPMorgan Chase Bank, N.A.` or smaller Alphabet/Amazon acquisitions).
- **No USCIS petition approval linkage:** Rankings measure **certified H-1B LCAs** (intent/prerequisite to petition), **not** approved petitions or unique sponsored workers.
