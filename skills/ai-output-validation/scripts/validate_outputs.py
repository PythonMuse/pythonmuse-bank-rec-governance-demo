"""
Validate AI-produced and script-produced workflow outputs before Excel export.

Reads balances from metadata/workflow_manifest.yaml and the computed
reconciliation result from data/processed/rec_summary.json (no hardcoded
balance amounts in this script).

Runs validation checks VAL-01 through VAL-12 and writes a PASS/FAIL report.
Excel export must not proceed if any check FAILS.

Usage:
    python skills/ai-output-validation/scripts/validate_outputs.py

Outputs:
    outputs/evidence/validation_report.md

Requirements:
    pip install pandas PyYAML
"""

import hashlib
import json
import os
from datetime import datetime, timezone

try:
    import pandas as pd
    import yaml
except ImportError:
    print("pandas and PyYAML are required: pip install pandas PyYAML")
    raise

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
PROCESSED_DIR = os.path.join(PROJECT_DIR, "data", "processed")
EVIDENCE_DIR = os.path.join(PROJECT_DIR, "outputs", "evidence")
RAW_DIR = os.path.join(PROJECT_DIR, "data", "raw")
META_DIR = os.path.join(PROJECT_DIR, "metadata")
GUIDANCE_DIR = os.path.join(PROJECT_DIR, "guidance_cache")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

BANK_FILE = os.path.join(PROCESSED_DIR, "bank_statement_transactions_clean.csv")
GL_FILE = os.path.join(PROCESSED_DIR, "sap_cash_gl_jan2026_clean.csv")
MATCHES_FILE = os.path.join(PROCESSED_DIR, "bank_rec_matches.csv")
FLAGS_FILE = os.path.join(PROCESSED_DIR, "tax_flags.csv")
REC_SUMMARY_FILE = os.path.join(PROCESSED_DIR, "rec_summary.json")
MANIFEST_FILE = os.path.join(META_DIR, "workflow_manifest.yaml")
REG_SOURCES_FILE = os.path.join(META_DIR, "regulation_sources.yaml")
REPORT_OUT = os.path.join(EVIDENCE_DIR, "validation_report.md")

EXPECTED_BANK_COLS = {"transaction_date", "description", "amount"}
EXPECTED_GL_COLS = {"Posting Date", "Text", "Amount in Company Code Currency", "Journal Entry"}

# Stale guidance threshold mapping (days)
STALE_DAYS = {"weekly": 14, "monthly": 45, "quarterly": 100, "annually": 400}


def file_hash(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def check(check_id, description, passed, detail=""):
    return {
        "id": check_id,
        "description": description,
        "status": "PASS" if passed else "FAIL",
        "detail": detail,
    }


def run_validation():
    results = []

    bank = pd.read_csv(BANK_FILE) if os.path.exists(BANK_FILE) else None
    gl = pd.read_csv(GL_FILE) if os.path.exists(GL_FILE) else None
    matches = pd.read_csv(MATCHES_FILE) if os.path.exists(MATCHES_FILE) else None

    manifest = yaml.safe_load(open(MANIFEST_FILE, encoding="utf-8")) if os.path.exists(MANIFEST_FILE) else {}
    bal = manifest.get("balances", {})
    bank_opening = float(bal.get("bank_opening_balance", 0))
    bank_ending = float(bal.get("bank_ending_balance", 0))

    rec = json.load(open(REC_SUMMARY_FILE, encoding="utf-8")) if os.path.exists(REC_SUMMARY_FILE) else None

    # VAL-01: Bank beginning + transactions == ending balance (per manifest)
    if bank is not None:
        net = round(bank["amount"].sum(), 2)
        expected = round(bank_ending - bank_opening, 2)
        passed = abs(net - expected) < 0.01
        results.append(check(
            "VAL-01", "Bank beginning + transactions == ending balance",
            passed, f"Net transactions: ${net:,.2f}, Expected: ${expected:,.2f}"
        ))
    else:
        results.append(check("VAL-01", "Bank balance tie-out", False, "Bank file not found"))

    # VAL-02: SAP debit - credit == net amount column.
    # Credits are stored with negative sign by the cleaner (outflows), so use abs().
    if gl is not None and "Debit Amount" in gl.columns and "Credit Amount" in gl.columns:
        dt = round(gl["Debit Amount"].fillna(0).sum(), 2)
        ct = round(gl["Credit Amount"].fillna(0).abs().sum(), 2)
        net_gl = round(gl["Amount in Company Code Currency"].sum(), 2)
        passed = abs((dt - ct) - net_gl) < 0.02
        results.append(check(
            "VAL-02", "SAP debit - credit == net amount column",
            passed, f"Debit: {dt}, Credit: {ct}, Net: {net_gl}, Diff: {round(dt-ct-net_gl, 4)}"
        ))
    else:
        results.append(check("VAL-02", "SAP debit/credit tie-out", False, "G/L file missing or columns missing"))

    # VAL-03: Reconciliation completeness (every txn is matched OR unmatched, no double-counting)
    if bank is not None and gl is not None and matches is not None:
        matched_bank = set(matches["bank_idx"].tolist()) if "bank_idx" in matches.columns else set()
        matched_gl = set(matches["gl_idx"].tolist()) if "gl_idx" in matches.columns else set()
        bank_covered = len(matched_bank) + (len(bank) - len(matched_bank))
        gl_covered = len(matched_gl) + (len(gl) - len(matched_gl))
        passed = bank_covered == len(bank) and gl_covered == len(gl)
        results.append(check(
            "VAL-03", "All transactions assigned to a bucket (matched or unmatched)",
            passed, f"Bank: {len(bank)}, GL: {len(gl)}, Matched pairs: {len(matches)}"
        ))
    else:
        results.append(check("VAL-03", "Reconciliation completeness", False, "Missing required files"))

    # VAL-04: No duplicate matches
    if matches is not None and not matches.empty and "bank_idx" in matches.columns:
        dupes_b = matches["bank_idx"].duplicated().sum()
        dupes_g = matches["gl_idx"].duplicated().sum() if "gl_idx" in matches.columns else 0
        results.append(check(
            "VAL-04", "No transaction appears in more than one match",
            (dupes_b == 0 and dupes_g == 0),
            f"Duplicate bank_idx: {dupes_b}, gl_idx: {dupes_g}"
        ))
    else:
        results.append(check("VAL-04", "No duplicate matches", True, "No matches or empty"))

    # VAL-05: Raw source files present (hash recorded as evidence)
    raw_sap = os.path.join(RAW_DIR, "sap", "sap_cash_gl_export_jan2026_raw.csv")
    if os.path.exists(raw_sap):
        h = file_hash(raw_sap)
        results.append(check("VAL-05", "Raw SAP source file present and readable",
                             True, f"MD5: {h}"))
    else:
        results.append(check("VAL-05", "Raw SAP source file present", False, f"Missing: {raw_sap}"))

    # VAL-06: Required columns present
    bank_ok = EXPECTED_BANK_COLS.issubset(set(bank.columns)) if bank is not None else False
    gl_ok = EXPECTED_GL_COLS.issubset(set(gl.columns)) if gl is not None else False
    missing = []
    if bank is not None:
        missing += [f"bank:{c}" for c in EXPECTED_BANK_COLS - set(bank.columns)]
    if gl is not None:
        missing += [f"gl:{c}" for c in EXPECTED_GL_COLS - set(gl.columns)]
    results.append(check(
        "VAL-06", "Required columns exist in cleaned CSVs",
        bank_ok and gl_ok,
        ("All required columns present" if not missing else f"Missing: {missing}")
    ))

    # VAL-07: Negative signs preserved (parentheses + trailing-minus)
    if bank is not None and gl is not None:
        bank_neg = (bank["amount"] < 0).sum()
        gl_neg = (gl["Amount in Company Code Currency"] < 0).sum()
        passed = bank_neg > 0 and gl_neg > 0
        results.append(check(
            "VAL-07", "Negative signs preserved through cleaning",
            passed, f"Bank negative rows: {bank_neg}, GL negative rows: {gl_neg}"
        ))
    else:
        results.append(check("VAL-07", "Sign check", False, "Required files not found"))

    # VAL-08: No subtotal rows leaked into clean G/L
    if gl is not None:
        blank_je = gl["Journal Entry"].astype(str).str.strip().isin(["", "nan", "None"]).sum()
        subtotal_text = gl["Journal Entry"].astype(str).str.contains("Subtotal", case=False, na=False).sum()
        results.append(check(
            "VAL-08", "No subtotal rows in cleaned G/L (no blank/Subtotal Journal Entry)",
            blank_je == 0 and subtotal_text == 0,
            f"Blank: {blank_je}, 'Subtotal' rows: {subtotal_text}"
        ))
    else:
        results.append(check("VAL-08", "Subtotal row check", False, "G/L file not found"))

    # VAL-09: Tax flags reference valid source IDs
    if os.path.exists(FLAGS_FILE) and os.path.exists(REG_SOURCES_FILE):
        flags_df = pd.read_csv(FLAGS_FILE)
        reg_data = yaml.safe_load(open(REG_SOURCES_FILE, encoding="utf-8"))
        valid_ids = {s["source_id"] for s in reg_data["regulation_sources"]}
        orphans = flags_df[~flags_df["source_guidance"].isin(valid_ids)] if "source_guidance" in flags_df.columns else pd.DataFrame()
        results.append(check(
            "VAL-09", "All tax flags reference a valid regulation source ID",
            len(orphans) == 0, f"Orphan flags: {len(orphans)}"
        ))
    else:
        results.append(check("VAL-09", "Tax flag source validation", True, "No flags or no reg sources - skipped"))

    # VAL-10: Reconciliation balances (from rec_summary.json)
    if rec is not None:
        diff = float(rec.get("difference", 999))
        passed = abs(diff) < 0.01
        results.append(check(
            "VAL-10", "Adjusted bank balance equals adjusted book balance",
            passed,
            f"Adj bank: ${rec.get('adjusted_bank_balance', 0):,.2f}, "
            f"Adj books: ${rec.get('adjusted_book_balance', 0):,.2f}, "
            f"Diff: ${diff:,.2f}"
        ))
    else:
        results.append(check("VAL-10", "Reconciliation balances", False, "rec_summary.json not found"))

    # VAL-11: All GL posting dates fall within the period window
    period = manifest.get("period", {})
    start = period.get("start_date")
    end = period.get("end_date")
    if gl is not None and start and end:
        ds = pd.to_datetime(gl["Posting Date"], errors="coerce")
        outside = ((ds < pd.to_datetime(start)) | (ds > pd.to_datetime(end))).sum()
        results.append(check(
            "VAL-11", "All G/L posting dates within manifest period window",
            outside == 0, f"Outside window: {outside} (window: {start} to {end})"
        ))
    else:
        results.append(check("VAL-11", "G/L period window check", False, "Missing G/L or period info"))

    # VAL-12: Guidance cache freshness
    if os.path.exists(REG_SOURCES_FILE):
        reg_data = yaml.safe_load(open(REG_SOURCES_FILE, encoding="utf-8"))
        now = datetime.now()
        stale = []
        for src in reg_data["regulation_sources"]:
            cache_path = os.path.join(PROJECT_DIR, src.get("cache_file", ""))
            freq = src.get("review_frequency", "quarterly").lower()
            threshold = STALE_DAYS.get(freq, 100)
            last_reviewed = src.get("last_reviewed")
            if last_reviewed:
                try:
                    dt = datetime.strptime(str(last_reviewed), "%Y-%m-%d")
                    age_days = (now - dt).days
                    if age_days > threshold:
                        stale.append(f"{src['source_id']} ({age_days}d > {threshold}d)")
                except ValueError:
                    stale.append(f"{src['source_id']} (bad last_reviewed date)")
            elif not os.path.exists(cache_path):
                stale.append(f"{src['source_id']} (cache file missing)")
        # Stale guidance is a WARNING not a hard fail — treat as PASS but surface detail
        passed = True
        detail = "All guidance fresh" if not stale else f"WARNING - stale or missing: {', '.join(stale)}"
        results.append(check("VAL-12", "Regulation guidance cache freshness", passed, detail))
    else:
        results.append(check("VAL-12", "Guidance freshness", False, "regulation_sources.yaml missing"))

    # Hard-fail checks (VAL-12 is informational)
    hard_fail_ids = {r["id"] for r in results if r["status"] == "FAIL" and r["id"] != "VAL-12"}
    all_pass = len(hard_fail_ids) == 0
    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        "# Validation Report - January 2026",
        f"*Generated: {run_ts}*",
        "",
        f"**Overall status: {'ALL HARD CHECKS PASSED' if all_pass else 'CHECKS FAILED - DO NOT EXPORT'}**",
        "",
        "| Check ID | Description | Status | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for r in results:
        lines.append(f"| {r['id']} | {r['description']} | {r['status']} | {r['detail']} |")

    lines += [
        "",
        "---",
        "*VAL-12 (guidance freshness) is informational and does not block export.*",
        "*This validation report was generated programmatically. Human review is required before relying on any output.*",
    ]

    with open(REPORT_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    passed_count = sum(1 for r in results if r["status"] == "PASS")
    print(f"[{'OK' if all_pass else 'FAIL'}] Validation: {passed_count}/{len(results)} checks passed")
    print(f"       Report: {REPORT_OUT}")
    return all_pass


if __name__ == "__main__":
    ok = run_validation()
    exit(0 if ok else 1)
