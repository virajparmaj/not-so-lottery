# Reports Index

All research outputs are organized by purpose and phase (CSV and JSON outputs are reproducible from `src/*.py`; `reports/**/*.csv` are tracked in Git per `.gitignore`).

| Folder | Status | Generator Script(s) | Purpose |
| --- | --- | --- | --- |
| [`validation/`](validation/) | **Active (Current)** | `src/validate.py` | Full-pipeline integrity checks across all 5 processed Parquet tables and 115 raw files |
| [`phase1/`](phase1/) | Historical Baseline *(partially superseded by Phase 2)* | `src/phase1_analyze.py` | Broad 13-SOC / 12-MSA exploratory study (`FY2022 Q4`, `FY2024 Q4`, `FY2026 Q1–Q4`) |
| [`phase2/`](phase2/) | **Active (Methodology Audits)** | `src/phase2_analyze.py` | SOC migration, FEIN-verified entity consolidation, multi-worksite & private-survey audits |
| [`phase3/`](phase3/) | **Active (Latest Research)** | `src/phase3_analyze.py`, `src/phase3_score.py` | Quant/Investment vs. Risk/Fintech across 8 markets + Dec 2026 DOL & DHS H-1B rules |

---

## `validation/` — Automated Pipeline Validation
- [`data_quality_summary.md`](validation/data_quality_summary.md) — Full raw-to-processed verification report (115 raw files, 5 Parquet tables).
- [`validation_metrics.json`](validation/validation_metrics.json) — Machine-readable validation summary metrics.

## `phase1/` — Initial Broad Research *(See Phase 2 for corrections)*
- [`initial_findings.md`](phase1/initial_findings.md) — Initial Phase 1 narrative (preserved intact; corrected in `phase2/revised_findings.md`).
- [`scoped_data_quality.md`](phase1/scoped_data_quality.md) — Scoped subset diagnostics *(renamed from `data_quality_report.md` to avoid collision with `validation/data_quality_summary.md`)*.
- [`occupation_comparison.csv`](phase1/occupation_comparison.csv) · [`geographic_comparison.csv`](phase1/geographic_comparison.csv) · [`employer_sponsorship.csv`](phase1/employer_sponsorship.csv) · [`salary_analysis.csv`](phase1/salary_analysis.csv)

## `phase2/` — Audits & Consolidated Corrections
- [`revised_findings.md`](phase2/revised_findings.md) — Corrected Phase 1 conclusions.
- [`soc_migration_analysis.md`](phase2/soc_migration_analysis.md) — `15-2051` Data Scientist reclassification audit (`FY2022 Q4` → `FY2026 Q4`).
- [`employer_entity_analysis.md`](phase2/employer_entity_analysis.md) — Parent/subsidiary/rebrand verification (`Fidelity`, `LTM`, `Capital One + Discover`, `Goldman`, etc.).
- [`geographic_accuracy_analysis.md`](phase2/geographic_accuracy_analysis.md) — Multi-worksite, secondary-entity, private-survey, and `Below L1` forensic audit.
- [`employer_entity_mapping.csv`](phase2/employer_entity_mapping.csv) (140 legal entities) · [`consolidated_employer_rankings.csv`](phase2/consolidated_employer_rankings.csv) (Top 50 groups).

## `phase3/` — Quant/Investment vs. Risk/Fintech & New H-1B Rules *(Dec 18, 2026)*
- **Narrative Reports:** [`policy_update.md`](phase3/policy_update.md) · [`pool1_quant_investment_analysis.md`](phase3/pool1_quant_investment_analysis.md) · [`pool2_risk_fintech_analysis.md`](phase3/pool2_risk_fintech_analysis.md) · [`final_recommendations.md`](phase3/final_recommendations.md)
- **Data Tables:** [`city_comparison.csv`](phase3/city_comparison.csv) · [`occupation_soc_mapping.csv`](phase3/occupation_soc_mapping.csv) · [`wage_thresholds_existing_vs_new.csv`](phase3/wage_thresholds_existing_vs_new.csv) · [`salary_scenario_comparison.csv`](phase3/salary_scenario_comparison.csv) · [`pool1_employer_rankings.csv`](phase3/pool1_employer_rankings.csv) · [`pool2_employer_rankings.csv`](phase3/pool2_employer_rankings.csv) · [`current_job_opportunities.csv`](phase3/current_job_opportunities.csv) · [`city_metrics.json`](phase3/city_metrics.json)
