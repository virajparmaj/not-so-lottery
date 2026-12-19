"""Raw dataset manifest generation and memory-safe Excel staging.

Reads source workbooks one file at a time using fastexcel (calamine backend)
with all columns loaded as strings so Excel date serials and BLS suppression
symbols (*, **, #, ~) are preserved without silent coercion errors.
"""
from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import os
import re
from pathlib import Path

import fastexcel
import polars as pl

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
METADATA_DIR = REPO_ROOT / "data" / "metadata"
MANIFEST_PATH = METADATA_DIR / "manifest.csv"

OFLC_RELEASES = {
    "2021-22": {
        "coverage": "2021-07-01 to 2022-06-30",
        "release": "OFLC Wage Year 2021-22 (2010 SOC / OEWS 2019 Hybrid)",
    },
    "2022-23": {
        "coverage": "2022-07-01 to 2023-06-30",
        "release": "OFLC Wage Year 2022-23 (2018 SOC / May 2021 OEWS)",
    },
    "2023-24": {
        "coverage": "2023-07-01 to 2024-06-30",
        "release": "OFLC Wage Year 2023-24 (2018 SOC / May 2022 OEWS)",
    },
    "2024-25": {
        "coverage": "2024-07-01 to 2025-06-30",
        "release": "OFLC Wage Year 2024-25 (2018 SOC / May 2023 OEWS)",
    },
    "2025-26": {
        "coverage": "2025-07-01 to 2026-06-30 (revised effective 2025-08-01)",
        "release": "OFLC Wage Year 2025-26 Updated (2018 SOC / May 2024 OEWS, 2020 Census MSAs)",
    },
    "2026-27": {
        "coverage": "2026-07-01 to 2027-06-30",
        "release": "OFLC Wage Year 2026-27 (2018 SOC / May 2025 OEWS)",
    },
}

LCA_SOURCE_URL = "https://www.dol.gov/agencies/eta/foreign-labor/performance"
OFLC_SOURCE_URL = "https://flag.dol.gov/wage-data/wage-data-downloads"
BLS_SOURCE_URL = "https://www.bls.gov/oes/tables.htm"
ONET_SOURCE_URL = "https://www.onetcenter.org/database.html"
USCIS_SOURCE_URL = (
    "https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub/"
    "h-1b-employer-data-hub-files"
)

MANIFEST_COLUMNS = [
    "dataset_name",
    "source_organization",
    "original_filename",
    "local_path",
    "source_url",
    "release_version",
    "coverage_period",
    "file_size_bytes",
    "sha256",
    "row_count",
    "validation_status",
    "notes",
]

# Canonical column map for harmonizing LCA FY2022–FY2026 (96–98 cols)
LCA_STAGE_COLUMNS = [
    "CASE_NUMBER",
    "CASE_STATUS",
    "RECEIVED_DATE",
    "DECISION_DATE",
    "ORIGINAL_CERT_DATE",
    "VISA_CLASS",
    "JOB_TITLE",
    "SOC_CODE",
    "SOC_TITLE",
    "FULL_TIME_POSITION",
    "BEGIN_DATE",
    "END_DATE",
    "TOTAL_WORKER_POSITIONS",
    "NEW_EMPLOYMENT",
    "CONTINUED_EMPLOYMENT",
    "CHANGE_PREVIOUS_EMPLOYMENT",
    "NEW_CONCURRENT_EMPLOYMENT",
    "CHANGE_EMPLOYER",
    "AMENDED_PETITION",
    "EMPLOYER_NAME",
    "TRADE_NAME_DBA",
    "EMPLOYER_CITY",
    "EMPLOYER_STATE",
    "EMPLOYER_POSTAL_CODE",
    "EMPLOYER_COUNTRY",
    "NAICS_CODE",
    "EMPLOYER_FEIN",
    "WORKSITE_WORKERS",
    "SECONDARY_ENTITY",
    "SECONDARY_ENTITY_BUSINESS_NAME",
    "WORKSITE_CITY",
    "WORKSITE_COUNTY",
    "WORKSITE_STATE",
    "WORKSITE_POSTAL_CODE",
    "TOTAL_WORKSITE_LOCATIONS",
    "WAGE_RATE_OF_PAY_FROM",
    "WAGE_RATE_OF_PAY_TO",
    "WAGE_UNIT_OF_PAY",
    "PREVAILING_WAGE",
    "PW_UNIT_OF_PAY",
    "PW_TRACKING_NUMBER",
    "PW_WAGE_LEVEL",
    "PW_OES_YEAR",
    "PW_OTHER_SOURCE",
    "PW_OTHER_YEAR",
    "PW_SURVEY_PUBLISHER",
    "PW_SURVEY_NAME",
    "H_1B_DEPENDENT",
    "WILLFUL_VIOLATOR",
    "SUPPORT_H1B",
    "STATUTORY_BASIS",
    "APPENDIX_A_ATTACHED",
    "PUBLIC_DISCLOSURE",
    "LAWFIRM_NAME_BUSINESS_NAME",
    "LAWFIRM_BUSINESS_FEIN",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def count_csv_data_rows(path: Path, encoding: str = "utf-8-sig", delimiter: str = ",") -> int:
    count = 0
    with path.open("r", encoding=encoding, newline="", errors="replace") as f:
        reader = csv.reader(f, delimiter=delimiter)
        next(reader, None)  # skip header
        for _ in reader:
            count += 1
    return count


def _parse_lca_fy_q(filename: str) -> tuple[int, str]:
    m = re.search(r"FY(\d{4})_(Q[1-4])", filename, re.IGNORECASE)
    if not m:
        raise ValueError(f"Cannot parse fiscal year/quarter from LCA filename: {filename}")
    return int(m.group(1)), m.group(2).upper()


def _infer_metadata(rel_path: str) -> dict[str, str]:
    parts = Path(rel_path).parts
    fn = parts[-1]
    if parts[:2] == ("data", "raw") and len(parts) >= 4:
        group = parts[2]
        if group == "oflc_wages":
            wy = parts[3]
            info = OFLC_RELEASES.get(wy, {"coverage": wy, "release": f"OFLC Wage Year {wy}"})
            return {
                "dataset_name": f"oflc_wages_{wy.replace('-', '_')}",
                "source_organization": "U.S. Department of Labor (ETA / OFLC)",
                "source_url": OFLC_SOURCE_URL,
                "release_version": info["release"],
                "coverage_period": info["coverage"],
                "notes": "Downloaded from OFLC_Wages_2025-26_Updated" if wy == "2025-26" else "",
            }
        if group == "lca":
            fy_dir = parts[3]
            fy, q = _parse_lca_fy_q(fn)
            q_label = {
                "Q1": f"FY{fy} Q1 (Oct 1 – Dec 31, {fy - 1}; disjoint quarter)",
                "Q2": f"FY{fy} Q2 (Jan 1 – Mar 31, {fy}; disjoint quarter)",
                "Q3": f"FY{fy} Q3 (Apr 1 – Jun 30, {fy}; disjoint quarter)",
                "Q4": (
                    f"FY{fy} Q4 (Jul 1 – Sep 30, {fy}; disjoint quarter)"
                    if fy == 2026
                    else f"FY{fy} Q4 ONLY (Jul 1 – Sep 30, {fy}; Q1–Q3 missing)"
                ),
            }[q]
            extra_note = (
                "Additional dataset found in ~/Downloads (not listed in initial text prompt)"
                if fy in (2023, 2025)
                else ""
            )
            return {
                "dataset_name": f"lca_{fy_dir}_{q.lower()}",
                "source_organization": "U.S. Department of Labor (ETA / OFLC)",
                "source_url": LCA_SOURCE_URL,
                "release_version": f"LCA Disclosure Data FY{fy} {q}",
                "coverage_period": q_label,
                "notes": extra_note,
            }
        if group == "bls_oews":
            return {
                "dataset_name": "bls_oews_2025",
                "source_organization": "U.S. Bureau of Labor Statistics (OEWS)",
                "source_url": BLS_SOURCE_URL,
                "release_version": "May 2025 OEWS (all_data_M_2025)",
                "coverage_period": "May 2025 reference period",
                "notes": "",
            }
        if group == "onet":
            return {
                "dataset_name": "onet_31_1",
                "source_organization": "U.S. Department of Labor / O*NET Resource Center",
                "source_url": ONET_SOURCE_URL,
                "release_version": "O*NET 31.1 (December 2026 Release, CC BY 4.0)",
                "coverage_period": "Release 31.1 (Dec 2026)",
                "notes": "",
            }
        if group == "uscis_employer_hub":
            return {
                "dataset_name": "uscis_h1b_employer_hub",
                "source_organization": "U.S. Citizenship and Immigration Services (USCIS)",
                "source_url": USCIS_SOURCE_URL,
                "release_version": "Employer Information.csv (UTF-16LE TSV)",
                "coverage_period": "FY2022–FY2026",
                "notes": (
                    "Additional relevant dataset found in ~/Downloads; cataloged and "
                    "validated in raw storage (not converted to a core processed table yet)."
                ),
            }
    return {
        "dataset_name": "unknown",
        "source_organization": "unknown",
        "source_url": "",
        "release_version": "",
        "coverage_period": "",
        "notes": "",
    }


def stage_lca_workbooks(stage_dir: Path, sample_rows: int | None = None) -> dict[str, int]:
    """Read each LCA .xlsx workbook one at a time and write compact staging Parquet."""
    stage_dir.mkdir(parents=True, exist_ok=True)
    row_counts: dict[str, int] = {}

    lca_files = sorted(RAW_DIR.glob("lca/*/*.xlsx"))
    for xlsx_path in lca_files:
        rel_path = str(xlsx_path.relative_to(REPO_ROOT))
        fy, quarter = _parse_lca_fy_q(xlsx_path.name)
        out_path = stage_dir / f"lca_{fy}_{quarter}.parquet"
        print(f"  [stage LCA] {rel_path} -> {out_path.name} (sample={sample_rows})...")

        wb = fastexcel.read_excel(str(xlsx_path))
        sheet_name = wb.sheet_names[0]
        kwargs: dict = {"dtypes": "string"}
        if sample_rows is not None:
            kwargs["n_rows"] = sample_rows
        df = wb.load_sheet(sheet_name, **kwargs).to_polars()
        del wb

        # Normalize header whitespace/casing for alignment check
        rename_map = {c: c.strip().upper() for c in df.columns}
        df = df.rename(rename_map)

        # Fail loudly if core expected columns are missing (except FEIN cols in FY2022-23/24)
        required_core = {"CASE_NUMBER", "CASE_STATUS", "RECEIVED_DATE", "DECISION_DATE", "VISA_CLASS", "SOC_CODE"}
        missing_core = required_core - set(df.columns)
        if missing_core:
            raise ValueError(f"{rel_path} missing core columns: {sorted(missing_core)}")

        # Keep standardized subset + metadata columns; missing era columns filled as NULL
        exprs = []
        for col in LCA_STAGE_COLUMNS:
            if col in df.columns:
                exprs.append(pl.col(col).cast(pl.Utf8).alias(col))
            else:
                exprs.append(pl.lit(None, dtype=pl.Utf8).alias(col))

        extra_cols = sorted(set(df.columns) - set(LCA_STAGE_COLUMNS))
        df_out = df.select(exprs).with_columns([
            pl.lit(fy, dtype=pl.Int16).alias("_SOURCE_FISCAL_YEAR"),
            pl.lit(quarter, dtype=pl.Utf8).alias("_SOURCE_QUARTER"),
            pl.lit(xlsx_path.name, dtype=pl.Utf8).alias("_SOURCE_FILE"),
            pl.lit(sheet_name, dtype=pl.Utf8).alias("_SOURCE_SHEET"),
            pl.lit(len(df.columns), dtype=pl.Int16).alias("_SOURCE_COL_COUNT"),
        ])

        n_rows = df_out.height
        df_out.write_parquet(out_path, compression="zstd")
        row_counts[rel_path] = n_rows
        print(
            f"    rows={n_rows:,} | src_cols={len(df.columns)} | sheet='{sheet_name}' "
            f"| dropped_contact_or_aux_cols={len(extra_cols)}"
        )

        del df, df_out
        gc.collect()

    return row_counts


def stage_oews_workbook(stage_dir: Path, sample_rows: int | None = None) -> dict[str, int]:
    """Read BLS OEWS May 2025 workbook as strings to preserve *, **, #, ~ flags."""
    stage_dir.mkdir(parents=True, exist_ok=True)
    row_counts: dict[str, int] = {}

    for xlsx_path in sorted(RAW_DIR.glob("bls_oews/*/*.xlsx")):
        rel_path = str(xlsx_path.relative_to(REPO_ROOT))
        out_path = stage_dir / f"oews_{xlsx_path.stem}.parquet"
        print(f"  [stage OEWS] {rel_path} -> {out_path.name} (sample={sample_rows})...")

        wb = fastexcel.read_excel(str(xlsx_path))
        target_sheet = wb.sheet_names[0]
        kwargs: dict = {"dtypes": "string"}
        if sample_rows is not None:
            kwargs["n_rows"] = sample_rows
        df = wb.load_sheet(target_sheet, **kwargs).to_polars()
        del wb

        df = df.rename({c: c.strip().upper() for c in df.columns})
        df = df.with_columns([
            pl.lit(xlsx_path.name, dtype=pl.Utf8).alias("_SOURCE_FILE"),
            pl.lit(target_sheet, dtype=pl.Utf8).alias("_SOURCE_SHEET"),
        ])
        n_rows = df.height
        df.write_parquet(out_path, compression="zstd")
        row_counts[rel_path] = n_rows
        print(f"    rows={n_rows:,} | cols={len(df.columns) - 2} | sheet='{target_sheet}'")

        del df
        gc.collect()

    return row_counts


def build_manifest(excel_row_counts: dict[str, int] | None = None) -> Path:
    """Walk data/raw/, compute SHA-256 and row counts, and write data/metadata/manifest.csv."""
    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    excel_row_counts = excel_row_counts or {}

    # Load previous row counts if manifest exists and we're not overwriting with sample counts
    prev_rows: dict[str, str] = {}
    if MANIFEST_PATH.exists():
        with MANIFEST_PATH.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("local_path") and r.get("row_count"):
                    prev_rows[r["local_path"]] = r["row_count"]

    entries: list[dict[str, str | int]] = []
    hash_to_paths: dict[str, list[str]] = {}

    for dirpath, _, filenames in sorted(os.walk(RAW_DIR)):
        for fn in sorted(filenames):
            if fn in (".DS_Store", "Thumbs.db") or fn.startswith("~$"):
                continue
            path = Path(dirpath) / fn
            rel_path = str(path.relative_to(REPO_ROOT))
            size_bytes = path.stat().st_size
            digest = sha256_file(path)
            hash_to_paths.setdefault(digest, []).append(rel_path)

            meta = _infer_metadata(rel_path)
            row_count: str | int = ""
            validation_status = "copied_hashed"

            ext = path.suffix.lower()
            if ext == ".csv":
                if "uscis_employer_hub" in rel_path:
                    row_count = count_csv_data_rows(path, encoding="utf-16", delimiter="\t")
                else:
                    row_count = count_csv_data_rows(path, encoding="utf-8-sig", delimiter=",")
                validation_status = "verified_row_count"
            elif ext == ".xlsx":
                if rel_path in excel_row_counts:
                    row_count = excel_row_counts[rel_path]
                    validation_status = "staged_verified"
                elif rel_path in prev_rows:
                    row_count = prev_rows[rel_path]
                    validation_status = "staged_verified"
                else:
                    # Count small O*NET / OFLC appendix workbooks directly (<20 MB)
                    if size_bytes < 20_000_000:
                        try:
                            wb = fastexcel.read_excel(str(path))
                            sh = wb.load_sheet(0, dtypes="string")
                            row_count = sh.height
                            del sh, wb
                            validation_status = "verified_row_count"
                        except Exception as exc:
                            validation_status = f"read_error:{type(exc).__name__}"
                    else:
                        validation_status = "hashed_not_yet_staged"
            elif ext in (".pdf", ".txt"):
                validation_status = "documentation_hashed"

            entries.append({
                "dataset_name": meta["dataset_name"],
                "source_organization": meta["source_organization"],
                "original_filename": fn,
                "local_path": rel_path,
                "source_url": meta["source_url"],
                "release_version": meta["release_version"],
                "coverage_period": meta["coverage_period"],
                "file_size_bytes": size_bytes,
                "sha256": digest,
                "row_count": row_count,
                "validation_status": validation_status,
                "notes": meta["notes"],
            })

    # Annotate exact cross-file SHA-256 duplicates explicitly
    dup_hashes = {h: paths for h, paths in hash_to_paths.items() if len(paths) > 1}
    for e in entries:
        h = str(e["sha256"])
        if h in dup_hashes:
            others = [p for p in dup_hashes[h] if p != e["local_path"]]
            dup_note = f"Exact SHA-256 duplicate of: {'; '.join(others)}"
            e["notes"] = f"{e['notes']} | {dup_note}".strip(" |")

    with MANIFEST_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(entries)

    print(f"[manifest] Wrote {len(entries)} entries to {MANIFEST_PATH.relative_to(REPO_ROOT)}")
    print(f"[manifest] Exact duplicate SHA-256 groups: {len(dup_hashes)}")
    for h, paths in sorted(dup_hashes.items()):
        print(f"  {h[:16]}... -> {paths}")
    return MANIFEST_PATH


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest raw datasets and stage large Excel workbooks.")
    parser.add_argument(
        "--mode",
        choices=["sample", "full", "manifest-only"],
        default="full",
        help="sample: stage first N rows; full: stage all rows; manifest-only: hash/catalog only.",
    )
    parser.add_argument(
        "--sample-rows",
        type=int,
        default=5000,
        help="Rows per Excel workbook when --mode sample.",
    )
    args = parser.parse_args()

    if args.mode == "manifest-only":
        build_manifest()
        return

    sample = args.sample_rows if args.mode == "sample" else None
    stage_dir = PROCESSED_DIR / ("_sample_stage" if sample is not None else "_stage")
    print(f"=== Staging raw Excel workbooks (mode={args.mode}, stage_dir={stage_dir.relative_to(REPO_ROOT)}) ===")
    excel_counts: dict[str, int] = {}
    excel_counts.update(stage_lca_workbooks(stage_dir, sample_rows=sample))
    excel_counts.update(stage_oews_workbook(stage_dir, sample_rows=sample))

    if args.mode == "full":
        build_manifest(excel_row_counts=excel_counts)
    else:
        print("[sample mode] Skipping manifest overwrite so manifest.csv retains full-data counts.")


if __name__ == "__main__":
    main()
