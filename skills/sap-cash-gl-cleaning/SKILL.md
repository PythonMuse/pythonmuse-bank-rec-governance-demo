# SKILL: sap-cash-gl-cleaning

**Use Case ID:** UC-002
**Skill directory:** `skills/sap-cash-gl-cleaning/`
**Script:** `skills/sap-cash-gl-cleaning/scripts/clean_sap_cash_gl.py`

---

## Purpose

Normalize a raw SAP S/4HANA cash G/L export CSV for reconciliation use.

Every SAP report may need its own SKILL because every SAP report has its own personality disorder.
This SKILL handles the specific formatting artifacts produced by the **Display Line Items in General Ledger** report.

---

## When to use this skill

Use this skill when a raw SAP CSV exists in `data/raw/sap/` and a clean version does not yet
exist in `data/processed/`.

---

## Inputs

| File | Location | Notes |
|------|----------|-------|
| Raw SAP G/L export | `data/raw/sap/` | Read-only — never modify |
| Report metadata | `metadata/report_catalog.yaml` | Confirm required fields |

## Outputs

| File | Location | Notes |
|------|----------|-------|
| Cleaned G/L CSV | `data/processed/` | Named `sap_cash_gl_{period}_clean.csv` |

---

## Known formatting issues to clean

| Issue | What the script does |
|-------|---------------------|
| Report title rows before actual header | Detect header row dynamically by scanning for `Company Code` |
| Blank lines between data rows | Remove rows where all cells are empty |
| Subtotal rows | Remove rows where `Journal Entry` is blank but amounts are present |
| Dates in `MM.DD.YYYY` format | Convert to ISO `YYYY-MM-DD` |
| Amounts with comma thousands separators | Remove commas; convert to float |
| Parentheses negatives: `(8,500.00)` | Convert to `-8500.00` |
| Trailing minus: `35.00-` | Convert to `-35.00` |
| Empty debit/credit fields | Fill with `0.0` |
| Preserve journal entry as text | Pad with leading zeros; keep as string |

---

## Steps

1. Confirm source file exists in `data/raw/sap/`. Do not proceed if missing.
2. Run the cleaning script:
   ```bash
   python skills/sap-cash-gl-cleaning/scripts/clean_sap_cash_gl.py data/raw/sap/sap_cash_gl_export_jan2026_raw.csv
   ```
3. Verify the clean CSV contains:
   - No report title rows
   - No blank rows
   - No subtotal rows
   - All dates in `YYYY-MM-DD` format
   - All amount fields as numeric (float)
   - `amount_in_company_code_currency` is a signed float
4. Confirm debit/credit tie-out: `sum(debit_amount) - sum(credit_amount) == sum(amount_in_company_code_currency)` (within $0.01).
5. Log to `outputs/logs/workflow_run_log.json`.

---

## Validation checks (after running)

- [ ] Row count is reasonable (no header or subtotal rows included)
- [ ] `posting_date` field is `YYYY-MM-DD` format on all rows
- [ ] `debit_amount` and `credit_amount` are numeric with no commas or parentheses
- [ ] `amount_in_company_code_currency` column has correct sign (positive for debits, negative for credits)
- [ ] Debit total minus credit total equals net amount total (within $0.01)
- [ ] `journal_entry` preserved as string

---

## Notes

- The script adds a `source_file` column and a `cleaned_timestamp` column for audit trail.
- Do not remove any transaction rows — only title rows, blank rows, and subtotal rows.
- If a new SAP report variant is encountered with different title rows, update the header detection logic in the script.
