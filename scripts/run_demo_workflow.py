"""
Full end-to-end demo workflow orchestrator for January 2026 bank reconciliation.

Executes all 10 steps in sequence. Logs each step to outputs/logs/workflow_run_log.json.
Stops on any critical failure.

Usage:
    python scripts/run_demo_workflow.py

Steps:
    1. Load metadata/workflow_manifest.yaml
    2. Confirm raw source files exist
    3. Convert bank PDF to markdown
    4. Parse bank markdown into transaction CSV
    5. Clean SAP G/L export
    6. Reconcile bank transactions to SAP G/L
    7. Apply cash tax mapping rules
    8. Validate outputs
    9. Export Excel workpaper
   10. Write evidence summary log entry

Requirements:
    pip install -r requirements.txt
"""

import argparse
import importlib.util
import json
import os
import re
import sys
from datetime import datetime, timezone

try:
    import pandas as pd
    import yaml
except ImportError:
    print("pandas and PyYAML are required: pip install pandas PyYAML")
    sys.exit(1)

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR.endswith("scripts"):
    PROJECT_DIR = os.path.dirname(PROJECT_DIR)

LOG_DIR = os.path.join(PROJECT_DIR, "outputs", "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "workflow_run_log.json")

run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
log_entries = []


def log(step, status, notes="", **kwargs):
    entry = {
        "run_id": run_id,
        "step": step,
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "notes": notes,
        **kwargs,
    }
    log_entries.append(entry)
    icons = {"complete": "OK", "pass": "OK", "fail": "FAIL", "skipped": "SKIP"}
    icon = icons.get(status, "...")
    print(f"  [{icon}] Step: {step} — {notes}")


def write_log():
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(log_entries, f, indent=2)


def load_script(path):
    spec = importlib.util.spec_from_file_location("mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    parser = argparse.ArgumentParser(description="Run the bank reconciliation demo workflow.")
    parser.add_argument("--force", action="store_true",
                        help="Re-run every step even if output files already exist.")
    args = parser.parse_args()
    force = args.force

    print("\n" + "=" * 60)
    print("  PythonMuse Bank Reconciliation Workflow \u2014 January 2026")
    if force:
        print("  (--force: re-running all steps)")
    print("=" * 60 + "\n")

    # Step 1: Load workflow manifest
    print("Step 1: Load metadata/workflow_manifest.yaml")
    manifest_path = os.path.join(PROJECT_DIR, "metadata", "workflow_manifest.yaml")
    if not os.path.exists(manifest_path):
        log("load_manifest", "fail", "workflow_manifest.yaml not found")
        write_log()
        sys.exit(1)
    manifest = yaml.safe_load(open(manifest_path))
    log("load_manifest", "complete", f"Workflow: {manifest.get('workflow_name', '')}")

    # Step 2: Confirm raw source files
    print("\nStep 2: Confirm raw source files")
    sources_path = os.path.join(PROJECT_DIR, "metadata", "source_files.yaml")
    sources = yaml.safe_load(open(sources_path))["source_files"]
    all_present = True
    for src in sources:
        fpath = os.path.join(PROJECT_DIR, src["file_path"])
        present = os.path.exists(fpath)
        if not present:
            all_present = False
        log("confirm_sources", "complete" if present else "fail",
            f"{src['file_id']}: {'FOUND' if present else 'MISSING — run generate_demo_bank_statement.py'}")
    if not all_present:
        write_log()
        print("\n[!] Some source files missing. Run: python scripts/generate_demo_bank_statement.py")
        sys.exit(1)

    # Step 3: Convert bank PDF to markdown
    print("\nStep 3: Convert bank PDF to markdown")
    pdf_script = os.path.join(PROJECT_DIR, "skills", "pdf-to-markdown", "scripts", "convert_pdf_to_markdown.py")
    bank_pdf = os.path.join(PROJECT_DIR, "data", "raw", "bank", "demo_bank_statement_jan2026.pdf")
    md_out = os.path.join(PROJECT_DIR, "data", "markdown", "demo_bank_statement_jan2026.md")
    if os.path.exists(md_out) and not force:
        log("pdf_to_markdown", "skipped", "Markdown already exists — use --force to regenerate")
    elif os.path.exists(pdf_script) and os.path.exists(bank_pdf):
        mod = load_script(pdf_script)
        mod.convert(bank_pdf)
        log("pdf_to_markdown", "complete", f"Converted to {md_out}")
    else:
        log("pdf_to_markdown", "fail", "PDF or converter script missing")
        write_log()
        sys.exit(1)

    # Step 4: Parse bank markdown into transaction CSV
    print("\nStep 4: Parse bank markdown into transaction CSV")
    bank_clean = os.path.join(PROJECT_DIR, "data", "processed", "bank_statement_transactions_clean.csv")
    if os.path.exists(bank_clean) and not force:
        log("parse_bank_markdown", "skipped", f"Already exists: {bank_clean}")
    else:
        _parse_bank_markdown(md_out, bank_clean)
        log("parse_bank_markdown", "complete", f"Output: {bank_clean}")

    # Step 5: Clean SAP G/L export
    print("\nStep 5: Clean SAP G/L export")
    sap_raw = os.path.join(PROJECT_DIR, "data", "raw", "sap", "sap_cash_gl_export_jan2026_raw.csv")
    clean_script = os.path.join(PROJECT_DIR, "skills", "sap-cash-gl-cleaning", "scripts", "clean_sap_cash_gl.py")
    gl_clean = os.path.join(PROJECT_DIR, "data", "processed", "sap_cash_gl_jan2026_clean.csv")
    if os.path.exists(gl_clean) and not force:
        log("sap_gl_cleaning", "skipped", f"Already exists: {gl_clean}")
    else:
        mod = load_script(clean_script)
        mod.clean(sap_raw)
        log("sap_gl_cleaning", "complete", f"Output: {gl_clean}")

    # Step 6: Reconcile bank to G/L
    print("\nStep 6: Reconcile bank to G/L")
    rec_script = os.path.join(PROJECT_DIR, "skills", "bank-reconciliation", "scripts", "reconcile_bank_to_gl.py")
    mod = load_script(rec_script)
    mod.reconcile()
    log("bank_reconciliation", "complete", "Matches and summary written")

    # Step 7: Tax flag analysis
    print("\nStep 7: Apply cash tax mapping rules")
    tax_script = os.path.join(PROJECT_DIR, "skills", "regulation-aware-tax-analysis", "scripts", "analyze_cash_for_tax_flags.py")
    mod = load_script(tax_script)
    mod.analyze()
    log("tax_analysis", "complete", "Tax flags written")

    # Step 8: Validate outputs
    print("\nStep 8: Validate outputs")
    val_script = os.path.join(PROJECT_DIR, "skills", "ai-output-validation", "scripts", "validate_outputs.py")
    mod = load_script(val_script)
    passed = mod.run_validation()
    log("validation", "pass" if passed else "fail",
        "All checks passed" if passed else "VALIDATION FAILED — review validation_report.md before proceeding")
    if not passed:
        write_log()
        print("\n[!] Validation failed. Check outputs/evidence/validation_report.md")
        sys.exit(1)

    # Step 9: Export Excel workpaper
    print("\nStep 9: Export Excel workpaper")
    excel_script = os.path.join(PROJECT_DIR, "skills", "excel-export-standard", "scripts", "export_bank_rec_to_excel.py")
    mod = load_script(excel_script)
    mod.export()
    log("excel_export", "complete", "outputs/excel/bank_reconciliation_workpaper_jan2026.xlsx")

    # Step 10: Write final log
    print("\nStep 10: Write workflow completion log")
    log("workflow_complete", "complete",
        "All steps passed. Workpaper ready for controller review.",
        output_file="outputs/excel/bank_reconciliation_workpaper_jan2026.xlsx")
    write_log()

    print("\n" + "=" * 60)
    print("  Workflow complete!")
    print(f"  Workpaper: outputs/excel/bank_reconciliation_workpaper_jan2026.xlsx")
    print(f"  Evidence:  outputs/evidence/")
    print(f"  Log:       {LOG_FILE}")
    print("=" * 60 + "\n")


def _parse_bank_markdown(md_path, out_path):
    """Parse bank statement markdown into a clean transaction CSV.

    Handles two formats:
      (a) Proper 4-column markdown table | Date | Description | Amount | Balance |
      (b) Single-cell row produced by pdfplumber when columns weren't detected,
          e.g. "| 01/02 ACH Deposit ... $24,850.00 $36,850.00 |"
    """
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if not os.path.exists(md_path):
        raise FileNotFoundError(f"Markdown file not found: {md_path}")

    # Pattern: date (MM/DD), description (anything), amount (signed currency),
    # balance (signed currency). The amount may be in parens for negatives.
    # Opening/closing balance rows omit the amount and are skipped.
    money = r"\(?-?\$?[\d,]+\.\d{2}\)?"
    txn_re = re.compile(
        rf"^(?P<date>\d{{1,2}}/\d{{1,2}})\s+(?P<desc>.+?)\s+(?P<amt>{money})\s+(?P<bal>{money})\s*$"
    )

    rows = []
    with open(md_path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue  # separator row
            # Either format (a) with 4 cells or format (b) with 1 cell. Coerce to text.
            if len(cells) == 4:
                date_str, desc, amt_str, _bal = cells
                if not date_str or "balance" in desc.lower():
                    continue
                amount = _parse_money(amt_str)
                if amount is None:
                    continue
                date_parsed = _parse_date(date_str)
                if date_parsed:
                    rows.append({"transaction_date": date_parsed, "description": desc, "amount": amount})
            else:
                text = " ".join(cells)
                m = txn_re.match(text)
                if not m:
                    continue
                desc = m.group("desc").strip()
                if "balance" in desc.lower():
                    continue
                amount = _parse_money(m.group("amt"))
                if amount is None:
                    continue
                date_parsed = _parse_date(m.group("date"))
                if date_parsed:
                    rows.append({"transaction_date": date_parsed, "description": desc, "amount": amount})

    df = pd.DataFrame(rows)
    df.to_csv(out_path, index=False)
    print(f"  [OK] Parsed {len(df)} bank transactions -> {out_path}")


def _parse_money(s):
    s = str(s).strip().replace("$", "").replace(",", "")
    if not s:
        return None
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1]
    if s.startswith("-"):
        negative = True
        s = s[1:]
    try:
        v = float(s)
        return -v if negative else v
    except ValueError:
        return None


def _parse_date(s):
    from datetime import datetime
    s = str(s).strip()
    for fmt in ("%m/%d", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.year == 1900:
                dt = dt.replace(year=2026)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


if __name__ == "__main__":
    main()
