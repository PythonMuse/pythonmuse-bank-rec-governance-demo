# `metadata/` — The Contract Layer

This folder is the **contract layer** between three audiences:

- **The AI agent** — needs unambiguous instructions and data definitions, not guesses
- **Humans** — controllers, auditors, new team members reading the repo cold
- **The deterministic scripts** — need configuration that lives outside code

Without metadata, all three audiences end up reading code or asking around. With it, the same facts are stated once and consumed everywhere.

> **Core principle:** *Code does. Metadata describes. SKILLs explain. Evidence proves.*

---

## When to read this

- You cloned the repo and want to understand what each YAML actually drives
- You're rolling the workflow to a new period
- You're adding a new source file, new SKILL, new regulation, or new control
- An auditor asked "where's your control matrix?" and you need to answer in 60 seconds
- You're considering this pattern for a larger corporate workflow (see the [Enterprise scaling](#enterprise-scaling-the-bigger-picture) section at the bottom)

---

## File-by-file purpose

### 1. `workflow_manifest.yaml` — *"What are we doing this run?"*

**Role:** Single config file for one workflow execution. Period, source files, expected balances, output paths.

**Concrete uses in this repo:**
- [scripts/run_demo_workflow.py](../scripts/run_demo_workflow.py) reads it in Step 1 to know the period and find the right source files
- [skills/bank-reconciliation/scripts/reconcile_bank_to_gl.py](../skills/bank-reconciliation/scripts/reconcile_bank_to_gl.py) reads `balances:` instead of hardcoding $12,000 opening / $49,213.42 ending
- [skills/ai-output-validation/scripts/validate_outputs.py](../skills/ai-output-validation/scripts/validate_outputs.py) reads `balances:` for VAL-01 (tie-out) and VAL-10 (adjusted bank = adjusted books)

**Practical example:** To run February 2026, you change `period:` + `file:` paths + 3 balance numbers in this one file. No script edits. No risk of the reconciler using January balances against February data.

---

### 2. `source_files.yaml` — *"What raw files are we expecting, and what do we already know about them?"*

**Role:** Catalogue of inputs with metadata that's too detailed for the manifest.

**Concrete uses:**
- Step 2 of the orchestrator iterates this list to confirm files exist before touching anything (control point CP-01)
- The `known_formatting_issues:` list for the SAP file is **documentation that doubles as a test spec** — every issue listed should be handled by the cleaner SKILL, and if you add a new one, you've signaled the cleaner needs an update
- The `cleaning_skill:` field tells the agent which SKILL to invoke for each file

**Practical example:** A new analyst opens this file and immediately knows: "Bank PDF is synthetic, SAP CSV has 7 known formatting quirks, both files are required, here's where they live." Without this file, they'd have to read three scripts and grep for filenames.

---

### 3. `field_dictionary.yaml` — *"What does each column actually mean?"*

**Role:** Data dictionary. The Rosetta Stone between SAP's column names, bank-statement terminology, and what the scripts expect.

**Concrete uses:**
- The AI agent reads this **before assuming** what `Amount in Company Code Currency` vs `Debit Amount` means (per AGENTS.md rule #6: *"Use metadata files before assuming what a file means"*)
- New SKILL authors use it to know what fields they can rely on in cleaned outputs
- It documents the **post-cleaning format** (e.g. *"YYYY-MM-DD after cleaning; source is MM.DD.YYYY"*) — this is the schema contract between the cleaner and everything downstream

**Practical example:** Someone asks "why does the reconciler use `amount_in_company_code_currency` and not `debit_amount - credit_amount`?" The dictionary answers it in one line: *"Net signed amount in company code currency; positive = debit, negative = credit."* No need to read the cleaning logic.

---

### 4. `control_points.yaml` — *"What controls is this workflow asserting?"*

**Role:** The bridge between an auditor's control matrix and the code. Each control has an ID, type (preventive/detective), trigger point, and failure action.

**Concrete uses (control → enforcement mapping):**

| Control | Enforced by |
|---|---|
| CP-01 Source File Completeness | Orchestrator Step 2 |
| CP-03 Bank Balance Tie-Out | Validation check VAL-01 |
| CP-04 SAP Debit/Credit Tie-Out | Validation check VAL-02 |
| CP-05 Reconciliation Completeness | Validation check VAL-03 |
| CP-06 Tax Flag Source Citation | Validation check VAL-09 |
| CP-07 AI Output Validation Before Reliance | Step 8 fails closed before Excel export |
| CP-08 Excel Formula Completeness | Excel exporter uses SUM/SUMIF, never hardcoded totals |

**Practical example:** An auditor asks *"show me where you control for AI hallucinating balances."* You point at CP-07 → it cites the validation SKILL → which reports VAL-10 status → which compares figures from `rec_summary.json` against `workflow_manifest.yaml` `balances:`. Full traceability in a 30-second walkthrough.

---

### 5. `regulation_sources.yaml` — *"Which external rules are we applying, and where are the cached copies?"*

**Role:** Registry of every regulation the workflow can cite. Each entry has an ID, agency, URL, cached file path, refresh cadence, and `used_for:` (which workflow step consumes it).

**Concrete uses:**
- Every tax flag in `outputs/evidence/tax_flags_review.md` cites a `source_id` from this file
- Validation check VAL-09 ensures **no flag is orphaned** (every flag's source must exist here)
- Validation check VAL-12 reads `review_frequency:` and `last_reviewed:` to warn when cached guidance is stale (e.g. quarterly source > 100 days old)

**Practical example:** The IRS updates Form 8300 guidance. You update one entry here (`last_reviewed: 2026-06-01`, refresh `cache_file:`). Every tax flag downstream now implicitly references the new version. No code change needed.

---

### 6. `report_catalog.yaml` — *"For each source system, what's the right way to export?"*

**Role:** Institutional knowledge about source systems — the *"go ask Linda how to run that SAP report"* knowledge, written down.

**Concrete uses:**
- Onboarding doc — a new preparer knows exactly which SAP transaction code, which export format
- Specifies `required_fields:` so when SAP adds/removes a column, you can detect drift
- The cleaner SKILL implicitly enforces these required fields

**Practical example:** New employee runs the SAP export for the first time. Instead of asking the controller, they open `report_catalog.yaml` and learn: *"Use FAGLL03, export as CSV (not XLSX), and these 18 columns must be present."*

---

## Three scenarios where metadata earns its keep

### Scenario A — Period rollover (January → February 2026)

1. Edit `workflow_manifest.yaml`: `period:` block, 3 balance numbers, 2 file paths
2. Edit `source_files.yaml`: 2 file paths + period values
3. Drop new raw files into `data/raw/bank/` and `data/raw/sap/`
4. Re-run `scripts/run_demo_workflow.py`
5. **Zero script changes.** Metadata is the configuration surface.

### Scenario B — New tax rule (e.g. state-level cannabis cash reporting)

1. Add entry to `regulation_sources.yaml` with new `source_id`
2. Drop guidance copy in `guidance_cache/<new_file>.md`
3. Add mapping rule to [data/reference/cash_tax_mapping_model.yaml](../data/reference/cash_tax_mapping_model.yaml) citing the new `source_id`
4. Tax analysis SKILL picks it up automatically
5. **Validation VAL-09 will catch you** if you forget step 1 — the new flag would be orphaned

### Scenario C — Auditor walkthrough

| Question | Where you point |
|---|---|
| "Show me your controls." | `control_points.yaml` |
| "Show me your data definitions." | `field_dictionary.yaml` |
| "Show me what regulations you're relying on." | `regulation_sources.yaml` |
| "Show me what changed between Jan and Feb runs." | `git diff metadata/` |

That last one is the killer feature: **metadata changes are reviewable as git diffs**. Code drift is hard to audit; YAML drift is one PR.

---

## How to add or change metadata safely

1. **Add a new source file:** entry in `source_files.yaml` → update `workflow_manifest.yaml` if it changes the run → add cleaning SKILL → re-run workflow → confirm validation still passes
2. **Add a new control:** entry in `control_points.yaml` → add corresponding check in [skills/ai-output-validation/scripts/validate_outputs.py](../skills/ai-output-validation/scripts/validate_outputs.py) (VAL-NN) → re-run
3. **Add a new regulation:** entry in `regulation_sources.yaml` → cached file in `guidance_cache/` → mapping rule in `data/reference/cash_tax_mapping_model.yaml`
4. **Change a field name:** update `field_dictionary.yaml` first → propagate to the cleaner SKILL → re-run validation
5. **Roll periods:** see Scenario A above

**Rule of thumb:** if a script would have to "know" something to work, that something belongs in metadata. If you find yourself hardcoding a period, a balance, a filename, a column name, or a tolerance — stop and put it in YAML.

---

## Enterprise scaling — the bigger picture

This demo runs a single workflow over a single month for a single company. The same metadata pattern scales to a much more interesting problem at larger organizations: **fast cross-corpus data retrieval**.

### The problem

Big companies have folder hierarchies like:

```
\\corp-fs\Finance\
  Subsidiary-NorthAmerica\
    Controllership\
      Close\
        Reconciliations\
          Cash\
            2026\
              01\
                bank_rec_workpaper_chase_op_acct.xlsx
              02\
                ...
            2025\
              ...
          AR\
          AP\
          Intercompany\
        Journal-Entries\
      Tax\
      Treasury\
    FP&A\
  Subsidiary-EMEA\
    ...
```

A controller working on the **March 2026** cash rec for the EMEA subsidiary asks: *"Pull the December 2025 unmatched-items list from the North America Chase operating account so I can compare patterns."*

Without metadata, the AI has to **crawl folder names and open files** to figure out where to look. With sparse permissions, large folders, and ambiguous names like `Final_v3_REVISED.xlsx`, this is slow, expensive, and unreliable.

### The metadata-enabled version

Each folder (or each meaningful file) carries a small sidecar `metadata.yaml` describing what's inside in **structured terms**:

```yaml
# \\corp-fs\Finance\Subsidiary-NorthAmerica\Controllership\Close\Reconciliations\Cash\2026\01\metadata.yaml
entity:
  subsidiary: north_america
  legal_entity_code: NA001
  region: AMER
function: controllership
process: month_end_close
sub_process: bank_reconciliation
account_type: cash
account_details:
  bank: chase
  account_purpose: operating
  account_masked: XXXX-9912
  currency: USD
period:
  year: 2026
  month: 01
  fiscal_quarter: Q1
  status: closed
prepared_by: jsmith
reviewed_by: lthomas
files:
  - workpaper: bank_rec_workpaper_chase_op_acct.xlsx
  - evidence: reconciliation_summary.md
  - log: workflow_run_log.json
related_periods:
  prior_month: ../2025/12/metadata.yaml
  same_month_prior_year: ../../2025/01/metadata.yaml
tags: [cash, reconciliation, sox_in_scope]
```

Now the AI can answer the controller's question by **querying metadata, not filenames**:

> *"Find files where `subsidiary = north_america`, `bank = chase`, `account_purpose = operating`, `period.year = 2025`, `period.month = 12`, `process = bank_reconciliation`."*

One indexed YAML query → one folder → done. No directory crawl. No guessing what `Final_v3_REVISED.xlsx` contains.

### Why this is the same pattern as this demo, just scaled

| This demo (one workflow) | Enterprise scaling (many workflows) |
|---|---|
| `workflow_manifest.yaml` describes *this run* | `metadata.yaml` in each folder describes *that folder's content* |
| `source_files.yaml` catalogs inputs for one run | A central index catalogs inputs across all runs |
| `field_dictionary.yaml` defines columns for this CSV | A corporate data dictionary defines columns across all reports |
| `control_points.yaml` lists controls for bank rec | An enterprise control library lists controls across all close processes |
| `regulation_sources.yaml` lists 3 IRS sources | A regulation library lists every authority the company tracks |

**The shape stays the same.** The pattern in this repo is a deliberately minimal version of what large finance organizations either already do (with tools like Alation, Collibra, SAP Information Steward) or *should* do but haven't formalized yet.

### Practical mini-example you can build today

Even without enterprise tooling, a team can adopt this pattern incrementally:

1. **Pick one shared folder** (e.g. `Close\Reconciliations\Cash\2026\`)
2. **Drop a `metadata.yaml` at each leaf folder** with 5–10 fields: entity, period, process, account, prepared_by, status
3. **Write a 30-line Python script** (or ask Copilot to write one) that recursively reads every `metadata.yaml` into a single Parquet index
4. **Point the AI at the index**, not the file tree

Now any prompt like *"find me the cash rec for Mexico, March 2024"* becomes a structured filter against the index — milliseconds, deterministic, auditable. The agent never has to crawl `\\corp-fs\Finance\` again.

This is the broader thesis of this repo: **metadata is how you make AI fast, cheap, and trustworthy at corporate scale.** Bank reconciliation is just a tractable example to prove the pattern.

---

## See also

- [AGENTS.md](../AGENTS.md) — top-level rules the agent must follow, including how it consults metadata
- [DEMO_SCRIPT.md](../DEMO_SCRIPT.md) — 60-minute presenter script for this workflow
- [examples/README.md](../examples/README.md) — sample outputs from a known-good run
- Individual SKILL.md files under `../skills/<name>/SKILL.md` — per-task instructions that read this metadata
