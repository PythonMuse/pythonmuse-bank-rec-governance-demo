"""
Analyze cash account activity for tax-sensitive review flags.

Applies rules from data/reference/cash_tax_mapping_model.yaml and
cross-references metadata/regulation_sources.yaml for guidance citations.

Usage:
    python skills/regulation-aware-tax-analysis/scripts/analyze_cash_for_tax_flags.py

Inputs:
    data/processed/bank_statement_transactions_clean.csv
    data/processed/sap_cash_gl_jan2026_clean.csv
    data/reference/cash_tax_mapping_model.yaml
    metadata/regulation_sources.yaml

Outputs:
    data/processed/tax_flags.csv
    outputs/evidence/tax_flags_review.md

Requirements:
    pip install pandas PyYAML
"""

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
os.makedirs(EVIDENCE_DIR, exist_ok=True)

BANK_FILE = os.path.join(PROCESSED_DIR, "bank_statement_transactions_clean.csv")
GL_FILE = os.path.join(PROCESSED_DIR, "sap_cash_gl_jan2026_clean.csv")
MAPPING_FILE = os.path.join(PROJECT_DIR, "data", "reference", "cash_tax_mapping_model.yaml")
REG_SOURCES_FILE = os.path.join(PROJECT_DIR, "metadata", "regulation_sources.yaml")
FLAGS_OUT = os.path.join(PROCESSED_DIR, "tax_flags.csv")
REVIEW_OUT = os.path.join(EVIDENCE_DIR, "tax_flags_review.md")

DISCLAIMER = (
    "\n---\n"
    "**DISCLAIMER:** All items above are **review flags only**. They are not tax positions, "
    "tax advice, or conclusions. A qualified tax professional must review all flagged items "
    "before any tax return position is taken or any regulatory filing is made.\n"
)


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def matches_rule(row, rule, amount_col, text_col):
    cond = rule.get("match_conditions", {})
    amount = float(row.get(amount_col, 0) or 0)
    text = str(row.get(text_col, "") or "").lower()

    sign = cond.get("amount_sign")
    if sign == "positive" and amount <= 0:
        return False
    if sign == "negative" and amount >= 0:
        return False

    threshold = cond.get("amount_greater_than")
    if threshold is not None and abs(amount) <= threshold:
        return False

    keywords = cond.get("text_contains_any", [])
    if keywords and not any(kw.lower() in text for kw in keywords):
        return False

    return True


def analyze():
    if not os.path.exists(BANK_FILE):
        print(f"[SKIP] Bank file not found: {BANK_FILE}")
        bank = pd.DataFrame(columns=["transaction_date", "description", "amount"])
    else:
        bank = pd.read_csv(BANK_FILE)

    if not os.path.exists(GL_FILE):
        print(f"[SKIP] G/L file not found: {GL_FILE}")
        gl = pd.DataFrame(columns=["Posting Date", "Text", "Amount in Company Code Currency", "Journal Entry"])
    else:
        gl = pd.read_csv(GL_FILE)

    model = load_yaml(MAPPING_FILE)
    reg_sources = {s["source_id"]: s for s in load_yaml(REG_SOURCES_FILE)["regulation_sources"]}
    rules = model["cash_tax_mapping_model"]["rules"]

    flags = []

    for rule in rules:
        rule_id = rule["rule_id"]
        flag_code = rule["output_flag"]
        source_id = rule["tax_treatment"]["source_guidance"]
        source_info = reg_sources.get(source_id, {})
        cache_file = source_info.get("cache_file", "")
        guidance_url = source_info.get("url", "")

        for _, row in bank.iterrows():
            if matches_rule(row, rule, "amount", "description"):
                flags.append({
                    "source": "bank",
                    "date": row.get("transaction_date", ""),
                    "description": row.get("description", ""),
                    "amount": row.get("amount", 0),
                    "rule_id": rule_id,
                    "flag_code": flag_code,
                    "source_guidance": source_id,
                    "cache_file": cache_file,
                    "guidance_url": guidance_url,
                    "review_status": "REVIEW_REQUIRED",
                })

        for _, row in gl.iterrows():
            if matches_rule(row, rule, "Amount in Company Code Currency", "Text"):
                flags.append({
                    "source": "gl",
                    "date": row.get("Posting Date", ""),
                    "description": row.get("Text", ""),
                    "amount": row.get("Amount in Company Code Currency", 0),
                    "rule_id": rule_id,
                    "flag_code": flag_code,
                    "source_guidance": source_id,
                    "cache_file": cache_file,
                    "guidance_url": guidance_url,
                    "review_status": "REVIEW_REQUIRED",
                })

    flags_df = pd.DataFrame(flags)
    flags_df.to_csv(FLAGS_OUT, index=False)

    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Tax Review Flags — January 2026",
        f"*Generated: {run_ts}*",
        "",
        f"**Total flags: {len(flags_df)}**",
        "",
    ]

    for flag_code in flags_df["flag_code"].unique() if not flags_df.empty else []:
        subset = flags_df[flags_df["flag_code"] == flag_code]
        rule_match = next((r for r in rules if r["output_flag"] == flag_code), {})
        source_id = rule_match.get("tax_treatment", {}).get("source_guidance", "")
        source_info = reg_sources.get(source_id, {})

        lines += [
            f"## {flag_code} ({len(subset)} item{'s' if len(subset) != 1 else ''})",
            "",
            f"**Rule:** {rule_match.get('description', '')}",
            f"**Guidance:** {source_info.get('topic', source_id)} — {source_info.get('url', '')}",
            f"**Cache file:** `{source_info.get('cache_file', '')}`",
            "",
            "| Date | Description | Amount | Source |",
            "| --- | --- | --- | --- |",
        ]
        for _, row in subset.iterrows():
            lines.append(f"| {row['date']} | {row['description']} | ${float(row['amount']):,.2f} | {row['source'].upper()} |")
        lines.append("")

    lines.append(DISCLAIMER)

    with open(REVIEW_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[OK] Tax flag analysis complete.")
    print(f"     Flags found: {len(flags_df)}")
    print(f"     Flags CSV:   {FLAGS_OUT}")
    print(f"     Review doc:  {REVIEW_OUT}")


if __name__ == "__main__":
    analyze()
