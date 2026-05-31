"""
Clean a raw SAP S/4HANA G/L cash account CSV export.

Handles all known formatting artifacts from the Display Line Items in General Ledger report:
  - Report title rows before actual header
  - Blank lines
  - Subtotal rows
  - Dates in MM.DD.YYYY format → YYYY-MM-DD
  - Comma-separated amounts → numeric float
  - Parentheses negatives: (8,500.00) → -8500.00
  - Trailing minus: 35.00- → -35.00
  - Empty debit/credit fields → 0.0

Usage:
    python skills/sap-cash-gl-cleaning/scripts/clean_sap_cash_gl.py data/raw/sap/sap_cash_gl_export_jan2026_raw.csv

Output:
    data/processed/sap_cash_gl_jan2026_clean.csv

Requirements:
    pip install pandas
"""

import os
import re
import sys
from datetime import datetime, timezone

try:
    import pandas as pd
except ImportError:
    print("pandas is required. Install it with: pip install pandas")
    sys.exit(1)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
PROCESSED_DIR = os.path.join(PROJECT_DIR, "data", "processed")
os.makedirs(PROCESSED_DIR, exist_ok=True)

EXPECTED_HEADER_COL = "Company Code"
EXPECTED_HEADER_SIBLINGS = ["Journal Entry", "Posting Date", "Amount in Company Code Currency"]
DATE_COLS = ["Posting Date", "Document Date", "Value Date"]
AMOUNT_COLS = ["Debit Amount", "Credit Amount", "Amount in Company Code Currency"]
PRESERVE_AS_TEXT = ["Journal Entry", "Journal Entry Item", "Clearing Document"]


def clean_amount(val):
    if pd.isna(val) or str(val).strip() == "":
        return 0.0
    s = str(val).strip()
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1]
    if s.endswith("-"):
        negative = True
        s = s[:-1]
    if s.startswith("-"):
        negative = True
        s = s[1:]
    s = s.replace(",", "").strip()
    try:
        result = float(s)
        return -result if negative else result
    except ValueError:
        return 0.0


def clean_date(val):
    if pd.isna(val) or str(val).strip() == "":
        return ""
    s = str(val).strip()
    for fmt in ("%m.%d.%Y", "%m/%d/%Y", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s


def find_header_row(raw_lines):
    """Find the true header row — one that contains the expected column name AND
    at least two sibling column headers separated by commas. This rejects report
    title rows like 'Company Code: 1000 - PythonMuse Demo Company'."""
    for i, line in enumerate(raw_lines):
        if EXPECTED_HEADER_COL not in line:
            continue
        matches = sum(1 for sib in EXPECTED_HEADER_SIBLINGS if sib in line)
        if matches >= 2:
            return i
    raise ValueError(
        f"Could not find header row containing '{EXPECTED_HEADER_COL}' "
        f"plus expected siblings {EXPECTED_HEADER_SIBLINGS}"
    )


def is_subtotal_row(row):
    """Subtotal/footer rows have no Journal Entry value but do carry totals.
    Also catches rows where the first column accidentally got a label like
    'Subtotal for G/L Account 100100' (i.e. the report's footer line)."""
    je_raw = row.get("Journal Entry", "")
    je = "" if pd.isna(je_raw) else str(je_raw).strip().lower()
    if je in ("", "nan", "none"):
        return True
    cc_raw = row.get("Company Code", "")
    cc = "" if pd.isna(cc_raw) else str(cc_raw).strip().lower()
    if "subtotal" in cc or "total" in cc:
        return True
    return False


def clean(input_path):
    with open(input_path, "r", encoding="utf-8-sig") as f:
        raw_lines = f.readlines()

    header_idx = find_header_row(raw_lines)
    data_lines = raw_lines[header_idx:]

    from io import StringIO
    df = pd.read_csv(StringIO("".join(data_lines)), dtype=str)

    df.columns = [c.strip() for c in df.columns]
    df = df.dropna(how="all")
    df = df[~df.apply(is_subtotal_row, axis=1)]

    for col in DATE_COLS:
        if col in df.columns:
            df[col] = df[col].apply(clean_date)

    for col in AMOUNT_COLS:
        if col in df.columns:
            df[col] = df[col].apply(clean_amount)

    for col in PRESERVE_AS_TEXT:
        if col in df.columns:
            df[col] = df[col].fillna("").astype(str).str.strip()

    basename = os.path.splitext(os.path.basename(input_path))[0]
    period_tag = "jan2026"
    if "jan2026" in basename.lower():
        period_tag = "jan2026"

    df["source_file"] = os.path.basename(input_path)
    df["cleaned_timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    out_path = os.path.join(PROCESSED_DIR, f"sap_cash_gl_{period_tag}_clean.csv")
    df.to_csv(out_path, index=False)

    print(f"[OK] Cleaned: {input_path}")
    print(f"     Rows:    {len(df)}")
    print(f"     Output:  {out_path}")
    return out_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python skills/sap-cash-gl-cleaning/scripts/clean_sap_cash_gl.py <path-to-raw-csv>")
        sys.exit(1)
    clean(sys.argv[1])
