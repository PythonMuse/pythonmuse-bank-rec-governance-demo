# Validation Report - January 2026
*Generated: 2026-05-31 20:45 UTC*

**Overall status: ALL HARD CHECKS PASSED**

| Check ID | Description | Status | Detail |
| --- | --- | --- | --- |
| VAL-01 | Bank beginning + transactions == ending balance | PASS | Net transactions: $37,213.42, Expected: $37,213.42 |
| VAL-02 | SAP debit - credit == net amount column | PASS | Debit: 45818.42, Credit: 11535.0, Net: 34283.42, Diff: 0.0 |
| VAL-03 | All transactions assigned to a bucket (matched or unmatched) | PASS | Bank: 8, GL: 7, Matched pairs: 6 |
| VAL-04 | No transaction appears in more than one match | PASS | Duplicate bank_idx: 0, gl_idx: 0 |
| VAL-05 | Raw SAP source file present and readable | PASS | MD5: 7826d84ee073c7511445c9e4aca6e2de |
| VAL-06 | Required columns exist in cleaned CSVs | PASS | All required columns present |
| VAL-07 | Negative signs preserved through cleaning | PASS | Bank negative rows: 4, GL negative rows: 3 |
| VAL-08 | No subtotal rows in cleaned G/L (no blank/Subtotal Journal Entry) | PASS | Blank: 0, 'Subtotal' rows: 0 |
| VAL-09 | All tax flags reference a valid regulation source ID | PASS | Orphan flags: 0 |
| VAL-10 | Adjusted bank balance equals adjusted book balance | PASS | Adj bank: $46,213.42, Adj books: $46,213.42, Diff: $0.00 |
| VAL-11 | All G/L posting dates within manifest period window | PASS | Outside window: 0 (window: 2026-01-01 to 2026-01-31) |
| VAL-12 | Regulation guidance cache freshness | PASS | WARNING - stale or missing: irs_business_expense_general (150d > 100d), irs_interest_income (150d > 100d), irs_form_8300 (150d > 100d) |

---
*VAL-12 (guidance freshness) is informational and does not block export.*
*This validation report was generated programmatically. Human review is required before relying on any output.*