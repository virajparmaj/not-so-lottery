# not-so-lottery

A Python-based **data analysis and research repository** studying U.S. employment opportunities, prevailing wages, OPT, STEM OPT, and H-1B sponsorship for **early-career international professionals (0–3 years of experience)**.

Target domains:
- Quantitative Research, Investment, Portfolio Management & Private Markets (*Pool 1*)
- Credit Risk, Fraud Analytics, Lending, Data Science & Applied ML (*Pool 2*)
- Statistics, Operations Research, Management/Tech Consulting & Core Software Engineering (*Phase 1–2 broad baseline*)

> **Scope note:** This is a research repository, **not** a software application (no frontend, backend, API, dashboard, or MCP server).

---

## Quick Links to Current Research Outputs

Start at [`reports/INDEX.md`](reports/INDEX.md):
- **Phase 3 (Latest, Dec 18, 2026):** [`final_recommendations.md`](reports/phase3/final_recommendations.md) · [`policy_update.md`](reports/phase3/policy_update.md) · [`pool1_quant_investment_analysis.md`](reports/phase3/pool1_quant_investment_analysis.md) · [`pool2_risk_fintech_analysis.md`](reports/phase3/pool2_risk_fintech_analysis.md)
- **Phase 2 (Methodology Audits):** [`revised_findings.md`](reports/phase2/revised_findings.md) · [`soc_migration_analysis.md`](reports/phase2/soc_migration_analysis.md) · [`employer_entity_analysis.md`](reports/phase2/employer_entity_analysis.md) · [`geographic_accuracy_analysis.md`](reports/phase2/geographic_accuracy_analysis.md)
- **Phase 1 (Historical Broad Baseline):** [`initial_findings.md`](reports/phase1/initial_findings.md) *(partially superseded by Phase 2)*
- **Pipeline Validation:** [`data_quality_summary.md`](reports/validation/data_quality_summary.md)

---

## Processed Dataset Inventory

All 5 core analytical tables are stored as ZSTD-compressed Parquet in `data/processed/` (161 MB total; gitignored). Source provenance, SHA-256 hashes, and exact duplicate annotations for all 115 raw files live in [`data/metadata/manifest.csv`](data/metadata/manifest.csv).

| Processed Table | Rows | Size | Coverage |
| --- | ---: | ---: | --- |
| `prevailing_wages.parquet` | 4,610,787 | 74 MB | OFLC Wage Years `2021-22`–`2026-27` (`ALC` all-industries + `EDC` ACWIA higher-ed) |
| `lca_cases.parquet` | 1,039,920 | 72 MB | `FY2022_Q4`–`FY2025_Q4` (**Q4 only!**) + `FY2026_Q1`–`Q4` (**complete disjoint FY2026**) |
| `occupational_wages.parquet` | 413,527 | 14 MB | BLS OEWS **May 2025** (national, state, territory, MSA, nonmetro) |
| `occupations.parquet` | 1,145 | 442 KB | **O*NET 31.1** (Dec 2026) + 129 legacy `2010_SOC` / `2019 Hybrid` codes |
| `geography_crosswalk.parquet` | 26,505 | 198 KB | OFLC `Geography.csv` across `2021-22`–`2026-27` + OEWS 2025 area match |

Additional raw dataset cataloged (not yet transformed into a processed table):
- `data/raw/uscis_employer_hub/Employer Information.csv` — USCIS H-1B Employer Data Hub (`FY2022`–`FY2026`, 307,198 rows, UTF-16LE TSV).

---

## Repository Structure

```text
not-so-lottery/
├── data/
│   ├── raw/                  # Unmodified source files (gitignored, 1.17 GB, 115 files)
│   │   ├── oflc_wages/       # 2021-22 .. 2026-27
│   │   ├── lca/              # fy2022 .. fy2026
│   │   ├── bls_oews/2025/
│   │   ├── onet/31.1/
│   │   └── uscis_employer_hub/
│   ├── processed/            # 5 core Parquet tables (gitignored, 161 MB)
│   └── metadata/manifest.csv # Tracked raw file inventory + SHA-256 hashes (115/115 synced)
├── src/
│   ├── ingest.py             # Pipeline 1: manifest builder + memory-safe fastexcel staging
│   ├── transform.py          # Pipeline 2: DuckDB/Polars builder for 5 core Parquet tables
│   ├── validate.py           # Pipeline 3: automated checks -> reports/validation/
│   ├── phase1_analyze.py     # Phase 1: broad 13-SOC / 12-MSA analysis -> reports/phase1/
│   ├── phase2_analyze.py     # Phase 2: entity consolidation & audits -> reports/phase2/
│   ├── phase3_analyze.py     # Phase 3: thresholds, scenarios, Pool 1/2 -> reports/phase3/
│   └── phase3_score.py       # Phase 3: city scoring & job opportunities -> reports/phase3/
├── notebooks/
│   ├── 01_data_exploration.ipynb   # DuckDB join verification + DS city example
│   └── 02_initial_research.ipynb   # Phase 1 exploratory research notebook
├── reports/
│   ├── INDEX.md              # Master catalog of all outputs and phase status
│   ├── validation/           # data_quality_summary.md, validation_metrics.json
│   ├── phase1/               # initial_findings.md, scoped_data_quality.md, 4 CSVs
│   ├── phase2/               # revised_findings.md, 3 audit reports, 2 CSVs
│   └── phase3/               # policy_update.md, Pool 1/2, final_recommendations.md, 7 CSVs, city_metrics.json
├── docs/
│   ├── DATA_SOURCES.md       # Raw datasets + Phase 3 primary government sources
│   ├── DATA_DICTIONARY.md    # Processed Parquet schemas + reports layout
│   └── METHODOLOGY.md        # Pipeline, deduplication, and Phase 3 estimation rules
├── AGENTS.md
├── requirements.txt
└── .gitignore
```

---

## Setup & Reproduction Commands

Tested on Apple Silicon macOS (8 GB RAM) with Python 3.13.

```bash
# 1. Create virtual environment and install dependencies
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# 2. Sample smoke test (fast verification before full build)
.venv/bin/python src/ingest.py --mode sample --sample-rows 3000
.venv/bin/python src/transform.py --mode sample --sample-rows 10000
.venv/bin/python src/validate.py --mode sample

# 3. Full core pipeline build (~1–2 min on 8 GB RAM)
.venv/bin/python src/ingest.py --mode full
.venv/bin/python src/transform.py --mode full
.venv/bin/python src/validate.py --mode full

# 4. Reproduce research phases (in order)
.venv/bin/python src/phase1_analyze.py
.venv/bin/python src/phase2_analyze.py
.venv/bin/python src/phase3_analyze.py
.venv/bin/python src/phase3_score.py

# 5. Launch Jupyter
.venv/bin/jupyter lab notebooks/
```

See [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md), [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md), [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md), and [`reports/validation/data_quality_summary.md`](reports/validation/data_quality_summary.md) for full details.

---

## Key Research Limitations & Scope Caveats

- **Incomplete FY2022–FY2025 LCA years:** `FY2022_Q4`–`FY2025_Q4` are **Q4-only (`Jul 1 – Sep 30`)**, not cumulative full-year files. Only `FY2026` covers all 4 disjoint quarters (`553,859` rows).
- **FY2025 Q4 upstream missing counties:** `98,769 / 118,580` rows (`83.3%`) in `LCA_Disclosure_Data_FY2025_Q4.xlsx` have `WORKSITE_COUNTY = NULL` (excluded from Phase 1–3 research comparisons).
- **LCA certification ≠ H-1B approval; LCA records ≠ unique employees; base salary excludes bonus/equity/carry.**
- **Reported LCA prevailing wage levels ≠ salary-based H-1B lottery wage levels.**
- **Phase 3 new-rule thresholds are OEWS May 2025 estimates** under `20 CFR 656.40(b)(2)(i)` (`91 FR 82032`, scheduled effective Feb 9, 2027), **not** official published DOL wage tables.
- **Missing companion datasets:** `LCA_Worksites_Appendix`, FY2022–FY2025 Q1–Q3 LCAs, prior BLS OEWS vintages, PERM disclosures, and ICE SEVP OPT/STEM OPT datasets are not yet downloaded.
