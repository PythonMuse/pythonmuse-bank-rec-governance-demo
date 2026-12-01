# SKILL: ai-output-validation

**Use Case ID:** UC-005
**Skill directory:** `skills/ai-output-validation/`
**Script:** `skills/ai-output-validation/scripts/validate_outputs.py`

---

## Purpose

Validate that all AI-produced and script-produced workflow outputs tie back to source data
before the Excel workpaper is generated and before any output is relied upon.

This skill exists because AI-assisted outputs must be checked, not trusted blindly.
A clean validation report is a prerequisite for exporting the final workpaper.

---

## When to use this skill

Run this skill after all processing steps are complete and before the Excel export.
If any check fails, do not proceed to Excel export.

---

## Inputs

| File | Location | Notes |
|------|----------|-------|
| Clean bank transactions | `data/processed/bank_statement_transactions_clean.csv` | |
| Clean SAP G/L | `data/processed/sap_cash_gl_clean.csv` | |
| Matched items | `data/processed/bank_rec_matches.csv` | |
| Bank statement markdown | `data/markdown/demo_bank_statement_jan2026.md` | For balance tie-out |
| Workflow manifest | `metadata/workflow_manifest.yaml` | For expected source files |
| Raw files | `data/raw/` | Confirm not modified |

## Outputs

| File | Location | Notes |
|------|----------|-------|
| Validation report | `outputs/evidence/validation_report.md` | PASS/FAIL for each check |

---

## Validation checks

| Check ID | Description | Tolerance |
|----------|-------------|-----------|
| VAL-01 | Bank beginning balance + sum(transactions) == bank ending balance | $0.00 |
| VAL-02 | SAP debit totals - SAP credit totals == sum(amount_in_company_code_currency) | $0.01 |
| VAL-03 | Matched + unmatched_bank + unmatched_gl == total transactions (both datasets) | 0 items |
| VAL-04 | No transaction appears in more than one match bucket | 0 duplicates |
| VAL-05 | No raw source files were modified | File hash check |
| VAL-06 | All required columns exist in each output CSV | Zero missing |
| VAL-07 | No negative signs lost (sample check: known negative entries remain negative) | 0 sign errors |
| VAL-08 | No subtotal rows included in transaction files (journal_entry is not blank on all rows) | 0 rows |
| VAL-09 | All tax flags reference a valid source_guidance ID from regulation_sources.yaml | 0 orphan flags |
| VAL-10 | Reconciliation balances: Adjusted bank (Bank Ending + DIT - Outstanding Checks) == Adjusted books (G/L Ending ± bank-only items) | $0.01 |

---

## Steps

1. Load all required files listed above.
2. Run each validation check.
3. Record PASS or FAIL with detail for each check.
4. Run the validation script:
   ```bash
   python skills/ai-output-validation/scripts/validate_outputs.py
   ```
5. Review `outputs/evidence/validation_report.md`.
6. If any check FAILS: stop, investigate, fix the upstream step, re-run that skill, then re-run validation.
7. Only after all checks PASS: proceed to Excel export.

---

## Notes

- Validation is not optional. An unvalidated workpaper is not a workpaper — it is a draft.
- File hash checks on `data/raw/` protect against accidental overwrite of source data.
- If a check FAILs with a small rounding difference (<$0.01), investigate before waiving — it may indicate a sign or format conversion error upstream.
