# SKILL: excel-export-standard

**Use Case ID:** UC-006
**Skill directory:** `skills/excel-export-standard/`
**Script:** `skills/excel-export-standard/scripts/export_bank_rec_to_excel.py`

---

## Purpose

Export the completed bank reconciliation workpaper to a formatted, multi-tab Excel file
with professional formatting, Excel formulas (no hardcoded totals), and a complete audit trail.

---

## When to use this skill

Use this skill only after all validation checks in the `ai-output-validation` SKILL have passed.

---

## Inputs

| File | Location | Notes |
|------|----------|-------|
| Clean bank transactions | `data/processed/bank_statement_transactions_clean.csv` | |
| Clean SAP G/L | `data/processed/sap_cash_gl_clean.csv` | |
| Matched items | `data/processed/bank_rec_matches.csv` | |
| Tax flags | `data/processed/tax_flags.csv` | |
| Validation report | `outputs/evidence/validation_report.md` | |
| Workflow manifest | `metadata/workflow_manifest.yaml` | For header metadata |

## Outputs

| File | Location | Notes |
|------|----------|-------|
| Excel workpaper | `outputs/excel/bank_reconciliation_workpaper_jan2026.xlsx` | Final deliverable |

---

## Workpaper tabs

| Tab # | Tab Name | Contents |
|-------|----------|----------|
| 1 | README | Workflow metadata, source files, preparer/reviewer, disclaimer |
| 2 | Bank Statement Clean | Cleaned bank transactions with column headers |
| 3 | SAP Cash GL Clean | Cleaned SAP G/L line items |
| 4 | Reconciliation Summary | Balance tie-out table with formulas; DIT and outstanding items |
| 5 | Matched Items | All matched bank-to-G/L pairs with match tier |
| 6 | Unmatched Bank Items | Bank items without a G/L match |
| 7 | Unmatched GL Items | G/L items without a bank match |
| 8 | Tax Review Flags | Tax-sensitive transactions with flag code and guidance citation |
| 9 | Validation Report | All validation check results (PASS/FAIL) |
| 10 | Metadata | Source file paths, workflow run date, manifest summary |

---

## Formatting requirements

- Header rows: dark blue background (`#003144`), white bold text, 11pt.
- Alternating data rows: white / light grey (`#F5F5F5`).
- Amount columns: right-aligned; number format with 2 decimal places and thousands separator.
- Date columns: `YYYY-MM-DD` text format.
- Total rows: bold; use Excel SUM formulas — **never hardcode totals**.
- Freeze top header row on each data tab.
- Tab 4 (Reconciliation Summary): use named cell references or formula cross-references to Tab 2/3 totals.

---

## Steps

1. Confirm validation passed (read `outputs/evidence/validation_report.md`).
2. Run the export script:
   ```bash
   python skills/excel-export-standard/scripts/export_bank_rec_to_excel.py
   ```
3. Open the output file and verify:
   - All 10 tabs are present.
   - Totals on Tab 4 tie to Tab 2 and Tab 3 data.
   - No cells contain hardcoded totals (check formula bar on total rows).
   - Header row formatting is correct.
4. Log to `outputs/logs/workflow_run_log.json`.

---

## Notes

- This skill uses `openpyxl` for Excel file creation. Install: `pip install openpyxl`
- The README tab should always include the disclaimer: "This workpaper was produced with AI assistance. All figures must be reviewed and approved by a qualified accounting professional before reliance."
- If exporting a revised workpaper, append a version suffix to the filename (e.g., `_v2.xlsx`) rather than overwriting the prior version.
