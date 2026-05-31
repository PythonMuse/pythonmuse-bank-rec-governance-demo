# PythonMuse Bank Reconciliation Governance Demo

> **About PythonMuse:** an open-source project building practical, governed patterns for using AI in accounting, audit, and finance workflows. Real controls. Real source files. Real evidence trails. No magic-wand demos.
>
> **This repo** is one of those patterns — a complete, runnable example of a bank reconciliation workflow where AI orchestrates but humans (and a validation layer) stay in charge.

This repo demonstrates how an accounting team can use AI, Python, metadata, and repeatable SKILLs to support a bank reconciliation workflow.

The example includes:
- a PDF bank statement (January 2026),
- a SAP-style cash G/L export,
- metadata files describing the workflow,
- SKILLs for repeatable accounting tasks,
- an AGENTS.md file for VS Code + ChatGPT/Codex-style workflows,
- regulation-aware tax review flags,
- validation checks,
- and an Excel workpaper output.

The goal is not to let AI "do the bank rec" without review.

The goal is to show how accountants can give AI a controlled workspace, documented instructions, source files, metadata, validation checks, and a proper audit trail.

In other words: less magic wand, more month-end close binder with a brain.

> **Want to see what the workflow produces without running it?** Browse [`examples/sample_outputs/`](examples/sample_outputs/) — a committed snapshot of a known-good run (Excel workpaper, evidence markdowns, validation report, run log). See [`examples/README.md`](examples/README.md) for the contents map and what each file proves.

> **Want to understand how the metadata layer works and how this pattern scales to a large corporation?** Read [`metadata/README.md`](metadata/README.md) — file-by-file purpose, three concrete scenarios (period rollover, new tax rule, auditor walkthrough), and an enterprise-scaling section on using folder-level metadata for fast cross-corpus AI retrieval.

> **Want to help build this out?** This is a public template and we'd love collaborators — accountants, auditors, tax pros, Python developers, anyone who's tired of "AI demos" that don't survive a controls walkthrough. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for ways to get involved (5 minutes to a few hours), open an [Issue](../../issues) or a [Discussion](../../discussions), or just fork it and let us know what you build.

---

## Preferred SAP export format

For this demo, we assume the user exports the SAP G/L cash account line items to CSV from the SAP S/4HANA **Display Line Items in General Ledger** report.

CSV is preferred because it is:
- easier for Python to read reliably,
- less dependent on Excel formatting,
- easier to validate and version-control,
- easier to compare across periods,
- better suited for repeatable AI-assisted workflows.

Excel exports may also work, but they often introduce hidden formatting issues such as merged headers, formatted numbers, subtotals, frozen layouts, or user-specific report variants.

> Excel is great for humans. CSV is great for robots.
> And in this repo, we are trying to keep the robot out of decorative spreadsheet therapy.

---

## Repo structure

```
pythonmuse-bank-rec-governance-demo/
├── README.md
├── AGENTS.md
├── requirements.txt
│
├── metadata/                          # Workflow metadata — what every file means
│   ├── workflow_manifest.yaml
│   ├── source_files.yaml
│   ├── report_catalog.yaml
│   ├── field_dictionary.yaml
│   ├── control_points.yaml
│   └── regulation_sources.yaml
│
├── data/
│   ├── raw/                           # Source files — never modified
│   │   ├── bank/demo_bank_statement_jan2026.pdf
│   │   └── sap/sap_cash_gl_export_jan2026_raw.csv
│   ├── markdown/                      # PDF converted to markdown
│   ├── processed/                     # Cleaned, normalized outputs
│   └── reference/                     # Mapping models and rules
│
├── skills/                            # Reusable task instructions + scripts
│   ├── pdf-to-markdown/
│   ├── sap-cash-gl-cleaning/
│   ├── bank-reconciliation/
│   ├── regulation-aware-tax-analysis/
│   ├── ai-output-validation/
│   └── excel-export-standard/
│
├── agents/                            # Agent instruction files
├── guidance_cache/                    # Cached IRS regulatory guidance
├── outputs/                           # Workpapers, evidence, logs
├── scripts/                           # Orchestration scripts
└── tests/                             # Automated validation tests
```

---

## Phases

| Phase | What it builds |
|-------|----------------|
| 1 | Repo scaffold: metadata, folder structure, AGENTS.md |
| 2 | Synthetic source data: SAP CSV, bank statement |
| 3 | Bank reconciliation: cleaning, matching, Excel export |
| 4 | Regulation-aware analysis: IRS guidance metadata + tax flag mapping |
| 5 | Full demo: one prompt runs the entire January 2026 workflow |

---

## Running the full demo

```bash
pip install -r requirements.txt

# Step 0 (one-time): generate the synthetic bank statement PDF
python scripts/generate_demo_bank_statement.py

# Run the complete workflow
python scripts/run_demo_workflow.py
```

Output workpaper: `outputs/excel/bank_reconciliation_workpaper_jan2026.xlsx`

---

## What this repo demonstrates

| Concept | How the repo demonstrates it |
|---------|------------------------------|
| Metadata | YAML files describe source files, reports, fields, rules, and controls |
| SKILLs | Each repeatable accounting task has its own instructions and scripts |
| Agent structure | AGENTS.md tells ChatGPT/Codex how to behave inside the repo |
| PDF conversion | Bank statement becomes markdown and structured data |
| ERP export cleaning | SAP CSV gets normalized for analysis |
| Reconciliation | Bank and G/L are matched with evidence |
| Regulation awareness | IRS guidance is referenced through metadata |
| Tax review | Cash activity is mapped to review flags |
| Validation | AI output is checked before reliance |
| Excel output | Final accountant-friendly workbook is produced |

---

## Important disclaimer

Tax flags produced by this workflow are **review flags only**. They are not tax advice. A qualified tax professional must review all flagged items before any tax return position is taken.
