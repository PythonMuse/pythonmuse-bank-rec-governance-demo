# Sample Outputs

This folder contains **reference artifacts from a known-good run** of the bank reconciliation workflow for the January 2026 demo period. They are committed so anyone browsing this repo on GitHub can see what the workflow produces **without cloning or running anything**.

## What's here

```
examples/sample_outputs/
├── data/
│   ├── markdown/
│   │   └── demo_bank_statement_jan2026.md      # Bank PDF converted to markdown
│   └── processed/
│       ├── bank_statement_transactions_clean.csv
│       ├── sap_cash_gl_jan2026_clean.csv
│       ├── bank_rec_matches.csv                # Matched bank↔G/L pairs with match tier
│       ├── rec_summary.json                    # Reconciliation figures (single source of truth for downstream steps)
│       └── tax_flags.csv                       # Tax review flags with regulation citations
└── outputs/
    ├── excel/
    │   └── bank_reconciliation_workpaper_jan2026.xlsx   # 10-tab Excel workpaper (the deliverable)
    ├── evidence/
    │   ├── reconciliation_summary.md           # Balance tie-out + match/unmatch summary
    │   ├── tax_flags_review.md                 # Tax flags formatted for controller review
    │   └── validation_report.md                # 12 validation checks, pass/fail with detail
    └── logs/
        └── workflow_run_log.json               # Step-by-step run log with timestamps
```

## What this run demonstrates

- **Reconciliation status:** BALANCED ($0.00 difference between adjusted bank and adjusted books)
- **Matches:** 6 transactions matched across 3 tiers (exact, date-tolerant, check-number)
- **Unmatched bank items:** 2 bank-only fees (NSF return, wire fee) — book-side adjustments needed
- **Unmatched G/L items:** 1 outstanding check (#4501) — deposit-in-transit / outstanding
- **Tax flags:** 8 review items raised (Form 8300 cash deposit, interest income, business expenses)
- **Validation:** 12 of 12 checks PASS

## How to regenerate these locally

From the repo root:

```powershell
pip install -r requirements.txt
python scripts/generate_demo_bank_statement.py    # creates the bank PDF
python scripts/run_demo_workflow.py               # runs all 10 steps
```

Your local artifacts will land in `outputs/` and `data/processed/` (gitignored). They should match the files here byte-for-byte for deterministic outputs, and match logically for outputs with timestamps. If they don't, that's a real finding — see [DEMO_SCRIPT.md](../../DEMO_SCRIPT.md) "break the workflow" segment for why that matters.

## Refresh policy

These artifacts are refreshed whenever the workflow logic changes meaningfully (new validation check, new tax rule, schema change). The run date is recorded in `outputs/logs/workflow_run_log.json` and at the top of each evidence markdown file.
