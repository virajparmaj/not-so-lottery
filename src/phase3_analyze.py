"""Phase 3 Analysis: Quant/Investment vs Risk/Fintech US Employment & H-1B Research.

Reads processed Parquet tables only (no raw re-ingestion, no downloads).
Generates reproducible CSV tables and JSON summary metrics under reports/phase3/:
  - reports/phase3/occupation_soc_mapping.csv
  - reports/phase3/wage_thresholds_existing_vs_new.csv
  - reports/phase3/salary_scenario_comparison.csv
  - reports/phase3/pool1_employer_rankings.csv
  - reports/phase3/pool2_employer_rankings.csv
  - reports/phase3/city_metrics.json

Policy & Research Integrity:
  - Existing thresholds = official OFLC 2026-27 all_industries (BLS OEWS May 2025).
  - New-rule thresholds = CLEARLY LABELLED ESTIMATES computed from BLS OEWS May 2025
    percentiles (P10, P25, P50, P75, P90) under 20 CFR 656.40(b)(2)(i) as amended by
    DOL Final Rule 91 FR 82032 (FR Doc. 2026-25225, published 2026-12-11, scheduled
    effective 2027-02-09):
        Level I  = 34th percentile (piecewise linear interp between P25 and P50)
        Level IV = 88th percentile (piecewise linear interp between P75 and P90;
                   if top-coded/suppressed, max(top interval, mean) flagged)
        Level II = Level I + (Level IV - Level I) / 3   [statutory equal-dollar step]
        Level III = Level IV - (Level IV - Level I) / 3 [statutory equal-dollar step]
    Sensitivity columns also report log-linear P34/P88 and direct P52/P70 estimates.
  - Weighted lottery entry counts reflect DHS Final Rule 90 FR 60864 (FR Doc. 2025-23853,
    published 2025-12-29, effective 2026-02-27): Level I=1, II=2, III=3, IV=4.
  - Certified H-1B LCAs != USCIS H-1B approvals != unique workers.
  - Historical FY2022 Q4 / FY2024 Q4 / FY2026 Q4 comparisons use matching Q4 windows only
    (FY2025 Q4 excluded due to 83.3% upstream NULL worksite counties).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "processed"
REPORTS_DIR = ROOT / "reports" / "phase3"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Geographic Scope (8 markets; SF Bay Area split into 2 primary MSAs,
#    Boulder included as adjacent Denver corridor reference)
# ---------------------------------------------------------------------------
TARGET_MSAS = [
    ("Chicago, IL", "16980", True),
    ("Seattle, WA", "42660", True),
    ("Portland, OR", "38900", True),
    ("San Diego, CA", "41740", True),
    ("Denver, CO", "19740", True),
    ("Denver, CO (Boulder Adjacent Ref)", "14500", False),
    ("SF Bay Area, CA (SF-Oakland-Fremont)", "41860", True),
    ("SF Bay Area, CA (San Jose-Sunnyvale-Santa Clara)", "41940", True),
    ("Sacramento, CA", "40900", True),
]
PRIMARY_MARKET_MAP = {
    "16980": "Chicago, IL",
    "42660": "Seattle, WA",
    "38900": "Portland, OR",
    "41740": "San Diego, CA",
    "19740": "Denver, CO",
    "14500": "Denver, CO",  # tracked separately in CSV, noted as adjacent
    "41860": "SF Bay Area, CA",
    "41940": "SF Bay Area, CA",
    "40900": "Sacramento, CA",
}
ALL_TARGET_AREA_CODES = tuple(a[1] for a in TARGET_MSAS)

# ---------------------------------------------------------------------------
# 2. Target SOC Universe & Pool Relevance
# ---------------------------------------------------------------------------
WAGE_TABLE_SOCS = {
    "13-2051": ("Financial and Investment Analysts", "Pool 1 (Core)"),
    "13-2099": ("Financial Specialists, All Other (incl. .01 Quant / .04 Fraud)", "Both (Core - Pooled Distortion)"),
    "13-2054": ("Financial Risk Specialists", "Both (Core)"),
    "13-2041": ("Credit Analysts", "Pool 2 (Core)"),
    "15-2051": ("Data Scientists", "Both (Core)"),
    "15-2041": ("Statisticians", "Both (Core)"),
    "15-2031": ("Operations Research Analysts", "Both (Core)"),
    "15-1221": ("Computer and Information Research Scientists", "Pool 2 (Applied AI/ML Core)"),
    "15-1252": ("Software Developers (ML Eng / Quant Dev ONLY)", "Pool 2 / Quant Dev (Restricted)"),
    "19-3011": ("Economists", "Pool 1 (Macro/Quant Ref)"),
    "15-2011": ("Actuaries", "Pool 2 (Insurance Risk Ref)"),
    "15-2021": ("Mathematicians", "Pool 1 (Quant Research Ref)"),
    "15-2099": ("Mathematical Science Occupations, All Other", "Pool 1 (Quant Ref)"),
    "13-2052": ("Personal Financial Advisors", "Pool 1 (Wealth Advisory Ref)"),
    "13-2053": ("Insurance Underwriters", "Pool 2 (Insurance UW Ref)"),
    "41-3031": ("Securities, Commodities, and Financial Services Sales Agents", "Pool 1 (Sales/Trading Ref)"),
}

SCENARIO_SOCS = [
    "13-2051",
    "13-2099",
    "13-2054",
    "13-2041",
    "15-2051",
    "15-2041",
    "15-2031",
    "15-1221",
    "15-1252",
    "19-3011",
]
SALARY_SCENARIOS = [80000, 90000, 100000, 110000, 120000, 130000, 140000, 150000, 160000, 180000, 200000, 220000]

# State FIPS lookup for OFLC geo_level = 3 fallback matching
AREA_STATE_FIPS = {
    "16980": ("17", "IL"),
    "42660": ("53", "WA"),
    "38900": ("41", "OR"),
    "41740": ("06", "CA"),
    "19740": ("08", "CO"),
    "14500": ("08", "CO"),
    "41860": ("06", "CA"),
    "41940": ("06", "CA"),
    "40900": ("06", "CA"),
}

# ---------------------------------------------------------------------------
# 3. Verified Corporate Entity Consolidation & Sector Tags
#    Built from Phase 2 verified employer_entity_mapping.csv plus Phase 3
#    FEIN/HQ/law-firm verification in src/phase3_analyze.py.
#    NO fuzzy matching; unrelated lookalikes explicitly excluded.
# ---------------------------------------------------------------------------
ENTITY_MAP: dict[str, tuple[str, str]] = {
    # (consolidated_group, sector_tag)
    # --- Investment Banks / Broker-Dealers / Universal Banks ---
    "GOLDMAN SACHS & CO": ("Goldman Sachs", "Investment Bank"),
    "GOLDMAN SACHS SERVICES": ("Goldman Sachs", "Investment Bank"),
    "GOLDMAN SACHS BANK USA": ("Goldman Sachs", "Investment Bank"),
    "GOLDMAN SACHS WEALTH SERVICES": ("Goldman Sachs", "Investment Bank"),
    "MORGAN STANLEY SERVICES GROUP": ("Morgan Stanley", "Investment Bank"),
    "MORGAN STANLEY & CO": ("Morgan Stanley", "Investment Bank"),
    "MORGAN STANLEY SMITH BARNEY": ("Morgan Stanley", "Investment Bank"),
    "MORGAN STANLEY INVESTMENT MANAGEMENT": ("Morgan Stanley", "Investment Bank"),
    "PARAMETRIC PORTFOLIO ASSOCIATES": ("Morgan Stanley (Parametric)", "Asset Manager"),
    "JPMORGAN CHASE &": ("JPMorgan Chase", "Bank / Investment Bank"),
    "BANK OF AMERICA NA": ("Bank of America", "Bank / Investment Bank"),
    "BOFA SECURITIES": ("Bank of America", "Bank / Investment Bank"),
    "MERRILL LYNCH": ("Bank of America", "Bank / Investment Bank"),
    "CITIBANK NA": ("Citigroup", "Bank / Investment Bank"),
    "CITIGROUP GLOBAL MARKETS": ("Citigroup", "Bank / Investment Bank"),
    "WELLS FARGO BANK NA": ("Wells Fargo", "Bank / Investment Bank"),
    "WELLS FARGO SECURITIES": ("Wells Fargo", "Bank / Investment Bank"),
    "BARCLAYS SERVICES": ("Barclays", "Investment Bank"),
    "BARCLAYS CAPITAL": ("Barclays", "Investment Bank"),
    "UBS BUSINESS SOLUTIONS US": ("UBS", "Investment Bank"),
    "UBS SECURITIES": ("UBS", "Investment Bank"),
    "LAZARD FRERES & CO": ("Lazard", "Investment Bank"),
    "MOELIS & COMPANY GROUP": ("Moelis & Company", "Investment Bank"),
    "QATALYST PARTNERS": ("Qatalyst Partners", "Investment Bank"),
    "MARATHON CAPITAL": ("Marathon Capital", "Investment Bank"),
    "JEFFERIES": ("Jefferies", "Investment Bank"),
    "EVERCORE PARTNERS SERVICES EAST": ("Evercore", "Investment Bank"),
    "WILLIAM BLAIR & COMPANY": ("William Blair", "Investment Bank / Asset Mgmt"),
    "WILLIAM BLAIR INVESTMENT MANAGEMENT": ("William Blair", "Investment Bank / Asset Mgmt"),
    "ROBERT W BAIRD & CO": ("Robert W. Baird", "Investment Bank / Wealth Mgmt"),
    "KEYBANC CAPITAL MARKETS": ("KeyCorp / KeyBanc", "Bank / Investment Bank"),
    "DA DAVIDSON &": ("D.A. Davidson", "Investment Bank / Wealth Mgmt"),
    "CIBC BANK USA": ("CIBC Bank USA", "Commercial / Corp Bank"),
    "US BANK NATIONAL ASSOCIATION": ("U.S. Bank", "Bank / Lending"),
    "FIRST CITIZENS BANK AND TRUST": ("First Citizens Bank", "Bank / Lending"),
    "THE PNC FINANCIAL SERVICES GROUP": ("PNC Financial", "Bank / Lending"),
    "FIFTH THIRD BANK NATIONAL ASSOCIATION": ("Fifth Third Bank", "Bank / Lending"),
    "TD BANK NATIONAL ASSOCIATION": ("TD Bank", "Bank / Lending"),
    "REGIONS BANK": ("Regions Bank", "Bank / Lending"),
    "KEYBANK NATIONAL ASSOCIATION": ("KeyCorp / KeyBanc", "Bank / Lending"),
    "AXOS BANK": ("Axos Financial", "Digital Bank / Lending"),
    "AXOS CLEARING": ("Axos Financial", "Digital Bank / Lending"),
    "LPL FINANCIAL": ("LPL Financial", "Wealth Management"),
    "CHARLES SCHWAB & COMPANY": ("Charles Schwab", "Wealth Management / Brokerage"),
    # --- Asset Managers / Wealth / Public Pensions / Financial Research ---
    "BLACKROCK FINANCIAL MANAGEMENT": ("BlackRock", "Asset Manager"),
    "BLACKROCK INVESTMENT MANAGEMENT": ("BlackRock", "Asset Manager"),
    "BLACKROCK CORPORATION US": ("BlackRock", "Asset Manager"),
    "BLACKROCK INSTITUTIONAL TRUST COMPANY NA": ("BlackRock", "Asset Manager"),
    "FIDELITY TECHNOLOGY GROUP LLC D/B/A FIDELITY INVESTMENTS": ("Fidelity Investments", "Asset Manager"),
    "FIDELITY BROKERAGE SERVICES LLC D/B/A FIDELITY INVESTMENTS": ("Fidelity Investments", "Asset Manager"),
    "FIDELITY TECHNOLOGY GROUP": ("Fidelity Investments", "Asset Manager"),
    "FIDELITY WORKPLACE INVESTING LLC D/B/A FIDELITY INVESTMENTS": ("Fidelity Investments", "Asset Manager"),
    "FMR LLC D/B/A FIDELITY INVESTMENTS": ("Fidelity Investments", "Asset Manager"),
    "FIDELITY MANAGEMENT & RESEARCH COMPANY LLC D/B/A FIDELITY INVESTMENTS": ("Fidelity Investments", "Asset Manager"),
    "FIDELITY INVESTMENTS INSTITUTIONAL OPERATIONS COMPANY D/B/A FIDELITY INVESTMENTS": ("Fidelity Investments", "Asset Manager"),
    "THE NORTHERN TRUST": ("Northern Trust", "Asset Manager / Custody"),
    "NUVEEN SERVICES": ("Nuveen", "Asset Manager"),
    "DODGE & COX": ("Dodge & Cox", "Asset Manager"),
    "JANUS HENDERSON INVESTORS US": ("Janus Henderson", "Asset Manager"),
    "PACIFIC INVESTMENT MANAGEMENT COMPANY": ("PIMCO", "Asset Manager"),
    "RUSSELL INVESTMENTS GROUP": ("Russell Investments", "Asset Manager"),
    "DIMENSIONAL FUND ADVISORS": ("Dimensional Fund Advisors", "Asset Manager"),
    "WELLINGTON MANAGEMENT COMPANY": ("Wellington Management", "Asset Manager"),
    "WELLINGTON FUNDS SERVICES": ("Wellington Management", "Asset Manager"),
    "T ROWE PRICE ASSOCIATES": ("T. Rowe Price", "Asset Manager"),
    "ALLSPRING GLOBAL INVESTMENTS HOLDINGS": ("Allspring Global Investments", "Asset Manager"),
    "BRANDES INVESTMENT PARTNERS": ("Brandes Investment Partners", "Asset Manager"),
    "EMPOWER RETIREMENT": ("Empower", "Retirement / Wealth Mgmt"),
    "CALIFORNIA PUBLIC EMPLOYEES' RETIREMENT SYSTEM": ("CalPERS", "Public Pension / Institutional Inv"),
    "STATE STREET BANK AND TRUST": ("State Street", "Asset Mgmt / Custody"),
    "MORNINGSTAR": ("Morningstar", "Financial Research / Data"),
    "BLOOMBERG": ("Bloomberg", "Financial Research / Data"),
    "FACTSET RESEARCH SYSTEMS": ("FactSet", "Financial Research / Data"),
    "MSCI": ("MSCI", "Financial Research / Portfolio Analytics"),
    "S&P GLOBAL": ("S&P Global", "Financial Research / Ratings"),
    "STANDARD & POOR'S FINANCIAL SERVICES": ("S&P Global", "Financial Research / Ratings"),
    "CLEARWATER ANALYTICS": ("Clearwater Analytics", "Portfolio Analytics Tech"),
    "RV KUHNS & ASSOCIATES": ("RVK (RV Kuhns)", "Institutional Inv Consulting"),
    "IPG INVESTMENT ADVISORS": ("IPG Investment Advisors", "Wealth / Inv Advisor"),
    "WEALTHFRONT": ("Wealthfront", "Wealth / Robo-Advisor Fintech"),
    "REDWOOD TRUST": ("Redwood Trust", "Mortgage / Credit Investments"),
    "AGINSKY CAPITAL GROUP": ("Aginsky Capital Group", "Investment Firm"),
    "VOYA SERVICES": ("Voya Financial", "Asset Mgmt / Retirement"),
    "FRANKLIN MUTUAL ADVISERS": ("Franklin Templeton", "Asset Manager"),
    # --- Hedge Funds / Prop Trading / Market Infrastructure ---
    "CITADEL AMERICAS SERVICES": ("Citadel", "Hedge Fund / Market Maker"),
    "CITADEL ENTERPRISE AMERICAS SERVICES": ("Citadel", "Hedge Fund / Market Maker"),
    "CITADEL ENTP SERVICES GROUP": ("Citadel", "Hedge Fund / Market Maker"),
    "MPG OPERATIONS": ("Millennium Management", "Hedge Fund"),
    "BALYASNY ASSET MANAGEMENT": ("Balyasny Asset Management", "Hedge Fund"),
    "POINT72": ("Point72", "Hedge Fund"),
    "TWO SIGMA INVESTMENTS": ("Two Sigma", "Quant Hedge Fund"),
    "TWO SIGMA SOLUTIONS": ("Two Sigma", "Quant Hedge Fund"),
    "AQR CAPITAL MANAGEMENT": ("AQR Capital Management", "Quant Asset Manager"),
    "JANE STREET GROUP": ("Jane Street", "Quant Prop Trading"),
    "HUDSON RIVER TRADING": ("Hudson River Trading", "Quant Prop Trading"),
    "SUSQUEHANNA INTERNATIONAL GROUP": ("Susquehanna (SIG)", "Quant Prop Trading"),
    "IMC AMERICAS": ("IMC Trading", "Quant Prop Trading"),
    "POLAR OPERATIONS": ("IMC Trading", "Quant Prop Trading"),
    "POLAR OPERATIONS LLC D/B/A IMC MARKETS": ("IMC Trading", "Quant Prop Trading"),
    "OPTIVER SERVICES US": ("Optiver", "Quant Prop Trading"),
    "JUMP OPERATIONS": ("Jump Trading", "Quant Prop Trading"),
    "DRW HOLDINGS": ("DRW", "Quant Prop Trading"),
    "AKUNA CAPITAL": ("Akuna Capital", "Quant Prop Trading"),
    "TEAM BELVEDERE": ("Belvedere Trading", "Quant Prop Trading"),
    "RADIX TRADING": ("Radix Trading", "Quant Prop Trading"),
    "CTC TRADING GROUP": ("CTC Trading Group", "Quant Prop Trading"),
    "HEADLANDS TECH ORGANIZATION": ("Headlands Technologies", "Quant Prop Trading"),
    "GENEVA TRADING USA": ("Geneva Trading", "Quant Prop Trading"),
    "OLD MISSION CAPITAL": ("Old Mission", "Quant Prop Trading"),
    "GROUP ONE TRADING": ("Group One Trading", "Quant Prop Trading"),
    "PEAK6 CAPITAL MANAGEMENT": ("PEAK6", "Trading / Fintech"),
    "PEAK6 SERVICES": ("PEAK6", "Trading / Fintech"),
    "WOLVERINE TRADING TECHNOLOGIES": ("Wolverine Trading", "Quant Prop Trading"),
    "AQUATIC GROUP": ("Aquatic Capital", "Quant Prop Trading"),
    "TOWER RESEARCH CAPITAL": ("Tower Research Capital", "Quant Prop Trading"),
    "DV GROUP": ("DV Trading", "Quant Prop Trading"),
    "SUNRISE FUTURES": ("Sunrise Futures", "Quant Prop Trading"),
    "CHICAGO MERCANTILE EXCHANGE": ("CME Group", "Exchange / Clearing"),
    "THE OPTIONS CLEARING": ("Options Clearing Corp (OCC)", "Clearing / Market Risk"),
    "CBOE GLOBAL MARKETS": ("Cboe Global Markets", "Exchange / Market Infra"),
    # --- Private Equity / Private Credit / Alternatives ---
    "BLACKSTONE": ("Blackstone", "PE / Private Credit / Alts"),
    "BAIN CAPITAL": ("Bain Capital", "PE / Private Credit"),
    "PARTNERS GROUP (USA)": ("Partners Group", "PE / Private Markets"),
    "STEPSTONE GROUP": ("StepStone Group", "PE / Private Markets"),
    "STEPSTONE GROUP PRIVATE WEALTH": ("StepStone Group", "PE / Private Markets"),
    "STEPSTONE GROUP REAL ASSETS": ("StepStone Group", "PE / Private Markets"),
    "STEPSTONE GROUP REAL ESTATE": ("StepStone Group", "PE / Private Markets"),
    "ARES OPERATIONS": ("Ares Management", "Private Credit / PE"),
    "ARES CAPITAL MANAGEMENT": ("Ares Management", "Private Credit / PE"),
    "ARES INSURANCE SOLUTIONS": ("Ares Management", "Private Credit / PE"),
    "THOMA BRAVO": ("Thoma Bravo", "Private Equity"),
    "TPG GLOBAL": ("TPG", "PE / Alternatives"),
    "GIC SPECIAL INVESTMENTS PTE": ("GIC", "Sovereign Wealth / PE"),
    "ERNST & YOUNG US": ("Ernst & Young (EY)", "Big 4 Advisory / Valuation & Risk"),
    # --- Fintech / Payments / Lending / Credit Cards / Bureaus / Fraud ---
    "CAPITAL ONE SERVICES": ("Capital One (incl. Discover)", "Credit Card / Bank / Fintech"),
    "CAPITAL ONE NATIONAL ASSOCIATION": ("Capital One (incl. Discover)", "Credit Card / Bank / Fintech"),
    "DISCOVER PRODUCTS": ("Capital One (incl. Discover)", "Credit Card / Bank / Fintech"),
    "DFS CORPORATE SERVICES": ("Capital One (incl. Discover)", "Credit Card / Bank / Fintech"),
    "DFS SERVICES": ("Capital One (incl. Discover)", "Credit Card / Bank / Fintech"),
    "AMERICAN EXPRESS TRAVEL RELATED SERVICES COMPANY": ("American Express", "Credit Card / Payments"),
    "SYNCHRONY BANK": ("Synchrony", "Consumer Lending / Cards"),
    "SALLIE MAE BANK": ("Sallie Mae", "Consumer Lending"),
    "ONEMAIN GENERAL SERVICES": ("OneMain Financial", "Consumer Lending"),
    "PAYPAL": ("PayPal", "Payments / Fintech"),
    "PAYPAL DATA SERVICES": ("PayPal", "Payments / Fintech"),
    "VISA USA": ("Visa", "Payments Network"),
    "VISA TECHNOLOGY & OPERATIONS": ("Visa", "Payments Network"),
    "CYBERSOURCE": ("Visa", "Payments / Fraud Tech"),
    "MASTERCARD INTERNATIONAL": ("Mastercard", "Payments Network"),
    "MASTERCARD TECHNOLOGIES": ("Mastercard", "Payments Network"),
    "MASTERCARD MOBILE TRANSACTIONS SOLUTIONS": ("Mastercard", "Payments Network"),
    "STRIPE": ("Stripe", "Payments / Fintech"),
    "STRIPE MALPB": ("Stripe", "Payments / Fintech"),
    "STRIPE PAYMENTS": ("Stripe", "Payments / Fintech"),
    "ADYEN NV": ("Adyen", "Payments / Fintech"),
    "REMITLY": ("Remitly", "Payments / Fintech"),
    "WISE US": ("Wise", "Payments / Fintech"),
    "WESTERN UNION": ("Western Union", "Payments"),
    "EARLY WARNING SERVICES": ("Early Warning (Zelle)", "Payments / Fraud Network"),
    "ROBINHOOD MARKETS": ("Robinhood", "Brokerage / Fintech"),
    "ROBINHOOD MARKETSINC": ("Robinhood", "Brokerage / Fintech"),
    "COINBASE": ("Coinbase", "Crypto / Fintech"),
    "OKBL USA TECHNOLOGY": ("OKX (OKBL)", "Crypto / Fintech"),
    "SOCIAL FINANCE": ("SoFi", "Fintech Lender / Bank"),
    "SOFI BANK NA": ("SoFi", "Fintech Lender / Bank"),
    "CHIME FINANCIAL": ("Chime", "Neobank / Fintech"),
    "AFFIRM": ("Affirm", "BNPL / Consumer Lending"),
    "KLARNA": ("Klarna", "BNPL / Payments"),
    "UPSTART NETWORK": ("Upstart", "AI Lending Fintech"),
    "LENDINGCLUB BANK NATIONAL ASSOCIATION": ("LendingClub", "Fintech Lender / Bank"),
    "AVANT": ("Avant", "Consumer Lending Fintech"),
    "ENOVA FINANCIAL HOLDINGS": ("Enova International", "Consumer/SMB Lending Fintech"),
    "OPPORTUNITY FINANCIAL": ("OppFi", "Consumer Lending Fintech"),
    "POSSIBLE FINANCIAL": ("Possible Finance", "Consumer Lending Fintech"),
    "MISSION LANE": ("Mission Lane", "Credit Card / Fintech"),
    "UPGRADE": ("Upgrade", "Fintech Lender"),
    "VARO BANK NA": ("Varo Bank", "Neobank / Fintech"),
    "ACTIVEHOURS": ("EarnIn (ActiveHours)", "Fintech / Earned Wage"),
    "CREDIT KARMA": ("Credit Karma (Intuit)", "Consumer Credit Fintech"),
    "INTUIT": ("Intuit", "Fintech / Tax & Credit Software"),
    "PLAID": ("Plaid", "Fintech Data Infrastructure"),
    "MARQETA": ("Marqeta", "Card Issuing Fintech"),
    "BREX": ("Brex", "B2B Fintech / Spend"),
    "RAMP BUSINESS": ("Ramp", "B2B Fintech / Spend"),
    "MERCURY TECHNOLOGIES": ("Mercury", "B2B Neobank / Fintech"),
    "GUSTO": ("Gusto", "Fintech / Payroll"),
    "TRANSUNION": ("TransUnion", "Credit Bureau"),
    "EXPERIAN INFORMATION SOLUTIONS": ("Experian", "Credit Bureau"),
    "EXPERIAN MARKETING SOLUTIONS": ("Experian", "Credit Bureau"),
    "EXPERIAN SERVICES": ("Experian", "Credit Bureau"),
    "EQUIFAX": ("Equifax", "Credit Bureau"),
    "FAIR ISAAC": ("FICO (Fair Isaac)", "Credit Scoring / Fraud Analytics"),
    "SOCURE": ("Socure", "Fraud / Identity Fintech"),
    "SIFT SCIENCE": ("Sift", "Fraud Prevention Fintech"),
    "SIFT DEVELOPMENT": ("Sift", "Fraud Prevention Fintech"),
    "SARDINEAI": ("Sardine", "Fraud Prevention Fintech"),
    "FEEDZAI": ("Feedzai", "Fraud / Risk AI"),
    "FORTER": ("Forter", "Fraud Prevention Fintech"),
    "MIDLAND CREDIT MANAGEMENT": ("Encore Capital (Midland)", "Credit / Debt Analytics"),
    "MULLIGAN FUNDING": ("Mulligan Funding", "SMB Lending"),
    "NATIONAL FUNDING": ("National Funding", "SMB Lending"),
    "FIRST TECHNOLOGY FEDERAL CREDIT UNION": ("First Tech Federal CU", "Credit Union / Lending"),
    "THE GOLDEN 1 CREDIT UNION": ("Golden 1 Credit Union", "Credit Union / Lending"),
    "ALLIANT CREDIT UNION": ("Alliant Credit Union", "Credit Union / Lending"),
    "PROSPER MARKETPLACE": ("Prosper Marketplace", "Consumer Lending Fintech"),
    "OPORTUN": ("Oportun", "Consumer Lending Fintech"),
    "CORPAY TECHNOLOGIES OPERATING COMPANY": ("Corpay", "B2B Payments"),
    "FIS MANAGEMENT SERVICES": ("FIS", "Fintech / Banking Tech"),
    "FISERV SOLUTIONS": ("Fiserv", "Fintech / Payments Tech"),
    "APEX FINTECH SERVICES": ("Apex Fintech Solutions", "Clearing / Fintech"),
    "SQUARE FINANCIAL SERVICES": ("Block (Square)", "Payments / Fintech"),
    "SQUARE INTERNATIONAL SERVICES": ("Block (Square)", "Payments / Fintech"),
    # --- P&C Insurance / Actuarial (non-health) ---
    "GOVERNMENT EMPLOYEE INSURANCE COMPANY (GEICO)": ("GEICO", "P&C Insurance / Pricing Risk"),
    "ZURICH AMERICAN INSURANCE": ("Zurich North America", "P&C Insurance / Risk"),
    "LIBERTY MUTUAL GROUP": ("Liberty Mutual", "P&C Insurance / Pricing Risk"),
    "MILLIMAN": ("Milliman", "Actuarial / Risk Consulting"),
    "ICW GROUP HOLDINGS": ("ICW Group", "P&C Insurance / Risk"),
    "ARTHUR J GALLAGHER SERVICE COMPANY": ("Arthur J. Gallagher", "Insurance Brokerage / Risk"),
    # --- Major Tech / Big Data / Retail DS & Applied ML Benchmark Entities (Tier 2B) ---
    "AMAZONCOM SERVICES": ("Amazon", "Big Tech (Tier 2B Benchmark)"),
    "AMAZON DEVELOPMENT CENTER US": ("Amazon", "Big Tech (Tier 2B Benchmark)"),
    "AMAZON WEB SERVICES": ("Amazon", "Big Tech (Tier 2B Benchmark)"),
    "AMAZON DATA SERVICES": ("Amazon", "Big Tech (Tier 2B Benchmark)"),
    "AMAZON ADVERTISING": ("Amazon", "Big Tech (Tier 2B Benchmark)"),
    "AMAZON PAYMENTS": ("Amazon", "Big Tech (Tier 2B Benchmark)"),
    "GOOGLE": ("Alphabet (Google)", "Big Tech (Tier 2B Benchmark)"),
    "WAYMO": ("Alphabet (Google)", "Big Tech (Tier 2B Benchmark)"),
    "MICROSOFT": ("Microsoft", "Big Tech (Tier 2B Benchmark)"),
    "LINKEDIN": ("Microsoft", "Big Tech (Tier 2B Benchmark)"),
    "META PLATFORMS": ("Meta Platforms", "Big Tech (Tier 2B Benchmark)"),
    "APPLE": ("Apple", "Big Tech (Tier 2B Benchmark)"),
    "NVIDIA": ("NVIDIA", "Big Tech (Tier 2B Benchmark)"),
    "UBER TECHNOLOGIES": ("Uber", "Tech Platform (Tier 2B Benchmark)"),
    "DOORDASH": ("DoorDash", "Tech Platform (Tier 2B Benchmark)"),
    "SALESFORCE": ("Salesforce", "Enterprise Tech (Tier 2B Benchmark)"),
    "DATABRICKS": ("Databricks", "Data/AI Tech (Tier 2B Benchmark)"),
    "SNOWFLAKE": ("Snowflake", "Data/AI Tech (Tier 2B Benchmark)"),
    "BYTEDANCE": ("ByteDance (TikTok)", "Tech Platform (Tier 2B Benchmark)"),
    "TIKTOK": ("ByteDance (TikTok)", "Tech Platform (Tier 2B Benchmark)"),
    "QUALCOMM TECHNOLOGIES": ("Qualcomm", "Semiconductors / AI (Tier 2B Benchmark)"),
    "SERVICENOW": ("ServiceNow", "Enterprise Tech (Tier 2B Benchmark)"),
    "INTEL": ("Intel", "Semiconductors / AI (Tier 2B Benchmark)"),
    "EXPEDIA": ("Expedia", "Travel Tech (Tier 2B Benchmark)"),
    "T-MOBILE USA": ("T-Mobile", "Telecom / Analytics (Tier 2B Benchmark)"),
    "PAYACTIV": ("Payactiv", "Fintech / Earned Wage"),
}

# Entities strictly excluded from Pool 1/2 sector auto-match (health insurers, non-finance, lookalikes)
EXCLUDED_ENTITY_SUBSTRINGS = [
    "HEALTH CARE SERVICE",
    "CAREMARK",
    "CVS ",
    "AETNA",
    "DELTA DENTAL",
    "CIGNA",
    "UNITED HEALTHCARE",
    "OPTUM",
    "HUMANA",
    "SIEMENS",
    "AXOS SOFT",
    "EXPERIAN HEALTH",
    "BEAN INFOSYSTEMS",
    "KI INFOSYSTEMS",
    "PLATINUM INFOSYS",
    "IGATE SOLUTIONS",
    "COGNIZANT",
    "INFOSYS",
    "TATA CONSULTANCY",
    "WIPRO",
    "COMPUNNEL",
    "CAPGEMINI",
    "HCL AMERICA",
    "TECH MAHINDRA",
    "VIRTUSA",
    "RANDSTAD DIGITAL",
    "INFINITE COMPUTER",
    "KFORCE",
    "INSIGHT GLOBAL",
    "INNOVA SOLUTIONS",
    "MPHASIS",
    "LTIMINDTREE",
]

POOL1_EMPLOYER_CATEGORIES = {
    "Investment Bank",
    "Bank / Investment Bank",
    "Investment Bank / Asset Mgmt",
    "Investment Bank / Wealth Mgmt",
    "Commercial / Corp Bank",
    "Asset Manager",
    "Asset Mgmt / Custody",
    "Asset Mgmt / Retirement",
    "Asset Manager / Custody",
    "Wealth Management",
    "Wealth Management / Brokerage",
    "Wealth / Inv Advisor",
    "Wealth / Robo-Advisor Fintech",
    "Retirement / Wealth Mgmt",
    "Public Pension / Institutional Inv",
    "Financial Research / Data",
    "Financial Research / Portfolio Analytics",
    "Financial Research / Ratings",
    "Portfolio Analytics Tech",
    "Institutional Inv Consulting",
    "Investment Firm",
    "Mortgage / Credit Investments",
    "Hedge Fund / Market Maker",
    "Hedge Fund",
    "Quant Hedge Fund",
    "Quant Asset Manager",
    "Quant Prop Trading",
    "Trading / Fintech",
    "Exchange / Clearing",
    "Clearing / Market Risk",
    "Exchange / Market Infra",
    "PE / Private Credit / Alts",
    "PE / Private Credit",
    "PE / Private Markets",
    "Private Credit / PE",
    "Private Equity",
    "PE / Alternatives",
    "Sovereign Wealth / PE",
    "Brokerage / Fintech",
    "Big 4 Advisory / Valuation & Risk",
}

POOL2_TIER2A_CATEGORIES = {
    "Credit Card / Bank / Fintech",
    "Credit Card / Payments",
    "Credit Card / Fintech",
    "Bank / Lending",
    "Bank / Investment Bank",
    "Commercial / Corp Bank",
    "Digital Bank / Lending",
    "Consumer Lending / Cards",
    "Consumer Lending",
    "Consumer Lending Fintech",
    "Consumer/SMB Lending Fintech",
    "SMB Lending",
    "Credit Union / Lending",
    "Payments / Fintech",
    "Payments Network",
    "Payments / Fraud Tech",
    "Payments / Fraud Network",
    "Payments",
    "B2B Payments",
    "Fintech / Banking Tech",
    "Fintech / Payments Tech",
    "Fintech / Tax & Credit Software",
    "Fintech / Earned Wage",
    "Fintech / Payroll",
    "Fintech Data Infrastructure",
    "Fintech Lender / Bank",
    "Fintech Lender",
    "AI Lending Fintech",
    "BNPL / Consumer Lending",
    "BNPL / Payments",
    "Neobank / Fintech",
    "B2B Fintech / Spend",
    "B2B Neobank / Fintech",
    "Card Issuing Fintech",
    "Consumer Credit Fintech",
    "Crypto / Fintech",
    "Brokerage / Fintech",
    "Clearing / Fintech",
    "Credit Bureau",
    "Credit Scoring / Fraud Analytics",
    "Fraud / Identity Fintech",
    "Fraud Prevention Fintech",
    "Fraud / Risk AI",
    "Credit / Debt Analytics",
    "P&C Insurance / Pricing Risk",
    "P&C Insurance / Risk",
    "Actuarial / Risk Consulting",
    "Insurance Brokerage / Risk",
    "Investment Bank",
    "Asset Manager",
    "Clearing / Market Risk",
    "Big 4 Advisory / Valuation & Risk",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def connect_duckdb() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET memory_limit = '2GB'")
    tmp = ROOT / "data" / "processed" / "_duckdb_phase3_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"SET temp_directory = '{tmp.as_posix()}'")
    return con


def interp_percentile(pct: float, p10: float, p25: float, p50: float, p75: float, p90: float, log_scale: bool = False) -> float:
    xs = np.array([10.0, 25.0, 50.0, 75.0, 90.0])
    ys = np.array([p10, p25, p50, p75, p90], dtype=float)
    if log_scale:
        return float(np.exp(np.interp(pct, xs, np.log(ys))))
    return float(np.interp(pct, xs, ys))


def assign_level(salary: float, l1: float | None, l2: float | None, l3: float | None, l4: float | None) -> tuple[str, bool, str, float | None, str]:
    """Return (level_label, reaches_l1, weighted_entries, shortfall_to_next, next_level)."""
    if any(v is None or (isinstance(v, float) and math.isnan(v)) for v in (l1, l2, l3, l4)):
        return ("Unavailable", False, "NA", None, "NA")
    assert l1 is not None and l2 is not None and l3 is not None and l4 is not None
    if salary < l1:
        return ("Below_I", False, "0_Ineligible_OEWS", round(l1 - salary, 2), "I")
    if salary < l2:
        return ("I", True, "1", round(l2 - salary, 2), "II")
    if salary < l3:
        return ("II", True, "2", round(l3 - salary, 2), "III")
    if salary < l4:
        return ("III", True, "3", round(l4 - salary, 2), "IV")
    return ("IV", True, "4", 0.0, "Max_IV")


# ---------------------------------------------------------------------------
# Part A: Build wage_thresholds_existing_vs_new.csv
# ---------------------------------------------------------------------------
def build_wage_thresholds(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    socs_sql = ",".join(f"'{s}'" for s in WAGE_TABLE_SOCS.keys())
    areas_sql = ",".join(f"'{a[1]}'" for a in TARGET_MSAS)

    pw_df = con.execute(f"""
        SELECT p.area_code, p.soc_code, p.geo_level, p.wage_label, p.wage_unit_source,
               p.level1_annual, p.level2_annual, p.level3_annual, p.level4_annual,
               p.level1_hourly, p.level2_hourly, p.level3_hourly, p.level4_hourly
        FROM read_parquet('{(DATA_DIR / "prevailing_wages.parquet").as_posix()}') p
        WHERE p.wage_series = '2026-27'
          AND p.industry_collection = 'all_industries'
          AND p.area_code IN ({areas_sql})
          AND p.soc_code IN ({socs_sql})
    """).fetchdf()

    oews_msa = con.execute(f"""
        SELECT area_code, area_title, soc_code, tot_emp, tot_emp_status,
               a_pct10, a_pct25, a_median, a_pct75, a_pct90, a_mean,
               a_pct10_status, a_pct25_status, a_median_status, a_pct75_status, a_pct90_status, a_mean_status
        FROM read_parquet('{(DATA_DIR / "occupational_wages.parquet").as_posix()}')
        WHERE naics_code = '000000' AND occ_group = 'detailed' AND ownership_code = '1235'
          AND (area_code IN ({areas_sql}) OR area_code IN ('06','08','17','41','53','99'))
          AND soc_code IN ({socs_sql})
    """).fetchdf()

    oews_idx = {(r.area_code, r.soc_code): r for r in oews_msa.itertuples(index=False)}

    # Also grab area names from geography_crosswalk
    area_names = dict(con.execute(f"""
        SELECT DISTINCT area_code, area_name
        FROM read_parquet('{(DATA_DIR / "geography_crosswalk.parquet").as_posix()}')
        WHERE wage_series = '2026-27' AND area_code IN ({areas_sql})
    """).fetchall())

    rows = []
    pw_idx = {(r.area_code, r.soc_code): r for r in pw_df.itertuples(index=False)}

    for market_label, area_code, is_primary in TARGET_MSAS:
        state_fips, state_abbr = AREA_STATE_FIPS[area_code]
        area_name = area_names.get(area_code, area_code)
        for soc_code, (soc_title, pool_rel) in WAGE_TABLE_SOCS.items():
            pw = pw_idx.get((area_code, soc_code))
            if pw is None:
                continue

            oews = oews_idx.get((area_code, soc_code))
            src_level = "msa_exact"
            if oews is None or pd.isna(oews.a_pct25) or pd.isna(oews.a_pct90):
                # Match OFLC fallback geographic level strictly (never fabricate!)
                if int(pw.geo_level) == 3:
                    st_oews = oews_idx.get((state_fips, soc_code))
                    if st_oews is not None and pd.notna(st_oews.a_pct25) and pd.notna(st_oews.a_pct90):
                        oews = st_oews
                        src_level = f"state_fallback_match_oflc ({state_abbr})"
                    else:
                        src_level = "unavailable_suppressed_state"
                elif int(pw.geo_level) == 4:
                    nat_oews = oews_idx.get(("99", soc_code))
                    if nat_oews is not None and pd.notna(nat_oews.a_pct25) and pd.notna(nat_oews.a_pct90):
                        oews = nat_oews
                        src_level = "national_fallback_match_oflc (US)"
                    else:
                        src_level = "unavailable_suppressed_national"
                else:
                    src_level = "unavailable_geo_level2_bundle"

            has_complete_oews = (
                oews is not None
                and all(pd.notna(getattr(oews, c)) for c in ("a_pct10", "a_pct25", "a_median", "a_pct75", "a_pct90"))
            )

            flags = []
            if oews is not None:
                for col in ("tot_emp_status", "a_pct25_status", "a_median_status", "a_pct75_status", "a_pct90_status", "a_mean_status"):
                    v = getattr(oews, col)
                    if pd.notna(v) and str(v).strip():
                        flags.append(f"{col.replace('_status','')}:{v}")

            if has_complete_oews:
                p10, p25, p50, p75, p90 = float(oews.a_pct10), float(oews.a_pct25), float(oews.a_median), float(oews.a_pct75), float(oews.a_pct90)
                new_l1 = interp_percentile(34.0, p10, p25, p50, p75, p90, log_scale=False)
                new_l4 = interp_percentile(88.0, p10, p25, p50, p75, p90, log_scale=False)
                new_l2 = new_l1 + (new_l4 - new_l1) / 3.0
                new_l3 = new_l4 - (new_l4 - new_l1) / 3.0

                new_l1_log = interp_percentile(34.0, p10, p25, p50, p75, p90, log_scale=True)
                new_l4_log = interp_percentile(88.0, p10, p25, p50, p75, p90, log_scale=True)
                new_p52_direct = interp_percentile(52.0, p10, p25, p50, p75, p90, log_scale=False)
                new_p70_direct = interp_percentile(70.0, p10, p25, p50, p75, p90, log_scale=False)
                est_status = "ESTIMATE_OEWS_MAY2025_FR_2026_25225"
                method_note = (
                    "L1=P34 & L4=P88 via piecewise linear interp of BLS OEWS May 2025 quantiles; "
                    "L2=L1+(L4-L1)/3 & L3=L4-(L4-L1)/3 per 20 CFR 656.40(b)(2)(i)(B)-(C)."
                )
                if src_level != "msa_exact":
                    method_note += f" Uses {src_level} matching OFLC geo_level={int(pw.geo_level)}."
                if soc_code == "13-2099":
                    method_note += " CAUTION: 13-2099 pools Financial Quant Analysts (.01) with Fraud Examiners (.04) & general specialists, suppressing OEWS thresholds."
            else:
                new_l1 = new_l2 = new_l3 = new_l4 = None
                new_l1_log = new_l4_log = new_p52_direct = new_p70_direct = None
                est_status = "UNAVAILABLE_NO_EXACT_OEWS_DISTRIBUTION"
                method_note = f"No exact BLS OEWS May 2025 distribution matching OFLC geo_level={int(pw.geo_level)} (not fabricated)."

            ex_l1 = float(pw.level1_annual) if pd.notna(pw.level1_annual) else None
            ex_l2 = float(pw.level2_annual) if pd.notna(pw.level2_annual) else None
            ex_l3 = float(pw.level3_annual) if pd.notna(pw.level3_annual) else None
            ex_l4 = float(pw.level4_annual) if pd.notna(pw.level4_annual) else None

            def pct_chg(new_v, old_v):
                if new_v is None or old_v is None or old_v == 0:
                    return None
                return round((new_v - old_v) / old_v * 100.0, 2)

            rows.append({
                "market": market_label,
                "area_code": area_code,
                "area_name": area_name,
                "is_primary_msa": is_primary,
                "soc_code": soc_code,
                "soc_title": soc_title,
                "pool_relevance": pool_rel,
                "oflc_2026_27_geo_level": int(pw.geo_level),
                "oews_source_area_level": src_level,
                "bls_oews_vintage": "May 2025",
                "bls_tot_emp": float(oews.tot_emp) if oews is not None and pd.notna(oews.tot_emp) else None,
                "bls_a_pct10": float(oews.a_pct10) if oews is not None and pd.notna(oews.a_pct10) else None,
                "bls_a_pct25": float(oews.a_pct25) if oews is not None and pd.notna(oews.a_pct25) else None,
                "bls_a_median": float(oews.a_median) if oews is not None and pd.notna(oews.a_median) else None,
                "bls_a_pct75": float(oews.a_pct75) if oews is not None and pd.notna(oews.a_pct75) else None,
                "bls_a_pct90": float(oews.a_pct90) if oews is not None and pd.notna(oews.a_pct90) else None,
                "bls_a_mean": float(oews.a_mean) if oews is not None and pd.notna(oews.a_mean) else None,
                "bls_suppression_flags": ";".join(flags) if flags else "",
                "existing_l1_annual": round(ex_l1, 2) if ex_l1 else None,
                "existing_l2_annual": round(ex_l2, 2) if ex_l2 else None,
                "existing_l3_annual": round(ex_l3, 2) if ex_l3 else None,
                "existing_l4_annual": round(ex_l4, 2) if ex_l4 else None,
                "existing_l1_hourly": round(float(pw.level1_hourly), 2) if pd.notna(pw.level1_hourly) else (round(ex_l1 / 2080, 2) if ex_l1 else None),
                "existing_l2_hourly": round(float(pw.level2_hourly), 2) if pd.notna(pw.level2_hourly) else (round(ex_l2 / 2080, 2) if ex_l2 else None),
                "existing_l3_hourly": round(float(pw.level3_hourly), 2) if pd.notna(pw.level3_hourly) else (round(ex_l3 / 2080, 2) if ex_l3 else None),
                "existing_l4_hourly": round(float(pw.level4_hourly), 2) if pd.notna(pw.level4_hourly) else (round(ex_l4 / 2080, 2) if ex_l4 else None),
                "new_l1_est_annual": round(new_l1, 0) if new_l1 else None,
                "new_l2_est_annual": round(new_l2, 0) if new_l2 else None,
                "new_l3_est_annual": round(new_l3, 0) if new_l3 else None,
                "new_l4_est_annual": round(new_l4, 0) if new_l4 else None,
                "new_l1_est_hourly": round(new_l1 / 2080.0, 2) if new_l1 else None,
                "new_l2_est_hourly": round(new_l2 / 2080.0, 2) if new_l2 else None,
                "new_l3_est_hourly": round(new_l3 / 2080.0, 2) if new_l3 else None,
                "new_l4_est_hourly": round(new_l4 / 2080.0, 2) if new_l4 else None,
                "l1_pct_change": pct_chg(new_l1, ex_l1),
                "l2_pct_change": pct_chg(new_l2, ex_l2),
                "l3_pct_change": pct_chg(new_l3, ex_l3),
                "l4_pct_change": pct_chg(new_l4, ex_l4),
                "new_l1_loglinear_sens_annual": round(new_l1_log, 0) if new_l1_log else None,
                "new_l4_loglinear_sens_annual": round(new_l4_log, 0) if new_l4_log else None,
                "new_l2_direct_p52_sens_annual": round(new_p52_direct, 0) if new_p52_direct else None,
                "new_l3_direct_p70_sens_annual": round(new_p70_direct, 0) if new_p70_direct else None,
                "estimate_status": est_status,
                "method_notes": method_note,
            })

    # Append US National REFERENCE-ONLY rows (explicitly NOT a remote threshold!)
    for soc_code, (soc_title, pool_rel) in WAGE_TABLE_SOCS.items():
        nat = oews_idx.get(("99", soc_code))
        if nat is None or pd.isna(nat.a_pct25) or pd.isna(nat.a_pct90):
            continue
        p10, p25, p50, p75, p90 = float(nat.a_pct10), float(nat.a_pct25), float(nat.a_median), float(nat.a_pct75), float(nat.a_pct90)
        new_l1 = interp_percentile(34.0, p10, p25, p50, p75, p90)
        new_l4 = interp_percentile(88.0, p10, p25, p50, p75, p90)
        new_l2 = new_l1 + (new_l4 - new_l1) / 3.0
        new_l3 = new_l4 - (new_l4 - new_l1) / 3.0
        rows.append({
            "market": "US_NATIONAL_REFERENCE_ONLY (NOT REMOTE THRESHOLD)",
            "area_code": "99",
            "area_name": "United States (OEWS National Benchmark Only)",
            "is_primary_msa": False,
            "soc_code": soc_code,
            "soc_title": soc_title,
            "pool_relevance": pool_rel,
            "oflc_2026_27_geo_level": 4,
            "oews_source_area_level": "national_reference_only",
            "bls_oews_vintage": "May 2025",
            "bls_tot_emp": float(nat.tot_emp) if pd.notna(nat.tot_emp) else None,
            "bls_a_pct10": p10, "bls_a_pct25": p25, "bls_a_median": p50, "bls_a_pct75": p75, "bls_a_pct90": p90,
            "bls_a_mean": float(nat.a_mean) if pd.notna(nat.a_mean) else None,
            "bls_suppression_flags": "",
            "existing_l1_annual": None, "existing_l2_annual": None, "existing_l3_annual": None, "existing_l4_annual": None,
            "existing_l1_hourly": None, "existing_l2_hourly": None, "existing_l3_hourly": None, "existing_l4_hourly": None,
            "new_l1_est_annual": round(new_l1, 0), "new_l2_est_annual": round(new_l2, 0),
            "new_l3_est_annual": round(new_l3, 0), "new_l4_est_annual": round(new_l4, 0),
            "new_l1_est_hourly": round(new_l1 / 2080.0, 2), "new_l2_est_hourly": round(new_l2 / 2080.0, 2),
            "new_l3_est_hourly": round(new_l3 / 2080.0, 2), "new_l4_est_hourly": round(new_l4 / 2080.0, 2),
            "l1_pct_change": None, "l2_pct_change": None, "l3_pct_change": None, "l4_pct_change": None,
            "new_l1_loglinear_sens_annual": round(interp_percentile(34.0, p10, p25, p50, p75, p90, True), 0),
            "new_l4_loglinear_sens_annual": round(interp_percentile(88.0, p10, p25, p50, p75, p90, True), 0),
            "new_l2_direct_p52_sens_annual": round(interp_percentile(52.0, p10, p25, p50, p75, p90), 0),
            "new_l3_direct_p70_sens_annual": round(interp_percentile(70.0, p10, p25, p50, p75, p90), 0),
            "estimate_status": "NATIONAL_BENCHMARK_ONLY_NOT_LEGAL_REMOTE_THRESHOLD",
            "method_notes": "For macro context ONLY. US Remote H-1B LCAs use the worker's ACTUAL physical worksite MSA/county, NOT a national wage.",
        })

    out = pd.DataFrame(rows)
    out.to_csv(REPORTS_DIR / "wage_thresholds_existing_vs_new.csv", index=False)
    print(f"Wrote wage_thresholds_existing_vs_new.csv: {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# Part B: Build salary_scenario_comparison.csv
# ---------------------------------------------------------------------------
def build_salary_scenarios(wt_df: pd.DataFrame) -> pd.DataFrame:
    primary = wt_df[(wt_df["is_primary_msa"] == True) & (wt_df["soc_code"].isin(SCENARIO_SOCS))].copy()
    rows = []
    for r in primary.itertuples(index=False):
        ex_vals = (
            None if pd.isna(r.existing_l1_annual) else float(r.existing_l1_annual),
            None if pd.isna(r.existing_l2_annual) else float(r.existing_l2_annual),
            None if pd.isna(r.existing_l3_annual) else float(r.existing_l3_annual),
            None if pd.isna(r.existing_l4_annual) else float(r.existing_l4_annual),
        )
        nw_vals = (
            None if pd.isna(r.new_l1_est_annual) else float(r.new_l1_est_annual),
            None if pd.isna(r.new_l2_est_annual) else float(r.new_l2_est_annual),
            None if pd.isna(r.new_l3_est_annual) else float(r.new_l3_est_annual),
            None if pd.isna(r.new_l4_est_annual) else float(r.new_l4_est_annual),
        )
        for sal in SALARY_SCENARIOS:
            ex_lvl, ex_r1, ex_ent, ex_gap, ex_nxt = assign_level(sal, *ex_vals)
            nw_lvl, nw_r1, nw_ent, nw_gap, nw_nxt = assign_level(sal, *nw_vals)
            ex_num = int(ex_ent) if ex_ent in ("1", "2", "3", "4") else (0 if ex_ent.startswith("0_") else None)
            nw_num = int(nw_ent) if nw_ent in ("1", "2", "3", "4") else (0 if nw_ent.startswith("0_") else None)
            delta_ent = (nw_num - ex_num) if (ex_num is not None and nw_num is not None) else None
            rows.append({
                "market": r.market,
                "area_code": r.area_code,
                "area_name": r.area_name,
                "soc_code": r.soc_code,
                "soc_title": r.soc_title,
                "pool_relevance": r.pool_relevance,
                "salary_annual": sal,
                "existing_l1_annual": ex_vals[0],
                "existing_l2_annual": ex_vals[1],
                "existing_l3_annual": ex_vals[2],
                "existing_l4_annual": ex_vals[3],
                "existing_wage_level": ex_lvl,
                "existing_reaches_l1": ex_r1,
                "existing_weighted_entries_dhs_90fr60864": ex_ent,
                "existing_shortfall_to_next": ex_gap,
                "existing_next_level": ex_nxt,
                "new_l1_est_annual": nw_vals[0],
                "new_l2_est_annual": nw_vals[1],
                "new_l3_est_annual": nw_vals[2],
                "new_l4_est_annual": nw_vals[3],
                "new_wage_level_est": nw_lvl,
                "new_reaches_l1_est": nw_r1,
                "new_weighted_entries_est_dhs_90fr60864": nw_ent,
                "new_shortfall_to_next_est": nw_gap,
                "new_next_level_est": nw_nxt,
                "entry_change_existing_to_new": delta_ent,
                "threshold_data_status": r.estimate_status,
                "assignment_caveat": (
                    "Salary alone does NOT determine official H-1B wage level; actual level also depends on "
                    "job duties, education, experience, supervision, and lowest level across multiple worksites. "
                    "If salary < OEWS L1, OEWS LCA cannot be filed (unless qualifying survey/CBA sets lower PW, "
                    "which receives 1 lottery entry under DHS 90 FR 60864)."
                ),
            })
    out = pd.DataFrame(rows)
    out.to_csv(REPORTS_DIR / "salary_scenario_comparison.csv", index=False)
    print(f"Wrote salary_scenario_comparison.csv: {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# Part C: Build occupation_soc_mapping.csv (grounded in actual FY26 LCA titles)
# ---------------------------------------------------------------------------
def build_occupation_soc_mapping(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    lca_path = (DATA_DIR / "lca_cases.parquet").as_posix()
    occ_path = (DATA_DIR / "occupations.parquet").as_posix()

    occ_meta = {
        r.soc_code: (r.oflc_2026_27_education, int(r.job_zone) if pd.notna(r.job_zone) else None)
        for r in con.execute(f"""
            SELECT soc_code, oflc_2026_27_education, job_zone
            FROM read_parquet('{occ_path}')
            WHERE soc_taxonomy = '2018_SOC' AND onet_soc_code = soc_code || '.00'
        """).fetchdf().itertuples(index=False)
    }

    job_specs = [
        # (pool, job_family, primary_soc, primary_title, onet_code, onet_title, alt_socs, ambig, ambig_notes, regex_sql, rationale, warning)
        ("Pool 1", "Quantitative Analyst", "13-2099", "Financial Specialists, All Other", "13-2099.01", "Financial Quantitative Analysts", "15-2051;15-2031;15-2041;15-2021;13-2051", True,
         "Split across 13-2099.01 (most common in finance), 15-2031, 15-2051, and 15-1252 for coding-heavy roles.", r"QUANTITATIVE ANALYST|QUANT ANALYST",
         "O*NET 13-2099.01 explicitly covers pricing, statistical finance, derivatives, and quantitative investment analysis.",
         "HIGH DISTORTION: BLS OEWS pools 13-2099.01 with Fraud Examiners (.04) & general specialists, suppressing wage floors; do NOT pick 13-2099 merely for lower thresholds."),
        ("Pool 1", "Quantitative Research Analyst", "13-2099", "Financial Specialists, All Other", "13-2099.01", "Financial Quantitative Analysts", "15-2051;15-2041;15-2031;15-2021;19-3011", True,
         "PhD/ML-heavy quant research sometimes filed under 15-2051, 15-2041, or 15-2021.", r"QUANTITATIVE RESEARCH|QUANT RESEARCH",
         "Primary finance-domain research code for alpha generation, factor models, and empirical asset pricing.",
         "HIGH DISTORTION: Same 13-2099 OEWS pooling issue; verify actual duties vs 15-2041/15-2051."),
        ("Pool 1", "Quantitative Portfolio Researcher", "13-2099", "Financial Specialists, All Other", "13-2099.01", "Financial Quantitative Analysts", "13-2051;15-2031;15-2051", True,
         "Blends portfolio optimization (13-2051/15-2031) with quantitative modeling (13-2099.01).", r"QUANTITATIVE PORTFOLIO|PORTFOLIO RESEARCH",
         "Systematic portfolio construction, optimization, and backtesting align with 13-2099.01.",
         "HIGH DISTORTION: 13-2099 OEWS thresholds far below actual buy-side compensation."),
        ("Pool 1", "Quantitative Developer (Quant Dev Ref)", "15-1252", "Software Developers", "15-1252.00", "Software Developers", "13-2099.01;15-2051", True,
         "Low-latency execution/pricing software engineers are 15-1252; math-research roles are 13-2099.01.", r"QUANTITATIVE DEVELOPER|QUANT DEV",
         "Used ONLY when duties center on production software/systems engineering for trading/quant platforms.",
         "Do not pool generic non-quant Software Developers into Pool 1."),
        ("Pool 1", "Portfolio Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "13-2099.01;15-2031", False,
         "Some credit-monitoring 'Portfolio Analyst' titles at banks fall under 13-2041 or 13-2054.", r"^PORTFOLIO ANALYST|INVESTMENT PORTFOLIO ANALYST",
         "Core asset/investment portfolio tracking, rebalancing, and fund analysis.",
         "Check whether duties are investment portfolio (Pool 1) vs loan/credit portfolio monitoring (Pool 2)."),
        ("Pool 1", "Portfolio Analytics Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "13-2099.01;15-2051;15-2031", True,
         "Python/SQL-heavy analytics roles split between 13-2051, 13-2099.01, and 15-2051.", r"PORTFOLIO ANALYTICS",
         "Investment portfolio analytics and reporting align primarily with 13-2051; heavy modeling shifts to 13-2099.01/15-2051.",
         "Inspect duties: Excel/Bloomberg/attribution vs statistical ML modeling."),
        ("Pool 1", "Portfolio Segmentation Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "15-2051;15-2031;13-2041", True,
         "In consumer lending/cards, 'Portfolio Segmentation' is actually Pool 2 credit/marketing analytics (15-2051/15-2031).", r"PORTFOLIO SEGMENT",
         "Maps to 13-2051 for investment/wealth books, but shifts to 15-2051 or 13-2041 for card/loan portfolios.",
         "Classic ambiguous title: sector (asset mgmt vs lender) determines pool & SOC."),
        ("Pool 1", "Investment Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "13-2099.01;11-3031.03", False,
         "Strong consensus in LCA filings (~96% of investment/equity analyst titles use 13-2051).", r"^INVESTMENT ANALYST|SENIOR INVESTMENT ANALYST",
         "Direct match to O*NET 13-2051.00 core tasks (security/fund evaluation, recommendations).",
         "Exclude sales-commission roles (41-3031) and personal advisory roles (13-2052)."),
        ("Pool 1", "Investment Research Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "19-3011;13-2099.01", False,
         "Macroeconomic research tracks may map to 19-3011 Economists.", r"INVESTMENT RESEARCH",
         "Fundamental, multi-asset, and manager research directly match 13-2051.00.",
         "Macro-economics PhD roles should be checked against 19-3011."),
        ("Pool 1", "Equity Research Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "13-2099.01", False,
         "Very tight mapping (>95% of LCA filings).", r"EQUITY RESEARCH",
         "Textbook O*NET 13-2051.00 role (valuation, earnings models, buy/sell recommendations).",
         "None; note base + variable bonus structure makes base-only LCA comparison conservative."),
        ("Pool 1", "Private Equity Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "13-1111;11-3031", False,
         "Occasional operations-heavy PE analysts use 13-1111; deal analysts overwhelmingly use 13-2051.", r"PRIVATE EQUITY",
         "LBO modeling, due diligence, and portfolio company valuation match 13-2051.00.",
         "Early-career PE seats often hire out of IB/consulting (2+ yrs) and sponsor selectively."),
        ("Pool 1", "Private Credit Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "13-2041;13-2054", True,
         "Corporate credit underwriting overlap with 13-2041 Credit Analysts.", r"PRIVATE CREDIT",
         "Direct lending/mezzanine deal valuation aligns with 13-2051; pure borrower creditworthiness aligns with 13-2041.",
         "Distinguish deal-investing private credit (Pool 1) from bank commercial credit underwriting (Pool 2)."),
        ("Pool 1", "Asset Management Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "11-3031;13-2099.01", False,
         "Real-estate asset management sometimes maps to 11-9141/13-2051; financial asset mgmt uses 13-2051.", r"ASSET MANAGEMENT.*ANALYST",
         "Direct investment/fund analysis match to 13-2051.00.",
         "Filter out non-investment IT/software-asset-management titles."),
        ("Pool 1", "Portfolio Risk Analyst", "13-2054", "Financial Risk Specialists", "13-2054.00", "Financial Risk Specialists", "13-2099.01;13-2051;15-2051", True,
         "Spans market/factor risk (13-2054 or 13-2099.01) and investment analysis (13-2051).", r"PORTFOLIO RISK",
         "O*NET 13-2054.00 covers VaR, stress testing, market/credit/liquidity risk measurement.",
         "Bridges Pool 1 (buy-side portfolio risk) and Pool 2 (bank credit/market risk)."),
        ("Pool 1", "Financial Modeling & Valuation Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "13-2099.01;13-2011", True,
         "Derivative/structured-product valuation uses 13-2099.01; DCF/corporate valuation uses 13-2051; tax/audit valuation sometimes uses 13-2011.", r"VALUATION ANALYST|FINANCIAL MODELING",
         "Primary corporate/asset valuation code is 13-2051.00; quantitative derivatives pricing is 13-2099.01.",
         "Verify advisory/accounting firm context (e.g., Big 4 valuations)."),
        ("Pool 1", "Performance & Attribution Analyst", "13-2051", "Financial and Investment Analysts", "13-2051.00", "Financial and Investment Analysts", "13-2099.01;15-2051", False,
         "Quantitative multi-factor attribution tools can tilt toward 13-2099.01.", r"PERFORMANCE.*ATTRIBUTION|ATTRIBUTION ANALYST",
         "Benchmarking, GIPS, Brinson/factor attribution, and risk-adjusted return reporting align with 13-2051.00.",
         "Low standalone LCA count; often titled 'Portfolio Analytics' or 'Investment Performance Analyst'."),
        ("Pool 1 (Ref)", "Personal Financial Advisor (Wealth Mgmt Ref)", "13-2052", "Personal Financial Advisors", "13-2052.00", "Personal Financial Advisors", "13-2051", True,
         "ONLY for client-facing wealth planning/advisory; NOT for institutional quant/investment analysts.", r"PERSONAL FINANCIAL ADVISOR|WEALTH ADVISOR",
         "Included strictly for client-facing wealth management reference where relevant.",
         "EXTREME SKEW: Commissioned tail drives statutory new L2 34%-63% above empirical P52 in target MSAs."),
        ("Pool 1 (Ref)", "Macro / Investment Economist (Ref)", "19-3011", "Economists", "19-3011.00", "Economists", "13-2051;13-2099.01", False,
         "Primarily Master's/PhD research economists.", r"\bECONOMIST\b",
         "Covers macroeconomic/rates/FX research desks at asset managers, banks, and research firms.",
         "OFLC falls back to national/state OEWS in Chicago and San Jose (missing MSA cells)."),
        ("Pool 1 (Ref)", "Securities & Trading Sales (Ref Only)", "41-3031", "Securities, Commodities, and Financial Services Sales Agents", "41-3031.00", "Securities, Commodities, and Financial Services Sales Agents", "13-2051;13-2099.01", True,
         "Institutional execution/trading desks sometimes file 41-3031; analytical traders use 13-2099.01.", r"TRADER|SECURITIES SALES",
         "Contextual reference only — excludes retail brokerage commission sales from core rankings.",
         "Do not confuse retail sales with quantitative trading/research."),
        # --- POOL 2 ---
        ("Pool 2", "Credit Risk Analyst", "13-2041", "Credit Analysts", "13-2041.00", "Credit Analysts", "13-2054;15-2051;13-2051", True,
         "Retail/ML credit-risk analytics often filed under 13-2054 or 15-2051; commercial/borrower underwriting uses 13-2041.", r"CREDIT RISK ANALYST",
         "O*NET 13-2041.00 covers creditworthiness, default risk, financial statements, and credit policy.",
         "Low volume (375 US FY26 LCAs) partly because banks/fintechs code ML credit roles as 15-2051 or 13-2054."),
        ("Pool 2", "Credit Risk Strategy Analyst", "13-2054", "Financial Risk Specialists", "13-2054.00", "Financial Risk Specialists", "13-2041;15-2051;15-2031", True,
         "Policy/cutoff optimization & scorecard strategy split across 13-2054, 15-2051, 15-2031, and 13-2041.", r"CREDIT.*STRATEGY|RISK STRATEGY",
         "Balances financial-risk policy design (13-2054) with analytics/optimization.",
         "Verify coding/ML intensity: XGBoost/Python strategy roles often file as 15-2051."),
        ("Pool 2", "Fraud Analytics Analyst", "15-2051", "Data Scientists", "15-2051.00", "Data Scientists", "13-2099.04;13-2054;15-2031", True,
         "Statistical/ML fraud detection uses 15-2051 (~40%); investigative/AML/BSA fraud uses 13-2099.04 (~19%).", r"FRAUD ANALYT|FRAUD DATA|FRAUD MODEL",
         "SQL/Python/anomaly-detection fraud analytics match 15-2051.00; rule/case investigation matches 13-2099.04.",
         "13-2099 OEWS distortion applies if filed under 13-2099.04; do not downgrade ML roles to investigative SOC."),
        ("Pool 2", "Fraud Strategy Analyst", "13-2099", "Financial Specialists, All Other", "13-2099.04", "Fraud Examiners, Investigators and Analysts", "15-2051;13-2054;15-2031", True,
         "Splits between 13-2099.04 (fraud rules/controls) and 15-2051 (ML fraud strategy).", r"FRAUD STRATEGY",
         "O*NET 13-2099.04 specifically lists fraud detection/prevention strategy and investigations.",
         "13-2099 OEWS pools .04 with .01 quants — check real employer base pay vs threshold."),
        ("Pool 2", "Lending Analyst", "13-2054", "Financial Risk Specialists", "13-2054.00", "Financial Risk Specialists", "13-2041;13-2051;15-2051", True,
         "Excludes 13-2072 Loan Officers (origination/sales) unless analytical.", r"LENDING ANALYST",
         "Credit/pricing/portfolio-level lending analysis maps to 13-2054 or 13-2041.",
         "Do NOT map analytical lending roles to 13-2072 Loan Officers."),
        ("Pool 2", "Underwriting Analyst", "13-2054", "Financial Risk Specialists", "13-2054.00", "Financial Risk Specialists", "13-2053;13-2041", True,
         "Commercial/fintech lending underwriting uses 13-2054/13-2041; insurance underwriting uses 13-2053.", r"UNDERWRITING ANALYST|UNDERWRITER",
         "73.3% of LCA lending/underwriting matches in FY26 filed under 13-2054.",
         "Separate P&C/life insurance underwriting (13-2053) from credit/lending underwriting (13-2041/13-2054)."),
        ("Pool 2", "Risk Analytics Analyst", "13-2054", "Financial Risk Specialists", "13-2054.00", "Financial Risk Specialists", "15-2051;15-2031;13-2099.01", True,
         "Statistical risk analytics roles frequently file as 15-2051.", r"RISK ANALYTICS",
         "Core risk measurement/reporting/stress testing match 13-2054.00.",
         "Check whether duties are enterprise/credit/market risk vs IT cybersecurity risk (15-1212)."),
        ("Pool 2", "Financial Risk Analyst", "13-2054", "Financial Risk Specialists", "13-2054.00", "Financial Risk Specialists", "13-2051;13-2099.01", False,
         "Direct match to O*NET 13-2054.00.", r"FINANCIAL RISK",
         "Textbook credit, market, liquidity, and counterparty risk analysis.",
         "High multi-worksite share in FY26 LCAs (57.5%)."),
        ("Pool 2", "Credit Modeling Analyst", "15-2051", "Data Scientists", "15-2051.00", "Data Scientists", "15-2041;13-2099.01;13-2054;13-2041", True,
         "PD/LGD/EAD, CECL, logistic regression, and XGBoost modeling span 15-2051, 15-2041, and 13-2099.01.", r"CREDIT MODEL|RISK MODEL",
         "Predictive statistical/ML modeling fits 15-2051.00 (or 15-2041 if advanced statistical theory).",
         "Notice legacy employers migrated from 15-2041 to 15-2051 post-2022."),
        ("Pool 2", "Model Risk Analyst / Validator", "13-2099", "Financial Specialists, All Other", "13-2099.01", "Financial Quantitative Analysts", "13-2054;15-2051;15-2041", True,
         "SR 11-7 model validation uses 13-2099.01 (43.4%), 13-2054 (19.7%), 15-2051 (18.2%).", r"MODEL RISK|MODEL VALIDAT",
         "Independent validation of pricing/credit/ML models combines financial math and stats.",
         "13-2099 pooling caveat applies; employers often pay $120k–$180k+ regardless of low 13-2099 OEWS floor."),
        ("Pool 2", "Portfolio Monitoring Analyst", "13-2054", "Financial Risk Specialists", "13-2054.00", "Financial Risk Specialists", "13-2041;13-2051;15-2051", True,
         "Credit-book vintage/delinquency monitoring (Pool 2) vs investment attribution (Pool 1).", r"PORTFOLIO MONITOR",
         "Delinquency, roll-rate, vintage loss, and covenant monitoring map to 13-2054/13-2041.",
         "Check loan-book vs PE/investment-fund context."),
        ("Pool 2", "Consumer Credit Analytics", "15-2051", "Data Scientists", "15-2051.00", "Data Scientists", "13-2054;13-2041;15-2031", True,
         "Cards, BNPL, auto, and personal loans analytics frequently use 15-2051 or 15-2031 (Capital One/Discover).", r"CONSUMER CREDIT|CARD RISK|COLLECTIONS ANALYT",
         "SQL/Python/experimentation/XGBoost on consumer bureau and repayment data fit 15-2051.00.",
         "Capital One historically shifted consumer-credit analysts from 15-2041/2031 into 15-2051."),
        ("Pool 2", "Quantitative Risk Analyst", "13-2099", "Financial Specialists, All Other", "13-2099.01", "Financial Quantitative Analysts", "13-2054;15-2041;15-2051", True,
         "Market/CCR/XVA/credit-quant roles split between 13-2099.01 and 13-2054.", r"QUANTITATIVE RISK|QUANT RISK",
         "Stochastic/statistical risk modeling matches 13-2099.01 & 13-2054.",
         "Same 13-2099 OEWS pooling distortion applies."),
        ("Pool 2", "Data Scientist", "15-2051", "Data Scientists", "15-2051.00", "Data Scientists", "15-2041;15-2031", False,
         "93.2% of exact 'Data Scientist' FY26 LCAs map to 15-2051 (post-2022 SOC migration largely complete).", r"^DATA SCIENTIST",
         "Direct match to 2018 SOC 15-2051.00. Absorbs many former 15-2041/15-2031 filings.",
         "Must separate finance/fintech DS (Tier 2A) from broad tech DS (Tier 2B) — do not conflate."),
        ("Pool 2", "Decision Scientist", "15-2051", "Data Scientists", "15-2051.00", "Data Scientists", "15-2031;15-2041", False,
         "78.7% map to 15-2051; experimentation/causal-inference focus sometimes uses 15-2031/15-2041.", r"DECISION SCIENT",
         "Experimentation, causal inference, credit/growth decisioning fit 15-2051.00.",
         "Common title at Capital One, Affirm, Chime, DoorDash, Meta, Google."),
        ("Pool 2", "Machine Learning Engineer", "15-1252", "Software Developers", "15-1252.00", "Software Developers", "15-1221;15-2051", True,
         "3-way split in FY26 LCAs: 15-1221 (37.6% ML/Applied AI), 15-1252 (30.9%), 15-2051 (25.9%).", r"MACHINE LEARNING ENGINEER|\bML ENGINEER\b",
         "Production ML infrastructure/deployment maps to 15-1252; modeling-heavy ML maps to 15-2051; novel R&D maps to 15-1221.",
         "STRICT RESTRICTION: Use 15-1252 ONLY for genuine ML/AI engineering; NEVER mix generic SWE counts into Pool 2."),
        ("Pool 2", "Applied AI / ML Scientist", "15-1221", "Computer and Information Research Scientists", "15-1221.00", "Computer and Information Research Scientists", "15-2051;15-1252", True,
         "Research-oriented applied AI/ML (typically Master's/PhD) uses 15-1221 or 15-2051.", r"APPLIED (AI|ML|SCIENTIST)|ML SCIENTIST|AI SCIENTIST",
         "OFLC lists Master's degree / Job Zone 5; higher wage thresholds than 15-2051.",
         "Higher barrier for 0-1 yr BS grads; strong fit for MS/PhD ML grads."),
        ("Pool 2 (Ref)", "Actuary (Insurance Risk Ref)", "15-2011", "Actuaries", "15-2011.00", "Actuaries", "15-2041;13-2054", False,
         "Insurance pricing/reserving only; distinct exam track (SOA/CAS).", r"\bACTUAR",
         "Reference for P&C/life risk & pricing analytics employers (e.g., ICW Group, Zurich, GEICO).",
         "Exclude from core lending/fraud totals; tracked separately as reference."),
        ("Pool 2 (Excl.)", "Loan Officer (Excluded - Origination/Sales)", "13-2072", "Loan Officers", "13-2072.00", "Loan Officers", "13-2041", False,
         "Sales/origination role, NOT quantitative/credit analytics (only 31 FY26 LCAs).", r"LOAN OFFICER",
         "Documented exclusion so analytical lending roles are not conflated with retail mortgage/loan sales.",
         "EXCLUDED from Pool 2 rankings and wage comparisons."),
    ]

    rows = []
    for spec in job_specs:
        pool, fam, psoc, ptitle, onet, otitle, alts, ambig, anotes, rx, rat, warn = spec
        tot = con.execute(f"""
            SELECT COUNT(*) FROM read_parquet('{lca_path}')
            WHERE source_fiscal_year = 2026 AND is_h1b = TRUE AND is_latest_appearance = TRUE
              AND case_status_normalized = 'CERTIFIED'
              AND regexp_matches(job_title_normalized, '{rx}')
        """).fetchone()[0]
        top_df = con.execute(f"""
            SELECT soc_code, COUNT(*) AS n
            FROM read_parquet('{lca_path}')
            WHERE source_fiscal_year = 2026 AND is_h1b = TRUE AND is_latest_appearance = TRUE
              AND case_status_normalized = 'CERTIFIED'
              AND regexp_matches(job_title_normalized, '{rx}')
              AND soc_code IS NOT NULL
            GROUP BY soc_code ORDER BY n DESC LIMIT 4
        """).fetchdf()
        emp_str = "; ".join(f"{r.soc_code}:{r.n} ({100.0*r.n/tot:.1f}%)" for r in top_df.itertuples()) if tot > 0 else "0 exact title matches"
        edu, jz = occ_meta.get(psoc, (None, None))
        rows.append({
            "pool": pool,
            "job_family": fam,
            "primary_soc_code": psoc,
            "primary_soc_title": ptitle,
            "onet_detailed_code": onet,
            "onet_detailed_title": otitle,
            "secondary_or_alt_soc_codes": alts,
            "ambiguous_classification_flag": ambig,
            "ambiguity_notes": anotes,
            "fy26_empirical_title_match_n": tot,
            "fy26_empirical_top_socs_in_lca": emp_str,
            "oflc_2026_27_education": edu,
            "job_zone": jz,
            "mapping_rationale": rat,
            "selection_warning": warn,
        })

    out = pd.DataFrame(rows)
    out.to_csv(REPORTS_DIR / "occupation_soc_mapping.csv", index=False)
    print(f"Wrote occupation_soc_mapping.csv: {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# Part D: Classify Pool 1 & Pool 2 LCAs, Rank Employers, Compute City Metrics
# ---------------------------------------------------------------------------
def build_pools_employers_and_cities(con: duckdb.DuckDBPyConnection, wt_df: pd.DataFrame) -> None:
    lca_path = (DATA_DIR / "lca_cases.parquet").as_posix()
    geo_path = (DATA_DIR / "geography_crosswalk.parquet").as_posix()

    # Load scoped FY2022 Q4, FY2024 Q4, FY2026 Q1-Q4 certified latest H-1B LCAs in relevant SOCs ONLY
    # (15-1252 restricted strictly to ML/AI/Quant-Dev/Risk-Eng/Fraud-Eng titles so we never blow RAM or dilute!)
    df = con.execute(f"""
        SELECT
            l.case_number,
            l.source_fiscal_year,
            l.source_quarter,
            l.decision_date_wage_year,
            l.soc_code,
            l.job_title_normalized,
            l.employer_name_normalized,
            l.employer_name,
            l.employer_fein,
            l.employer_city,
            l.employer_state,
            l.naics_code,
            l.worksite_city,
            l.worksite_state,
            l.total_worker_positions,
            l.total_worksite_locations,
            l.secondary_entity,
            l.full_time_position,
            l.wage_from_annualized,
            l.reported_pw_wage_level,
            l.pw_oes_year,
            l.pw_other_source,
            g.area_code,
            g.area_name
        FROM read_parquet('{lca_path}') l
        LEFT JOIN read_parquet('{geo_path}') g
          ON l.decision_date_wage_year = g.wage_series
         AND l.worksite_state = g.state_abbr
         AND l.worksite_county_normalized = g.county_name_normalized
        WHERE l.is_h1b = TRUE
          AND l.is_latest_appearance = TRUE
          AND l.case_status_normalized = 'CERTIFIED'
          AND (
              (l.source_fiscal_year = 2026)
              OR (l.source_fiscal_year IN (2022, 2024) AND l.source_quarter = 'Q4')
          )
          AND (
              l.soc_code IN ('13-2041','13-2051','13-2052','13-2053','13-2054','13-2099',
                             '15-2011','15-2021','15-2031','15-2041','15-2051','15-2099',
                             '15-1221','19-3011','41-3031')
              OR (
                  l.soc_code = '15-1252'
                  AND regexp_matches(l.job_title_normalized,
                      'MACHINE LEARNING|\\bML ENGINEER\\b|APPLIED (AI|ML|SCIENT)|\\bAI ENGINEER\\b|\\bAI SCIENTIST\\b|QUANTITATIVE DEV|QUANT DEV|RISK.*ENGINEER|FRAUD.*ENGINEER|CREDIT.*ENGINEER|DEEP LEARNING|NLP ENGINEER|COMPUTER VISION')
              )
          )
    """).fetchdf()
    print(f"Loaded scoped non-diluted Pool 1/2 candidate LCAs (FY22Q4, FY24Q4, FY26): {len(df):,}")

    # Exclude health insurers / IT staffing / verified lookalikes from sector tagging
    excl_mask = df["employer_name_normalized"].fillna("").apply(
        lambda x: any(sub in x for sub in EXCLUDED_ENTITY_SUBSTRINGS)
    )

    # Map consolidated group + category
    mapped = df["employer_name_normalized"].map(ENTITY_MAP)
    df["consolidated_group"] = [
        m[0] if isinstance(m, tuple) else (n if isinstance(n, str) else "UNKNOWN")
        for m, n in zip(mapped, df["employer_name_normalized"])
    ]
    df["sector_category"] = [m[1] if isinstance(m, tuple) else "Other / Unmapped" for m in mapped]

    naics = df["naics_code"].fillna("")
    title = df["job_title_normalized"].fillna("")
    soc = df["soc_code"].fillna("")
    cat = df["sector_category"]

    # Strict Title Regexes (no generic "business analyst" or generic SWE!)
    is_p1_title = title.str.contains(
        r"QUANTITATIVE (?:ANALYST|RESEARCH|PORTFOLIO|STRATEG|DEVELOPER|TRADER)|QUANT (?:ANALYST|RESEARCH|DEV|TRADER)|"
        r"PORTFOLIO (?:ANALYST|ANALYTICS|RESEARCH|RISK|SEGMENT|CONSTRUCT|OPTIMIZ|MANAGER)|"
        r"INVESTMENT (?:ANALYST|RESEARCH)|EQUITY RESEARCH|PRIVATE (?:EQUITY|CREDIT)|ASSET MANAGEMENT.*ANALYST|"
        r"VALUATION ANALYST|FINANCIAL MODELING|PERFORMANCE.*ATTRIBUTION|ATTRIBUTION ANALYST|"
        r"ALPHA RESEARCH|FIXED INCOME.*(?:ANALYST|RESEARCH)|DERIVATIVES.*ANALYST|STRUCTURED PRODUCT",
        regex=True,
    )
    is_p1_sector = (
        cat.isin(POOL1_EMPLOYER_CATEGORIES)
        | naics.str.startswith(("523", "5259"))
    ) & (~excl_mask) & (~naics.str.startswith(("524114", "525120")))
    # Exclude non-finance 19-3011 tech economists (e.g. Amazon marketplace economists) from Pool 1!
    is_p1_soc = soc.isin(["13-2051", "13-2099", "13-2054", "15-2031", "15-2041", "15-2051", "15-2021", "15-2099", "13-2052", "41-3031"]) | (
        (soc == "19-3011") & is_p1_sector
    ) | (
        (soc == "15-1252") & title.str.contains(r"QUANTITATIVE DEV|QUANT DEV", regex=True)
    )
    # Pool 1: (Explicit Pool 1 job title in Pool 1 SOC, excluding IT staffing) OR (Pool 1 sector firm hiring core finance/quant/investment SOCs — exclude pure fraud-only titles at brokerages)
    is_fraud_only_title = title.str.contains(r"\bFRAUD\b|\bAML\b|\bKYC\b|\bBSA\b", regex=True)
    df["in_pool1"] = (
        (~excl_mask)
        & is_p1_soc
        & (
            (is_p1_title & (~is_fraud_only_title))
            | (is_p1_sector & soc.isin(["13-2051", "13-2099", "13-2054", "15-2021", "15-2099", "19-3011"]) & (~is_fraud_only_title))
            | (is_p1_sector & is_p1_title)
        )
    )

    # Pool 2: Strict Risk, Fraud, Lending, Underwriting, Model Risk, Credit, Decision Science, DS, Applied ML
    is_p2_risk_title = title.str.contains(
        r"CREDIT (?:RISK|MODEL|ANALYST|STRATEGY|SCOR)|FRAUD (?:ANALY|STRATEG|MODEL|RISK|DATA|EXAMIN|INVESTIG)|"
        r"LENDING ANALYST|UNDERWRITING ANALYST|UNDERWRITER|RISK ANALYTICS|FINANCIAL RISK|MODEL (?:RISK|VALIDAT)|"
        r"PORTFOLIO MONITOR|CONSUMER CREDIT|CARD RISK|QUANTITATIVE RISK|QUANT RISK|AML.*ANALYST|KYC.*MODEL|"
        r"COLLECTIONS ANALYT|PRICING.*RISK|LOSS FORECAST|CCAR|CECL|SR 11-7",
        regex=True,
    )
    is_p2_dsml_title = title.str.contains(
        r"DATA SCIENT|DECISION SCIENT|MACHINE LEARNING ENGINEER|\bML ENGINEER\b|APPLIED (?:AI|ML|SCIENT)|"
        r"\bAI ENGINEER\b|\bAI SCIENTIST\b|\bML SCIENTIST\b|STATISTICIAN|OPERATIONS RESEARCH|DEEP LEARNING|NLP ENGINEER|COMPUTER VISION",
        regex=True,
    )
    is_p2_fin_sector = (
        cat.isin(POOL2_TIER2A_CATEGORIES)
        | naics.str.startswith(("522", "524126", "524127", "524128", "5242"))
    ) & (~excl_mask) & (~naics.str.startswith(("524114", "525120")))
    is_p2_soc = soc.isin(["13-2041", "13-2054", "13-2099", "15-2051", "15-2041", "15-2031", "15-1221", "15-2011", "13-2053"]) | (
        (soc == "15-1252") & title.str.contains(r"MACHINE LEARNING|\bML ENGINEER\b|APPLIED (?:AI|ML|SCIENT)|\bAI ENGINEER\b|\bAI SCIENTIST\b|RISK.*ENGINEER|FRAUD.*ENGINEER|CREDIT.*ENGINEER|DEEP LEARNING|NLP ENGINEER|COMPUTER VISION", regex=True)
    )
    # Tier 2A: Domain-Core Risk / Fraud / Lending / Credit / Underwriting / Model Risk + Finance/Fintech/Payments/Bureau DS/ML
    df["in_pool2_tier2a"] = (
        (~excl_mask)
        & is_p2_soc
        & (
            is_p2_risk_title
            | (is_p2_fin_sector & soc.isin(["13-2041", "13-2054", "15-2051", "15-2041", "15-2031", "15-1221", "15-2011"]))
            | (is_p2_fin_sector & is_p2_dsml_title)
        )
    )
    # Exclude pure equity/PE/IB analysts accidentally caught via 13-2099? Note 13-2099 wasn't in the broad sector list above — only if risk/fraud title! Clean!
    # Tier 2B: Broader Non-Finance Tech/Product/Enterprise DS, Decision Science, OR, Stats, Applied ML Benchmark (NO generic SWE/BA/DE!)
    df["in_pool2_tier2b"] = (
        (~df["in_pool2_tier2a"])
        & (~excl_mask)
        & is_p2_soc
        & is_p2_dsml_title
        & soc.isin(["15-2051", "15-2041", "15-2031", "15-1221", "15-1252"])
    )
    df["in_pool2_all"] = df["in_pool2_tier2a"] | df["in_pool2_tier2b"]

    # Map MSA to 7 markets
    df["market_7"] = df["area_code"].map(PRIMARY_MARKET_MAP)
    df["in_7markets"] = df["area_code"].isin(ALL_TARGET_AREA_CODES)

    # Pre-index new-rule thresholds by (area_code, soc_code) for median-offer wage-level check
    new_thresh = {
        (r.area_code, r.soc_code): (
            None if pd.isna(r.new_l1_est_annual) else float(r.new_l1_est_annual),
            None if pd.isna(r.new_l2_est_annual) else float(r.new_l2_est_annual),
            None if pd.isna(r.new_l3_est_annual) else float(r.new_l3_est_annual),
            None if pd.isna(r.new_l4_est_annual) else float(r.new_l4_est_annual),
        )
        for r in wt_df[wt_df["area_code"] != "99"].itertuples(index=False)
    }

    def summarize_employer_rankings(sub: pd.DataFrame, pool_name: str, out_csv: str, max_rows: int = 80) -> pd.DataFrame:
        fy26 = sub[sub["source_fiscal_year"] == 2026].copy()
        fy22q4 = sub[(sub["source_fiscal_year"] == 2022) & (sub["source_quarter"] == "Q4")]
        fy24q4 = sub[(sub["source_fiscal_year"] == 2024) & (sub["source_quarter"] == "Q4")]
        fy26q4 = sub[(sub["source_fiscal_year"] == 2026) & (sub["source_quarter"] == "Q4")]

        # Precompute FY26 Q4 / FY22 Q4 / FY24 Q4 counts by group
        c22 = fy22q4.groupby("consolidated_group").size().to_dict()
        c24 = fy24q4.groupby("consolidated_group").size().to_dict()
        c26q4 = fy26q4.groupby("consolidated_group").size().to_dict()

        rows = []
        for grp, g in fy26.groupby("consolidated_group"):
            g_ft = g[(g["full_time_position"] == True) & g["wage_from_annualized"].notna() & (g["wage_from_annualized"] > 0)]
            g_7 = g[g["in_7markets"]]
            # Tier tag for Pool 2
            if pool_name == "Pool 2":
                t2a_n = int(g["in_pool2_tier2a"].sum())
                t2b_n = int(g["in_pool2_tier2b"].sum())
                tier_label = "Tier_2A_Risk_Fraud_Lending_Fintech" if t2a_n >= t2b_n else "Tier_2B_Broader_DS_ML_Tech"
            else:
                tier_label = "Pool_1_Quant_Inv_Portfolio"

            # OEWS vs private survey
            oews_mask = g["pw_oes_year"].notna() & (g["pw_oes_year"].astype(str).str.strip() != "")
            surv_mask = g["pw_other_source"].fillna("").str.upper() == "SURVEY"
            n_tot = len(g)
            n_oews = int(oews_mask.sum())
            n_surv = int(surv_mask.sum())
            g_oews = g[oews_mask & g["reported_pw_wage_level"].notna()]
            l1_pct_oews = round(100.0 * (g_oews["reported_pw_wage_level"] == "I").mean(), 1) if len(g_oews) else None
            l2_pct_oews = round(100.0 * (g_oews["reported_pw_wage_level"] == "II").mean(), 1) if len(g_oews) else None

            # Evaluate median offer vs new-rule threshold in modal target MSA+SOC (if present)
            modal_target_level = "Outside_7Markets"
            if len(g_7) > 0:
                g7_ft = g_7[(g_7["full_time_position"] == True) & g_7["wage_from_annualized"].notna()]
                if len(g7_ft) > 0:
                    top_pair = g7_ft.groupby(["area_code", "soc_code"]).size().idxmax()
                    if top_pair in new_thresh:
                        med_pair_sal = float(g7_ft[(g7_ft["area_code"] == top_pair[0]) & (g7_ft["soc_code"] == top_pair[1])]["wage_from_annualized"].median())
                        modal_target_level = assign_level(med_pair_sal, *new_thresh[top_pair])[0]
                    else:
                        modal_target_level = "No_New_Thresh"

            n22 = c22.get(grp, 0)
            n24 = c24.get(grp, 0)
            n26q = c26q4.get(grp, 0)
            q4_chg = round((n26q - n22) / n22 * 100.0, 1) if n22 >= 5 else None

            mkts = "; ".join(f"{k}({v})" for k, v in g_7["market_7"].value_counts().items()) if len(g_7) else ""
            modal_socs = "; ".join(f"{k}:{v}" for k, v in g["soc_code"].value_counts().head(3).items())
            sample_titles = "; ".join(g["job_title_normalized"].value_counts().head(3).index.tolist())
            cat_mode = g["sector_category"].mode().iloc[0] if len(g["sector_category"].mode()) else "Other / Unmapped"
            if cat_mode == "Other / Unmapped":
                naics_mode = g["naics_code"].dropna().mode()
                cat_mode = f"Unmapped (NAICS {naics_mode.iloc[0]})" if len(naics_mode) else "Unmapped"

            # Confidence rating based on sample size & entity verification
            if grp in set(v[0] for v in ENTITY_MAP.values()) and n_tot >= 20:
                conf = "High"
            elif grp in set(v[0] for v in ENTITY_MAP.values()) or n_tot >= 15:
                conf = "Medium"
            else:
                conf = "Low"

            rows.append({
                "consolidated_employer": grp,
                "employer_category": cat_mode,
                "pool_tier": tier_label,
                "fy26_pool_lcas_7markets": int(len(g_7)),
                "fy26_pool_lcas_us_total": int(n_tot),
                "fy26_pool_worker_positions_us": int(g["total_worker_positions"].fillna(0).sum()),
                "states_filed_fy26": int(g["worksite_state"].nunique()),
                "primary_target_markets": mkts,
                "fy22_q4_pool_lcas_us": int(n22),
                "fy24_q4_pool_lcas_us": int(n24),
                "fy26_q4_pool_lcas_us": int(n26q),
                "q4_change_pct_22_to_26": q4_chg,
                "fy26_p25_wage_from": round(float(g_ft["wage_from_annualized"].quantile(0.25)), 0) if len(g_ft) else None,
                "fy26_median_wage_from": round(float(g_ft["wage_from_annualized"].median()), 0) if len(g_ft) else None,
                "fy26_p75_wage_from": round(float(g_ft["wage_from_annualized"].quantile(0.75)), 0) if len(g_ft) else None,
                "fy26_oews_source_pct": round(100.0 * n_oews / n_tot, 1) if n_tot else None,
                "fy26_private_survey_pct": round(100.0 * n_surv / n_tot, 1) if n_tot else None,
                "fy26_reported_l1_pct_of_oews": l1_pct_oews,
                "fy26_reported_l2_pct_of_oews": l2_pct_oews,
                "fy26_multi_worksite_pct": round(100.0 * (g["total_worksite_locations"].fillna(1) >= 2).mean(), 1),
                "fy26_secondary_entity_pct": round(100.0 * (g["secondary_entity"].fillna("").str.upper() == "YES").mean(), 1),
                "modal_socs": modal_socs,
                "sample_job_titles": sample_titles,
                "new_rule_median_offer_level_est": modal_target_level,
                "confidence_rating": conf,
                "notes": (
                    "Certified H-1B LCAs != USCIS approvals or unique workers; base salary only (excludes bonus/equity/carry). "
                    f"Q4 trend uses matching Q4 windows only (excl. FY25 Q4). {'Includes Tier 2A+2B counts; see pool_tier.' if pool_name == 'Pool 2' else ''}"
                ).strip(),
            })

        out = pd.DataFrame(rows)
        # Rank prioritizing 7-market relevance + US scale (separate Tier 2A priority note!)
        out = out.sort_values(
            ["fy26_pool_lcas_7markets", "fy26_pool_lcas_us_total"],
            ascending=[False, False],
        ).reset_index(drop=True)
        out.insert(0, "rank_7markets_then_us", out.index + 1)

        # Keep top rows for clean readability PLUS ensure Tier 2A leaders are fully represented in Pool 2
        if pool_name == "Pool 2":
            top_2a = out[out["pool_tier"] == "Tier_2A_Risk_Fraud_Lending_Fintech"].head(55)
            top_2b = out[out["pool_tier"] == "Tier_2B_Broader_DS_ML_Tech"].head(25)
            out_save = pd.concat([top_2a, top_2b], ignore_index=True)
            out_save = out_save.sort_values(["pool_tier", "fy26_pool_lcas_7markets", "fy26_pool_lcas_us_total"], ascending=[True, False, False]).reset_index(drop=True)
            out_save["rank_within_tier"] = out_save.groupby("pool_tier").cumcount() + 1
        else:
            out_save = out.head(max_rows).copy()

        out_save.to_csv(REPORTS_DIR / out_csv, index=False)
        print(f"Wrote {out_csv}: {len(out_save)} rows (from {len(out)} total {pool_name} consolidated groups)")
        return out

    p1_sub = df[df["in_pool1"]].copy()
    p2_sub = df[df["in_pool2_all"]].copy()
    print(f"Pool 1 classified LCAs (FY22Q4/24Q4/26): {len(p1_sub):,} | FY26: {(p1_sub.source_fiscal_year==2026).sum():,} | 7-mkts FY26: {((p1_sub.source_fiscal_year==2026)&p1_sub.in_7markets).sum():,}")
    print(f"Pool 2A (Risk/Fraud/Lending/Fintech) FY26: {((p2_sub.source_fiscal_year==2026)&p2_sub.in_pool2_tier2a).sum():,} | 7-mkts: {((p2_sub.source_fiscal_year==2026)&p2_sub.in_pool2_tier2a&p2_sub.in_7markets).sum():,}")
    print(f"Pool 2B (Broader DS/ML Tech)         FY26: {((p2_sub.source_fiscal_year==2026)&p2_sub.in_pool2_tier2b).sum():,} | 7-mkts: {((p2_sub.source_fiscal_year==2026)&p2_sub.in_pool2_tier2b&p2_sub.in_7markets).sum():,}")

    summarize_employer_rankings(p1_sub, "Pool 1", "pool1_employer_rankings.csv", max_rows=70)
    summarize_employer_rankings(p2_sub, "Pool 2", "pool2_employer_rankings.csv", max_rows=80)

    # -----------------------------------------------------------------------
    # Build City-by-City Metrics JSON (for both pools + US Remote proxy)
    # -----------------------------------------------------------------------
    def city_pool_stats(sub: pd.DataFrame, mkt_filter: str | None) -> dict:
        if mkt_filter == "US_REMOTE_MULTISTATE":
            # Employers with >= 10 distinct states in FY26 pool LCAs (multi-state dispersion proxy, NOT proof of remote!)
            s26 = sub[sub["source_fiscal_year"] == 2026]
            st_cnt = s26.groupby("consolidated_group")["worksite_state"].nunique()
            disp_grps = set(st_cnt[st_cnt >= 10].index)
            f = sub[sub["consolidated_group"].isin(disp_grps)]
        elif mkt_filter == "US_TOTAL":
            f = sub
        else:
            f = sub[sub["market_7"] == mkt_filter]

        f26 = f[f["source_fiscal_year"] == 2026]
        f22q4 = f[(f["source_fiscal_year"] == 2022) & (f["source_quarter"] == "Q4")]
        f24q4 = f[(f["source_fiscal_year"] == 2024) & (f["source_quarter"] == "Q4")]
        f26q4 = f[(f["source_fiscal_year"] == 2026) & (f["source_quarter"] == "Q4")]
        ft26 = f26[(f26["full_time_position"] == True) & f26["wage_from_annualized"].notna() & (f26["wage_from_annualized"] > 0)]

        oews_mask = f26["pw_oes_year"].notna() & (f26["pw_oes_year"].astype(str).str.strip() != "")
        g_oews = f26[oews_mask & f26["reported_pw_wage_level"].notna()]

        # Compute share of FT offers reaching each new-rule level in target MSAs
        new_lvls = {"Below_I": 0, "I": 0, "II": 0, "III": 0, "IV": 0, "Unavailable": 0}
        ex_lvls = {"Below_I": 0, "I": 0, "II": 0, "III": 0, "IV": 0, "Unavailable": 0}
        if mkt_filter not in ("US_REMOTE_MULTISTATE", "US_TOTAL"):
            for row in ft26.itertuples(index=False):
                if (row.area_code, row.soc_code) in new_thresh:
                    lvl_n = assign_level(float(row.wage_from_annualized), *new_thresh[(row.area_code, row.soc_code)])[0]
                    new_lvls[lvl_n] += 1
                    ex_row = wt_df[(wt_df["area_code"] == row.area_code) & (wt_df["soc_code"] == row.soc_code)]
                    if len(ex_row):
                        er = ex_row.iloc[0]
                        ex_vals = tuple(None if pd.isna(er[c]) else float(er[c]) for c in ("existing_l1_annual", "existing_l2_annual", "existing_l3_annual", "existing_l4_annual"))
                        lvl_e = assign_level(float(row.wage_from_annualized), *ex_vals)[0]
                        ex_lvls[lvl_e] += 1
                    else:
                        ex_lvls["Unavailable"] += 1
                else:
                    new_lvls["Unavailable"] += 1
                    ex_lvls["Unavailable"] += 1

        top_emps = []
        for grp, cnt in f26["consolidated_group"].value_counts().head(12).items():
            gf = ft26[ft26["consolidated_group"] == grp]
            top_emps.append({
                "employer": grp,
                "fy26_lcas": int(cnt),
                "median_wage": round(float(gf["wage_from_annualized"].median()), 0) if len(gf) else None,
                "modal_soc": str(f26[f26["consolidated_group"] == grp]["soc_code"].mode().iloc[0]),
            })

        return {
            "fy26_lcas": int(len(f26)),
            "fy26_worker_positions": int(f26["total_worker_positions"].fillna(0).sum()),
            "fy26_unique_employers": int(f26["consolidated_group"].nunique()),
            "fy26_employers_ge5_lcas": int((f26["consolidated_group"].value_counts() >= 5).sum()),
            "fy22_q4_lcas": int(len(f22q4)),
            "fy24_q4_lcas": int(len(f24q4)),
            "fy26_q4_lcas": int(len(f26q4)),
            "q4_pct_change_22_to_26": round((len(f26q4) - len(f22q4)) / len(f22q4) * 100.0, 1) if len(f22q4) >= 5 else None,
            "fy26_p25_wage": round(float(ft26["wage_from_annualized"].quantile(0.25)), 0) if len(ft26) else None,
            "fy26_median_wage": round(float(ft26["wage_from_annualized"].median()), 0) if len(ft26) else None,
            "fy26_p75_wage": round(float(ft26["wage_from_annualized"].quantile(0.75)), 0) if len(ft26) else None,
            "fy26_p90_wage": round(float(ft26["wage_from_annualized"].quantile(0.90)), 0) if len(ft26) else None,
            "fy26_oews_pct": round(100.0 * oews_mask.mean(), 1) if len(f26) else None,
            "fy26_private_survey_pct": round(100.0 * (f26["pw_other_source"].fillna("").str.upper() == "SURVEY").mean(), 1) if len(f26) else None,
            "fy26_reported_l1_pct_of_oews": round(100.0 * (g_oews["reported_pw_wage_level"] == "I").mean(), 1) if len(g_oews) else None,
            "fy26_reported_l2_pct_of_oews": round(100.0 * (g_oews["reported_pw_wage_level"] == "II").mean(), 1) if len(g_oews) else None,
            "fy26_multi_worksite_pct": round(100.0 * (f26["total_worksite_locations"].fillna(1) >= 2).mean(), 1) if len(f26) else None,
            "fy26_secondary_entity_pct": round(100.0 * (f26["secondary_entity"].fillna("").str.upper() == "YES").mean(), 1) if len(f26) else None,
            "soc_breakdown": {str(k): int(v) for k, v in f26["soc_code"].value_counts().items()},
            "existing_rule_offer_level_counts": ex_lvls,
            "new_rule_offer_level_counts": new_lvls,
            "top_employers": top_emps,
        }

    markets = ["Chicago, IL", "Seattle, WA", "Portland, OR", "San Diego, CA", "Denver, CO", "SF Bay Area, CA", "Sacramento, CA", "US_REMOTE_MULTISTATE", "US_TOTAL"]
    city_json = {
        "metadata": {
            "scope": "Certified, latest-appearance, H-1B-only LCAs; FY2026 full year + Q4 comparisons (FY2022 Q4, FY2024 Q4, FY2026 Q4; FY2025 Q4 excluded).",
            "sf_bay_area_msas": ["41860", "41940"],
            "denver_note": "Includes 19740 Denver-Aurora-Centennial and adjacent 14500 Boulder reference counts.",
            "pool2_tiers": "pool2_tier2a = Risk/Fraud/Lending/Underwriting/Model Risk + Fintech/Bank/Bureau DS/ML; pool2_tier2b = Broader non-finance Tech DS/Decision Science/OR/Stats/Applied ML (NO generic SWE).",
            "us_remote_note": "US_REMOTE_MULTISTATE lists consolidated employers filing pool LCAs in >=10 states in FY26 as a geographic dispersion proxy only (NOT proof of remote policy).",
        },
        "markets": {},
    }
    p2a_sub = p2_sub[p2_sub["in_pool2_tier2a"]].copy()
    p2b_sub = p2_sub[p2_sub["in_pool2_tier2b"]].copy()
    for m in markets:
        city_json["markets"][m] = {
            "pool1": city_pool_stats(p1_sub, m),
            "pool2_tier2a": city_pool_stats(p2a_sub, m),
            "pool2_tier2b": city_pool_stats(p2b_sub, m),
            "pool2_combined": city_pool_stats(p2_sub, m),
        }

    # Sub-area split for SF vs San Jose and Denver vs Boulder
    for sub_label, code in [("SF_Oakland_41860", "41860"), ("San_Jose_41940", "41940"), ("Denver_19740", "19740"), ("Boulder_14500", "14500")]:
        city_json["markets"][sub_label] = {
            "pool1_fy26": int(((p1_sub.source_fiscal_year == 2026) & (p1_sub.area_code == code)).sum()),
            "pool2a_fy26": int(((p2a_sub.source_fiscal_year == 2026) & (p2a_sub.area_code == code)).sum()),
            "pool2b_fy26": int(((p2b_sub.source_fiscal_year == 2026) & (p2b_sub.area_code == code)).sum()),
        }

    with open(REPORTS_DIR / "city_metrics.json", "w") as fh:
        json.dump(city_json, fh, indent=2)
    print("Wrote city_metrics.json")

    # Quick console verification summary
    print("\n=== SUMMARY BY MARKET (FY2026 Certified H-1B LCAs) ===")
    print(f"{'Market':22s} | {'P1':>5s} {'P1Med':>7s} | {'P2A':>5s} {'2AMed':>7s} | {'P2B':>5s} {'2BMed':>7s}")
    for m in ["Chicago, IL", "Seattle, WA", "Portland, OR", "San Diego, CA", "Denver, CO", "SF Bay Area, CA", "Sacramento, CA"]:
        d = city_json["markets"][m]
        print(
            f"{m:22s} | {d['pool1']['fy26_lcas']:5d} {str(d['pool1']['fy26_median_wage']):>7s} | "
            f"{d['pool2_tier2a']['fy26_lcas']:5d} {str(d['pool2_tier2a']['fy26_median_wage']):>7s} | "
            f"{d['pool2_tier2b']['fy26_lcas']:5d} {str(d['pool2_tier2b']['fy26_median_wage']):>7s}"
        )


def main() -> None:
    con = connect_duckdb()
    wt_df = build_wage_thresholds(con)
    build_salary_scenarios(wt_df)
    build_occupation_soc_mapping(con)
    build_pools_employers_and_cities(con, wt_df)
    con.close()


if __name__ == "__main__":
    main()
