# AGENTS.md — Repository Rules & Research Context

## Purpose

This repository is a **Python-based data analysis and research project** studying US employment opportunities, prevailing wages, OPT, STEM OPT, and H-1B sponsorship for **early-career international professionals (0–3 years of experience)**.

Target occupational domains:
- Data Science and Statistics
- Machine Learning and Artificial Intelligence
- Computer Science and Software Engineering
- Business and Data Analytics
- Management and Technology Consulting
- Quantitative Research and Finance
- Fintech, Credit Risk, Fraud and Lending Analytics
- Financial and Investment Research

## Hard Scope Boundaries

- **Research repository only.** Do NOT build a frontend, backend, REST API, web dashboard, MCP server, Docker stack, or unnecessary orchestration infrastructure.
- Prioritize simplicity, statistical correctness, reproducibility, and research usefulness over engineering complexity.
- Never push to GitHub automatically unless explicitly requested.
- Never download additional large datasets or call paid APIs without explicit approval.

## Hardware & Memory Constraints

- Development machine: Apple Silicon macOS with **8 GB RAM**.
- Never load multiple large Excel workbooks (50–125 MB `.xlsx`) into memory simultaneously.
- Read `.xlsx` files one at a time using `fastexcel` (`dtypes="string"`) so Excel date serials and BLS suppression codes (`*`, `**`, `#`, `~`) are never silently corrupted, and release memory (`del`, `gc.collect()`) after each file.
- Use DuckDB with bounded memory (`SET memory_limit = '2GB'`, disk spill enabled) for joins, window functions, aggregations, and Parquet export.

## Dataset Handling Conventions

1. **Preserve raw data unchanged.** Never modify, rename, or delete original source files under `data/raw/` or `~/Downloads/`.
2. **Naming.** Use lowercase directory names and processed Parquet filenames. Preserve original source filenames inside `data/raw/` directories where practical.
3. **Manifest.** Record every raw source file in `data/metadata/manifest.csv` with source URL, release/version, coverage period, file size, SHA-256 hash, row count (where applicable), validation status, and duplicate annotations.
4. **Git exclusions.** Keep `data/raw/`, `data/processed/`, `.duckdb`, `.parquet`, `.xlsx`, `.csv` (except `data/metadata/manifest.csv` and small `reports/**/*.csv`), and `.venv/` out of Git.
5. **Core processed tables only.** Maintain the 5 core analytical tables in `data/processed/`:
   - `prevailing_wages.parquet`
   - `lca_cases.parquet`
   - `occupational_wages.parquet`
   - `occupations.parquet`
   - `geography_crosswalk.parquet`
   Add supplementary tables only when the source data or active research question clearly requires them.
6. **Inspect real schemas before transforming.** Do not assume column names, sheet names, character encodings, or file overlap semantics across years.

## Mandatory Research Integrity Rules

Always uphold these distinctions in code, notebooks, tables, and prose:

- **LCA certification ≠ H-1B petition approval.** LCAs precede USCIS H-1B petitions; certified counts substantially exceed actual approvals.
- **LCA records ≠ unique employees.** One application can cover multiple worker positions (`total_worker_positions`), and one worker may have multiple LCAs (amendments, transfers, extensions, renewals).
- **Historical sponsorship ≠ future sponsorship guarantee.**
- **Reported LCA prevailing wage levels (`reported_pw_wage_level`) ≠ salary-based H-1B lottery wage levels.** Keep policy rules versioned and explicitly separated.
- **Employer headquarters (`employer_city`/`employer_state`) ≠ intended worksite (`worksite_city`/`worksite_state`).**
- **Job title ≠ unique SOC code.** Do not assign SOC codes solely from job titles when responsibilities are ambiguous.
- **Historical wages ≠ current salaries.** Always pair wage figures with their wage year, fiscal year, or BLS OEWS reference period.
- **No fabricated values.** Never invent, interpolate, or extrapolate missing observations or future wage thresholds as official published data.
- **No unmodeled lottery probabilities.** Do not estimate individual H-1B selection probabilities without registration-level evidence and an explicitly documented statistical model.
- **Separate visa classes.** Always distinguish `H-1B` (`is_h1b = TRUE`) from `H-1B1 Chile`, `H-1B1 Singapore`, and `E-3 Australian`.
- **Keep OFLC `Average` separate.** OFLC `average_hourly` / `average_annual` applies to H-2 programs and is NOT a valid H-1B/PERM prevailing wage level.
- **Preserve raw units and flags.** Keep original wage units, suspect-wage flags, and BLS suppression codes (`*`, `**`, `#`, `~`) intact.

## Reproducibility & Pipeline Commands

```bash
# 1. Sample smoke test
.venv/bin/python src/ingest.py --mode sample --sample-rows 3000
.venv/bin/python src/transform.py --mode sample --sample-rows 10000
.venv/bin/python src/validate.py --mode sample

# 2. Full rebuild
.venv/bin/python src/ingest.py --mode full
.venv/bin/python src/transform.py --mode full
.venv/bin/python src/validate.py --mode full
```

## Coding & Documentation Standards

- Prefer simple, readable Python (`pathlib`, `duckdb`, `polars`, `fastexcel`, `pyarrow`, `pandas`).
- Fail loudly on missing core columns, encoding errors, or unexpected schema drift.
- Update `docs/DATA_SOURCES.md`, `docs/DATA_DICTIONARY.md`, `docs/METHODOLOGY.md`, and `reports/validation/data_quality_summary.md` whenever datasets or transformations change.
- Attribute external reference repositories and datasets accurately and respect their licenses (do not copy code from unlicensed repositories).
