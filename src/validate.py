"""Validate processed analytical tables and generate data-quality report.

Writes:
  - reports/validation/data_quality_summary.md
  - reports/validation/validation_metrics.json
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
MANIFEST_PATH = REPO_ROOT / "data" / "metadata" / "manifest.csv"
REPORTS_DIR = REPO_ROOT / "reports" / "validation"


def run_validation(data_dir: Path, write_reports: bool = True) -> dict:
    pw_p = (data_dir / "prevailing_wages.parquet").as_posix()
    lca_p = (data_dir / "lca_cases.parquet").as_posix()
    oews_p = (data_dir / "occupational_wages.parquet").as_posix()
    occ_p = (data_dir / "occupations.parquet").as_posix()
    geo_p = (data_dir / "geography_crosswalk.parquet").as_posix()

    con = duckdb.connect()
    con.execute("SET memory_limit = '2GB'")

    metrics: dict = {"data_dir": str(data_dir.relative_to(REPO_ROOT))}

    # 1. Row counts & schema summary
    metrics["table_row_counts"] = {
        "prevailing_wages": con.execute(f"SELECT COUNT(*) FROM '{pw_p}'").fetchall()[0][0],
        "lca_cases": con.execute(f"SELECT COUNT(*) FROM '{lca_p}'").fetchall()[0][0],
        "occupational_wages": con.execute(f"SELECT COUNT(*) FROM '{oews_p}'").fetchall()[0][0],
        "occupations": con.execute(f"SELECT COUNT(*) FROM '{occ_p}'").fetchall()[0][0],
        "geography_crosswalk": con.execute(f"SELECT COUNT(*) FROM '{geo_p}'").fetchall()[0][0],
    }

    # 2. OFLC prevailing wages breakdown & checks
    pw_by_yr = con.execute(f"""
        SELECT wage_series, industry_collection, soc_taxonomy, COUNT(*) AS rows,
               SUM(CASE WHEN wage_unit_source = 'Hour' THEN 1 ELSE 0 END) AS hourly_rows,
               SUM(CASE WHEN wage_unit_source = 'Year' THEN 1 ELSE 0 END) AS annual_rows,
               SUM(CASE WHEN wage_label = 'High Wage' THEN 1 ELSE 0 END) AS high_wage_rows,
               SUM(CASE WHEN level1_annual IS NULL AND average_annual IS NULL THEN 1 ELSE 0 END) AS all_null_wage_rows,
               SUM(CASE WHEN level1_annual < 0 OR average_annual < 0 THEN 1 ELSE 0 END) AS neg_wage_rows
        FROM '{pw_p}'
        GROUP BY 1, 2, 3
        ORDER BY 1, 2
    """).fetchall()
    metrics["prevailing_wages_by_series"] = [
        {
            "wage_series": r[0], "industry_collection": r[1], "soc_taxonomy": r[2],
            "rows": r[3], "hourly_rows": r[4], "annual_rows": r[5],
            "high_wage_rows": r[6], "all_null_wage_rows": r[7], "neg_wage_rows": r[8],
        }
        for r in pw_by_yr
    ]

    # Duplicate check on natural key (wage_series, industry_collection, area_code, soc_code)
    pw_dup_keys = con.execute(f"""
        SELECT COUNT(*) FROM (
            SELECT wage_series, industry_collection, area_code, soc_code, COUNT(*) AS c
            FROM '{pw_p}'
            GROUP BY 1, 2, 3, 4
            HAVING c > 1
        )
    """).fetchall()[0][0]
    metrics["prevailing_wages_duplicate_natural_keys"] = pw_dup_keys

    # Check OFLC -> geography_crosswalk match rate
    pw_geo_match = con.execute(f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN g.area_code IS NOT NULL THEN 1 ELSE 0 END) AS matched
        FROM '{pw_p}' p
        LEFT JOIN (SELECT DISTINCT wage_series, area_code FROM '{geo_p}') g
          ON p.wage_series = g.wage_series AND p.area_code = g.area_code
    """).fetchall()[0]
    metrics["pw_to_geo_match"] = {
        "total": pw_geo_match[0],
        "matched": pw_geo_match[1],
        "rate_pct": round(100.0 * pw_geo_match[1] / pw_geo_match[0], 3) if pw_geo_match[0] else 0,
    }

    # Check OFLC -> occupations match rate
    pw_soc_match = con.execute(f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN o.soc_code IS NOT NULL THEN 1 ELSE 0 END) AS matched
        FROM '{pw_p}' p
        LEFT JOIN (SELECT DISTINCT soc_code FROM '{occ_p}') o
          ON p.soc_code = o.soc_code
    """).fetchall()[0]
    metrics["pw_to_occ_match"] = {
        "total": pw_soc_match[0],
        "matched": pw_soc_match[1],
        "rate_pct": round(100.0 * pw_soc_match[1] / pw_soc_match[0], 3) if pw_soc_match[0] else 0,
    }

    # Check OFLC 2026-27 -> OEWS 2025 area match
    pw26_oews_area = con.execute(f"""
        SELECT
            COUNT(DISTINCT area_code) AS total_areas,
            COUNT(DISTINCT CASE WHEN in_bls_oews_2025 THEN area_code END) AS matched_areas
        FROM '{geo_p}'
        WHERE wage_series = '2026-27'
    """).fetchall()[0]
    metrics["geo_2026_27_to_oews_2025_areas"] = {
        "total_areas": pw26_oews_area[0],
        "matched_areas": pw26_oews_area[1],
        "rate_pct": round(100.0 * pw26_oews_area[1] / pw26_oews_area[0], 3) if pw26_oews_area[0] else 0,
    }

    # 3. LCA checks: per file rows, date ranges, visa classes, statuses
    lca_by_file = con.execute(f"""
        SELECT source_fiscal_year, source_quarter, source_file,
               COUNT(*) AS rows,
               COUNT(DISTINCT case_number) AS unique_cases,
               MIN(decision_date)::VARCHAR AS min_decision_date,
               MAX(decision_date)::VARCHAR AS max_decision_date,
               SUM(CASE WHEN decision_date IS NULL THEN 1 ELSE 0 END) AS null_decision_date,
               SUM(CASE WHEN received_date IS NULL THEN 1 ELSE 0 END) AS null_received_date,
               SUM(CASE WHEN begin_date IS NULL THEN 1 ELSE 0 END) AS null_begin_date,
               SUM(CASE WHEN worksite_county IS NULL THEN 1 ELSE 0 END) AS null_worksite_county,
               SUM(CASE WHEN is_h1b THEN 1 ELSE 0 END) AS h1b_rows
        FROM '{lca_p}'
        GROUP BY 1, 2, 3
        ORDER BY 1, 2
    """).fetchall()
    metrics["lca_by_file"] = [
        {
            "fy": r[0], "quarter": r[1], "source_file": r[2],
            "rows": r[3], "unique_cases": r[4],
            "min_decision_date": r[5], "max_decision_date": r[6],
            "null_decision_date": r[7], "null_received_date": r[8],
            "null_begin_date": r[9], "null_worksite_county": r[10], "h1b_rows": r[11],
        }
        for r in lca_by_file
    ]

    # FY2026 pairwise case_number overlap (checks cumulative vs disjoint!)
    fy26_qs = [r[0] for r in con.execute(f"""
        SELECT DISTINCT source_quarter FROM '{lca_p}'
        WHERE source_fiscal_year = 2026 ORDER BY 1
    """).fetchall()]
    fy26_overlaps = {}
    for i, qa in enumerate(fy26_qs):
        for qb in fy26_qs[i + 1:]:
            ov = con.execute(f"""
                SELECT COUNT(*) FROM (
                    SELECT DISTINCT case_number FROM '{lca_p}'
                    WHERE source_fiscal_year = 2026 AND source_quarter = '{qa}'
                    INTERSECT
                    SELECT DISTINCT case_number FROM '{lca_p}'
                    WHERE source_fiscal_year = 2026 AND source_quarter = '{qb}'
                )
            """).fetchall()[0][0]
            fy26_overlaps[f"{qa}_vs_{qb}"] = ov
    metrics["lca_fy2026_quarter_case_overlap"] = fy26_overlaps

    # Cross-FY case_number overlap
    lca_dups = con.execute(f"""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT case_number) AS unique_case_numbers,
            SUM(CASE WHEN is_latest_appearance THEN 1 ELSE 0 END) AS latest_rows,
            SUM(CASE WHEN is_duplicate_content_row THEN 1 ELSE 0 END) AS duplicate_content_rows,
            (SELECT COUNT(*) FROM (
                SELECT case_number FROM '{lca_p}' GROUP BY 1 HAVING COUNT(DISTINCT source_fiscal_year) > 1
            )) AS cases_spanning_multiple_fys
        FROM '{lca_p}'
    """).fetchall()[0]
    metrics["lca_dedup_summary"] = {
        "total_rows": lca_dups[0],
        "unique_case_numbers": lca_dups[1],
        "latest_rows": lca_dups[2],
        "non_latest_rows": lca_dups[0] - lca_dups[2],
        "duplicate_content_rows": lca_dups[3],
        "cases_spanning_multiple_fys": lca_dups[4],
    }

    # Visa class & case status breakdown
    metrics["lca_visa_classes"] = [
        {"visa_class": r[0], "rows": r[1]}
        for r in con.execute(f"""
            SELECT COALESCE(visa_class, '<NULL>'), COUNT(*) FROM '{lca_p}' GROUP BY 1 ORDER BY 2 DESC
        """).fetchall()
    ]
    metrics["lca_case_statuses"] = [
        {"case_status": r[0], "rows": r[1]}
        for r in con.execute(f"""
            SELECT COALESCE(case_status_normalized, '<NULL>'), COUNT(*) FROM '{lca_p}' GROUP BY 1 ORDER BY 2 DESC
        """).fetchall()
    ]

    # LCA wage quality & missingness
    wq = con.execute(f"""
        SELECT
            SUM(CASE WHEN wage_rate_of_pay_from IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN wage_rate_of_pay_from <= 0 THEN 1 ELSE 0 END),
            SUM(CASE WHEN wage_unit_of_pay IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN wage_unit_unrecognized_flag THEN 1 ELSE 0 END),
            SUM(CASE WHEN wage_from_suspect_flag THEN 1 ELSE 0 END),
            SUM(CASE WHEN wage_to_suspect_flag THEN 1 ELSE 0 END),
            SUM(CASE WHEN prevailing_wage IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN prevailing_wage <= 0 THEN 1 ELSE 0 END),
            SUM(CASE WHEN pw_suspect_flag THEN 1 ELSE 0 END),
            SUM(CASE WHEN reported_pw_wage_level IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN soc_code IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN employer_name IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN worksite_county_normalized IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN worksite_state IS NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN total_worksite_locations > 1 THEN 1 ELSE 0 END)
        FROM '{lca_p}'
    """).fetchall()[0]
    metrics["lca_quality_counts"] = {
        "null_wage_from": wq[0],
        "non_positive_wage_from": wq[1],
        "null_wage_unit": wq[2],
        "unrecognized_wage_unit": wq[3],
        "suspect_wage_from": wq[4],
        "suspect_wage_to": wq[5],
        "null_prevailing_wage": wq[6],
        "non_positive_prevailing_wage": wq[7],
        "suspect_prevailing_wage": wq[8],
        "null_reported_pw_wage_level": wq[9],
        "unparsed_or_null_soc_code": wq[10],
        "null_employer_name": wq[11],
        "null_worksite_county": wq[12],
        "null_worksite_state": wq[13],
        "multi_worksite_applications": wq[14],
    }

    metrics["lca_unrecognized_wage_units"] = [
        {"unit": r[0], "rows": r[1]}
        for r in con.execute(f"""
            SELECT wage_unit_of_pay, COUNT(*) FROM '{lca_p}'
            WHERE wage_unit_unrecognized_flag GROUP BY 1 ORDER BY 2 DESC LIMIT 20
        """).fetchall()
    ]

    metrics["lca_suspect_wage_samples"] = [
        {
            "case_number": r[0], "fy": r[1], "job_title": r[2],
            "wage_from": r[3], "wage_unit": r[4], "pw": r[5], "pw_unit": r[6],
        }
        for r in con.execute(f"""
            SELECT case_number, source_fiscal_year, job_title, wage_rate_of_pay_from,
                   wage_unit_of_pay, prevailing_wage, pw_unit_of_pay
            FROM '{lca_p}'
            WHERE wage_from_suspect_flag
            ORDER BY wage_rate_of_pay_from DESC NULLS LAST
            LIMIT 8
        """).fetchall()
    ]

    # SOC & Geography mapping success rates for latest H-1B LCA rows
    lca_occ_m = con.execute(f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN o.soc_code IS NOT NULL THEN 1 ELSE 0 END) AS matched_occ
        FROM '{lca_p}' l
        LEFT JOIN (SELECT DISTINCT soc_code FROM '{occ_p}') o ON l.soc_code = o.soc_code
        WHERE l.is_latest_appearance
    """).fetchall()[0]
    metrics["lca_latest_to_occ_match"] = {
        "total": lca_occ_m[0],
        "matched": lca_occ_m[1],
        "rate_pct": round(100.0 * lca_occ_m[1] / lca_occ_m[0], 3) if lca_occ_m[0] else 0,
    }

    lca_geo_m = con.execute(f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN g.area_code IS NOT NULL THEN 1 ELSE 0 END) AS matched_geo,
            SUM(CASE WHEN g2.area_code IS NOT NULL THEN 1 ELSE 0 END) AS matched_geo_with_pw
        FROM '{lca_p}' l
        LEFT JOIN (
            SELECT DISTINCT wage_series, state_abbr, county_name_normalized, MIN(area_code) AS area_code
            FROM '{geo_p}'
            GROUP BY 1, 2, 3
        ) g
          ON l.decision_date_wage_year = g.wage_series
         AND l.worksite_state = g.state_abbr
         AND l.worksite_county_normalized = g.county_name_normalized
        LEFT JOIN (
            SELECT DISTINCT wage_series, area_code, soc_code
            FROM '{pw_p}'
            WHERE industry_collection = 'all_industries'
        ) g2
          ON g.wage_series = g2.wage_series
         AND g.area_code = g2.area_code
         AND l.soc_code = g2.soc_code
        WHERE l.is_latest_appearance
    """).fetchall()[0]
    metrics["lca_latest_to_geo_and_pw_match"] = {
        "total": lca_geo_m[0],
        "matched_county_to_area": lca_geo_m[1],
        "county_match_rate_pct": round(100.0 * lca_geo_m[1] / lca_geo_m[0], 3) if lca_geo_m[0] else 0,
        "matched_area_soc_to_pw": lca_geo_m[2],
        "pw_match_rate_pct": round(100.0 * lca_geo_m[2] / lca_geo_m[0], 3) if lca_geo_m[0] else 0,
    }

    # Non-FY2025 county match rate (since FY2025_Q4 has 98,769 upstream NULL counties)
    lca_geo_non25 = con.execute(f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN g.area_code IS NOT NULL THEN 1 ELSE 0 END) AS matched_geo,
            SUM(CASE WHEN g2.area_code IS NOT NULL THEN 1 ELSE 0 END) AS matched_geo_with_pw
        FROM '{lca_p}' l
        LEFT JOIN (
            SELECT DISTINCT wage_series, state_abbr, county_name_normalized, MIN(area_code) AS area_code
            FROM '{geo_p}'
            GROUP BY 1, 2, 3
        ) g
          ON l.decision_date_wage_year = g.wage_series
         AND l.worksite_state = g.state_abbr
         AND l.worksite_county_normalized = g.county_name_normalized
        LEFT JOIN (
            SELECT DISTINCT wage_series, area_code, soc_code
            FROM '{pw_p}'
            WHERE industry_collection = 'all_industries'
        ) g2
          ON g.wage_series = g2.wage_series
         AND g.area_code = g2.area_code
         AND l.soc_code = g2.soc_code
        WHERE l.is_latest_appearance AND l.source_fiscal_year != 2025
    """).fetchall()[0]
    metrics["lca_latest_excl_fy2025_geo_and_pw_match"] = {
        "total": lca_geo_non25[0],
        "matched_county_to_area": lca_geo_non25[1],
        "county_match_rate_pct": round(100.0 * lca_geo_non25[1] / lca_geo_non25[0], 3) if lca_geo_non25[0] else 0,
        "matched_area_soc_to_pw": lca_geo_non25[2],
        "pw_match_rate_pct": round(100.0 * lca_geo_non25[2] / lca_geo_non25[0], 3) if lca_geo_non25[0] else 0,
    }

    # Top unmatched LCA (state, county) pairs for diagnostics (non-null counties first)
    unmatched_counties = con.execute(f"""
        SELECT l.worksite_state, l.worksite_county, l.decision_date_wage_year, COUNT(*) AS n
        FROM '{lca_p}' l
        LEFT JOIN (
            SELECT DISTINCT wage_series, state_abbr, county_name_normalized
            FROM '{geo_p}'
        ) g
          ON l.decision_date_wage_year = g.wage_series
         AND l.worksite_state = g.state_abbr
         AND l.worksite_county_normalized = g.county_name_normalized
        WHERE l.is_latest_appearance AND g.state_abbr IS NULL
        GROUP BY 1, 2, 3
        ORDER BY 4 DESC
        LIMIT 12
    """).fetchall()
    metrics["top_unmatched_lca_counties"] = [
        {"state": r[0], "county": r[1], "wage_year": r[2], "rows": r[3]}
        for r in unmatched_counties
    ]

    unmatched_nonnull_counties = con.execute(f"""
        SELECT l.worksite_state, l.worksite_county, l.decision_date_wage_year, COUNT(*) AS n
        FROM '{lca_p}' l
        LEFT JOIN (
            SELECT DISTINCT wage_series, state_abbr, county_name_normalized
            FROM '{geo_p}'
        ) g
          ON l.decision_date_wage_year = g.wage_series
         AND l.worksite_state = g.state_abbr
         AND l.worksite_county_normalized = g.county_name_normalized
        WHERE l.is_latest_appearance AND l.worksite_county IS NOT NULL AND g.state_abbr IS NULL
        GROUP BY 1, 2, 3
        ORDER BY 4 DESC
        LIMIT 12
    """).fetchall()
    metrics["top_unmatched_nonnull_lca_counties"] = [
        {"state": r[0], "county": r[1], "wage_year": r[2], "rows": r[3]}
        for r in unmatched_nonnull_counties
    ]

    # Top unmatched LCA SOC codes
    unmatched_socs = con.execute(f"""
        SELECT l.soc_code_raw, l.soc_title, COUNT(*) AS n
        FROM '{lca_p}' l
        LEFT JOIN (SELECT DISTINCT soc_code FROM '{occ_p}') o ON l.soc_code = o.soc_code
        WHERE l.is_latest_appearance AND o.soc_code IS NULL
        GROUP BY 1, 2
        ORDER BY 3 DESC
        LIMIT 12
    """).fetchall()
    metrics["top_unmatched_lca_socs"] = [
        {"soc_code_raw": r[0], "soc_title": r[1], "rows": r[2]}
        for r in unmatched_socs
    ]

    # 4. BLS OEWS 2025 checks
    oews_stats = con.execute(f"""
        SELECT
            COUNT(*),
            SUM(CASE WHEN tot_emp_status IS NOT NULL THEN 1 ELSE 0 END),
            SUM(CASE WHEN a_mean_status = '*' THEN 1 ELSE 0 END),
            SUM(CASE WHEN a_mean_status = '#' THEN 1 ELSE 0 END),
            SUM(CASE WHEN a_pct90_status = '#' THEN 1 ELSE 0 END),
            SUM(CASE WHEN annual_only_flag THEN 1 ELSE 0 END),
            SUM(CASE WHEN hourly_only_flag THEN 1 ELSE 0 END),
            COUNT(DISTINCT CASE WHEN occ_group = 'detailed' THEN soc_code END)
        FROM '{oews_p}'
    """).fetchall()[0]
    metrics["oews_2025_summary"] = {
        "rows": oews_stats[0],
        "suppressed_tot_emp": oews_stats[1],
        "a_mean_unavailable_star": oews_stats[2],
        "a_mean_topcoded_hash": oews_stats[3],
        "a_pct90_topcoded_hash": oews_stats[4],
        "annual_only_rows": oews_stats[5],
        "hourly_only_rows": oews_stats[6],
        "distinct_detailed_socs": oews_stats[7],
    }

    metrics["oews_area_types"] = [
        {"area_type": r[0], "label": r[1], "rows": r[2], "distinct_areas": r[3]}
        for r in con.execute(f"""
            SELECT area_type, area_type_label, COUNT(*), COUNT(DISTINCT area_code)
            FROM '{oews_p}' GROUP BY 1, 2 ORDER BY 1
        """).fetchall()
    ]

    # 5. Occupations table breakdown
    metrics["occupations_summary"] = [
        {"record_source": r[0], "soc_taxonomy": r[1], "rows": r[2], "in_oews_2025": r[3]}
        for r in con.execute(f"""
            SELECT record_source, soc_taxonomy, COUNT(*), SUM(CASE WHEN in_oews_2025 THEN 1 ELSE 0 END)
            FROM '{occ_p}' GROUP BY 1, 2 ORDER BY 1, 2
        """).fetchall()
    ]

    # 6. Geography crosswalk breakdown
    metrics["geography_by_series"] = [
        {"wage_series": r[0], "geo_regime": r[1], "rows": r[2], "distinct_areas": r[3], "oews_matched_areas": r[4]}
        for r in con.execute(f"""
            SELECT wage_series, geo_regime, COUNT(*), COUNT(DISTINCT area_code),
                   COUNT(DISTINCT CASE WHEN in_bls_oews_2025 THEN area_code END)
            FROM '{geo_p}' GROUP BY 1, 2 ORDER BY 1
        """).fetchall()
    ]

    con.close()

    # Check manifest duplicate groups if present
    if MANIFEST_PATH.exists():
        from collections import defaultdict
        by_sha = defaultdict(list)
        with MANIFEST_PATH.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
            for r in rows:
                by_sha[r["sha256"]].append(r["local_path"])
        metrics["manifest_total_files"] = len(rows)
        metrics["manifest_duplicate_groups"] = {h: p for h, p in by_sha.items() if len(p) > 1}

    if write_reports:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        json_path = REPORTS_DIR / "validation_metrics.json"
        json_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

        md_path = REPORTS_DIR / "data_quality_summary.md"
        md_path.write_text(_render_markdown(metrics), encoding="utf-8")
        print(f"[validate] Wrote {json_path.relative_to(REPO_ROOT)} and {md_path.relative_to(REPO_ROOT)}")

    return metrics


def _render_markdown(m: dict) -> str:
    tc = m["table_row_counts"]
    dd = m["lca_dedup_summary"]
    qc = m["lca_quality_counts"]
    lines = [
        "# Data Quality Summary",
        "",
        f"Data directory validated: `{m['data_dir']}`",
        "",
        "## 1. Core Processed Tables",
        "",
        "| Table | Rows |",
        "| --- | ---: |",
    ]
    for k, v in tc.items():
        lines.append(f"| `{k}.parquet` | {v:,} |")

    lines += [
        "",
        "## 2. Dataset Coverage & Missing Years / Files",
        "",
        "- **OFLC Prevailing Wages**: Continuous coverage for **6 wage years** (`2021-22` through `2026-27`), both `all_industries` (`ALC_Export.csv`) and `acwia_higher_ed` (`EDC_Export.csv`).",
        "  - `2021-22` uses **2010 SOC / OEWS 2019 Hybrid** codes (mapping hybrid `15-2098` wages onto `15-2099` rather than `15-2051`).",
        "  - `2025-26` comes from `OFLC_Wages_2025-26_Updated` (revised effective **August 1, 2025**; adopts 2020 Census MSA delineations and discontinues New England NECTAs).",
        "- **DOL LCA Disclosure Data (IMPORTANT — Q1–Q4 Files Are Disjoint, NOT Cumulative)**:",
        "  - **FY2022–FY2025 are INCOMPLETE fiscal years**: each `*_Q4.xlsx` file contains **Q4 only (`Jul 1 – Sep 30`)**, NOT the full fiscal year! (`FY2023_Q4` and `FY2025_Q4` were present in `~/Downloads` in addition to the initial prompt list.)",
        "  - **FY2026 is COMPLETE**: Q1 (`Oct–Dec 2025`), Q2 (`Jan–Mar 2026`), Q3 (`Apr–Jun 2026`), and Q4 (`Jul–Sep 2026`) have **0 overlapping `case_number`s** across all 6 pairs.",
        "  - **Missing**: FY2022–FY2025 Q1–Q3 workbooks; FY2021 and earlier LCA workbooks; `LCA_Worksites_Appendix` secondary-worksite files (FY2020+ main disclosure files show only primary worksite); PERM disclosures; OFLC Prevailing Wage Determinations (PWD).",
        "  - **Upstream FY2025_Q4 data quirk**: `98,769 / 118,580` rows (**83.3%**) in `LCA_Disclosure_Data_FY2025_Q4.xlsx` have `WORKSITE_COUNTY = NULL` while `WORKSITE_CITY` and `WORKSITE_POSTAL_CODE` remain populated.",
        "- **BLS OEWS**: May 2025 only (`all_data_M_2025.xlsx`). Prior OEWS vintages (2020–2024) are not downloaded.",
        "- **O*NET**: Version 31.1 (December 2026 release, CC BY 4.0).",
        "- **USCIS H-1B Employer Data Hub**: Raw `Employer Information.csv` (FY2022–FY2026, 307,198 rows, UTF-16LE TSV) is staged in `data/raw/uscis_employer_hub/` and hashed in `manifest.csv`; not yet transformed into a core processed table.",
        "- **OPT / STEM OPT (SEVP / ICE)**: Not downloaded yet.",
        "",
        "## 3. LCA Per-File Row Counts & Date Ranges",
        "",
        "| FY | Quarter | Source File | Rows | Unique Cases | Min Decision Date | Max Decision Date | Null Decision Date | Null Received Date | Null County | H-1B Rows |",
        "| ---: | --- | --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for r in m["lca_by_file"]:
        lines.append(
            f"| {r['fy']} | {r['quarter']} | `{r['source_file']}` | {r['rows']:,} | "
            f"{r['unique_cases']:,} | {r['min_decision_date']} | {r['max_decision_date']} | "
            f"{r['null_decision_date']:,} | {r['null_received_date']:,} | {r['null_worksite_county']:,} | {r['h1b_rows']:,} |"
        )

    lines += [
        "",
        "## 4. LCA Deduplication & FY2026 Quarter Overlap",
        "",
        f"- Total disclosure rows retained: **{dd['total_rows']:,}**",
        f"- Unique `case_number` values: **{dd['unique_case_numbers']:,}**",
        f"- Latest appearance per case (`is_latest_appearance = TRUE`): **{dd['latest_rows']:,}**",
        f"- Non-latest disclosure appearances preserved (status revisions/re-appearances): **{dd['non_latest_rows']:,}**",
        f"- Exact duplicate content rows across/within files (`is_duplicate_content_row = TRUE`): **{dd['duplicate_content_rows']:,}**",
        f"- Cases spanning multiple fiscal years: **{dd['cases_spanning_multiple_fys']:,}**",
        "",
        "### FY2026 Pairwise `case_number` Overlap",
        "",
        "| Pair | Shared `case_number` Count |",
        "| --- | ---: |",
    ]
    for pair, cnt in m["lca_fy2026_quarter_case_overlap"].items():
        lines.append(f"| `{pair}` | {cnt:,} |")

    lines += [
        "",
        "### LCA Visa Class Distribution (All Rows)",
        "",
        "| Visa Class | Rows |",
        "| --- | ---: |",
    ]
    for r in m["lca_visa_classes"]:
        lines.append(f"| `{r['visa_class']}` | {r['rows']:,} |")

    lines += [
        "",
        "### LCA Case Status Distribution (All Rows)",
        "",
        "| Case Status | Rows |",
        "| --- | ---: |",
    ]
    for r in m["lca_case_statuses"]:
        lines.append(f"| `{r['case_status']}` | {r['rows']:,} |")

    lines += [
        "",
        "## 5. LCA Missing Values, Wage Quality & Unrecognized Units",
        "",
        "| Check | Count |",
        "| --- | ---: |",
    ]
    for k, v in qc.items():
        lines.append(f"| `{k}` | {v:,} |")

    if m["lca_unrecognized_wage_units"]:
        lines += ["", "Unrecognized wage units: " + ", ".join(
            f"`{r['unit']}` ({r['rows']:,})" for r in m["lca_unrecognized_wage_units"]
        )]
    else:
        lines += ["", "Unrecognized wage units: **0**"]

    if m["lca_suspect_wage_samples"]:
        lines += [
            "",
            "### Top Suspect Offered Wages (Raw Preserved; Annualized Set to NULL)",
            "",
            "| Case | FY | Job Title | Wage From | Unit | PW | PW Unit |",
            "| --- | ---: | --- | ---: | --- | ---: | --- |",
        ]
        for s in m["lca_suspect_wage_samples"]:
            lines.append(
                f"| `{s['case_number']}` | {s['fy']} | {s['job_title']} | "
                f"{s['wage_from']} | {s['wage_unit']} | {s['pw']} | {s['pw_unit']} |"
            )

    lines += [
        "",
        "## 6. OFLC Prevailing Wages Summary",
        "",
        f"- Duplicate `(wage_series, industry_collection, area_code, soc_code)` keys: **{m['prevailing_wages_duplicate_natural_keys']}**",
        f"- OFLC -> `geography_crosswalk` match: **{m['pw_to_geo_match']['matched']:,} / {m['pw_to_geo_match']['total']:,} ({m['pw_to_geo_match']['rate_pct']}%)**",
        f"- OFLC -> `occupations` match: **{m['pw_to_occ_match']['matched']:,} / {m['pw_to_occ_match']['total']:,} ({m['pw_to_occ_match']['rate_pct']}%)**",
        "",
        "| Wage Series | Collection | SOC Taxonomy | Rows | Hourly | Annual | High Wage Label | All-Null Wages | Negative Wages |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in m["prevailing_wages_by_series"]:
        lines.append(
            f"| {r['wage_series']} | {r['industry_collection']} | {r['soc_taxonomy']} | {r['rows']:,} | "
            f"{r['hourly_rows']:,} | {r['annual_rows']:,} | {r['high_wage_rows']:,} | "
            f"{r['all_null_wage_rows']:,} | {r['neg_wage_rows']:,} |"
        )

    lines += [
        "",
        "## 7. Cross-Dataset Mapping Success Rates (Latest LCA Appearances)",
        "",
        f"- LCA `soc_code` -> `occupations`: **{m['lca_latest_to_occ_match']['matched']:,} / {m['lca_latest_to_occ_match']['total']:,} ({m['lca_latest_to_occ_match']['rate_pct']}%)**",
        f"- LCA `(decision_date_wage_year, state, county)` -> `geography_crosswalk` (**all latest**): **{m['lca_latest_to_geo_and_pw_match']['matched_county_to_area']:,} / {m['lca_latest_to_geo_and_pw_match']['total']:,} ({m['lca_latest_to_geo_and_pw_match']['county_match_rate_pct']}%)**",
        f"- LCA `(decision_date_wage_year, state, county)` -> `geography_crosswalk` (**excluding FY2025_Q4**): **{m['lca_latest_excl_fy2025_geo_and_pw_match']['matched_county_to_area']:,} / {m['lca_latest_excl_fy2025_geo_and_pw_match']['total']:,} ({m['lca_latest_excl_fy2025_geo_and_pw_match']['county_match_rate_pct']}%)**",
        f"- LCA -> `prevailing_wages` (`all_industries`, **all latest**): **{m['lca_latest_to_geo_and_pw_match']['matched_area_soc_to_pw']:,} / {m['lca_latest_to_geo_and_pw_match']['total']:,} ({m['lca_latest_to_geo_and_pw_match']['pw_match_rate_pct']}%)**",
        f"- LCA -> `prevailing_wages` (`all_industries`, **excluding FY2025_Q4**): **{m['lca_latest_excl_fy2025_geo_and_pw_match']['matched_area_soc_to_pw']:,} / {m['lca_latest_excl_fy2025_geo_and_pw_match']['total']:,} ({m['lca_latest_excl_fy2025_geo_and_pw_match']['pw_match_rate_pct']}%)**",
        f"- `geography_crosswalk` 2026-27 areas in BLS OEWS May 2025: **{m['geo_2026_27_to_oews_2025_areas']['matched_areas']} / {m['geo_2026_27_to_oews_2025_areas']['total_areas']} ({m['geo_2026_27_to_oews_2025_areas']['rate_pct']}%)**",
        "",
        "### Top Unmatched LCA Counties (Diagnostic)",
        "",
        "| State | County | Wage Year | Rows |",
        "| --- | --- | --- | ---: |",
    ]
    for r in m["top_unmatched_lca_counties"]:
        lines.append(f"| {r['state']} | {r['county']} | {r['wage_year']} | {r['rows']:,} |")

    lines += [
        "",
        "### Top Unmatched Non-Null LCA Counties (Diagnostic)",
        "",
        "| State | County | Wage Year | Rows |",
        "| --- | --- | --- | ---: |",
    ]
    for r in m.get("top_unmatched_nonnull_lca_counties", []):
        lines.append(f"| {r['state']} | {r['county']} | {r['wage_year']} | {r['rows']:,} |")

    lines += [
        "",
        "### Top Unmatched LCA SOC Codes (Diagnostic)",
        "",
        "| Raw SOC Code | SOC Title | Rows |",
        "| --- | --- | ---: |",
    ]
    for r in m["top_unmatched_lca_socs"]:
        lines.append(f"| `{r['soc_code_raw']}` | {r['soc_title']} | {r['rows']:,} |")

    o = m["oews_2025_summary"]
    lines += [
        "",
        "## 8. BLS OEWS May 2025 Suppression & Coverage",
        "",
        f"- Total rows: **{o['rows']:,}** (`{o['distinct_detailed_socs']}` distinct detailed SOC codes)",
        f"- Suppressed employment (`tot_emp_status` not null): **{o['suppressed_tot_emp']:,}**",
        f"- Mean annual wage unavailable (`*`): **{o['a_mean_unavailable_star']:,}**",
        f"- Mean annual wage top-coded (`#`, >= $239,200/yr): **{o['a_mean_topcoded_hash']:,}**",
        f"- 90th pct annual wage top-coded (`#`, >= $239,200/yr): **{o['a_pct90_topcoded_hash']:,}**",
        f"- Annual-only occupations: **{o['annual_only_rows']:,}** | Hourly-only occupations: **{o['hourly_only_rows']:,}**",
        "",
        "| Area Type | Label | Rows | Distinct Areas |",
        "| ---: | --- | ---: | ---: |",
    ]
    for r in m["oews_area_types"]:
        lines.append(f"| {r['area_type']} | {r['label']} | {r['rows']:,} | {r['distinct_areas']:,} |")

    lines += [
        "",
        "## 9. Detected Schema Changes Across Years",
        "",
        "- **OFLC Wage Exports (`ALC_Export.csv`, `EDC_Export.csv`)**: `2021-22` and `2022-23` have 8 columns; `2023-24`–`2026-27` add `Label` (`Annual Wage`, `High Wage`, `No Leveled Wage`, or blank for hourly).",
        "- **OFLC `Geography.csv`**: `2021-22`–`2024-25` have ~4,988–4,991 rows (including New England NECTAs); `2025-26`–`2026-27` drop to 3,275 rows after BLS adopted 2020 Census MSAs and discontinued NECTAs.",
        "- **OFLC `oes_soc_occs.csv`**: `2021-22`–`2023-24` use `soccode, soctitle, socdefinition`; `2024-25`–`2026-27` rename to `soccode, Title, Description`.",
        "- **OFLC `Onet_Occs.csv`**: Present in `2021-22`–`2024-25` (5 cols in 2021-24, 3 cols in 2024-25); removed in `2025-26`–`2026-27` in favor of `Appendix A, Job Zone, and Education.xlsx`.",
        "- **DOL LCA Disclosure Workbooks**: `FY2022_Q4`–`FY2023_Q4` have 96 columns; `FY2024_Q4` adds `EMPLOYER_FEIN` (97 cols); `FY2025_Q4`–`FY2026_Q4` add `LAWFIRM_BUSINESS_FEIN` (98 cols). Sheet names vary (`LCA_Disclosure_Data_FY20XX_Q4`, `Q4`, `Sheet1`).",
        "",
        "## 10. Exact SHA-256 Duplicate Files in Raw Storage",
        "",
        "No `(1)` duplicate LCA downloads were present in `~/Downloads` at ingestion time. Cross-year identical lookup files redistributed by DOL:",
        "",
    ]
    dup_groups = m.get("manifest_duplicate_groups", {})
    if dup_groups:
        for h, paths in sorted(dup_groups.items()):
            lines.append(f"- `{h[:16]}...`: " + ", ".join(f"`{p}`" for p in paths))
    else:
        lines.append("- None detected.")

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate processed tables and emit reports.")
    parser.add_argument("--mode", choices=["sample", "full"], default="full")
    args = parser.parse_args()
    data_dir = PROCESSED_DIR / "_sample" if args.mode == "sample" else PROCESSED_DIR
    metrics = run_validation(data_dir, write_reports=(args.mode == "full"))
    print(json.dumps({
        "table_row_counts": metrics["table_row_counts"],
        "lca_dedup_summary": metrics["lca_dedup_summary"],
        "lca_fy2026_quarter_case_overlap": metrics["lca_fy2026_quarter_case_overlap"],
        "pw_to_geo_match": metrics["pw_to_geo_match"],
        "lca_latest_to_occ_match": metrics["lca_latest_to_occ_match"],
        "lca_latest_to_geo_and_pw_match": metrics["lca_latest_to_geo_and_pw_match"],
    }, indent=2))


if __name__ == "__main__":
    main()
