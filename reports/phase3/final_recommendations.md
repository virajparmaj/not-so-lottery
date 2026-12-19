# Phase 3 Final Recommendations: Quant/Investment vs. Risk/Fintech US Markets Under New H-1B Rules

**Analysis Date:** December 18, 2026  
**Data Sources:** Existing repository Parquet tables (OFLC `2026-27`, BLS OEWS `May 2025`, DOL LCA `FY2022 Q4` / `FY2024 Q4` / `FY2026 Q1–Q4`, O*NET `31.1`) + live primary government policy verification + verified employer career portals/postings.  
**Supporting Deliverables:** [`policy_update.md`](policy_update.md) · [`pool1_quant_investment_analysis.md`](pool1_quant_investment_analysis.md) · [`pool2_risk_fintech_analysis.md`](pool2_risk_fintech_analysis.md) · [`city_comparison.csv`](city_comparison.csv) · [`occupation_soc_mapping.csv`](occupation_soc_mapping.csv) · [`wage_thresholds_existing_vs_new.csv`](wage_thresholds_existing_vs_new.csv) · [`salary_scenario_comparison.csv`](salary_scenario_comparison.csv) · [`pool1_employer_rankings.csv`](pool1_employer_rankings.csv) · [`pool2_employer_rankings.csv`](pool2_employer_rankings.csv) · [`current_job_opportunities.csv`](current_job_opportunities.csv)

---

## 1. Direct Executive Answer

**For an early-career international professional (0–3 years) facing BOTH the active DHS 4-3-2-1 weighted lottery (`90 FR 60864`, eff. Feb 27, 2026) AND DOL's final prevailing-wage rule (`91 FR 82032`, scheduled eff. Feb 9, 2027):**

| Decision Objective | Winning Market(s) | Why (Evidence-Backed) |
| --- | --- | --- |
| **Best City — Pool 1 (Quant, Investment & Portfolio)** | **SF Bay Area (`89.37`)** for scale & IB/PE/AM breadth; **Chicago (`83.02`)** for **best new-rule wage-level outcome & prop trading** | SF has `585` LCAs (`$175k` med.), **Chicago has `482` LCAs (`$150k` med.) with `80.2%` ≥ Level II and `62.9%` Level III–IV under the new rule** — #1 attainability among all 8 markets! |
| **Best City — Pool 2 (Risk, Fraud, Lending & Applied ML)** | **SF Bay Area (`88.82`)** overall; **Seattle (`67.73`)** for Applied ML/Big Tech breadth; **Chicago (`67.42`)** for **pure Credit Risk / Lending / Cards** | SF dominates Tier 2A (`654`) + Tier 2B (`3,427`). Seattle beats Chicago narrowly ONLY due to Tier 2B Big Tech (`1,421` vs `336`). **Chicago beats Seattle 423 vs 109 on pure Tier 2A risk/lending/cards** and leads attainability (`66.0%` ≥ L2)! |
| **Best Single City Considering BOTH Pools** | **Chicago, IL** *(for early-career `$100k–$150k` wage-level odds + dual-pool depth)* or **SF Bay Area, CA** *(for absolute volume & ceiling pay if earning `$160k+`)* | Chicago is the **only market** where `$120k` clears **Level II** across `13-2051`, `15-2051`, `15-2031`, and `13-2041` under the **new** rule while offering top-2 employer density in **both** Pool 1 and Pool 2A. |
| **Best US-Remote Strategy** | **Pool 2 remote-first fintechs (`Coinbase`, `Affirm`, `Upstart`, `Ramp`, `Mercury`, `Block`)** — **live in Chicago/lower-cost MSA if permitted** | True US-wide remote Pool 1 seats are rare. In Pool 2, **remote worksite arbitrage** turns a `$120k` non-geo-banded offer from **`Below_I` (SF/Seattle)** into **Level II (2× entries) in Chicago**! |
| **Best Occupation-City Combos (New Rule)** | **(1) `13-2099.01` Quant Research in Chicago** (prop shops `$165k–$250k` → L4); **(2) `15-2051` Credit/Risk DS in Chicago** (`$117k+` → L2, `$141k+` → L3); **(3) `13-2051` Investment/IB/PE in Chicago/Denver/SF** (`$112k–$143k` → L2); **(4) `13-2041` Credit Analyst in Chicago/Seattle** (`$77k–$81k` L1, `$105k–$107k` L2) | Avoid `15-2051`/`15-1221` entry offers under `$145k–$189k` in SF/San Jose/Seattle unless private survey applies. Do **not** misuse `13-2099` when duties belong in `15-2051`. |

*(Scoring strictly follows Section 9 weights: 25% early-career availability, 20% historical sponsorship, 20% salary competitiveness, 20% new-rule attainability, 10% employer concentration, 5% geographic flexibility. **Pool 1 and Pool 2 are NEVER forced into one combined ranking** — full breakdown in [`city_comparison.csv`](city_comparison.csv).)*

---

## 2. Policy Implications Summary (Verified Dec 18, 2026)

1. **Both rules converge for FY 2028 (March 2027):** DHS weighted selection (`90 FR 60864`, **in effect**) gives `L1=1, L2=2, L3=3, L4=4` entries. DOL's final rule (`91 FR 82032`, **scheduled effective Feb 9, 2027**, no injunction as of Dec 18, 2026) raises `L1` to `P34`, `L4` to `P88`, and sets statutory **`L2 = L1 + (L4−L1)/3`** and **`L3 = L4 − (L4−L1)/3`**.
2. **Entry-level wage cliff:** Under the new rule, a **`$100,000`** `15-2051` offer becomes **`Below_I` (OEWS-ineligible)** in **6 of 8 primary MSAs** (all except Chicago `$92.9k` and Sacramento `$94.3k`!). A **`$120,000`** `15-2051` offer is **`Below_I`** in **SF (`$144.7k`), San Jose (`$162.4k`), and Seattle (`$128.9k`)**.
3. **Private-survey & multi-worksite rules matter:** Private surveys (Radford/WTW/Mercer) remain lawful (`20 CFR 656.40(b)(3)`), but survey-backed offers below OEWS L1 are forced to **1 entry**. Hybrid split-site roles receive the **lowest equivalent wage level** across all listed worksites.
4. **No `$100,000` fee collection today:** Vacated/enjoined in *California v. Mullin* (1st Cir. denied stay) and *Global Nurse Force v. Trump*, though appeals continue.

---

## 3. Market-by-Market Profiles (All 8 Markets, Both Pools Independently)

*(Official `2026-27` existing vs. **new-rule estimated** annual thresholds for `13-2051` & `15-2051`; all 16 SOCs including hourly rates in [`wage_thresholds_existing_vs_new.csv`](wage_thresholds_existing_vs_new.csv).)*

### Market 1: Chicago, Illinois (`MSA 16980` — incl. Naperville, Elgin, Riverwoods, Evanston, Oak Brook, NW IN)
- **Pool 1 — Score `83.02` (`#2`, High Conf.):** `482` `FY26` LCAs (`153` employers, `19` with ≥5), median base **`$150,000`** (`P25 $116.5k / P75 $195k`). Global prop-trading powerhouse (`IMC` 33 at `$250k`, `Radix` 15, `Optiver` 14 at `$200k`, `Akuna` 14, `Belvedere` 11, `CTC` 11, `DRW` 8, `Sunrise` 7, `Aquatic` 5, `Tower` 4, `DV` 4, plus `Citadel`/`Jump`/`Balyasny`) + clearing/markets (`OCC` 16, `CME` 8) + banks/advisory (`EY` 66, `JPM` 15, `GS` 14, `BofA` 14, `Citi` 8, `Schwab` 5, `William Blair`). **Only `5.0%` Below L1; `80.2%` ≥ L2; `62.9%` L3/L4 under new rule!** *(Watch Q4 `-56.6%` trend.)*
- **Pool 2 — Score `67.42` (`#3` overall / `#2` pure Tier 2A, High Conf.):** `423` Tier 2A + `336` Tier 2B LCAs (`85` 2A employers, `16` ≥5), 2A median **`$131,500`**. Anchored by **`Capital One incl. Discover` (`125` — Riverwoods/Chicago)**, `PayPal` (26), `EY` (25), `Citigroup` (20), `OCC` (18), `GS` (17), `Avant` (16), `CIBC` (13), `TransUnion` (12), `JPM` (12), `Chime` (6), `Synchrony` (6), `Alliant CU` (6), `Milliman` (5). **`66.0%` ≥ L2 under new rule** (#1 among major hubs!). Active postings verified at `Enova`, `Avant`, `TransUnion`, `Capital One`, `Adobe`.
- **Key Thresholds (`Existing → New Est.`):** `13-2051` L1 `$72.1k→$87.4k`, L2 `$92.3k→$112.4k`, L3 `$112.5k→$137.3k`, L4 `$132.7k→$162.3k`. `15-2051` L1 `$76.3k→$92.9k`, L2 `$97.5k→$116.9k`, L3 `$118.7k→$140.8k`, L4 `$139.8k→$164.8k`.

### Market 2: San Francisco Bay Area, California (`MSA 41860` SF-Oakland-Fremont + `MSA 41940` San Jose-Sunnyvale-Santa Clara)
- **Pool 1 — Score `89.37` (`#1`, High Conf.):** `585` `FY26` LCAs (`496` SF-Oakland + `89` San Jose; `217` employers, `19` ≥5), median **`$175,000`** (`Q4 -11.6%`, most resilient major hub!). Top sponsors: `EY` (70), `BlackRock` (40), `JPM` (34), `BofA` (27), `MS` (22), `Wells Fargo` (21), `GS` (19), `Citi` (11), `Dodge & Cox` (10), `Evercore` (9), `Barclays` (8), `Jefferies` (7), `Millennium` (7), `GIC` (6), `MSCI` (6), `Qatalyst` (6), `Lazard` (5), `TPG` (5). New rule: `6.0%` Below L1, `76.5%` ≥ L2.
- **Pool 2 — Score `88.82` (`#1`, High Conf.):** `654` Tier 2A (`312` SF + `342` SJ!) + **`3,427` Tier 2B** LCAs (`103` 2A employers, `20` ≥5), 2A median **`$179,300`**. Unmatched fintech ecosystem: `Intuit` (157), `PayPal` (69), `Visa/CyberSource` (39), `Capital One` (39), `JPM` (37), `EY` (28), `Chime` (23), `LendingClub` (17), `Robinhood` (16), `GEICO` (16), `Stripe` (14), `SoFi` (11), `Wells Fargo` (9), `Affirm` (8), `EarnIn` (8), `Credit Karma` (7), `Gusto` (6), `Plaid` (5). New rule: `13.5%` Below L1 in 2A (**`21.4%` in 2B!**), `59.1%` ≥ L2. Active postings verified at `Atlas` (`$120k–$180k`), `Divine`, `Plaid` (`$162k–$243.6k`).
- **Key Thresholds (`SF-Oakland 41860` / `San Jose 41940` New Est.):** `13-2051` L1 `$109.4k / $130.2k`, L2 `$143.0k / $158.4k`, L3 `$176.7k / $186.6k`, L4 `$210.4k / $214.8k`. `15-2051` L1 **`$144.7k / $162.4k`**, L2 **`$184.6k / $199.7k`**, L3 `$224.6k / $237.0k`, L4 `$264.5k / $274.4k`.

### Market 3: Seattle, Washington (`MSA 42660` — incl. Bellevue, Redmond, Kirkland, Tacoma, Everett)
- **Pool 1 — Score `46.42` (`#6`, High Conf.):** Only `63` true finance/quant Pool 1 LCAs *(after excluding 61 Amazon marketplace tech economists!)*, median **`$115,000`** (`P25 $90k`), `Q4 -35.3%`. Top: `EY` (13), `BlackRock` (11), `Parametric/MS` (5, **`$74.5k` med. — Below L1!**), `Russell Investments` (3), `GS` (2). **Highest Pool 1 Below-L1 exposure (`26.2%`, 16/61)**!
- **Pool 2 — Score `67.73` (`#2` overall, High Conf.):** `109` Tier 2A (`$160k` med., `9.2%` Below L1, `65.1%` ≥ L2) + **`1,421` Tier 2B** (`Amazon` 711, `Meta` 59, `Pinterest` 34, `Expedia` 32 — **`21.9%` Below L1!**). Tier 2A leaders: `JPM` (12), `Stripe` (11), `EY` (8), `T-Mobile` (8), `Remitly` (7), `BlackRock` (7), `GEICO` (6), `Liberty Mutual` (5), `Coinbase` (3), `Affirm` (3). Active hiring: `Brex`, `Remitly` (`$108k–$204k`), `Plaid`.
- **Key Thresholds (`New Est.`):** `13-2051` L1 `$108.2k`, L2 `$130.7k`, L3 `$153.2k`, L4 `$175.7k`. `15-2051` L1 **`$128.9k`**, L2 **`$162.0k`**, L3 `$195.1k`, L4 `$228.2k`.

### Market 4: Denver, Colorado (`MSA 19740` Denver-Aurora-Centennial + `14500` Boulder adjacent ref.)
- **Pool 1 — Score `47.69` (`#4`, Medium Conf.):** `33` `FY26` LCAs (`32` Denver + `1` Boulder), median `$127,995`. Strong niche PE/asset-management anchor: **`Partners Group` (9, Broomfield HQ — structured FAP!)**, `Charles Schwab` (5), `Janus Henderson` (5), `Ares Management` (2), `EY` (2). Only `6.2%` Below L1, `56.2%` ≥ L2.
- **Pool 2 — Score `39.06` (`#6`, Medium Conf.):** `30` Tier 2A (`$119.5k` med., **`26.7%` Below L1!**) + `77` Tier 2B (`31.1%` Below L1). Small distributed offices: `Robinhood` (3), `Visa` (3), `TransUnion` (3), `Schwab` (2), `U.S. Bank` (2), `EY` (2). Zero employers with ≥5 Tier 2A LCAs.
- **Key Thresholds (`Denver 19740` New Est.):** `13-2051` L1 `$90.7k`, L2 `$117.2k`, L3 `$143.7k`, L4 `$170.2k`. `15-2051` L1 `$102.7k`, L2 `$126.7k`, L3 `$150.6k`, L4 `$174.6k`. *(Note: Boulder `14500` `15-1252` new L1 is `$141.9k` vs Denver `$128.7k`.)*

### Market 5: San Diego, California (`MSA 41740` — incl. La Jolla, Carlsbad, Chula Vista, Sorrento Valley)
- **Pool 1 — Score `46.45` (`#5`, Medium Conf.):** `30` `FY26` LCAs, median `$135,500`. Niche private-markets anchor: **`StepStone Group` (6 — La Jolla, First STEP program)**, `EY` (5), `IPG` (3), `Brandes` (2), `Encore Capital` (2). `13.3%` Below L1, `66.7%` ≥ L2.
- **Pool 2 — Score `36.57` (`#7`, Medium Conf.):** `48` Tier 2A (`$102.7k` med.) + `199` Tier 2B (`Amazon` 65, `Qualcomm` 20, `Apple` 7). **MAJOR WARNING:** **`54.2%` (26/48)** of Tier 2A offers fall **Below estimated new-rule L1** — led by `Encore Capital/Midland` (`16` LCAs at `$84.2k` vs `15-2051` new L1 `$106.9k`)! Bright spot: `Intuit` (`15` LCAs, `$148k` med.), `ICW Group` (`5`), `Axos Financial` (active portal, selective).
- **Key Thresholds (`New Est.`):** `13-2051` L1 `$90.3k`, L2 `$116.2k`, L3 `$142.2k`, L4 `$168.1k`. `15-2051` L1 `$106.9k`, L2 `$136.7k`, L3 `$166.5k`, L4 `$196.3k`.

### Market 6: Portland, Oregon (`MSA 38900` — incl. Beaverton, Hillsboro, Lake Oswego, Vancouver/Camas WA)
- **Pool 1 — Score `36.14` (`#7`, Low Conf.):** Only **`7`** `FY26` LCAs (`JPM` 2, `Aginsky` 2, `KeyBanc` 1, `RVK` 1, `D.A. Davidson` 1). `Fisher Investments` (Camas WA) hires locally (`$73.5k–$135k`) but had **0** Pool 1 FY26 LCAs detected. Not a viable standalone Pool 1 target market for sponsorship-seeking grads.
- **Pool 2 — Score `41.32` (`#5`, Medium Conf.):** `11` Tier 2A (`$140k` med.) + `55` Tier 2B (`Intel` 34, `Nike` 2). `First Tech Federal CU` had only 1 Tier 2A LCA. Better pursued via remote roles while living in Portland than local employers.
- **Key Thresholds (`New Est.`):** `13-2051` L1 `$103.6k`, L2 `$137.9k`, L3 `$172.3k`, L4 `$206.7k`. `15-2051` L1 `$109.6k`, L2 `$140.6k`, L3 `$171.7k`, L4 `$202.7k`.

### Market 7: Sacramento, California (`MSA 40900` — incl. Roseville, Folsom, Davis/Yolo, Elk Grove)
- **Pool 1 — Score `21.01` (`#8`, Low Conf.):** Only **`2`** `FY26` LCAs — both `CalPERS`. Current **CalPERS and CalSTRS postings on `calcareers.ca.gov` explicitly state NO visa sponsorship.**
- **Pool 2 — Score `29.71` (`#8`, Low Conf.):** Only **`2`** Tier 2A LCAs (`Varo Bank` `$180k`, `Golden 1 CU` `$212.8k` — senior outliers, NOT entry-level!) + `38` Tier 2B. **Do not target Sacramento for local H-1B sponsorship.** *(Only useful as a **lower-cost California physical base** if working **100% US Remote** for a Bay Area/national fintech without geo-pay cuts — `15-2051` new L1 is `$94.3k` vs `$144.7k` SF / `$162.4k` San Jose!)*
- **Key Thresholds (`New Est.`):** `13-2051` L1 `$90.8k`, L2 `$117.6k`, L3 `$144.5k`, L4 `$171.3k`. `15-2051` L1 `$94.3k`, L2 `$114.8k`, L3 `$135.4k`, L4 `$155.9k`.

### Market 8: US Remote (Physical Worksite Determines Threshold — No National Wage Floor!)
- **Pool 1 — Score `49.57` (`#3`, Low-Med Conf.):** Very few genuinely US-wide remote early-career Pool 1 seats. Multi-state dispersion reflects hybrid hub networks (`EY`, `GS`, `JPM`, `Citi`, `BofA`, `BlackRock`).
- **Pool 2 — Score `63.22` (`#4`, Medium Conf.):** **Viable real market!** Verified remote-first postings/portals at `Coinbase`, `Affirm`, `Upstart`, `Ramp` (`$80k–$155k`), `Slope` (`$100k–$140k`), `Imprint` (`$120k–$150k`), `Mercury`, `Block (Afterpay)`. **Watch state restrictions** (tax nexus, pay transparency, Colorado AI governance) AND **posting-specific sponsorship text**.
- **Wage Rule:** Prevailing wage uses the worker's **actual home-office MSA/county**, NOT HQ or a national average. (`US` national OEWS `May 2025` reference only, *never a legal remote floor*: `13-2051` new L1 `$87.7k` / L2 `$116.7k`; `15-2051` new L1 `$98.1k` / L2 `$130.0k` — see CSV.)

---

## 4. Prioritized Application Action Matrix

1. **Tier 1 — Highest Return on Applications (Sponsor Depth + Wage-Level Odds):**
   - **Pool 1 Chicago:** `IMC`, `Optiver`, `Radix`, `Akuna`, `DRW`, `Belvedere`, `CTC`, `Citadel`, `Jump`, `Balyasny`, `OCC`, `CME`, `JPMorgan`, `Goldman Sachs`, `BofA`, `Citigroup`, `EY Valuation`.
   - **Pool 1 SF Bay Area:** `BlackRock`, `JPMorgan`, `BofA`, `Goldman Sachs`, `Morgan Stanley`, `Wells Fargo`, `Citigroup`, `Dodge & Cox`, `Evercore`, `Barclays`, `Jefferies`, `MSCI`, `EY Valuation`.
   - **Pool 2 Chicago:** `Capital One (incl. Discover)` *(ONLY reqs stating sponsorship!)*, `PayPal`, `Citigroup`, `OCC`, `Avant`, `Enova`, `TransUnion`, `JPMorgan`, `Chime`, `Synchrony`, `EY Risk`.
   - **Pool 2 SF Bay Area:** `Intuit`, `PayPal`, `Visa/CyberSource`, `Capital One`, `JPMorgan`, `Chime`, `Stripe`, `SoFi`, `LendingClub`, `Robinhood`, `Affirm` *(check req)*, `Plaid`, `Upstart`, `Credit Karma`, `GEICO`.
2. **Tier 2 — Targeted Niche / Regional Champions:**
   - **Pool 1:** `Partners Group` & `Janus Henderson` (Denver), `StepStone Group` (San Diego), `BlackRock` (Seattle). *(Approach `Parametric` Seattle cautiously due to `$74.5k` median vs `$108.2k` new L1.)*
   - **Pool 2:** `Stripe`, `Remitly`, `JPMorgan`, `Brex`, `Plaid`, `Coinbase`, `T-Mobile` (Seattle); `Intuit` (San Diego); plus remote-first `Coinbase`, `Affirm`, `Upstart`, `Ramp`, `Mercury`, `Block` *(if authorized to work from a lower-cost MSA)*.
3. **Avoid / Deprioritize for Primary Local H-1B Job Search:**
   - `CalPERS` / `CalSTRS` (Sacramento — explicitly no sponsorship).
   - `Encore Capital / Midland` (San Diego — `$84.2k` median vs `$106.9k` new L1 unless base pay rises ~27%+).
   - Portland (`7` P1 / `11` P2A) and Sacramento (`2` P1 / `2` P2A) local finance markets as primary relocation targets.

---

## 5. Confidence Ratings & Study Limitations
- **High Confidence:** Chicago, SF Bay Area, and Seattle Pool 1/2A LCA volumes, entity consolidations, official `2026-27` OFLC thresholds, codified regulatory formulas (`91 FR 82032`, `90 FR 60864`).
- **Medium Confidence:** Denver and San Diego Pool 1/2A; US Remote Pool 2 (real remote postings verified, but state exclusions & req-level sponsorship shift dynamically); new-rule dollar figures (linear interpolation inside observed May 2025 BLS brackets — ~`0.3%–0.7%` median sensitivity vs log-linear, **not official DOL published tables**).
- **Low / Low-Medium Confidence:** Portland Pool 1 (`n=7`), Sacramento both pools (`n=2` each), US Remote Pool 1.
- **Key Unobserved Factors:** USCIS petition approval/denial rates, unique headcount, total compensation (bonus/RSU/carry), cost of living / state income taxes (note WA has 0% state income tax vs CA top rates & IL 4.95% flat tax), `LCA_Worksites_Appendix` secondary locations, potential federal litigation against `91 FR 82032` before February 9, 2027, and unmodeled individual H-1B lottery probabilities.
