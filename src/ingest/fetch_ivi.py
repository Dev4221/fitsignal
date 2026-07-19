"""Parse the JSA Internet Vacancy Index XLSX into the database.

The IVI is published monthly at:
    https://www.jobsandskills.gov.au/data/internet-vacancy-index
as an XLSX at ANZSCO 4-digit level by state and territory. The download
URL changes each month, so download it manually (or add the current URL
to .env as IVI_URL) and drop it in data/ivi/.

The file layout is wide: one row per (state, ANZSCO code), one column per
month. This script melts it to long form for the ivi_vacancies table.
Column names in the published file occasionally shift between releases,
so inspect the sheet once with --inspect before the first load.

Usage:
    uv run python src/ingest/fetch_ivi.py --inspect          # see sheet structure
    uv run python src/ingest/fetch_ivi.py                    # parse and load
"""
import argparse
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "skills_mismatch.db"
IVI_DIR = ROOT / "data" / "ivi"

# ICT-relevant ANZSCO 4-digit unit groups (extend as needed)
ICT_ANZSCO = {
    "1351", "2247", "2249", "2611", "2612", "2613",
    "2621", "2631", "2632", "2633", "3131", "3132",
}


def latest_ivi_file() -> Path:
    files = sorted(IVI_DIR.glob("*.xlsx"))
    if not files:
        raise SystemExit(
            f"No XLSX found in {IVI_DIR}. Download the latest "
            "'Internet vacancies, ANZSCO4 occupations, states and territories' "
            "file from jobsandskills.gov.au/data/internet-vacancy-index"
        )
    return files[-1]


def inspect(path: Path) -> None:
    xl = pd.ExcelFile(path)
    print(f"File: {path.name}")
    print(f"Sheets: {xl.sheet_names}")
    for sheet in xl.sheet_names[:3]:
        df = pd.read_excel(path, sheet_name=sheet, nrows=5)
        print(f"\n--- {sheet} (first 5 rows) ---")
        print(df.head().to_string())


def parse_and_load(path: Path, sheet: str | None = None) -> None:
    """Melt wide IVI sheet to long form and load ICT occupations."""
    xl = pd.ExcelFile(path)
    # IVI workbooks usually carry the data in a sheet named like
    # 'Trend' / 'Seasonally Adjusted' / '4 digit'; prefer seasonally adjusted.
    if sheet is None:
        candidates = [s for s in xl.sheet_names
                      if re.search(r"season|trend|4", s, re.I)]
        sheet = candidates[0] if candidates else xl.sheet_names[0]
    df = pd.read_excel(path, sheet_name=sheet)

    # Identify id columns vs month columns (month cols parse as datetimes
    # or match 'Mon-YY' style strings)
    id_cols, month_cols = [], []
    for col in df.columns:
        if isinstance(col, pd.Timestamp):
            month_cols.append(col)
        elif isinstance(col, str) and re.match(r"^[A-Z][a-z]{2}-\d{2,4}$", col.strip()):
            month_cols.append(col)
        else:
            id_cols.append(col)
    if not month_cols:
        raise SystemExit(
            f"Could not identify month columns in sheet '{sheet}'. "
            "Run with --inspect and adjust parse_and_load()."
        )

    # Find the state and ANZSCO columns among the id columns
    def find_col(pattern: str) -> str:
        for c in id_cols:
            if isinstance(c, str) and re.search(pattern, c, re.I):
                return c
        raise SystemExit(f"No column matching '{pattern}' in {id_cols}")

    state_col = find_col(r"state|region")
    code_col = find_col(r"anzsco|code")

    long = df.melt(
        id_vars=[state_col, code_col],
        value_vars=month_cols,
        var_name="month",
        value_name="vacancy_count",
    )
    long["anzsco_code"] = long[code_col].astype(str).str.extract(r"(\d{4})")[0]
    long = long[long["anzsco_code"].isin(ICT_ANZSCO)].copy()
    long["month"] = pd.to_datetime(long["month"], errors="coerce").dt.strftime("%Y-%m")
    long = long.dropna(subset=["month", "vacancy_count"])
    long["state"] = long[state_col].astype(str).str.strip()

    conn = sqlite3.connect(DB_PATH)
    try:
        rows = [
            (r.anzsco_code, r.state, r.month, float(r.vacancy_count))
            for r in long.itertuples()
        ]
        conn.executemany(
            """INSERT OR REPLACE INTO ivi_vacancies
               (anzsco_code, state, month, vacancy_count) VALUES (?,?,?,?)""",
            rows,
        )
        conn.commit()
        print(f"Loaded {len(rows)} IVI rows from sheet '{sheet}' "
              f"({long['month'].min()} to {long['month'].max()})")
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--sheet", default=None)
    args = parser.parse_args()

    path = latest_ivi_file()
    if args.inspect:
        inspect(path)
    else:
        parse_and_load(path, args.sheet)
