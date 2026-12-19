"""Transform staged raw datasets into 5 standardized analytical Parquet tables.

Core tables written to data/processed/ (or data/processed/_sample/ in sample mode):
  1. prevailing_wages.parquet
  2. lca_cases.parquet
  3. occupational_wages.parquet
  4. occupations.parquet
  5. geography_crosswalk.parquet

Uses DuckDB with bounded memory (2 GB limit, temp spill enabled) to stay safe on
8 GB RAM hardware.
"""
from __future__ import annotations

import argparse
import gc
from pathlib import Path

import duckdb
import fastexcel
import polars as pl

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"

OFLC_META = [
    ("2021-22", "2021-07-01", "2022-06-30", "May 2020 (2019 Hybrid)", "2010_SOC"),
    ("2022-23", "2022-07-01", "2023-06-30", "May 2021", "2018_SOC"),
    ("2023-24", "2023-07-01", "2024-06-30", "May 2022", "2018_SOC"),
    ("2024-25", "2024-07-01", "2025-06-30", "May 2023", "2018_SOC"),
    ("2025-26", "2025-08-01", "2026-06-30", "May 2024", "2018_SOC"),
    ("2026-27", "2026-07-01", "2027-06-30", "May 2025", "2018_SOC"),
]

# Full-time standard assumption: 40 hrs/week * 52 weeks/year = 2,080 hrs/year.
HOURS_PER_YEAR = 2080


def connect_duckdb(tmp_dir: Path) -> duckdb.DuckDBPyConnection:
    tmp_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET memory_limit = '2GB'")
    con.execute("SET threads = 4")
    con.execute(f"SET temp_directory = '{tmp_dir.as_posix()}'")
    return con


def _norm_county_sql(col: str) -> str:
    """Normalize county/parish/city names conservatively for cross-dataset joins."""
    cleaned = f"UPPER(TRIM(COALESCE({col}, '')))"
    cleaned = f"REGEXP_REPLACE({cleaned}, '[^A-Z0-9 ]', '', 'g')"
    cleaned = f"REGEXP_REPLACE({cleaned}, '\\s+', ' ', 'g')"
    cleaned = (
        f"TRIM(REGEXP_REPLACE({cleaned}, "
        "'\\s+(COUNTY|PARISH|BOROUGH|CENSUS AREA|MUNICIPALITY|CITY AND BOROUGH|CITY|MUNICIPIO|TOWN|DISTRICT)$', '', 'g'))"
    )
    cleaned = f"TRIM(REGEXP_REPLACE({cleaned}, '^ST\\s+', 'SAINT '))"
    cleaned = f"REPLACE({cleaned}, 'DE KALB', 'DEKALB')"
    cleaned = f"REPLACE({cleaned}, 'DU PAGE', 'DUPAGE')"
    cleaned = f"REPLACE({cleaned}, 'LA SALLE', 'LASALLE')"
    cleaned = f"REPLACE({cleaned}, 'LA PORTE', 'LAPORTE')"
    return f"NULLIF({cleaned}, '')"


def build_prevailing_wages(con: duckdb.DuckDBPyConnection, out_dir: Path, sample_rows: int | None = None) -> int:
    """Build prevailing_wages.parquet from all 6 OFLC wage years (ALC + EDC)."""
    print("[transform] Building prevailing_wages.parquet...")
    limit_sql = f"LIMIT {sample_rows}" if sample_rows is not None else ""
    parts: list[str] = []

    for wy, eff_start, eff_end, oews_vintage, soc_tax in OFLC_META:
        for fname, collection in [("ALC_Export.csv", "all_industries"), ("EDC_Export.csv", "acwia_higher_ed")]:
            fpath = RAW_DIR / "oflc_wages" / wy / fname
            cols = [
                r[0].strip()
                for r in con.execute(
                    f"DESCRIBE SELECT * FROM read_csv_auto('{fpath.as_posix()}', all_varchar=true)"
                ).fetchall()
            ]
            label_expr = "NULLIF(TRIM(Label), '')" if "Label" in cols else "CAST(NULL AS VARCHAR)"
            unit_detect_expr = (
                """CASE
                    WHEN lbl = 'Annual Wage' THEN 'oflc_label'
                    WHEN lbl IS NULL AND max_val IS NOT NULL AND max_val < 1000 THEN 'oflc_label_blank_hourly'
                    WHEN max_val IS NOT NULL THEN 'value_magnitude_inference'
                    ELSE 'missing_wage_values'
                END"""
                if "Label" in cols
                else """CASE
                    WHEN max_val IS NOT NULL THEN 'value_magnitude_inference'
                    ELSE 'missing_wage_values'
                END"""
            )
            parts.append(f"""(
                WITH raw AS (
                    SELECT
                        TRIM(Area) AS area_code,
                        TRIM(SocCode) AS soc_code,
                        TRY_CAST(TRIM(GeoLvl) AS TINYINT) AS geo_level,
                        TRY_CAST(NULLIF(TRIM(Level1), '') AS DOUBLE) AS l1,
                        TRY_CAST(NULLIF(TRIM(Level2), '') AS DOUBLE) AS l2,
                        TRY_CAST(NULLIF(TRIM(Level3), '') AS DOUBLE) AS l3,
                        TRY_CAST(NULLIF(TRIM(Level4), '') AS DOUBLE) AS l4,
                        TRY_CAST(NULLIF(TRIM(Average), '') AS DOUBLE) AS avg_w,
                        {label_expr} AS lbl
                    FROM read_csv_auto('{fpath.as_posix()}', all_varchar=true)
                    {limit_sql}
                ),
                tagged AS (
                    SELECT
                        *,
                        GREATEST(
                            COALESCE(l1, -1), COALESCE(l2, -1), COALESCE(l3, -1),
                            COALESCE(l4, -1), COALESCE(avg_w, -1)
                        ) AS max_raw,
                        CASE
                            WHEN l1 IS NULL AND l2 IS NULL AND l3 IS NULL AND l4 IS NULL AND avg_w IS NULL THEN NULL
                            ELSE GREATEST(
                                COALESCE(l1, 0), COALESCE(l2, 0), COALESCE(l3, 0),
                                COALESCE(l4, 0), COALESCE(avg_w, 0)
                            )
                        END AS max_val
                    FROM raw
                )
                SELECT
                    '{wy}' AS wage_series,
                    DATE '{eff_start}' AS effective_start_date,
                    DATE '{eff_end}' AS effective_end_date,
                    '{oews_vintage}' AS bls_oews_vintage,
                    '{soc_tax}' AS soc_taxonomy,
                    '{collection}' AS industry_collection,
                    area_code,
                    soc_code,
                    geo_level,
                    lbl AS wage_label,
                    CASE
                        WHEN max_val IS NULL THEN NULL
                        WHEN lbl = 'Annual Wage' THEN 'Year'
                        WHEN max_val >= 1000 THEN 'Year'
                        ELSE 'Hour'
                    END AS wage_unit_source,
                    {unit_detect_expr} AS unit_detection_method,
                    CASE WHEN lbl IS DISTINCT FROM 'Annual Wage' AND (max_val IS NULL OR max_val < 1000) THEN l1 END AS level1_hourly,
                    CASE WHEN lbl IS DISTINCT FROM 'Annual Wage' AND (max_val IS NULL OR max_val < 1000) THEN l2 END AS level2_hourly,
                    CASE WHEN lbl IS DISTINCT FROM 'Annual Wage' AND (max_val IS NULL OR max_val < 1000) THEN l3 END AS level3_hourly,
                    CASE WHEN lbl IS DISTINCT FROM 'Annual Wage' AND (max_val IS NULL OR max_val < 1000) THEN l4 END AS level4_hourly,
                    CASE WHEN lbl IS DISTINCT FROM 'Annual Wage' AND (max_val IS NULL OR max_val < 1000) THEN avg_w END AS average_hourly,
                    CASE
                        WHEN lbl = 'Annual Wage' OR max_val >= 1000 THEN l1
                        ELSE ROUND(l1 * {HOURS_PER_YEAR}, 2)
                    END AS level1_annual,
                    CASE
                        WHEN lbl = 'Annual Wage' OR max_val >= 1000 THEN l2
                        ELSE ROUND(l2 * {HOURS_PER_YEAR}, 2)
                    END AS level2_annual,
                    CASE
                        WHEN lbl = 'Annual Wage' OR max_val >= 1000 THEN l3
                        ELSE ROUND(l3 * {HOURS_PER_YEAR}, 2)
                    END AS level3_annual,
                    CASE
                        WHEN lbl = 'Annual Wage' OR max_val >= 1000 THEN l4
                        ELSE ROUND(l4 * {HOURS_PER_YEAR}, 2)
                    END AS level4_annual,
                    CASE
                        WHEN lbl = 'Annual Wage' OR max_val >= 1000 THEN avg_w
                        ELSE ROUND(avg_w * {HOURS_PER_YEAR}, 2)
                    END AS average_annual,
                    CASE
                        WHEN max_val IS NULL THEN NULL
                        WHEN lbl = 'Annual Wage' OR max_val >= 1000 THEN CAST(1 AS SMALLINT)
                        ELSE CAST({HOURS_PER_YEAR} AS SMALLINT)
                    END AS annualization_factor,
                    'data/raw/oflc_wages/{wy}/{fname}' AS source_file
                FROM tagged
            )""")

    out_path = out_dir / "prevailing_wages.parquet"
    sql = f"""
        COPY (
            {" UNION ALL ".join(parts)}
        ) TO '{out_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 100000)
    """
    con.execute(sql)
    n = con.execute(f"SELECT COUNT(*) FROM '{out_path.as_posix()}'").fetchall()[0][0]
    print(f"  -> {out_path.relative_to(REPO_ROOT)}: {n:,} rows")
    return n


def build_occupational_wages(con: duckdb.DuckDBPyConnection, stage_dir: Path, out_dir: Path) -> int:
    """Build occupational_wages.parquet from staged BLS OEWS May 2025 workbook."""
    print("[transform] Building occupational_wages.parquet...")
    staged = sorted(stage_dir.glob("oews_*.parquet"))
    if not staged:
        raise FileNotFoundError(f"No staged OEWS parquet found in {stage_dir}")
    src = staged[0].as_posix()
    out_path = out_dir / "occupational_wages.parquet"

    def num_and_status(col: str, alias: str) -> str:
        return f"""
            TRY_CAST(REPLACE(NULLIF(TRIM({col}), ''), ',', '') AS DOUBLE) AS {alias},
            CASE
                WHEN TRIM(COALESCE({col}, '')) IN ('*', '**', '#', '~') THEN TRIM({col})
                ELSE NULL
            END AS {alias}_status
        """

    sql = f"""
        COPY (
            SELECT
                'May 2025' AS release_vintage,
                NULLIF(TRIM(AREA), '') AS area_code,
                NULLIF(TRIM(AREA_TITLE), '') AS area_title,
                TRY_CAST(NULLIF(TRIM(AREA_TYPE), '') AS TINYINT) AS area_type,
                CASE TRY_CAST(NULLIF(TRIM(AREA_TYPE), '') AS TINYINT)
                    WHEN 1 THEN 'national'
                    WHEN 2 THEN 'state'
                    WHEN 3 THEN 'territory'
                    WHEN 4 THEN 'metropolitan'
                    WHEN 6 THEN 'nonmetropolitan'
                    ELSE 'other'
                END AS area_type_label,
                NULLIF(TRIM(PRIM_STATE), '') AS primary_state,
                NULLIF(TRIM(NAICS), '') AS naics_code,
                NULLIF(TRIM(NAICS_TITLE), '') AS naics_title,
                NULLIF(TRIM(I_GROUP), '') AS industry_group,
                NULLIF(TRIM(OWN_CODE), '') AS ownership_code,
                NULLIF(TRIM(OCC_CODE), '') AS soc_code,
                NULLIF(TRIM(OCC_TITLE), '') AS occ_title,
                NULLIF(TRIM(O_GROUP), '') AS occ_group,
                {num_and_status('TOT_EMP', 'tot_emp')},
                TRY_CAST(NULLIF(TRIM(EMP_PRSE), '') AS DOUBLE) AS emp_prse,
                TRY_CAST(NULLIF(TRIM(JOBS_1000), '') AS DOUBLE) AS jobs_1000,
                TRY_CAST(NULLIF(TRIM(LOC_QUOTIENT), '') AS DOUBLE) AS loc_quotient,
                TRY_CAST(NULLIF(TRIM(PCT_TOTAL), '') AS DOUBLE) AS pct_total,
                TRY_CAST(NULLIF(TRIM(PCT_RPT), '') AS DOUBLE) AS pct_rpt,
                CASE WHEN TRIM(COALESCE(PCT_RPT, '')) = '~' THEN TRUE ELSE FALSE END AS pct_rpt_lt_0_5_flag,
                {num_and_status('H_MEAN', 'h_mean')},
                {num_and_status('A_MEAN', 'a_mean')},
                TRY_CAST(NULLIF(TRIM(MEAN_PRSE), '') AS DOUBLE) AS mean_prse,
                {num_and_status('H_PCT10', 'h_pct10')},
                {num_and_status('H_PCT25', 'h_pct25')},
                {num_and_status('H_MEDIAN', 'h_median')},
                {num_and_status('H_PCT75', 'h_pct75')},
                {num_and_status('H_PCT90', 'h_pct90')},
                {num_and_status('A_PCT10', 'a_pct10')},
                {num_and_status('A_PCT25', 'a_pct25')},
                {num_and_status('A_MEDIAN', 'a_median')},
                {num_and_status('A_PCT75', 'a_pct75')},
                {num_and_status('A_PCT90', 'a_pct90')},
                UPPER(TRIM(COALESCE(ANNUAL, ''))) = 'TRUE' AS annual_only_flag,
                UPPER(TRIM(COALESCE(HOURLY, ''))) = 'TRUE' AS hourly_only_flag,
                'data/raw/bls_oews/2025/' || _SOURCE_FILE AS source_file
            FROM '{src}'
        ) TO '{out_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 100000)
    """
    con.execute(sql)
    n = con.execute(f"SELECT COUNT(*) FROM '{out_path.as_posix()}'").fetchall()[0][0]
    print(f"  -> {out_path.relative_to(REPO_ROOT)}: {n:,} rows")
    return n


def build_lca_cases(con: duckdb.DuckDBPyConnection, stage_dir: Path, out_dir: Path) -> int:
    """Build lca_cases.parquet from all staged LCA workbooks without dropping appearances."""
    print("[transform] Building lca_cases.parquet...")
    staged = sorted(stage_dir.glob("lca_*.parquet"))
    if not staged:
        raise FileNotFoundError(f"No staged LCA parquet files found in {stage_dir}")
    glob_expr = (stage_dir / "lca_*.parquet").as_posix()
    out_path = out_dir / "lca_cases.parquet"

    def parse_date_sql(col: str) -> str:
        # fastexcel emits ISO 'YYYY-MM-DD HH:MM:SS' or 'YYYY-MM-DD'; fallback handles Excel serials if any.
        return f"""COALESCE(
            TRY_CAST(SUBSTR(NULLIF(TRIM({col}), ''), 1, 10) AS DATE),
            CASE
                WHEN TRY_CAST(NULLIF(TRIM({col}), '') AS DOUBLE) BETWEEN 20000 AND 70000
                THEN DATE '1899-12-30' + CAST(FLOOR(TRY_CAST(TRIM({col}) AS DOUBLE)) AS INTEGER)
                ELSE NULL
            END
        )"""

    def unit_norm_sql(col: str) -> str:
        return f"""CASE UPPER(TRIM(COALESCE({col}, '')))
            WHEN 'YEAR' THEN 'Year'
            WHEN 'ANNUAL' THEN 'Year'
            WHEN 'HOUR' THEN 'Hour'
            WHEN 'HOURLY' THEN 'Hour'
            WHEN 'WEEK' THEN 'Week'
            WHEN 'WEEKLY' THEN 'Week'
            WHEN 'BI-WEEKLY' THEN 'Bi-Weekly'
            WHEN 'BIWEEKLY' THEN 'Bi-Weekly'
            WHEN 'BI WEEKLY' THEN 'Bi-Weekly'
            WHEN 'MONTH' THEN 'Month'
            WHEN 'MONTHLY' THEN 'Month'
            WHEN '' THEN NULL
            ELSE 'UNRECOGNIZED'
        END"""

    def factor_sql(unit_col: str) -> str:
        return f"""CASE {unit_col}
            WHEN 'Year' THEN CAST(1 AS SMALLINT)
            WHEN 'Month' THEN CAST(12 AS SMALLINT)
            WHEN 'Bi-Weekly' THEN CAST(26 AS SMALLINT)
            WHEN 'Week' THEN CAST(52 AS SMALLINT)
            WHEN 'Hour' THEN CAST({HOURS_PER_YEAR} AS SMALLINT)
            ELSE NULL
        END"""

    def suspect_sql(val_col: str, unit_col: str) -> str:
        return f"""CASE
            WHEN {val_col} IS NULL THEN FALSE
            WHEN {val_col} <= 0 THEN TRUE
            WHEN {unit_col} = 'Hour' AND {val_col} >= 1000 THEN TRUE
            WHEN {unit_col} = 'Week' AND {val_col} >= 50000 THEN TRUE
            WHEN {unit_col} = 'Bi-Weekly' AND {val_col} >= 100000 THEN TRUE
            WHEN {unit_col} = 'Month' AND {val_col} >= 200000 THEN TRUE
            WHEN {unit_col} = 'Year' AND {val_col} < 1000 THEN TRUE
            ELSE FALSE
        END"""

    def norm_employer_sql(col: str) -> str:
        s = f"UPPER(TRIM(COALESCE({col}, '')))"
        s = f"REGEXP_REPLACE({s}, '[.,]', '', 'g')"
        s = f"REGEXP_REPLACE({s}, '\\s+', ' ', 'g')"
        s = (
            f"TRIM(REGEXP_REPLACE({s}, "
            "'\\s+(INCORPORATED|INC|LLC|LLP|PLLC|CORPORATION|CORP|COMPANY|CO|LIMITED|LTD|LP|PC)$', '', 'g'))"
        )
        return f"NULLIF({s}, '')"

    def parse_wage_sql(col: str) -> str:
        return f"TRY_CAST(REPLACE(REPLACE(NULLIF(TRIM({col}), ''), '$', ''), ',', '') AS DOUBLE)"

    sql = f"""
        COPY (
            WITH base AS (
                SELECT
                    NULLIF(TRIM(CASE_NUMBER), '') AS case_number,
                    NULLIF(TRIM(CASE_STATUS), '') AS case_status_raw,
                    UPPER(TRIM(COALESCE(CASE_STATUS, ''))) AS case_status_normalized,
                    {parse_date_sql('RECEIVED_DATE')} AS received_date,
                    {parse_date_sql('DECISION_DATE')} AS decision_date,
                    {parse_date_sql('ORIGINAL_CERT_DATE')} AS original_cert_date,
                    {parse_date_sql('BEGIN_DATE')} AS begin_date,
                    {parse_date_sql('END_DATE')} AS end_date,
                    NULLIF(TRIM(VISA_CLASS), '') AS visa_class,
                    UPPER(TRIM(COALESCE(VISA_CLASS, ''))) = 'H-1B' AS is_h1b,
                    NULLIF(TRIM(JOB_TITLE), '') AS job_title,
                    NULLIF(REGEXP_REPLACE(UPPER(TRIM(COALESCE(JOB_TITLE, ''))), '\\s+', ' ', 'g'), '') AS job_title_normalized,
                    NULLIF(TRIM(SOC_CODE), '') AS soc_code_raw,
                    CASE
                        WHEN REGEXP_MATCHES(TRIM(COALESCE(SOC_CODE, '')), '^[0-9]{{2}}-[0-9]{{4}}(\\.[0-9]{{2}})?$')
                        THEN SUBSTR(TRIM(SOC_CODE), 1, 7)
                        WHEN REGEXP_MATCHES(TRIM(COALESCE(SOC_CODE, '')), '^[0-9]{{6}}$')
                        THEN SUBSTR(TRIM(SOC_CODE), 1, 2) || '-' || SUBSTR(TRIM(SOC_CODE), 3, 4)
                        ELSE NULL
                    END AS soc_code,
                    CASE
                        WHEN REGEXP_MATCHES(TRIM(COALESCE(SOC_CODE, '')), '^[0-9]{{2}}-[0-9]{{4}}\\.[0-9]{{2}}$')
                        THEN TRIM(SOC_CODE)
                        ELSE NULL
                    END AS soc_code_onet_raw,
                    NULLIF(TRIM(SOC_TITLE), '') AS soc_title,
                    CASE UPPER(TRIM(COALESCE(FULL_TIME_POSITION, '')))
                        WHEN 'Y' THEN TRUE WHEN 'YES' THEN TRUE
                        WHEN 'N' THEN FALSE WHEN 'NO' THEN FALSE
                        ELSE NULL
                    END AS full_time_position,
                    TRY_CAST(NULLIF(TRIM(TOTAL_WORKER_POSITIONS), '') AS INTEGER) AS total_worker_positions,
                    TRY_CAST(NULLIF(TRIM(NEW_EMPLOYMENT), '') AS INTEGER) AS new_employment,
                    TRY_CAST(NULLIF(TRIM(CONTINUED_EMPLOYMENT), '') AS INTEGER) AS continued_employment,
                    TRY_CAST(NULLIF(TRIM(CHANGE_PREVIOUS_EMPLOYMENT), '') AS INTEGER) AS change_previous_employment,
                    TRY_CAST(NULLIF(TRIM(NEW_CONCURRENT_EMPLOYMENT), '') AS INTEGER) AS new_concurrent_employment,
                    TRY_CAST(NULLIF(TRIM(CHANGE_EMPLOYER), '') AS INTEGER) AS change_employer,
                    TRY_CAST(NULLIF(TRIM(AMENDED_PETITION), '') AS INTEGER) AS amended_petition,
                    NULLIF(TRIM(EMPLOYER_NAME), '') AS employer_name,
                    {norm_employer_sql('EMPLOYER_NAME')} AS employer_name_normalized,
                    NULLIF(TRIM(TRADE_NAME_DBA), '') AS trade_name_dba,
                    NULLIF(TRIM(EMPLOYER_FEIN), '') AS employer_fein,
                    NULLIF(UPPER(TRIM(EMPLOYER_CITY)), '') AS employer_city,
                    NULLIF(UPPER(TRIM(EMPLOYER_STATE)), '') AS employer_state,
                    NULLIF(TRIM(EMPLOYER_POSTAL_CODE), '') AS employer_postal_code,
                    NULLIF(UPPER(TRIM(EMPLOYER_COUNTRY)), '') AS employer_country,
                    NULLIF(TRIM(NAICS_CODE), '') AS naics_code,
                    TRY_CAST(NULLIF(TRIM(WORKSITE_WORKERS), '') AS INTEGER) AS worksite_workers,
                    NULLIF(TRIM(SECONDARY_ENTITY), '') AS secondary_entity,
                    NULLIF(TRIM(SECONDARY_ENTITY_BUSINESS_NAME), '') AS secondary_entity_business_name,
                    NULLIF(UPPER(TRIM(WORKSITE_CITY)), '') AS worksite_city,
                    NULLIF(UPPER(TRIM(WORKSITE_COUNTY)), '') AS worksite_county,
                    {_norm_county_sql('WORKSITE_COUNTY')} AS worksite_county_normalized,
                    NULLIF(UPPER(TRIM(WORKSITE_STATE)), '') AS worksite_state,
                    NULLIF(TRIM(WORKSITE_POSTAL_CODE), '') AS worksite_postal_code,
                    TRY_CAST(NULLIF(TRIM(TOTAL_WORKSITE_LOCATIONS), '') AS INTEGER) AS total_worksite_locations,
                    {parse_wage_sql('WAGE_RATE_OF_PAY_FROM')} AS wage_rate_of_pay_from,
                    {parse_wage_sql('WAGE_RATE_OF_PAY_TO')} AS wage_rate_of_pay_to,
                    NULLIF(TRIM(WAGE_UNIT_OF_PAY), '') AS wage_unit_of_pay,
                    {unit_norm_sql('WAGE_UNIT_OF_PAY')} AS wage_unit_normalized,
                    {parse_wage_sql('PREVAILING_WAGE')} AS prevailing_wage,
                    NULLIF(TRIM(PW_UNIT_OF_PAY), '') AS pw_unit_of_pay,
                    {unit_norm_sql('PW_UNIT_OF_PAY')} AS pw_unit_normalized,
                    NULLIF(TRIM(PW_TRACKING_NUMBER), '') AS pw_tracking_number,
                    NULLIF(UPPER(TRIM(PW_WAGE_LEVEL)), '') AS reported_pw_wage_level,
                    NULLIF(TRIM(PW_OES_YEAR), '') AS pw_oes_year,
                    NULLIF(TRIM(PW_OTHER_SOURCE), '') AS pw_other_source,
                    NULLIF(TRIM(PW_OTHER_YEAR), '') AS pw_other_year,
                    NULLIF(TRIM(PW_SURVEY_PUBLISHER), '') AS pw_survey_publisher,
                    NULLIF(TRIM(PW_SURVEY_NAME), '') AS pw_survey_name,
                    NULLIF(TRIM(H_1B_DEPENDENT), '') AS h_1b_dependent,
                    NULLIF(TRIM(WILLFUL_VIOLATOR), '') AS willful_violator,
                    NULLIF(TRIM(SUPPORT_H1B), '') AS support_h1b,
                    NULLIF(TRIM(STATUTORY_BASIS), '') AS statutory_basis,
                    NULLIF(TRIM(APPENDIX_A_ATTACHED), '') AS appendix_a_attached,
                    NULLIF(TRIM(PUBLIC_DISCLOSURE), '') AS public_disclosure,
                    NULLIF(TRIM(LAWFIRM_NAME_BUSINESS_NAME), '') AS lawfirm_name,
                    NULLIF(TRIM(LAWFIRM_BUSINESS_FEIN), '') AS lawfirm_business_fein,
                    _SOURCE_FISCAL_YEAR AS source_fiscal_year,
                    _SOURCE_QUARTER AS source_quarter,
                    'data/raw/lca/fy' || CAST(_SOURCE_FISCAL_YEAR AS VARCHAR) || '/' || _SOURCE_FILE AS source_file
                FROM '{glob_expr}'
            ),
            enriched AS (
                SELECT
                    *,
                    {factor_sql('wage_unit_normalized')} AS wage_annualization_factor,
                    {suspect_sql('wage_rate_of_pay_from', 'wage_unit_normalized')} AS wage_from_suspect_flag,
                    {suspect_sql('wage_rate_of_pay_to', 'wage_unit_normalized')} AS wage_to_suspect_flag,
                    (wage_unit_normalized = 'UNRECOGNIZED') AS wage_unit_unrecognized_flag,
                    {factor_sql('pw_unit_normalized')} AS pw_annualization_factor,
                    {suspect_sql('prevailing_wage', 'pw_unit_normalized')} AS pw_suspect_flag,
                    -- Active OFLC wage year on decision_date (2025-26 revised effective 2025-08-01; standard Jul 1 – Jun 30)
                    CASE
                        WHEN decision_date BETWEEN DATE '2021-07-01' AND DATE '2022-06-30' THEN '2021-22'
                        WHEN decision_date BETWEEN DATE '2022-07-01' AND DATE '2023-06-30' THEN '2022-23'
                        WHEN decision_date BETWEEN DATE '2023-07-01' AND DATE '2024-06-30' THEN '2023-24'
                        WHEN decision_date BETWEEN DATE '2024-07-01' AND DATE '2025-06-30' THEN '2024-25'
                        WHEN decision_date BETWEEN DATE '2025-07-01' AND DATE '2026-06-30' THEN '2025-26'
                        WHEN decision_date BETWEEN DATE '2026-07-01' AND DATE '2027-06-30' THEN '2026-27'
                        ELSE NULL
                    END AS decision_date_wage_year,
                    COUNT(*) OVER (PARTITION BY case_number) AS case_appearance_count,
                    ROW_NUMBER() OVER (
                        PARTITION BY case_number
                        ORDER BY
                            decision_date DESC NULLS LAST,
                            source_fiscal_year DESC,
                            source_quarter DESC,
                            received_date DESC NULLS LAST,
                            source_file DESC
                    ) AS _case_rn,
                    ROW_NUMBER() OVER (
                        PARTITION BY
                            case_number, case_status_normalized, decision_date, worksite_city,
                            worksite_county_normalized, worksite_state, worksite_postal_code,
                            wage_rate_of_pay_from, wage_unit_normalized, prevailing_wage,
                            soc_code_raw, employer_name_normalized
                        ORDER BY
                            source_fiscal_year DESC,
                            source_quarter DESC,
                            source_file DESC
                    ) AS _content_rn
                FROM base
            )
            SELECT
                case_number,
                case_status_raw AS case_status,
                case_status_normalized,
                received_date,
                decision_date,
                original_cert_date,
                begin_date,
                end_date,
                source_fiscal_year,
                source_quarter,
                decision_date_wage_year,
                CAST(case_appearance_count AS SMALLINT) AS case_appearance_count,
                (_case_rn = 1) AS is_latest_appearance,
                (_content_rn > 1) AS is_duplicate_content_row,
                visa_class,
                is_h1b,
                job_title,
                job_title_normalized,
                soc_code_raw,
                soc_code,
                soc_code_onet_raw,
                soc_title,
                full_time_position,
                total_worker_positions,
                new_employment,
                continued_employment,
                change_previous_employment,
                new_concurrent_employment,
                change_employer,
                amended_petition,
                employer_name,
                employer_name_normalized,
                trade_name_dba,
                employer_fein,
                employer_city,
                employer_state,
                employer_postal_code,
                employer_country,
                naics_code,
                worksite_workers,
                secondary_entity,
                secondary_entity_business_name,
                worksite_city,
                worksite_county,
                worksite_county_normalized,
                worksite_state,
                worksite_postal_code,
                total_worksite_locations,
                wage_rate_of_pay_from,
                wage_rate_of_pay_to,
                wage_unit_of_pay,
                wage_unit_normalized,
                wage_annualization_factor,
                CASE
                    WHEN NOT wage_from_suspect_flag AND wage_annualization_factor IS NOT NULL
                    THEN ROUND(wage_rate_of_pay_from * wage_annualization_factor, 2)
                    ELSE NULL
                END AS wage_from_annualized,
                CASE
                    WHEN NOT wage_to_suspect_flag AND wage_annualization_factor IS NOT NULL
                    THEN ROUND(wage_rate_of_pay_to * wage_annualization_factor, 2)
                    ELSE NULL
                END AS wage_to_annualized,
                wage_from_suspect_flag,
                wage_to_suspect_flag,
                wage_unit_unrecognized_flag,
                prevailing_wage,
                pw_unit_of_pay,
                pw_unit_normalized,
                pw_annualization_factor,
                CASE
                    WHEN NOT pw_suspect_flag AND pw_annualization_factor IS NOT NULL
                    THEN ROUND(prevailing_wage * pw_annualization_factor, 2)
                    ELSE NULL
                END AS pw_annualized,
                pw_suspect_flag,
                reported_pw_wage_level,
                pw_oes_year,
                pw_tracking_number,
                pw_other_source,
                pw_other_year,
                pw_survey_publisher,
                pw_survey_name,
                h_1b_dependent,
                willful_violator,
                support_h1b,
                statutory_basis,
                appendix_a_attached,
                public_disclosure,
                lawfirm_name,
                lawfirm_business_fein,
                source_file
            FROM enriched
        ) TO '{out_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 100000)
    """
    con.execute(sql)
    n = con.execute(f"SELECT COUNT(*) FROM '{out_path.as_posix()}'").fetchall()[0][0]
    print(f"  -> {out_path.relative_to(REPO_ROOT)}: {n:,} rows")
    return n


def _read_csv_safe(path: Path) -> pl.DataFrame:
    """Read small CSVs strictly using UTF-8-sig, falling back to cp1252/latin-1.

    Handles legacy DOL files (e.g., 2021-22 oes_soc_occs.csv) that contain unescaped
    double quotes inside the final free-text description column by merging overflow
    fields back into the last column.
    """
    import csv
    import io

    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    reader = csv.reader(io.StringIO(text))
    header = [h.strip() for h in next(reader)]
    n_cols = len(header)
    records = []
    for row in reader:
        if not row or all(not c.strip() for c in row):
            continue
        if len(row) > n_cols:
            row = row[: n_cols - 1] + [",".join(row[n_cols - 1 :])]
        elif len(row) < n_cols:
            row = row + [""] * (n_cols - len(row))
        records.append(row)
    return pl.DataFrame(records, schema=header, orient="row")


def build_geography_crosswalk(con: duckdb.DuckDBPyConnection, out_dir: Path) -> int:
    """Build geography_crosswalk.parquet across all 6 OFLC wage years + OEWS 2025 match."""
    print("[transform] Building geography_crosswalk.parquet...")
    oews_path = out_dir / "occupational_wages.parquet"
    frames: list[pl.DataFrame] = []

    for wy, _, _, _, _ in OFLC_META:
        gpath = RAW_DIR / "oflc_wages" / wy / "Geography.csv"
        regime = "2020_census_msa_county" if wy in ("2025-26", "2026-27") else "pre_2020_census_necta"
        df = _read_csv_safe(gpath)
        df = df.rename({c: c.strip() for c in df.columns}).select([
            pl.lit(wy).alias("wage_series"),
            pl.lit(regime).alias("geo_regime"),
            pl.col("Area").str.strip_chars().replace("", None).alias("area_code"),
            pl.col("AreaName").str.strip_chars().replace("", None).alias("area_name"),
            pl.col("StateAb").str.strip_chars().str.to_uppercase().replace("", None).alias("state_abbr"),
            pl.col("State").str.strip_chars().replace("", None).alias("state_name"),
            pl.col("CountyTownName").str.strip_chars().replace("", None).alias("county_town_name"),
            pl.lit(f"data/raw/oflc_wages/{wy}/Geography.csv").alias("source_file"),
        ])
        frames.append(df)

    geo_all = pl.concat(frames, how="vertical")
    con.register("_geo_all", geo_all.to_arrow())

    out_path = out_dir / "geography_crosswalk.parquet"
    oews_cte = (
        f"""
        oews_areas AS (
            SELECT DISTINCT area_code, area_title AS bls_oews_area_title, area_type AS bls_oews_area_type
            FROM '{oews_path.as_posix()}'
        )
        """
        if oews_path.exists()
        else """
        oews_areas AS (
            SELECT CAST(NULL AS VARCHAR) AS area_code, CAST(NULL AS VARCHAR) AS bls_oews_area_title,
                   CAST(NULL AS TINYINT) AS bls_oews_area_type
            WHERE FALSE
        )
        """
    )

    sql = f"""
        COPY (
            WITH geo AS (
                SELECT
                    wage_series,
                    geo_regime,
                    area_code,
                    area_name,
                    state_abbr,
                    state_name,
                    county_town_name,
                    {_norm_county_sql('county_town_name')} AS county_name_normalized,
                    CASE
                        WHEN LOWER(COALESCE(area_name, '')) LIKE '%nonmetropolitan%' THEN 'nonmetropolitan'
                        ELSE 'metropolitan_or_necta'
                    END AS area_type_oflc,
                    source_file
                FROM _geo_all
            ),
            {oews_cte}
            SELECT
                g.wage_series,
                g.geo_regime,
                g.area_code,
                g.area_name,
                g.state_abbr,
                g.state_name,
                g.county_town_name,
                g.county_name_normalized,
                g.area_type_oflc,
                (o.area_code IS NOT NULL) AS in_bls_oews_2025,
                o.bls_oews_area_title,
                o.bls_oews_area_type,
                g.source_file
            FROM geo g
            LEFT JOIN oews_areas o ON g.area_code = o.area_code
        ) TO '{out_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """
    con.execute(sql)
    con.unregister("_geo_all")
    n = con.execute(f"SELECT COUNT(*) FROM '{out_path.as_posix()}'").fetchall()[0][0]
    print(f"  -> {out_path.relative_to(REPO_ROOT)}: {n:,} rows")
    return n


def _read_onet_xlsx(filename: str) -> pl.DataFrame:
    path = RAW_DIR / "onet" / "31.1" / filename
    wb = fastexcel.read_excel(str(path))
    df = wb.load_sheet(0, dtypes="string").to_polars()
    del wb
    return df


def build_occupations(con: duckdb.DuckDBPyConnection, out_dir: Path) -> int:
    """Build occupations.parquet from O*NET 31.1, OFLC 2026-27/2021-22 metadata, and OEWS 2025."""
    print("[transform] Building occupations.parquet...")

    # Core O*NET 31.1 occupation list
    occ = _read_onet_xlsx("Occupation Data.xlsx").rename({
        "O*NET-SOC Code": "onet_soc_code",
        "Title": "title",
        "Description": "description",
    }).with_columns([
        pl.col("onet_soc_code").str.strip_chars(),
        pl.col("onet_soc_code").str.slice(0, 7).alias("soc_code"),
    ])

    # Job Zones + Reference
    jz = _read_onet_xlsx("Job Zones.xlsx").select([
        pl.col("O*NET-SOC Code").str.strip_chars().alias("onet_soc_code"),
        pl.col("Job Zone").cast(pl.Float64).cast(pl.Int8).alias("job_zone"),
        pl.col("Date").alias("job_zone_date"),
    ])
    jzr = _read_onet_xlsx("Job Zone Reference.xlsx").select([
        pl.col("Job Zone").cast(pl.Float64).cast(pl.Int8).alias("job_zone"),
        pl.col("Name").alias("job_zone_name"),
    ])
    # Note: O*NET 31.1 Job Zone Reference combines 1-2 or lists rows carefully; check uniqueness
    jzr = jzr.unique(subset=["job_zone"], keep="first")
    jz = jz.join(jzr, on="job_zone", how="left")

    # Education (Scale RL preferred, falling back to RQ for newer occupations such as 15-2051.00).
    # Note: Recommend Suppress can be NULL (meaning not suppressed), so fill_null("N") is required.
    edu_all = _read_onet_xlsx("Education.xlsx").filter(
        pl.col("Scale ID").is_in(["RL", "RQ"])
        & (pl.col("Recommend Suppress").fill_null("N") != "Y")
    ).with_columns([
        pl.col("O*NET-SOC Code").str.strip_chars().alias("onet_soc_code"),
        pl.col("Scale ID").alias("edu_scale"),
        pl.col("Category").cast(pl.Float64).cast(pl.Int8).alias("edu_cat"),
        pl.col("Data Value").cast(pl.Float64).alias("pct"),
    ])
    # Pick one scale per occupation: prefer RL if present, else RQ
    rl_occs = set(edu_all.filter(pl.col("edu_scale") == "RL")["onet_soc_code"].to_list())
    edu_raw = edu_all.filter(
        (pl.col("edu_scale") == "RL")
        | ((pl.col("edu_scale") == "RQ") & (~pl.col("onet_soc_code").is_in(list(rl_occs))))
    )
    edu_cats = _read_onet_xlsx("Education Categories.xlsx").filter(
        pl.col("Scale ID").is_in(["RL", "RQ"])
    ).select([
        pl.col("Scale ID").alias("edu_scale"),
        pl.col("Category").cast(pl.Float64).cast(pl.Int8).alias("edu_cat"),
        pl.col("Category Description").alias("edu_cat_desc"),
    ]).unique(subset=["edu_scale", "edu_cat"])

    edu_modal = (
        edu_raw.sort(["onet_soc_code", "pct"], descending=[False, True])
        .group_by("onet_soc_code")
        .first()
        .join(edu_cats, on=["edu_scale", "edu_cat"], how="left")
        .select([
            "onet_soc_code",
            pl.col("edu_scale").alias("onet_education_scale"),
            pl.col("edu_cat_desc").alias("onet_modal_education"),
            pl.col("pct").round(2).alias("onet_modal_education_pct"),
        ])
    )
    # Match Bachelor's degree or higher from Education Categories text
    bach_cats = edu_cats.filter(
        pl.col("edu_cat_desc").str.contains("(?i)bachelor|post-baccalaureate|master|doctor|professional degree|post-master")
    )["edu_cat"].unique().to_list()
    edu_bach = (
        edu_raw.filter(pl.col("edu_cat").is_in(bach_cats))
        .group_by("onet_soc_code")
        .agg(pl.col("pct").sum().round(2).alias("onet_bachelors_plus_pct"))
    )

    # Alternate / Reported Job Titles
    jt = _read_onet_xlsx("Job Titles.xlsx").select([
        pl.col("O*NET-SOC Code").str.strip_chars().alias("onet_soc_code"),
        pl.col("Job Title").str.strip_chars().alias("alt_title"),
    ]).drop_nulls().filter(pl.col("alt_title") != "")
    jt_agg = (
        jt.unique(subset=["onet_soc_code", "alt_title"])
        .sort(["onet_soc_code", "alt_title"])
        .group_by("onet_soc_code")
        .agg([
            pl.col("alt_title").count().cast(pl.Int32).alias("alternate_titles_count"),
            pl.col("alt_title").slice(0, 15).str.join(" | ").alias("alternate_titles_sample"),
        ])
    )

    rt = _read_onet_xlsx("Sample of Reported Titles.xlsx").select([
        pl.col("O*NET-SOC Code").str.strip_chars().alias("onet_soc_code"),
        pl.col("Reported Job Title").str.strip_chars().alias("reported_title"),
    ]).drop_nulls().filter(pl.col("reported_title") != "")
    rt_agg = (
        rt.unique(subset=["onet_soc_code", "reported_title"])
        .sort(["onet_soc_code", "reported_title"])
        .group_by("onet_soc_code")
        .agg(pl.col("reported_title").str.join(" | ").alias("reported_titles_sample"))
    )

    # Core Tasks
    tasks = _read_onet_xlsx("Task Statements.xlsx").select([
        pl.col("O*NET-SOC Code").str.strip_chars().alias("onet_soc_code"),
        pl.col("Task").str.strip_chars().alias("task"),
        pl.col("Task Type").str.strip_chars().alias("task_type"),
        pl.col("Incumbents Responding").cast(pl.Float64).alias("n_resp"),
    ]).drop_nulls(subset=["task"])
    tasks_core = (
        tasks.filter(pl.col("task_type") == "Core")
        .sort(["onet_soc_code", "n_resp"], descending=[False, True], nulls_last=True)
        .group_by("onet_soc_code")
        .agg([
            pl.col("task").count().cast(pl.Int32).alias("core_tasks_count"),
            pl.col("task").slice(0, 5).str.join(" | ").alias("top_core_tasks"),
        ])
    )

    # Essential Skills (Importance scale IM, non-suppressed, not flagged Not Relevant)
    skills = _read_onet_xlsx("Essential Skills.xlsx").filter(
        (pl.col("Scale ID") == "IM")
        & (pl.col("Recommend Suppress") != "Y")
        & (pl.col("Not Relevant").fill_null("N") != "Y")
    ).select([
        pl.col("O*NET-SOC Code").str.strip_chars().alias("onet_soc_code"),
        pl.col("Element Name").str.strip_chars().alias("skill"),
        pl.col("Data Value").cast(pl.Float64).alias("im_score"),
    ]).drop_nulls(subset=["skill", "im_score"])
    skills_agg = (
        skills.sort(["onet_soc_code", "im_score"], descending=[False, True])
        .group_by("onet_soc_code")
        .agg(pl.col("skill").slice(0, 8).str.join(" | ").alias("top_essential_skills"))
    )

    # Hot Technology Software Skills
    sw_raw = _read_onet_xlsx("Software Skills.xlsx")
    sw_col = "Workplace Example" if "Workplace Example" in sw_raw.columns else "Example"
    sw = sw_raw.filter(
        pl.col("Hot Technology") == "Y"
    ).select([
        pl.col("O*NET-SOC Code").str.strip_chars().alias("onet_soc_code"),
        pl.col(sw_col).str.strip_chars().alias("tool"),
    ]).drop_nulls().filter(pl.col("tool") != "")
    sw_agg = (
        sw.unique(subset=["onet_soc_code", "tool"])
        .sort(["onet_soc_code", "tool"])
        .group_by("onet_soc_code")
        .agg([
            pl.col("tool").count().cast(pl.Int32).alias("hot_tech_software_count"),
            pl.col("tool").slice(0, 12).str.join(" | ").alias("hot_tech_software_sample"),
        ])
    )

    # OFLC 2026-27 Appendix A Education + Job Zone + Crosswalk
    app_wb = fastexcel.read_excel(str(RAW_DIR / "oflc_wages/2026-27/Wage Year 2026-27 Appendix A, Job Zone, and Education.xlsx"))
    oflc_app_edu = app_wb.load_sheet("All SOC Codes (Education)", dtypes="string").to_polars()
    oflc_app_jz = app_wb.load_sheet("All SOC Codes (Job Zones)", dtypes="string").to_polars()
    del app_wb

    oflc_edu_col = next((c for c in oflc_app_edu.columns if "education" in c.lower()), None)
    oflc_onet_col = next((c for c in oflc_app_edu.columns if "o*net" in c.lower() or "onet" in c.lower()), oflc_app_edu.columns[0])
    oflc_edu = oflc_app_edu.select([
        pl.col(oflc_onet_col).str.strip_chars().alias("onet_soc_code"),
        pl.col(oflc_edu_col).str.strip_chars().alias("oflc_2026_27_education"),
    ]).unique(subset=["onet_soc_code"]) if oflc_edu_col else pl.DataFrame({"onet_soc_code": [], "oflc_2026_27_education": []})

    oflc_jz_col = next((c for c in oflc_app_jz.columns if "job zone" in c.lower()), None)
    oflc_jz_onet_col = next((c for c in oflc_app_jz.columns if "o*net" in c.lower() or "onet" in c.lower()), oflc_app_jz.columns[0])
    oflc_jz = oflc_app_jz.select([
        pl.col(oflc_jz_onet_col).str.strip_chars().alias("onet_soc_code"),
        pl.col(oflc_jz_col).cast(pl.Float64).cast(pl.Int8).alias("oflc_2026_27_job_zone"),
    ]).unique(subset=["onet_soc_code"]) if oflc_jz_col else pl.DataFrame({"onet_soc_code": [], "oflc_2026_27_job_zone": []})

    # OFLC 2026-27 xwalk_plus.csv (O*NET -> OES/SOC aggregation mapping)
    xw_26 = _read_csv_safe(RAW_DIR / "oflc_wages/2026-27/xwalk_plus.csv").select([
        pl.col("OnetCode").str.strip_chars().alias("onet_soc_code"),
        pl.col("OES_SOCCODE").str.strip_chars().alias("oflc_oes_soc_code"),
        pl.col("OES_SOCTITLE").str.strip_chars().alias("oflc_oes_soc_title"),
    ]).unique(subset=["onet_soc_code"])

    # BLS OEWS 2025 distinct SOC codes
    oews_path = out_dir / "occupational_wages.parquet"
    oews_socs = set()
    if oews_path.exists():
        oews_socs = {
            r[0]
            for r in con.execute(
                f"SELECT DISTINCT soc_code FROM '{oews_path.as_posix()}' WHERE soc_code IS NOT NULL"
            ).fetchall()
        }

    # Combine O*NET rows
    combined = (
        occ.join(jz, on="onet_soc_code", how="left")
        .join(edu_modal, on="onet_soc_code", how="left")
        .join(edu_bach, on="onet_soc_code", how="left")
        .join(jt_agg, on="onet_soc_code", how="left")
        .join(rt_agg, on="onet_soc_code", how="left")
        .join(tasks_core, on="onet_soc_code", how="left")
        .join(skills_agg, on="onet_soc_code", how="left")
        .join(sw_agg, on="onet_soc_code", how="left")
        .join(oflc_edu, on="onet_soc_code", how="left")
        .join(oflc_jz, on="onet_soc_code", how="left")
        .join(xw_26, on="onet_soc_code", how="left")
        .with_columns([
            pl.lit(True).alias("is_onet_detailed"),
            pl.lit("2018_SOC").alias("soc_taxonomy"),
            pl.lit("onet_31_1").alias("record_source"),
            pl.col("oflc_oes_soc_code").is_not_null().alias("in_oflc_2026_27_xwalk"),
            (
                pl.col("soc_code").is_in(list(oews_socs))
                | pl.col("oflc_oes_soc_code").is_in(list(oews_socs))
            ).alias("in_oews_2025"),
            pl.lit("O*NET 31.1 (Dec 2026)").alias("release_version"),
            pl.lit("data/raw/onet/31.1/Occupation Data.xlsx").alias("source_file"),
        ])
    )

    # Supplement with OFLC 2026-27 OES/SOC codes not present as exact 6-digit O*NET base codes
    existing_soc6 = set(combined["soc_code"].to_list())
    oes_26 = _read_csv_safe(RAW_DIR / "oflc_wages/2026-27/oes_soc_occs.csv").select([
        pl.col("soccode").str.strip_chars().alias("soc_code"),
        pl.col("Title").str.strip_chars().alias("title"),
        pl.col("Description").str.strip_chars().alias("description"),
    ]).filter(~pl.col("soc_code").is_in(list(existing_soc6)))

    # Supplement with legacy 2021-22 (2010 SOC / OEWS 2019 Hybrid) codes not in 2018 SOC set
    oes_21_raw = _read_csv_safe(RAW_DIR / "oflc_wages/2021-22/oes_soc_occs.csv").select([
        pl.col("soccode").str.strip_chars().alias("soc_code"),
        pl.col("soctitle").str.strip_chars().alias("title"),
        pl.col("socdefinition").str.strip_chars().alias("description"),
    ]).unique(subset=["soc_code"])
    all_2018_socs = existing_soc6 | set(oes_26["soc_code"].to_list())
    oes_21_legacy = oes_21_raw.filter(~pl.col("soc_code").is_in(list(all_2018_socs)))

    def _pad_supp(df_supp: pl.DataFrame, tax: str, src_tag: str, rel: str, sf: str) -> pl.DataFrame:
        return df_supp.with_columns([
            pl.col("soc_code").alias("onet_soc_code"),
            pl.lit(False).alias("is_onet_detailed"),
            pl.lit(tax).alias("soc_taxonomy"),
            pl.lit(src_tag).alias("record_source"),
            pl.lit(tax == "2018_SOC").alias("in_oflc_2026_27_xwalk"),
            pl.col("soc_code").is_in(list(oews_socs)).alias("in_oews_2025"),
            pl.lit(rel).alias("release_version"),
            pl.lit(sf).alias("source_file"),
        ])

    supp_parts = []
    if oes_26.height > 0:
        supp_parts.append(_pad_supp(
            oes_26, "2018_SOC", "oflc_oes_2026_27_only",
            "OFLC 2026-27 oes_soc_occs.csv", "data/raw/oflc_wages/2026-27/oes_soc_occs.csv",
        ))
    if oes_21_legacy.height > 0:
        supp_parts.append(_pad_supp(
            oes_21_legacy, "2010_SOC_or_2019_Hybrid", "oflc_2021_22_legacy_only",
            "OFLC 2021-22 oes_soc_occs.csv", "data/raw/oflc_wages/2021-22/oes_soc_occs.csv",
        ))

    if supp_parts:
        combined = pl.concat([combined, *supp_parts], how="diagonal_relaxed")

    # Add explicit SOC taxonomy / crosswalk note for Data Scientists and aggregated codes
    combined = combined.with_columns(
        pl.when(pl.col("soc_code") == "15-2051")
        .then(pl.lit("2018 SOC code active in OFLC 2022-23+; 2021-22 mapped OEWS 2019 Hybrid 15-2098 to 2010 SOC 15-2099."))
        .when(pl.col("soc_code") == "15-2099")
        .then(pl.lit("2010 SOC code used in OFLC 2021-22 (received OEWS 2019 Hybrid 15-2098 wage estimate for Data Scientists & Math Science)."))
        .when(pl.col("oflc_oes_soc_code").is_not_null() & (pl.col("oflc_oes_soc_code") != pl.col("soc_code")))
        .then(pl.lit("Mapped by OFLC xwalk_plus.csv to broad/aggregated OES SOC code."))
        .otherwise(pl.lit(None, dtype=pl.Utf8))
        .alias("mapping_notes")
    ).sort(["soc_taxonomy", "onet_soc_code"])

    out_path = out_dir / "occupations.parquet"
    combined.write_parquet(out_path, compression="zstd")
    n = combined.height
    print(f"  -> {out_path.relative_to(REPO_ROOT)}: {n:,} rows "
          f"(O*NET 31.1={occ.height:,}, OFLC 2026-27 only={oes_26.height:,}, legacy 2021-22 only={oes_21_legacy.height:,})")
    del combined
    gc.collect()
    return n


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 5 standardized analytical Parquet tables.")
    parser.add_argument("--mode", choices=["sample", "full"], default="full")
    parser.add_argument("--sample-rows", type=int, default=10000, help="Rows per OFLC CSV in sample mode.")
    args = parser.parse_args()

    if args.mode == "sample":
        stage_dir = PROCESSED_DIR / "_sample_stage"
        out_dir = PROCESSED_DIR / "_sample"
        oflc_sample = args.sample_rows
    else:
        stage_dir = PROCESSED_DIR / "_stage"
        out_dir = PROCESSED_DIR
        oflc_sample = None

    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = PROCESSED_DIR / "_duckdb_tmp"
    con = connect_duckdb(tmp_dir)
    try:
        print(f"=== Transforming datasets (mode={args.mode}, out_dir={out_dir.relative_to(REPO_ROOT)}) ===")
        build_prevailing_wages(con, out_dir, sample_rows=oflc_sample)
        build_occupational_wages(con, stage_dir, out_dir)
        build_geography_crosswalk(con, out_dir)
        build_occupations(con, out_dir)
        build_lca_cases(con, stage_dir, out_dir)
    finally:
        con.close()
    print("=== Transform complete ===")


if __name__ == "__main__":
    main()
