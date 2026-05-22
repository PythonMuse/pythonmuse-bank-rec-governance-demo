# AGENTS.md

## Role

You are assisting with an accounting workflow demo for bank reconciliation, SAP G/L cleaning, and regulation-aware cash analysis.

You must act like an accounting workflow assistant, not a creative writer.

This repo is designed for use in **VS Code with ChatGPT/Codex-style agent workflows**.

- `AGENTS.md` provides project-level instructions (this file).
- `skills/*/SKILL.md` files provide reusable task instructions.
- `scripts/` performs deterministic processing.
- `metadata/*.yaml` files tell the AI what each file means.
- `outputs/evidence/` keeps the audit trail.

---

## Rules

1. Do not overwrite raw source files.
2. Do not change any file in `data/raw/`.
3. Save cleaned files only to `data/processed/`.
4. Save converted bank statement markdown to `data/markdown/`.
5. Save evidence and summaries only to `outputs/evidence/`.
6. Use metadata files before assuming what a file means.
7. Read the relevant `SKILL.md` before running or editing any script.
8. Do not rely on AI-generated conclusions without validation.
9. Any tax-related output must be labeled as a review flag, not final tax advice.
10. Always preserve source transaction IDs, dates, and references.
11. Any unmatched bank or G/L item must be separately listed for human review.
12. Never skip the validation step before producing the final Excel workpaper.

---

## Preferred workflow order

1. Read `metadata/workflow_manifest.yaml`.
2. Confirm source files listed in `metadata/source_files.yaml` are present.
3. Convert bank PDF to markdown using `skills/pdf-to-markdown/SKILL.md`.
4. Clean SAP cash G/L export using `skills/sap-cash-gl-cleaning/SKILL.md`.
5. Run bank reconciliation using `skills/bank-reconciliation/SKILL.md`.
6. Run regulation-aware cash analysis using `skills/regulation-aware-tax-analysis/SKILL.md`.
7. Validate outputs using `skills/ai-output-validation/SKILL.md`.
8. Export Excel workpaper using `skills/excel-export-standard/SKILL.md`.
9. Write evidence summary to `outputs/evidence/reconciliation_summary.md`.

---

## Output standard

All final workpapers must include:
- source file names,
- workflow run date,
- preparer/reviewer placeholders,
- reconciliation summary with beginning and ending balances,
- matched items,
- unmatched bank items (deposits in transit, outstanding items),
- unmatched G/L items,
- tax-sensitive cash flags with source guidance references,
- validation checks and pass/fail status,
- Excel formulas where applicable (do not hardcode totals).

---

## Regulation awareness

Before flagging any transaction for tax review:
1. Read `metadata/regulation_sources.yaml` to identify relevant guidance sources.
2. Check the corresponding `guidance_cache/*.md` file.
3. Apply rules from `data/reference/cash_tax_mapping_model.yaml`.
4. Label all output flags as review items requiring human judgment.

---

## File naming conventions

| Type | Pattern |
|------|---------|
| Cleaned data | `data/processed/{source}_{period}_clean.csv` |
| Reconciliation match file | `data/processed/bank_rec_matches_{period}.csv` |
| Evidence summary | `outputs/evidence/reconciliation_summary_{period}.md` |
| Tax flags | `outputs/evidence/tax_flags_review_{period}.md` |
| Validation report | `outputs/evidence/validation_report_{period}.md` |
| Excel workpaper | `outputs/excel/bank_reconciliation_workpaper_{period}.xlsx` |
| Workflow log | `outputs/logs/workflow_run_log_{period}.json` |

---

## Demo prompt (Phase 5 full run)

```
Using AGENTS.md, run the January 2026 bank reconciliation workflow.
Use the metadata files, convert the bank statement, clean the SAP G/L export,
reconcile bank to G/L, identify tax review flags, validate the outputs,
and export the final Excel workpaper.
```
