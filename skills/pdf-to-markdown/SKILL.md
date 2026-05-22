# SKILL: pdf-to-markdown

**Use Case ID:** UC-001
**Skill directory:** `skills/pdf-to-markdown/`
**Script:** `skills/pdf-to-markdown/scripts/convert_pdf_to_markdown.py`

---

## Purpose

Convert a bank statement PDF into structured Markdown, preserving:
- statement period and account information,
- beginning balance,
- ending balance,
- all transactions (date, description, amount, running balance if available),
- fees and interest lines.

The output Markdown is the input to downstream parsing and reconciliation steps.

---

## When to use this skill

Use this skill when a raw PDF bank statement exists in `data/raw/bank/` and the corresponding
Markdown file does not yet exist in `data/markdown/`.

---

## Inputs

| File | Location | Notes |
|------|----------|-------|
| Bank statement PDF | `data/raw/bank/` | Read-only — never modify |

## Outputs

| File | Location | Notes |
|------|----------|-------|
| Converted Markdown | `data/markdown/` | Named `{original_stem}.md` |

---

## Steps

1. Confirm the source PDF exists in `data/raw/bank/`. Do not proceed if missing.
2. Run the conversion script:
   ```bash
   python skills/pdf-to-markdown/scripts/convert_pdf_to_markdown.py data/raw/bank/demo_bank_statement_jan2026.pdf
   ```
3. Verify the output Markdown file contains:
   - Account holder name and account number (masked)
   - Statement period dates
   - Opening balance
   - Closing balance
   - Transaction table with at least: Date, Description, Amount, Balance columns
4. If tables are not extracted correctly, review the script's `table_to_markdown()` output and check for merged cells or non-standard PDF formatting.
5. Log successful conversion to `outputs/logs/workflow_run_log.json`.

---

## Validation checks (after running)

- [ ] Opening balance + sum(transaction amounts) == Closing balance (within $0.01)
- [ ] At least one transaction row extracted
- [ ] No blank Description cells in transaction rows
- [ ] Dates are in a parseable format (MM/DD or YYYY-MM-DD)

---

## Notes

- This skill uses `pdfplumber` for text and table extraction. Install: `pip install pdfplumber`
- Tables are converted to Markdown pipe-table format.
- Non-table text is preserved as paragraphs above/below tables.
- If the bank statement has multiple pages, each page is labeled `## Page N`.
- This skill is **assistive only**. A human reviewer must confirm the extracted data matches the source PDF before downstream use.
