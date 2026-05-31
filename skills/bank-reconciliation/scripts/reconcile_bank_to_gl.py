"""
Reconcile bank statement transactions to SAP cash G/L line items.

Reads opening/ending balances from metadata/workflow_manifest.yaml (single source of
truth — no hardcoded amounts in this script).

Applies tiered matching from data/reference/bank_rec_rules.yaml:
  Tier 1: Exact amount + exact date
  Tier 2: Exact amount + date within 3 days + similar text
  Tier 4: Check number match
  Tier 5: Unmatched — classified by side + sign:
            - Bank-only positive  -> deposit recorded by bank not yet on books
            - Bank-only negative  -> bank fee / NSF not yet on books (needs adjusting JE)
            - G/L-only positive   -> deposit in transit
            - G/L-only negative   -> outstanding check

Reconciliation identity used:
    Adjusted bank balance  =  Bank ending + DIT + outstanding checks (signed)
    Adjusted book balance  =  G/L opening + G/L net + bank-only items (signed)
    Difference             =  Adjusted bank - Adjusted book  (must equal 0.00)

Usage:
    python skills/bank-reconciliation/scripts/reconcile_bank_to_gl.py

Inputs:
    data/processed/bank_statement_transactions_clean.csv
    data/processed/sap_cash_gl_jan2026_clean.csv
    metadata/workflow_manifest.yaml

Outputs:
    data/processed/bank_rec_matches.csv
    data/processed/rec_summary.json       (consumed by validation + Excel export)
    outputs/evidence/reconciliation_summary.md

Requirements:
    pip install pandas PyYAML
"""

import json
import os
import re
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
META_DIR = os.path.join(PROJECT_DIR, "metadata")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

BANK_FILE = os.path.join(PROCESSED_DIR, "bank_statement_transactions_clean.csv")
GL_FILE = os.path.join(PROCESSED_DIR, "sap_cash_gl_jan2026_clean.csv")
MANIFEST_FILE = os.path.join(META_DIR, "workflow_manifest.yaml")
MATCHES_OUT = os.path.join(PROCESSED_DIR, "bank_rec_matches.csv")
REC_JSON_OUT = os.path.join(PROCESSED_DIR, "rec_summary.json")
SUMMARY_OUT = os.path.join(EVIDENCE_DIR, "reconciliation_summary.md")


def text_similarity(a, b):
    a_words = set(str(a).lower().split())
    b_words = set(str(b).lower().split())
    if not a_words or not b_words:
        return 0.0
    return len(a_words & b_words) / max(len(a_words), len(b_words))


def extract_check_number(text):
    m = re.search(r"check\s*#?\s*(\d+)", str(text), re.IGNORECASE)
    return m.group(1) if m else None


def reconcile():
    if not os.path.exists(BANK_FILE):
        raise FileNotFoundError(f"Bank file not found: {BANK_FILE}")
    if not os.path.exists(GL_FILE):
        raise FileNotFoundError(f"G/L file not found: {GL_FILE}")

    manifest = yaml.safe_load(open(MANIFEST_FILE, encoding="utf-8"))
    bal = manifest.get("balances", {})
    bank_opening = float(bal.get("bank_opening_balance", 0))
    bank_ending = float(bal.get("bank_ending_balance", 0))
    gl_opening = float(bal.get("gl_opening_balance", bank_opening))

    bank = pd.read_csv(BANK_FILE, parse_dates=["transaction_date"])
    gl = pd.read_csv(GL_FILE, parse_dates=["Posting Date"])

    bank["_matched"] = False
    gl["_matched"] = False
    matches = []

    def try_match(b_idx, g_idx, tier, confidence, notes=""):
        if bank.at[b_idx, "_matched"] or gl.at[g_idx, "_matched"]:
            return False
        bank.at[b_idx, "_matched"] = True
        gl.at[g_idx, "_matched"] = True
        matches.append({
            "bank_idx": int(b_idx),
            "gl_idx": int(g_idx),
            "bank_date": bank.at[b_idx, "transaction_date"],
            "gl_date": gl.at[g_idx, "Posting Date"],
            "bank_amount": bank.at[b_idx, "amount"],
            "gl_amount": gl.at[g_idx, "Amount in Company Code Currency"],
            "bank_description": bank.at[b_idx, "description"],
            "gl_text": gl.at[g_idx, "Text"],
            "match_tier": tier,
            "confidence": confidence,
            "notes": notes,
        })
        return True

    # Tier 1: Exact amount + exact date
    for b_idx, b_row in bank.iterrows():
        if b_row["_matched"]:
            continue
        for g_idx, g_row in gl.iterrows():
            if g_row["_matched"]:
                continue
            if (round(b_row["amount"], 2) == round(g_row["Amount in Company Code Currency"], 2)
                    and b_row["transaction_date"] == g_row["Posting Date"]):
                try_match(b_idx, g_idx, 1, "high", "exact amount + date")
                break

    # Tier 2: Exact amount + date within 3 days + similar text
    for b_idx, b_row in bank.iterrows():
        if b_row["_matched"]:
            continue
        for g_idx, g_row in gl.iterrows():
            if g_row["_matched"]:
                continue
            date_diff = abs((b_row["transaction_date"] - g_row["Posting Date"]).days)
            sim = text_similarity(b_row["description"], g_row["Text"])
            if (round(b_row["amount"], 2) == round(g_row["Amount in Company Code Currency"], 2)
                    and date_diff <= 3 and sim >= 0.2):
                try_match(b_idx, g_idx, 2, "medium",
                          f"amount match + {date_diff}d date diff + text sim {sim:.2f}")
                break

    # Tier 4: Check number matching
    for b_idx, b_row in bank.iterrows():
        if b_row["_matched"]:
            continue
        b_check = extract_check_number(b_row["description"])
        if not b_check:
            continue
        for g_idx, g_row in gl.iterrows():
            if g_row["_matched"]:
                continue
            g_check = extract_check_number(
                str(g_row.get("Assignment", "")) + " " + str(g_row.get("Text", ""))
            )
            if g_check and b_check == g_check:
                try_match(b_idx, g_idx, 4, "high", f"check #{b_check}")
                break

    matches_df = pd.DataFrame(matches) if matches else pd.DataFrame(columns=[
        "bank_idx", "gl_idx", "bank_date", "gl_date", "bank_amount", "gl_amount",
        "bank_description", "gl_text", "match_tier", "confidence", "notes",
    ])
    matches_df.to_csv(MATCHES_OUT, index=False)

    unmatched_bank = bank[~bank["_matched"]].copy()
    unmatched_gl = gl[~gl["_matched"]].copy()

    def _sum(s):
        return round(float(s.sum()), 2) if len(s) else 0.0

    deposits_in_transit = _sum(
        unmatched_gl.loc[unmatched_gl["Amount in Company Code Currency"] > 0,
                         "Amount in Company Code Currency"]
    ) if not unmatched_gl.empty else 0.0
    outstanding_checks = _sum(
        unmatched_gl.loc[unmatched_gl["Amount in Company Code Currency"] < 0,
                         "Amount in Company Code Currency"]
    ) if not unmatched_gl.empty else 0.0
    bank_only_credits = _sum(
        unmatched_bank.loc[unmatched_bank["amount"] > 0, "amount"]
    ) if not unmatched_bank.empty else 0.0
    bank_only_debits = _sum(
        unmatched_bank.loc[unmatched_bank["amount"] < 0, "amount"]
    ) if not unmatched_bank.empty else 0.0

    gl_net = round(gl["Amount in Company Code Currency"].sum(), 2)
    bank_net = round(bank["amount"].sum(), 2)
    gl_ending = round(gl_opening + gl_net, 2)

    adj_bank = round(bank_ending + deposits_in_transit + outstanding_checks, 2)
    adj_books = round(gl_ending + bank_only_debits + bank_only_credits, 2)
    difference = round(adj_bank - adj_books, 2)

    rec_summary = {
        "period": manifest.get("period", {}).get("month", ""),
        "currency": manifest.get("balances", {}).get("currency", "USD"),
        "bank_opening_balance": bank_opening,
        "bank_ending_balance": bank_ending,
        "bank_net_activity": bank_net,
        "gl_opening_balance": gl_opening,
        "gl_net_activity": gl_net,
        "gl_ending_balance": gl_ending,
        "deposits_in_transit": deposits_in_transit,
        "outstanding_checks": outstanding_checks,
        "bank_only_credits_not_on_books": bank_only_credits,
        "bank_only_debits_not_on_books": bank_only_debits,
        "adjusted_bank_balance": adj_bank,
        "adjusted_book_balance": adj_books,
        "difference": difference,
        "matched_count": len(matches),
        "unmatched_bank_count": int(len(unmatched_bank)),
        "unmatched_gl_count": int(len(unmatched_gl)),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(REC_JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(rec_summary, f, indent=2)

    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    diff_status = "BALANCED" if abs(difference) < 0.01 else f"OUT OF BALANCE BY ${difference:,.2f}"
    summary_lines = [
        "# Reconciliation Summary - January 2026",
        f"*Generated: {run_ts}*",
        "",
        f"**Reconciliation status: {diff_status}**",
        "",
        "## Balance Tie-Out",
        "",
        "| Line | Amount (USD) |",
        "| --- | ---: |",
        f"| Bank Ending Balance (per statement) | ${bank_ending:,.2f} |",
        f"| Add: Deposits in Transit (G/L receipts not yet on bank) | ${deposits_in_transit:,.2f} |",
        f"| Add: Outstanding Checks (G/L payments not yet on bank) | ${outstanding_checks:,.2f} |",
        f"| **Adjusted Bank Balance** | **${adj_bank:,.2f}** |",
        "| | |",
        f"| G/L Opening Balance | ${gl_opening:,.2f} |",
        f"| Add: G/L Net Activity | ${gl_net:,.2f} |",
        f"| G/L Ending Balance | ${gl_ending:,.2f} |",
        f"| Add: Bank credits not on books | ${bank_only_credits:,.2f} |",
        f"| Add: Bank debits not on books (NSF, fees) | ${bank_only_debits:,.2f} |",
        f"| **Adjusted Book Balance** | **${adj_books:,.2f}** |",
        "| | |",
        f"| **Difference (should be 0.00)** | **${difference:,.2f}** |",
        "",
        "## Match Summary",
        "",
        f"- Matched items: {len(matches)}",
        f"- Unmatched bank items: {len(unmatched_bank)}",
        f"- Unmatched G/L items: {len(unmatched_gl)}",
        "",
        "## Unmatched Bank Items (need adjusting journal entries or investigation)",
        "",
    ]

    if unmatched_bank.empty:
        summary_lines.append("*(none)*")
    else:
        summary_lines.append("| Date | Description | Amount | Action |")
        summary_lines.append("| --- | --- | ---: | --- |")
        for _, row in unmatched_bank.iterrows():
            action = "Record on books (adjusting JE)" if row["amount"] < 0 else "Investigate - unexpected credit"
            summary_lines.append(
                f"| {row['transaction_date'].date()} | {row['description']} | ${row['amount']:,.2f} | {action} |"
            )

    summary_lines += ["", "## Unmatched G/L Items (timing differences)", ""]

    if unmatched_gl.empty:
        summary_lines.append("*(none)*")
    else:
        summary_lines.append("| Posting Date | Text | Amount | Classification |")
        summary_lines.append("| --- | --- | ---: | --- |")
        for _, row in unmatched_gl.iterrows():
            amt = row["Amount in Company Code Currency"]
            classification = "Deposit in transit" if amt > 0 else "Outstanding check / unpresented payment"
            summary_lines.append(
                f"| {row['Posting Date'].date()} | {row['Text']} | ${amt:,.2f} | {classification} |"
            )

    summary_lines += [
        "",
        "---",
        "*Preparer: ________________  Date: __________*",
        "*Reviewer: _______________  Date: __________*",
        "",
        "*All unmatched items require human investigation before this reconciliation is approved.*",
    ]

    with open(SUMMARY_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(summary_lines))

    print(f"[OK] Reconciliation complete. Status: {diff_status}")
    print(f"     Matched:          {len(matches)}")
    print(f"     Unmatched bank:   {len(unmatched_bank)}")
    print(f"     Unmatched G/L:    {len(unmatched_gl)}")
    print(f"     Matches output:   {MATCHES_OUT}")
    print(f"     Rec summary:      {REC_JSON_OUT}")
    print(f"     Evidence:         {SUMMARY_OUT}")


if __name__ == "__main__":
    reconcile()
