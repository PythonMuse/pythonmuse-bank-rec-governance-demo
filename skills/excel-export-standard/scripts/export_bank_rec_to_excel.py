"""
Export the completed bank reconciliation workpaper to a 10-tab formatted Excel file.

Reads balances from data/processed/rec_summary.json (no hardcoded amounts).
Uses openpyxl with professional formatting and Excel SUM formulas where applicable.

Usage:
    python skills/excel-export-standard/scripts/export_bank_rec_to_excel.py

Output:
    outputs/excel/bank_reconciliation_workpaper_jan2026.xlsx

Requirements:
    pip install pandas openpyxl PyYAML
"""

import json
import os
from datetime import datetime, timezone

try:
    import pandas as pd
    import yaml
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.utils.dataframe import dataframe_to_rows
except ImportError:
    print("pandas, openpyxl, and PyYAML are required: pip install pandas openpyxl PyYAML")
    raise

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
PROCESSED_DIR = os.path.join(PROJECT_DIR, "data", "processed")
EVIDENCE_DIR = os.path.join(PROJECT_DIR, "outputs", "evidence")
EXCEL_DIR = os.path.join(PROJECT_DIR, "outputs", "excel")
META_DIR = os.path.join(PROJECT_DIR, "metadata")
os.makedirs(EXCEL_DIR, exist_ok=True)

HEADER_FILL = PatternFill("solid", fgColor="003144")
ALT_FILL = PatternFill("solid", fgColor="F5F5F5")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
TOTAL_FONT = Font(bold=True)
AMOUNT_FORMAT = '#,##0.00'
DATE_FORMAT = 'YYYY-MM-DD'

OUT_FILE = os.path.join(EXCEL_DIR, "bank_reconciliation_workpaper_jan2026.xlsx")


def style_header_row(ws, row_num, ncols):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row_num, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")


def write_df_to_sheet(ws, df, freeze=True):
    headers = list(df.columns)
    ws.append(headers)
    style_header_row(ws, 1, len(headers))
    if freeze:
        ws.freeze_panes = "A2"

    amount_cols = {i + 1 for i, h in enumerate(headers)
                   if any(k in str(h).lower() for k in ("amount", "debit", "credit", "balance"))}
    date_cols = {i + 1 for i, h in enumerate(headers)
                 if "date" in str(h).lower()}

    for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=False), start=2):
        ws.append(row)
        fill = ALT_FILL if r_idx % 2 == 0 else None
        for c_idx, _ in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx)
            if fill:
                cell.fill = fill
            if c_idx in amount_cols:
                cell.number_format = AMOUNT_FORMAT
                cell.alignment = Alignment(horizontal="right")
            if c_idx in date_cols:
                cell.number_format = DATE_FORMAT

    for col in ws.columns:
        max_len = max((len(str(cell.value)) if cell.value is not None else 0) for cell in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 50)


def write_rec_summary(ws, rec):
    ws.title = "Reconciliation Summary"
    ws["A1"] = "Bank Reconciliation - January 2026"
    ws["A1"].font = Font(bold=True, size=13)
    ws.append(["", "", ""])

    # Header row at row 3
    ws.append(["Line", "", "Amount (USD)"])
    style_header_row(ws, 3, 3)
    ws.freeze_panes = "A4"

    # Rows are tuples of (label, value_or_formula, is_total)
    rows = [
        ("BANK SIDE", "", False),
        ("Bank Ending Balance (per statement)", rec["bank_ending_balance"], False),       # row 5
        ("Add: Deposits in Transit", rec["deposits_in_transit"], False),                  # row 6
        ("Add: Outstanding Checks (signed)", rec["outstanding_checks"], False),           # row 7
        ("Adjusted Bank Balance", "=C5+C6+C7", True),                                     # row 8
        ("", "", False),
        ("G/L SIDE", "", False),
        ("G/L Opening Balance", rec["gl_opening_balance"], False),                        # row 11
        ("Add: G/L Net Activity", rec["gl_net_activity"], False),                         # row 12
        ("G/L Ending Balance", "=C11+C12", True),                                         # row 13
        ("Add: Bank credits not on books", rec["bank_only_credits_not_on_books"], False), # row 14
        ("Add: Bank debits not on books (NSF, fees)", rec["bank_only_debits_not_on_books"], False),  # row 15
        ("Adjusted Book Balance", "=C13+C14+C15", True),                                  # row 16
        ("", "", False),
        ("DIFFERENCE (should be 0.00)", "=C8-C16", True),                                 # row 18
    ]

    for i, (label, value, is_total) in enumerate(rows, start=4):
        ws.cell(row=i, column=1, value=label)
        ws.cell(row=i, column=3, value=value)
        if is_total:
            ws.cell(row=i, column=1).font = TOTAL_FONT
            ws.cell(row=i, column=3).font = TOTAL_FONT
        if isinstance(value, (int, float)) or (isinstance(value, str) and value.startswith("=")):
            ws.cell(row=i, column=3).number_format = AMOUNT_FORMAT

    ws.column_dimensions["A"].width = 50
    ws.column_dimensions["C"].width = 20


def export():
    def _read_csv(p, cols=None):
        if os.path.exists(p):
            return pd.read_csv(p)
        return pd.DataFrame(columns=cols or [])

    bank = _read_csv(
        os.path.join(PROCESSED_DIR, "bank_statement_transactions_clean.csv"),
        ["transaction_date", "description", "amount"],
    )
    gl = _read_csv(os.path.join(PROCESSED_DIR, "sap_cash_gl_jan2026_clean.csv"))
    matches = _read_csv(os.path.join(PROCESSED_DIR, "bank_rec_matches.csv"))
    flags = _read_csv(os.path.join(PROCESSED_DIR, "tax_flags.csv"))

    rec_json = os.path.join(PROCESSED_DIR, "rec_summary.json")
    if not os.path.exists(rec_json):
        raise FileNotFoundError(f"rec_summary.json not found - run reconciliation first: {rec_json}")
    rec = json.load(open(rec_json, encoding="utf-8"))

    manifest_path = os.path.join(META_DIR, "workflow_manifest.yaml")
    manifest = yaml.safe_load(open(manifest_path, encoding="utf-8")) if os.path.exists(manifest_path) else {}

    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    wb = Workbook()
    wb.remove(wb.active)

    # Tab 1: README
    ws_readme = wb.create_sheet("README")
    ws_readme["A1"] = "PythonMuse Bank Reconciliation Governance Demo"
    ws_readme["A1"].font = Font(bold=True, size=14)
    readme_rows = [
        ("", ""),
        ("Period:", "January 2026"),
        ("Workflow ID:", manifest.get("workflow_id", "")),
        ("Prepared by:", manifest.get("prepared_by", "_______________")),
        ("Preparer date:", "_______________"),
        ("Reviewed by:", "_______________"),
        ("Reviewer date:", "_______________"),
        ("Run timestamp:", run_ts),
        ("", ""),
        ("Bank source:", manifest.get("source_systems", {}).get("bank", {}).get("file", "")),
        ("SAP source:", manifest.get("source_systems", {}).get("erp", {}).get("file", "")),
        ("", ""),
        ("Reconciliation status:",
         "BALANCED" if abs(rec.get("difference", 999)) < 0.01 else "OUT OF BALANCE"),
        ("Adjusted bank balance:", f"${rec['adjusted_bank_balance']:,.2f}"),
        ("Adjusted book balance:", f"${rec['adjusted_book_balance']:,.2f}"),
        ("Difference:", f"${rec['difference']:,.2f}"),
        ("", ""),
        ("DISCLAIMER:", "This workpaper was produced with AI assistance. All figures must be reviewed and"),
        ("", "approved by a qualified accounting professional before reliance."),
        ("", "Tax review flags are informational only and do not constitute tax advice."),
    ]
    for label, value in readme_rows:
        ws_readme.append([label, value])
    ws_readme.column_dimensions["A"].width = 25
    ws_readme.column_dimensions["B"].width = 70

    # Tab 2: Bank Statement Clean
    ws_bank = wb.create_sheet("Bank Statement Clean")
    write_df_to_sheet(ws_bank, bank)

    # Tab 3: SAP Cash GL Clean
    ws_gl = wb.create_sheet("SAP Cash GL Clean")
    write_df_to_sheet(ws_gl, gl)

    # Tab 4: Reconciliation Summary
    ws_rec = wb.create_sheet("Reconciliation Summary")
    write_rec_summary(ws_rec, rec)

    # Tab 5: Matched Items
    ws_matched = wb.create_sheet("Matched Items")
    write_df_to_sheet(
        ws_matched,
        matches if not matches.empty else pd.DataFrame(columns=[
            "bank_date", "gl_date", "bank_amount", "bank_description",
            "gl_text", "match_tier", "confidence",
        ]),
    )

    # Compute unmatched from matches indices
    if not matches.empty and "bank_idx" in matches.columns:
        matched_bank_idx = set(matches["bank_idx"].astype(int).tolist())
        matched_gl_idx = set(matches["gl_idx"].astype(int).tolist()) if "gl_idx" in matches.columns else set()
        unmatched_bank = bank[~bank.index.isin(matched_bank_idx)]
        unmatched_gl = gl[~gl.index.isin(matched_gl_idx)]
    else:
        unmatched_bank = bank
        unmatched_gl = gl

    # Tab 6: Unmatched Bank Items
    ws_ub = wb.create_sheet("Unmatched Bank Items")
    write_df_to_sheet(
        ws_ub,
        unmatched_bank if not unmatched_bank.empty
        else pd.DataFrame(columns=["transaction_date", "description", "amount"]),
    )

    # Tab 7: Unmatched GL Items
    ws_ug = wb.create_sheet("Unmatched GL Items")
    write_df_to_sheet(
        ws_ug,
        unmatched_gl if not unmatched_gl.empty
        else pd.DataFrame(columns=["Posting Date", "Text", "Amount in Company Code Currency"]),
    )

    # Tab 8: Tax Review Flags
    ws_tax = wb.create_sheet("Tax Review Flags")
    write_df_to_sheet(
        ws_tax,
        flags if not flags.empty
        else pd.DataFrame(columns=["date", "description", "amount", "flag_code",
                                   "source_guidance", "review_status"]),
    )
    ws_tax.append([])
    ws_tax.append([
        "DISCLAIMER: All items above are review flags only. Not tax advice. "
        "Requires qualified tax professional review."
    ])

    # Tab 9: Validation Report (inline contents of markdown)
    val_report = os.path.join(EVIDENCE_DIR, "validation_report.md")
    ws_val = wb.create_sheet("Validation Report")
    ws_val["A1"] = "Validation Report"
    ws_val["A1"].font = Font(bold=True, size=12)
    if os.path.exists(val_report):
        with open(val_report, "r", encoding="utf-8") as f:
            for i, line in enumerate(f.readlines(), start=2):
                ws_val.cell(row=i, column=1, value=line.rstrip())
    ws_val.column_dimensions["A"].width = 140

    # Tab 10: Metadata
    ws_meta = wb.create_sheet("Metadata")
    meta_rows = [
        ("workflow_id", manifest.get("workflow_id", "")),
        ("period", manifest.get("period", {}).get("month", "")),
        ("bank_file", manifest.get("source_systems", {}).get("bank", {}).get("file", "")),
        ("sap_file", manifest.get("source_systems", {}).get("erp", {}).get("file", "")),
        ("bank_opening_balance", rec["bank_opening_balance"]),
        ("bank_ending_balance", rec["bank_ending_balance"]),
        ("gl_opening_balance", rec["gl_opening_balance"]),
        ("gl_ending_balance", rec["gl_ending_balance"]),
        ("difference", rec["difference"]),
        ("matched_count", rec["matched_count"]),
        ("unmatched_bank_count", rec["unmatched_bank_count"]),
        ("unmatched_gl_count", rec["unmatched_gl_count"]),
        ("run_timestamp", run_ts),
        ("skills_used", ", ".join(manifest.get("skills_used", []))),
    ]
    ws_meta.append(["Field", "Value"])
    style_header_row(ws_meta, 1, 2)
    ws_meta.freeze_panes = "A2"
    for row in meta_rows:
        ws_meta.append(list(row))
    ws_meta.column_dimensions["A"].width = 30
    ws_meta.column_dimensions["B"].width = 70

    wb.save(OUT_FILE)
    print(f"[OK] Excel workpaper exported: {OUT_FILE}")


if __name__ == "__main__":
    export()
