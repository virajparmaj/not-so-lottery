"""Phase 2 reproducible research analysis:
  1. SOC migration & job-title reclassification audit
  2. Verified employer entity consolidation (FEIN, HQ, law firm, corporate ownership)
  3. Multiple-worksite & prevailing-wage-source forensic audit

Reads only existing data/processed/ Parquet tables (scoped to FY2022 Q4, FY2024 Q4,
and FY2026 Q1-Q4 for LCA disclosures). Does NOT modify raw files or initial_findings.md.

Outputs:
  - reports/phase2/employer_entity_mapping.csv
  - reports/phase2/consolidated_employer_rankings.csv
  - stdout JSON summary for Phase 2 markdown reports
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data" / "processed"
REPORTS_DIR = REPO_ROOT / "reports" / "phase2"
PHASE1_REPORTS_DIR = REPO_ROOT / "reports" / "phase1"

TARGET_SOCS = (
    "15-2051", "15-2041", "15-1252", "13-2054", "15-2031", "13-1111",
    "15-1221", "15-1211", "15-1243", "15-1299", "13-2051", "13-2099", "15-2011",
)
CORE_6 = ("15-2051", "15-2041", "15-1252", "13-2054", "15-2031", "13-1111")

# Explicit, evidence-backed corporate entity mapping (NO fuzzy name-only merging).
# Tuple: (employer_name_normalized, consolidated_group, grouping_status, evidence_basis)
VERIFIED_AFFILIATE_MAP: list[tuple[str, str, str, str]] = [
    # Amazon
    ("AMAZONCOM SERVICES", "Amazon", "verified_affiliate_or_subsidiary", "Amazon primary retail/services entity; Seattle WA HQ; FEIN 82-0544687"),
    ("AMAZON DEVELOPMENT CENTER US", "Amazon", "verified_affiliate_or_subsidiary", "Amazon R&D subsidiary; Seattle WA HQ; FEIN 20-8424306"),
    ("AMAZON WEB SERVICES", "Amazon", "verified_affiliate_or_subsidiary", "Amazon cloud subsidiary; Seattle WA HQ; FEIN 20-4938068"),
    ("AMAZON DATA SERVICES", "Amazon", "verified_affiliate_or_subsidiary", "Amazon data-center subsidiary; Seattle WA HQ; FEIN 91-1986543"),
    ("ZOOX", "Amazon", "verified_affiliate_or_subsidiary", "Amazon autonomous-vehicle subsidiary (acquired 2020); Foster City CA"),
    ("AUDIBLE", "Amazon", "verified_affiliate_or_subsidiary", "Amazon audiobook subsidiary (acquired 2008); Newark NJ"),
    ("AMAZON ADVERTISING", "Amazon", "verified_affiliate_or_subsidiary", "Amazon advertising subsidiary; Seattle WA HQ; FEIN 42-1749823"),
    ("ANNAPURNA LABS (US)", "Amazon", "verified_affiliate_or_subsidiary", "Amazon semiconductor subsidiary (acquired 2015); Seattle WA HQ"),
    ("TWITCH INTERACTIVE", "Amazon", "verified_affiliate_or_subsidiary", "Amazon livestreaming subsidiary (acquired 2014); San Francisco CA"),
    # Alphabet / Google
    ("GOOGLE", "Alphabet (Google)", "verified_affiliate_or_subsidiary", "Alphabet core subsidiary; Mountain View CA HQ; BAL law firm"),
    ("WAYMO", "Alphabet (Google)", "verified_affiliate_or_subsidiary", "Alphabet autonomous-driving subsidiary; Mountain View CA HQ; BAL law firm"),
    ("VERILY HEALTH", "Alphabet (Google)", "verified_affiliate_or_subsidiary", "Alphabet life-sciences affiliate; shares BAL law firm (smaller entity, 15 FY26 domain LCAs)"),
    # Microsoft
    ("MICROSOFT", "Microsoft", "verified_affiliate_or_subsidiary", "Microsoft parent entity; Redmond WA HQ; FEIN 91-1144442"),
    ("LINKEDIN", "Microsoft", "verified_affiliate_or_subsidiary", "Microsoft wholly owned subsidiary (acquired 2016); Sunnyvale CA"),
    ("ACTIVISION PUBLISHING", "Microsoft", "verified_affiliate_or_subsidiary", "Microsoft gaming subsidiary (acquired Oct 2023); Santa Monica CA"),
    # ByteDance / TikTok
    ("BYTEDANCE", "ByteDance (TikTok)", "verified_affiliate_or_subsidiary", "Parent/affiliate operating entity; San Jose CA; shares Farrell LLP law firm"),
    ("TIKTOK", "ByteDance (TikTok)", "verified_affiliate_or_subsidiary", "ByteDance U.S. platform subsidiary; Culver City CA; shares Farrell LLP law firm"),
    # Deloitte
    ("DELOITTE CONSULTING", "Deloitte", "verified_affiliate_or_subsidiary", "Deloitte U.S. consulting practice; Philadelphia PA HQ; FEIN 06-1454513"),
    ("DELOITTE & TOUCHE", "Deloitte", "verified_affiliate_or_subsidiary", "Deloitte U.S. audit/risk practice; Philadelphia PA HQ; FEIN 13-3891517"),
    ("DELOITTE TAX", "Deloitte", "verified_affiliate_or_subsidiary", "Deloitte U.S. tax practice; Philadelphia PA HQ; FEIN 86-1065772"),
    ("DELOITTE SERVICES", "Deloitte", "verified_affiliate_or_subsidiary", "Deloitte U.S. shared services; Philadelphia PA HQ; FEIN 13-4147118"),
    ("DELOITTE TOUCHE TOHMATSU SERVICES", "Deloitte", "verified_affiliate_or_subsidiary", "Deloitte global network services LLC; New York NY"),
    ("DELOITTE TRANSACTIONS AND BUSINESS ANALYTICS", "Deloitte", "verified_affiliate_or_subsidiary", "Deloitte advisory/analytics LLP; Philadelphia PA HQ"),
    # Accenture
    ("ACCENTURE", "Accenture", "verified_affiliate_or_subsidiary", "Accenture U.S. LLP; Chicago IL HQ; FEIN 72-0542904"),
    ("AVANADE", "Accenture", "joint_venture_majority_owned", "Majority-owned Accenture-Microsoft JV (consolidating into Accenture group; noted separately)"),
    # Cognizant
    ("COGNIZANT TECHNOLOGY SOLUTIONS US", "Cognizant", "verified_affiliate_or_subsidiary", "Cognizant primary U.S. entity; College Station TX HQ; FEIN 13-3924155"),
    ("COGNIZANT TRIZETTO SOFTWARE GROUP", "Cognizant", "verified_affiliate_or_subsidiary", "Cognizant healthcare software subsidiary (acquired 2014); Englewood CO"),
    # LTM / LTIMindtree (SAME FEIN legal rebrand!)
    ("LTIMINDTREE", "LTM (formerly LTIMindtree)", "same_fein_rebrand_or_dba", "Exact same FEIN 22-3524303 & Edison NJ HQ; legally renamed to LTM Limited eff. 2026-03-17"),
    ("LTM", "LTM (formerly LTIMindtree)", "same_fein_rebrand_or_dba", "Exact same FEIN 22-3524303 & Edison NJ HQ; post-rebrand legal name of LTIMindtree"),
    # Capital One + Discover
    ("CAPITAL ONE SERVICES", "Capital One", "verified_affiliate_or_subsidiary", "Capital One services affiliate; Richmond VA HQ; Fragomen law firm; FEIN 54-1780389"),
    ("CAPITAL ONE NATIONAL ASSOCIATION", "Capital One", "verified_affiliate_or_subsidiary", "Capital One bank charter; Richmond VA HQ; Fragomen law firm; FEIN 72-0210640"),
    ("DISCOVER PRODUCTS", "Capital One", "verified_affiliate_or_subsidiary", "Acquisition completed 2025-05-18; filing HQ relocated to Richmond VA; shares Fragomen law firm"),
    # JPMorgan Chase (single filing entity observed >=15 LCAs; noted in report)
    ("JPMORGAN CHASE &", "JPMorgan Chase", "verified_primary_entity", "Primary filing entity 'JPMorgan Chase & Co.'; FEIN 13-2624428; Chicago IL"),
    # Goldman Sachs
    ("GOLDMAN SACHS & CO", "Goldman Sachs", "verified_affiliate_or_subsidiary", "Broker-dealer LLC; New York NY HQ; FEIN 13-5108880"),
    ("GOLDMAN SACHS SERVICES", "Goldman Sachs", "verified_affiliate_or_subsidiary", "Internal tech/services LLC; New York NY HQ; FEIN 13-3937419"),
    ("GOLDMAN SACHS BANK USA", "Goldman Sachs", "verified_affiliate_or_subsidiary", "Bank entity; New York NY HQ; FEIN 13-3571598"),
    ("GOLDMAN SACHS WEALTH SERVICES", "Goldman Sachs", "verified_affiliate_or_subsidiary", "Wealth services L.P.; New York NY HQ; FEIN 33-1187432"),
    # Morgan Stanley
    ("MORGAN STANLEY SERVICES GROUP", "Morgan Stanley", "verified_affiliate_or_subsidiary", "Services entity; New York NY HQ; FEIN 26-0116361"),
    ("MORGAN STANLEY & CO", "Morgan Stanley", "verified_affiliate_or_subsidiary", "Broker-dealer LLC; New York NY HQ; FEIN 13-2655998"),
    ("MORGAN STANLEY SMITH BARNEY", "Morgan Stanley", "verified_affiliate_or_subsidiary", "Wealth management LLC; New York NY HQ; FEIN 26-4310844"),
    ("MORGAN STANLEY INVESTMENT MANAGEMENT", "Morgan Stanley", "verified_affiliate_or_subsidiary", "Asset management inc.; New York NY HQ; FEIN 13-3040307"),
    # Bank of America
    ("BANK OF AMERICA NA", "Bank of America", "verified_affiliate_or_subsidiary", "Primary bank charter; Charlotte NC HQ; FEIN 94-1687665"),
    ("BOFA SECURITIES", "Bank of America", "verified_affiliate_or_subsidiary", "Securities affiliate; Charlotte NC HQ; FEIN 47-4921463"),
    ("MERRILL LYNCH", "Bank of America", "verified_affiliate_or_subsidiary", "Wealth/brokerage affiliate (acquired 2009); Charlotte NC HQ; FEIN 13-5674085"),
    # Citigroup
    ("CITIBANK NA", "Citigroup", "verified_affiliate_or_subsidiary", "Primary bank charter; New York NY HQ; FEIN 13-5266470"),
    ("CITIGROUP GLOBAL MARKETS", "Citigroup", "verified_affiliate_or_subsidiary", "Broker-dealer affiliate; New York NY HQ; FEIN 11-2418191"),
    # Wells Fargo
    ("WELLS FARGO BANK NA", "Wells Fargo", "verified_affiliate_or_subsidiary", "Primary bank charter; Phoenix AZ HQ; FEIN 94-1347393"),
    ("WELLS FARGO SECURITIES", "Wells Fargo", "verified_affiliate_or_subsidiary", "Securities LLC; Phoenix AZ HQ; FEIN 56-2326000"),
    # Fidelity Investments
    ("FIDELITY TECHNOLOGY GROUP LLC D/B/A FIDELITY INVESTMENTS", "Fidelity Investments", "same_fein_rebrand_or_dba", "Exact same FEIN 20-8636067 as FIDELITY TECHNOLOGY GROUP; Boston MA; BAL law firm"),
    ("FIDELITY TECHNOLOGY GROUP", "Fidelity Investments", "same_fein_rebrand_or_dba", "Exact same FEIN 20-8636067 (omits d/b/a suffix); Boston MA; BAL law firm"),
    ("FIDELITY BROKERAGE SERVICES LLC D/B/A FIDELITY INVESTMENTS", "Fidelity Investments", "verified_affiliate_or_subsidiary", "Fidelity brokerage affiliate; Boston MA; shares BAL law firm"),
    ("FMR LLC D/B/A FIDELITY INVESTMENTS", "Fidelity Investments", "verified_affiliate_or_subsidiary", "Fidelity parent holding LLC; Boston MA; shares BAL law firm"),
    ("FIDELITY MANAGEMENT & RESEARCH COMPANY LLC D/B/A FIDELITY INVESTMENTS", "Fidelity Investments", "verified_affiliate_or_subsidiary", "Fidelity asset-mgmt affiliate; Boston MA; shares BAL law firm"),
    ("FIDELITY WORKPLACE INVESTING LLC D/B/A FIDELITY INVESTMENTS", "Fidelity Investments", "verified_affiliate_or_subsidiary", "Fidelity workplace affiliate; Boston MA; shares BAL law firm"),
    ("FIDELITY INVESTMENTS INSTITUTIONAL OPERATIONS COMPANY D/B/A FIDELITY INVESTMENTS", "Fidelity Investments", "verified_affiliate_or_subsidiary", "Fidelity institutional ops; Boston MA; shares BAL law firm"),
    # BlackRock
    ("BLACKROCK FINANCIAL MANAGEMENT", "BlackRock", "verified_affiliate_or_subsidiary", "Princeton NJ HQ; shares Ogletree law firm; FEIN 13-3806691"),
    ("BLACKROCK INVESTMENT MANAGEMENT", "BlackRock", "verified_affiliate_or_subsidiary", "Princeton NJ HQ; shares Ogletree law firm; FEIN 20-5319476"),
    ("BLACKROCK CORPORATION US", "BlackRock", "verified_affiliate_or_subsidiary", "Princeton NJ HQ; shares Ogletree law firm; FEIN 20-0393218"),
    ("BLACKROCK INSTITUTIONAL TRUST COMPANY NA", "BlackRock", "verified_affiliate_or_subsidiary", "Princeton NJ HQ; shares Ogletree law firm; FEIN 94-3112180"),
    # CVS Health
    ("CVS SHARED SERVICES RESOURCES", "CVS Health", "verified_affiliate_or_subsidiary", "Woonsocket RI HQ; shares Ogletree law firm; FEIN 99-2848079"),
    ("CAREMARK", "CVS Health", "verified_affiliate_or_subsidiary", "CVS PBM subsidiary; Woonsocket RI HQ; shares Ogletree law firm; FEIN 95-3382344"),
    ("AETNA RESOURCES", "CVS Health", "verified_affiliate_or_subsidiary", "CVS health-insurer subsidiary (acquired 2018); Woonsocket RI HQ; shares Ogletree law firm"),
    # UnitedHealth Group
    ("OPTUM SERVICES", "UnitedHealth Group", "verified_affiliate_or_subsidiary", "UHG health-services subsidiary; Eden Prairie MN; shares BAL law firm"),
    ("UNITED HEALTHCARE SERVICES", "UnitedHealth Group", "verified_affiliate_or_subsidiary", "UHG insurance-ops subsidiary; Minnetonka MN; shares BAL law firm"),
    # Visa
    ("VISA TECHNOLOGY & OPERATIONS", "Visa", "verified_affiliate_or_subsidiary", "Visa tech/ops LLC; Foster City CA; shares BAL law firm"),
    ("VISA USA", "Visa", "verified_affiliate_or_subsidiary", "Visa U.S.A. Inc.; Foster City CA; shares BAL law firm"),
    # PayPal
    ("PAYPAL", "PayPal", "verified_affiliate_or_subsidiary", "PayPal Inc.; San Jose CA HQ; FEIN 77-0510487"),
    ("PAYPAL DATA SERVICES", "PayPal", "verified_affiliate_or_subsidiary", "PayPal data-services affiliate; Austin TX; FEIN 20-8747984"),
    # PwC
    ("PRICEWATERHOUSECOOPERS ADVISORY SERVICES", "PwC", "verified_affiliate_or_subsidiary", "PwC advisory LLC; Tampa FL HQ; shares Vialto Partners LLP"),
    ("PRICEWATERHOUSECOOPERS", "PwC", "verified_affiliate_or_subsidiary", "PwC LLP; Tampa FL HQ; shares Vialto Partners LLP"),
    # Explicit lookalikes documented as NOT merged
    ("IGATE SOLUTIONS", "UNMERGED_LOOKALIKE: IGATE Solutions LLC", "excluded_lookalike_not_merged", "Frisco TX, missing law firm; unverified link to Capgemini (Chicago IL) - DO NOT MERGE"),
    ("BEAN INFOSYSTEMS", "UNMERGED_LOOKALIKE: Bean Infosystems LLC", "excluded_lookalike_not_merged", "Independent staffing entity (McKinney TX) - NOT Infosys Limited"),
    ("KI INFOSYSTEMS", "UNMERGED_LOOKALIKE: KI Infosystems LLC", "excluded_lookalike_not_merged", "Independent staffing entity (Chesterfield MO) - NOT Infosys Limited"),
    ("PLATINUM INFOSYS", "UNMERGED_LOOKALIKE: Platinum Infosys Inc", "excluded_lookalike_not_merged", "Independent staffing entity (Irving TX) - NOT Infosys Limited"),
]


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET memory_limit = '2GB'")
    con.execute(f"""
        CREATE TEMP VIEW lca AS
        SELECT * FROM '{(DATA_DIR / "lca_cases.parquet").as_posix()}'
        WHERE ((source_fiscal_year = 2022 AND source_quarter = 'Q4')
            OR (source_fiscal_year = 2024 AND source_quarter = 'Q4')
            OR (source_fiscal_year = 2026))
          AND is_h1b = TRUE
          AND is_latest_appearance = TRUE
          AND case_status_normalized = 'CERTIFIED'
    """)
    con.execute(f"""
        CREATE TEMP VIEW geo_dedup AS
        SELECT wage_series, state_abbr, county_name_normalized, MIN(area_code) AS area_code, MIN(area_name) AS area_name
        FROM '{(DATA_DIR / "geography_crosswalk.parquet").as_posix()}'
        GROUP BY 1, 2, 3
    """)

    # 1. Build employer_entity_mapping.csv covering Top 100 + all verified affiliates + explicit lookalikes
    top100_df = pd.read_csv(PHASE1_REPORTS_DIR / "employer_sponsorship.csv")
    top100_set = set(top100_df["employer_name_normalized"].tolist())
    aff_map_dict = {row[0]: row for row in VERIFIED_AFFILIATE_MAP}

    all_entities = sorted(top100_set | set(aff_map_dict.keys()))
    map_rows = []
    for ent in all_entities:
        if ent in aff_map_dict:
            _, grp, status, basis = aff_map_dict[ent]
        else:
            grp = ent
            status = "standalone_top100"
            basis = "No verified subsidiary/affiliate >=15 FY26 domain LCAs found; kept standalone"
        map_rows.append((ent, grp, status, basis, ent in top100_set))
    map_df = pd.DataFrame(
        map_rows,
        columns=["employer_name_normalized", "consolidated_group", "grouping_status", "evidence_basis", "in_phase1_top100"],
    )
    con.register("entity_map", map_df)

    # Pull actual filing attributes for every entity in map_df
    entity_enriched = con.execute(f"""
        SELECT
            m.consolidated_group,
            m.grouping_status,
            m.in_phase1_top100,
            m.employer_name_normalized,
            MODE(l.employer_name) AS raw_employer_name_sample,
            MODE(l.employer_fein) AS employer_fein,
            MODE(l.employer_city) AS hq_city,
            MODE(l.employer_state) AS hq_state,
            MODE(l.lawfirm_name) AS lawfirm_name_modal,
            SUM(CASE WHEN l.source_fiscal_year = 2026 AND l.soc_code IN {TARGET_SOCS} THEN 1 ELSE 0 END) AS fy26_domain_cert_h1b_lcas,
            SUM(CASE WHEN l.source_fiscal_year = 2026 THEN 1 ELSE 0 END) AS fy26_all_socs_cert_h1b_lcas,
            SUM(CASE WHEN l.source_fiscal_year = 2022 AND l.source_quarter = 'Q4' AND l.soc_code IN {TARGET_SOCS} THEN 1 ELSE 0 END) AS fy22_q4_domain_lcas,
            SUM(CASE WHEN l.source_fiscal_year = 2026 AND l.source_quarter = 'Q4' AND l.soc_code IN {TARGET_SOCS} THEN 1 ELSE 0 END) AS fy26_q4_domain_lcas,
            m.evidence_basis
        FROM entity_map m
        LEFT JOIN lca l ON m.employer_name_normalized = l.employer_name_normalized
        GROUP BY 1, 2, 3, 4, 14
        ORDER BY
            CASE WHEN m.grouping_status = 'excluded_lookalike_not_merged' THEN 1 ELSE 0 END,
            m.consolidated_group,
            fy26_domain_cert_h1b_lcas DESC
    """).fetchdf()
    entity_enriched.to_csv(REPORTS_DIR / "employer_entity_mapping.csv", index=False)

    # 2. Build consolidated_employer_rankings.csv (Top 50 corporate groups, excluding unmerged lookalikes)
    rankings_df = con.execute(f"""
        WITH valid_map AS (
            SELECT employer_name_normalized, consolidated_group
            FROM entity_map
            WHERE grouping_status != 'excluded_lookalike_not_merged'
        ),
        grp_lca AS (
            SELECT
                COALESCE(vm.consolidated_group, l.employer_name_normalized) AS consolidated_group,
                (vm.consolidated_group IS NOT NULL) AS in_verified_map,
                l.*
            FROM lca l
            LEFT JOIN valid_map vm ON l.employer_name_normalized = vm.employer_name_normalized
        ),
        fy26_dom AS (
            SELECT
                consolidated_group,
                COUNT(DISTINCT employer_name_normalized) AS num_entities_grouped,
                STRING_AGG(DISTINCT employer_name_normalized, ' | ' ORDER BY employer_name_normalized) AS grouped_entities,
                COUNT(*) AS fy26_domain_cert_h1b_lcas,
                SUM(total_worker_positions) AS fy26_domain_worker_positions,
                SUM(CASE WHEN soc_code = '15-2051' THEN 1 ELSE 0 END) AS fy26_ds_15_2051_lcas,
                SUM(CASE WHEN soc_code = '15-1252' THEN 1 ELSE 0 END) AS fy26_swe_15_1252_lcas,
                SUM(CASE WHEN soc_code IN ('15-2041','15-2031','15-1221','13-2054','13-1111') THEN 1 ELSE 0 END) AS fy26_other_core_and_ai_lcas,
                COUNT(DISTINCT worksite_state) AS fy26_distinct_worksite_states,
                ROUND(QUANTILE_CONT(CASE WHEN full_time_position AND NOT wage_from_suspect_flag THEN wage_from_annualized END, 0.25), 0) AS fy26_ft_offered_p25,
                ROUND(MEDIAN(CASE WHEN full_time_position AND NOT wage_from_suspect_flag THEN wage_from_annualized END), 0) AS fy26_ft_offered_median,
                ROUND(QUANTILE_CONT(CASE WHEN full_time_position AND NOT wage_from_suspect_flag THEN wage_from_annualized END, 0.75), 0) AS fy26_ft_offered_p75,
                ROUND(100.0 * SUM(CASE WHEN pw_oes_year IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS fy26_oews_source_pct,
                ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(pw_other_source,'')) = 'SURVEY' THEN 1 ELSE 0 END) / COUNT(*), 1) AS fy26_private_survey_pct,
                ROUND(100.0 * SUM(CASE WHEN reported_pw_wage_level = 'I' THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN reported_pw_wage_level IN ('I','II','III','IV') THEN 1 ELSE 0 END), 0), 1) AS fy26_lvl_i_pct_of_oews,
                ROUND(100.0 * SUM(CASE WHEN reported_pw_wage_level = 'II' THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN reported_pw_wage_level IN ('I','II','III','IV') THEN 1 ELSE 0 END), 0), 1) AS fy26_lvl_ii_pct_of_oews,
                ROUND(100.0 * SUM(CASE WHEN total_worksite_locations > 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS fy26_multi_worksite_pct,
                ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(secondary_entity,'')) IN ('YES','Y') THEN 1 ELSE 0 END) / COUNT(*), 1) AS fy26_secondary_entity_pct
            FROM grp_lca
            WHERE source_fiscal_year = 2026 AND soc_code IN {TARGET_SOCS}
            GROUP BY 1
        ),
        fy26_all AS (
            SELECT consolidated_group, COUNT(*) AS fy26_all_socs_cert_h1b_lcas
            FROM grp_lca
            WHERE source_fiscal_year = 2026
            GROUP BY 1
        ),
        q4_tr AS (
            SELECT
                consolidated_group,
                SUM(CASE WHEN source_fiscal_year = 2022 THEN 1 ELSE 0 END) AS fy22_q4_domain_lcas,
                SUM(CASE WHEN source_fiscal_year = 2024 THEN 1 ELSE 0 END) AS fy24_q4_domain_lcas,
                SUM(CASE WHEN source_fiscal_year = 2026 THEN 1 ELSE 0 END) AS fy26_q4_domain_lcas
            FROM grp_lca
            WHERE source_quarter = 'Q4' AND soc_code IN {TARGET_SOCS}
            GROUP BY 1
        )
        SELECT
            ROW_NUMBER() OVER (ORDER BY d.fy26_domain_cert_h1b_lcas DESC) AS consolidated_rank,
            d.consolidated_group,
            d.num_entities_grouped,
            d.fy26_domain_cert_h1b_lcas,
            a.fy26_all_socs_cert_h1b_lcas,
            d.fy26_domain_worker_positions,
            d.fy26_ds_15_2051_lcas,
            d.fy26_swe_15_1252_lcas,
            d.fy26_other_core_and_ai_lcas,
            d.fy26_distinct_worksite_states,
            d.fy26_ft_offered_p25,
            d.fy26_ft_offered_median,
            d.fy26_ft_offered_p75,
            d.fy26_oews_source_pct,
            d.fy26_private_survey_pct,
            d.fy26_lvl_i_pct_of_oews,
            d.fy26_lvl_ii_pct_of_oews,
            d.fy26_multi_worksite_pct,
            d.fy26_secondary_entity_pct,
            COALESCE(q.fy22_q4_domain_lcas, 0) AS fy22_q4_domain_lcas,
            COALESCE(q.fy24_q4_domain_lcas, 0) AS fy24_q4_domain_lcas,
            COALESCE(q.fy26_q4_domain_lcas, 0) AS fy26_q4_domain_lcas,
            CASE
                WHEN COALESCE(q.fy22_q4_domain_lcas, 0) >= 10
                THEN ROUND((q.fy26_q4_domain_lcas::DOUBLE / q.fy22_q4_domain_lcas - 1) * 100, 1)
                ELSE NULL
            END AS q4_pct_chg_fy22_to_fy26,
            d.grouped_entities
        FROM fy26_dom d
        JOIN fy26_all a ON d.consolidated_group = a.consolidated_group
        LEFT JOIN q4_tr q ON d.consolidated_group = q.consolidated_group
        ORDER BY d.fy26_domain_cert_h1b_lcas DESC
        LIMIT 50
    """).fetchdf()
    rankings_df.to_csv(REPORTS_DIR / "consolidated_employer_rankings.csv", index=False)

    # 3. Exact wage-source & Est_Below_I forensic decomposition (with 1% rounding check on BOTH alc_l1 and edc_l1!)
    below_l1 = con.execute(f"""
        WITH m AS (
            SELECT
                l.case_number, l.employer_name_normalized, l.naics_code, l.soc_code,
                l.decision_date_wage_year, l.pw_oes_year, l.pw_other_source,
                l.wage_from_annualized, l.pw_annualized, l.reported_pw_wage_level,
                alc.level1_annual AS alc_l1, edc.level1_annual AS edc_l1
            FROM lca l
            JOIN geo_dedup g
              ON l.decision_date_wage_year = g.wage_series
             AND l.worksite_state = g.state_abbr
             AND l.worksite_county_normalized = g.county_name_normalized
            JOIN '{(DATA_DIR / "prevailing_wages.parquet").as_posix()}' alc
              ON l.decision_date_wage_year = alc.wage_series
             AND alc.industry_collection = 'all_industries'
             AND g.area_code = alc.area_code
             AND l.soc_code = alc.soc_code
            LEFT JOIN '{(DATA_DIR / "prevailing_wages.parquet").as_posix()}' edc
              ON l.decision_date_wage_year = edc.wage_series
             AND edc.industry_collection = 'acwia_higher_ed'
             AND g.area_code = edc.area_code
             AND l.soc_code = edc.soc_code
            WHERE l.source_fiscal_year = 2026
              AND l.soc_code IN {CORE_6}
              AND l.full_time_position = TRUE
              AND l.wage_from_suspect_flag = FALSE
              AND l.reported_pw_wage_level = 'I'
              AND alc.level1_annual IS NOT NULL
              AND l.wage_from_annualized < alc.level1_annual
        )
        SELECT
            CASE
                WHEN pw_other_source IS NOT NULL THEN 'private_survey_or_cba'
                WHEN ABS(wage_from_annualized - alc_l1) / alc_l1 <= 0.01 THEN 'alc_l1_rounding_within_1pct'
                WHEN edc_l1 IS NOT NULL AND (wage_from_annualized >= edc_l1 OR ABS(wage_from_annualized - edc_l1) / edc_l1 <= 0.01) THEN 'acwia_higher_ed_schedule_match'
                WHEN pw_oes_year IS NOT NULL AND (
                    (decision_date_wage_year = '2025-26' AND pw_oes_year LIKE '%2024 - 6/30/2025%')
                    OR (decision_date_wage_year = '2026-27' AND pw_oes_year LIKE '%2025 - 6/30/2026%')
                    OR (decision_date_wage_year = '2026-27' AND pw_oes_year LIKE '%2024 - 6/30/2025%')
                    OR (decision_date_wage_year = '2025-26' AND pw_oes_year LIKE '%2023 - 6/30/2024%')
                ) THEN 'prior_wage_year_oes_timing'
                ELSE 'other_residual'
            END AS reason,
            COUNT(*) AS lcas,
            SUM(CASE WHEN wage_from_annualized < pw_annualized THEN 1 ELSE 0 END) AS below_own_reported_pw,
            ROUND(MEDIAN(alc_l1 - wage_from_annualized), 0) AS med_gap_usd
        FROM m
        GROUP BY 1 ORDER BY lcas DESC
    """).fetchdf()

    # 4. City-level multi-worksite & private-survey exposure (12 target MSAs, FY2026 core 6)
    city_ws = con.execute(f"""
        SELECT
            g.area_code,
            g.area_name,
            COUNT(*) AS fy26_core6_lcas,
            ROUND(100.0 * SUM(CASE WHEN l.total_worksite_locations > 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_multi_ws,
            ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(l.secondary_entity,'')) IN ('YES','Y') THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_secondary_entity,
            ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(l.pw_other_source,'')) = 'SURVEY' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_private_survey,
            ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(l.employer_state,'')) != UPPER(COALESCE(l.worksite_state,'')) THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_hq_diff_state
        FROM lca l
        JOIN geo_dedup g
          ON l.decision_date_wage_year = g.wage_series
         AND l.worksite_state = g.state_abbr
         AND l.worksite_county_normalized = g.county_name_normalized
        WHERE l.source_fiscal_year = 2026
          AND l.soc_code IN {CORE_6}
          AND g.area_code IN ('35620','41860','42660','31080','16980','14460','12420','19100','12060','19740','41740','38900')
        GROUP BY 1, 2
        ORDER BY pct_multi_ws DESC
    """).fetchdf()

    # 5. Private survey share by occupation (FY2026, all 13 target SOCs)
    soc_pw_src = con.execute(f"""
        SELECT
            soc_code,
            COUNT(*) AS fy26_lcas,
            ROUND(100.0 * SUM(CASE WHEN pw_oes_year IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS oews_pct,
            ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(pw_other_source,'')) = 'SURVEY' THEN 1 ELSE 0 END) / COUNT(*), 1) AS survey_pct,
            ROUND(MEDIAN(CASE WHEN pw_oes_year IS NOT NULL AND full_time_position AND NOT wage_from_suspect_flag THEN wage_from_annualized END), 0) AS med_offered_oews,
            ROUND(MEDIAN(CASE WHEN UPPER(COALESCE(pw_other_source,'')) = 'SURVEY' AND full_time_position AND NOT wage_from_suspect_flag THEN wage_from_annualized END), 0) AS med_offered_survey
        FROM lca
        WHERE source_fiscal_year = 2026 AND soc_code IN {TARGET_SOCS}
        GROUP BY 1 ORDER BY survey_pct DESC
    """).fetchdf()

    # 6. Private survey top employers (FY2026, core 6)
    emp_survey = con.execute(f"""
        SELECT
            employer_name_normalized AS emp,
            COUNT(*) AS core6_lcas,
            SUM(CASE WHEN UPPER(COALESCE(pw_other_source,'')) = 'SURVEY' THEN 1 ELSE 0 END) AS survey_lcas,
            ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(pw_other_source,'')) = 'SURVEY' THEN 1 ELSE 0 END) / COUNT(*), 1) AS survey_pct,
            MODE(pw_survey_publisher) AS top_publisher
        FROM lca
        WHERE source_fiscal_year = 2026 AND soc_code IN {CORE_6}
        GROUP BY 1 HAVING SUM(CASE WHEN UPPER(COALESCE(pw_other_source,'')) = 'SURVEY' THEN 1 ELSE 0 END) >= 200
        ORDER BY survey_lcas DESC LIMIT 12
    """).fetchdf()

    con.close()

    print(f"Wrote employer_entity_mapping.csv ({len(entity_enriched)} rows)")
    print(f"Wrote consolidated_employer_rankings.csv ({len(rankings_df)} rows)")
    print("\n=== TOP 25 CONSOLIDATED CORPORATE GROUPS ===")
    print(rankings_df.head(25)[[
        "consolidated_rank", "consolidated_group", "num_entities_grouped",
        "fy26_domain_cert_h1b_lcas", "fy26_ds_15_2051_lcas", "fy26_swe_15_1252_lcas",
        "fy26_ft_offered_median", "fy26_private_survey_pct", "fy26_multi_worksite_pct",
        "fy26_secondary_entity_pct", "fy22_q4_domain_lcas", "fy26_q4_domain_lcas", "q4_pct_chg_fy22_to_fy26"
    ]].to_string(index=False))
    print("\n=== EST_BELOW_I FORENSIC DECOMPOSITION ===")
    print(below_l1.to_string(index=False))
    print("\n=== CITY MULTI-WORKSITE & SURVEY EXPOSURE (FY26 CORE 6) ===")
    print(city_ws.to_string(index=False))
    print("\n=== PRIVATE SURVEY SHARE BY TARGET SOC (FY26) ===")
    print(soc_pw_src.to_string(index=False))
    print("\n=== TOP PRIVATE-SURVEY EMPLOYERS (FY26 CORE 6) ===")
    print(emp_survey.to_string(index=False))


if __name__ == "__main__":
    main()
