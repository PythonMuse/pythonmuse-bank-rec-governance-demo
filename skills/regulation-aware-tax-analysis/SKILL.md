# SKILL: regulation-aware-tax-analysis

**Use Case ID:** UC-004
**Skill directory:** `skills/regulation-aware-tax-analysis/`
**Script:** `skills/regulation-aware-tax-analysis/scripts/analyze_cash_for_tax_flags.py`

---

## Purpose

Analyze cash account activity for tax-sensitive transactions and produce review flags with
citations to regulatory guidance.

This skill produces **review flags only**. It is not a tax return position and does not constitute tax advice.
All flagged items require review by a qualified tax professional before any action is taken.

---

## When to use this skill

Use this skill after bank reconciliation is complete and the matched/unmatched transaction files are available.
Apply to both the clean bank transactions and clean G/L transactions.

---

## Inputs

| File | Location | Notes |
|------|----------|-------|
| Clean bank transactions | `data/processed/bank_statement_transactions_clean.csv` | |
| Clean SAP G/L | `data/processed/sap_cash_gl_clean.csv` | |
| Tax mapping model | `data/reference/cash_tax_mapping_model.yaml` | Defines matching rules and flags |
| Regulation sources | `metadata/regulation_sources.yaml` | Maps source IDs to cache files |
| Guidance cache | `guidance_cache/*.md` | Summary of relevant IRS guidance |

## Outputs

| File | Location | Notes |
|------|----------|-------|
| Tax flags CSV | `data/processed/tax_flags.csv` | One row per flagged transaction |
| Tax flags review | `outputs/evidence/tax_flags_review.md` | Human-readable summary with guidance citations |

---

## Rules applied (from cash_tax_mapping_model.yaml)

| Rule ID | Description | Flag |
|---------|-------------|------|
| bank_interest_income | Bank interest credited to cash account | `TAX_REVIEW_INTEREST_INCOME` |
| bank_service_charges | Bank fees and service charges | `TAX_REVIEW_BANK_FEES` |
| large_cash_receipts | Positive receipts > $10,000 matching cash/deposit keywords | `TAX_REVIEW_FORM_8300_POSSIBLE` |

---

## Steps

1. Load `data/reference/cash_tax_mapping_model.yaml` for rule definitions.
2. Load `metadata/regulation_sources.yaml` to resolve `source_guidance` IDs to cache files.
3. For each rule, apply match conditions to both bank and G/L transaction datasets.
4. For each flagged transaction, record:
   - transaction ID or journal entry
   - posting date
   - description / text
   - amount
   - flag code
   - source guidance ID
   - cache file path for reference
5. Run the analysis script:
   ```bash
   python skills/regulation-aware-tax-analysis/scripts/analyze_cash_for_tax_flags.py
   ```
6. Write `outputs/evidence/tax_flags_review.md` with:
   - summary of flags by type
   - per-flag detail with guidance citation
   - disclaimer that all flags are for review only.

---

## Validation checks (after running)

- [ ] Every flag has a non-empty `source_guidance` field matching a known `source_id`
- [ ] Every `source_guidance` ID resolves to an existing `cache_file`
- [ ] Output file includes the disclaimer text
- [ ] No flag is labeled as "confirmed" or "required" — only "review required"

---

## Notes

- **Form 8300 note:** A large bank deposit is NOT automatically subject to Form 8300. The tax definition of "cash" under IRC 6050I requires coin/currency or specific monetary instruments — NOT ACH or wire transfers. The flag is informational only.
- **Interest income note:** Bank interest is generally taxable in the year credited, reportable on Form 1099-INT if $10 or more for the calendar year.
- **Bank fees note:** Generally deductible as ordinary and necessary business expenses; timing depends on accounting method.

YAML is the recipe card. The script is the kitchen appliance. The agent is the sous chef who still needs a Controller watching the oven.
