# Demo Script — Bank Rec Governance Workflow

**Target length:** 60 minutes (≈40 min content + 20 min Q&A)
**Audience:** Accounting / controllership / audit + IT governance
**One-line pitch:** *"Metadata + SKILLs + AGENTS.md turn an AI coding agent into a governed accounting workflow — reproducible, validated, and audit-ready."*

---

## Pre-demo checklist (do this 10 min before)

> **Recommended:** clone the public template into a fresh folder (e.g. `~/demo-live/`) and present from there. Generated artifacts (`outputs/`, `data/processed/`, `data/markdown/`) are gitignored, so a fresh clone naturally starts with empty output folders — perfect for the live run.

- [ ] Fresh clone in a dedicated demo folder
- [ ] `pip install -r requirements.txt` (one-time per clone)
- [ ] `python scripts/generate_demo_bank_statement.py` to produce the bank PDF
- [ ] Open VS Code at that folder, Explorer panel visible
- [ ] Open a PowerShell terminal in VS Code
- [ ] Confirm Python works: `& "C:\Users\sgruz\AppData\Local\Programs\Python\Python314\python.exe" --version`
- [ ] Run a dry rehearsal: `python scripts/run_demo_workflow.py` → should end with 12/12 validation
- [ ] **Delete the rehearsal artifacts so the live run produces them fresh:**
  `Remove-Item outputs/excel/*.xlsx, outputs/evidence/*.md, outputs/logs/*.json, data/processed/*, data/markdown/* -ErrorAction SilentlyContinue`
- [ ] Close all extra editor tabs; pin `AGENTS.md`, `metadata/workflow_manifest.yaml`, `data/raw/sap/sap_cash_gl_export_jan2026_raw.csv`
- [ ] Zoom level 2–3 in VS Code for readability

---

## Time budget at a glance

| Block | Minutes | Cum. |
|---|---:|---:|
| 1. Hook & problem framing | 4 | 4 |
| 2. Repo tour — the governance layers | 6 | 10 |
| 3. The "messy SAP file" + the SKILL pattern | 6 | 16 |
| 4. Metadata as the single source of truth | 5 | 21 |
| 5. Regulation-aware tax flags | 5 | 26 |
| 6. Live end-to-end run | 7 | 33 |
| 7. The Excel workpaper + evidence trail | 5 | 38 |
| 8. Wrap: what makes this auditable | 2 | 40 |
| 9. Q&A | 20 | 60 |

If running long, drop Block 3 to 3 min and Block 5 to 3 min — never cut Block 6 (the live run) or Block 7 (the workpaper).

---

## Block 1 — Hook & problem framing (4 min)

**Say:**
> "Every accounting team already does bank rec. The problem isn't *doing* it — it's *proving* it. Today I'll show a workflow where an AI agent does the work, but every step is governed by metadata and SKILLs that a controller can audit. No black box."

**Show:** `README.md` top section, then close.

**Key claims to plant early (you'll prove each one later):**
1. The agent **cannot drift** from policy — `AGENTS.md` is the contract.
2. Every output traces back to a **named source file** and a **named regulation**.
3. The workflow **fails closed** — bad output blocks the Excel export.

---

## Block 2 — Repo tour: the governance layers (6 min)

Open these files in order, ~45 seconds each. Don't read them line-by-line; point at structure.

1. **`AGENTS.md`** — "This is the agent's standing orders. Rules 1–12, workflow order, file naming conventions. Anyone reviewing this repo knows exactly what the agent is allowed to do."
2. **`metadata/workflow_manifest.yaml`** — "Single source of truth: period, source files, expected balances, output paths. Change the period here, the whole workflow follows."
3. **`metadata/source_files.yaml`** + **`metadata/field_dictionary.yaml`** — "The agent doesn't *guess* what a column means. It looks it up."
4. **`skills/`** folder — "Each SKILL is a self-contained capability: a SKILL.md (instructions for the agent) plus a deterministic Python script (the thing that actually runs). The agent reads the SKILL.md, then calls the script. Reproducible by humans without the AI."
5. **`guidance_cache/`** — "Snapshots of IRS rules. Pinned, dated, reviewable."

**Punchline:** "Six folders, three layers — metadata, skills, evidence. That's the whole governance pattern."

---

## Block 3 — The messy SAP file + the SKILL pattern (6 min)

**Open:** `data/raw/sap/sap_cash_gl_export_jan2026_raw.csv`

> "This is what a real SAP cash G/L export looks like — title rows, merged headers, parentheses for negatives, trailing minus signs, MM.DD.YYYY dates, a subtotal footer row. Try giving this raw to ChatGPT and asking for a reconciliation. You'll get something that looks right and is wrong."

**Open:** `skills/sap-cash-gl-cleaning/SKILL.md` (scroll briefly), then `skills/sap-cash-gl-cleaning/scripts/clean_sap_cash_gl.py`.

> "The SKILL tells the agent *what* clean means for this specific report. The script enforces it deterministically. If SAP changes the export format, we update the SKILL — not the agent's prompt."

**(Optional, only if time):** show the `is_subtotal_row()` function. "Yesterday this caused a validation failure — the cleaner missed a subtotal row, the debit/credit tie-out broke, and the workflow refused to produce an Excel file. That's governance working."

---

## Block 4 — Metadata as single source of truth (5 min)

**Open:** `metadata/workflow_manifest.yaml`, scroll to `balances:` block.

> "Beginning bank balance, ending bank balance, G/L opening — all here. The reconciliation script reads these. The validation script reads these. The Excel workpaper reads these. Change one number in one place, every downstream artifact updates."

**Open:** `metadata/control_points.yaml`.

> "Twelve named control points — VAL-01 through VAL-12. Each one maps to a specific check in the validation SKILL. This is the bridge between an auditor's control matrix and the code."

**Open:** `data/reference/cash_tax_mapping_model.yaml`.

> "And here's how cash transactions map to tax-sensitive categories — each rule cites the IRS guidance source by ID."

---

## Block 5 — Regulation-aware tax flags (5 min)

**Open:** `metadata/regulation_sources.yaml`.

> "Each regulation has an ID, a URL, a cached copy in `guidance_cache/`, and a refresh cadence."

**Open:** `guidance_cache/irs_form_8300_rules.md` (briefly).

> "The agent doesn't browse the IRS website mid-workflow. It reads the cached copy. The validation SKILL checks freshness — if `irs_form_8300` is older than 100 days, you get a warning."

**Open:** `skills/regulation-aware-tax-analysis/SKILL.md`.

> "Result: every tax flag in the output is traceable to a rule in the mapping model, which is traceable to a cached IRS source, which has a fetched-on date. Auditable chain."

---

## Block 6 — Live end-to-end run (7 min) ★ CENTERPIECE

**In the terminal, run:**
```powershell
& "C:\Users\sgruz\AppData\Local\Programs\Python\Python314\python.exe" scripts/run_demo_workflow.py --force
```

**Narrate as it runs (≈30 seconds total runtime):**
- Step 1–2: "Loads the manifest, confirms source files exist."
- Step 3: "PDF bank statement → markdown. We don't trust the PDF — we convert it deterministically."
- Step 4: "Parses the markdown into a transactions CSV."
- Step 5: "Cleans SAP — 8 raw rows in, 7 transactions out (subtotal stripped)."
- Step 6: **"Reconciliation: BALANCED. 6 matched, 1 outstanding check, 2 bank-only fees."**
- Step 7: "Tax mapping: 8 review flags raised — Form 8300 cash deposit, interest income, etc."
- Step 8: **"Validation: 12 of 12 checks pass."** *(If it fails here, you have a great recovery story — see Block 3 punchline.)*
- Step 9–10: "Excel workpaper written, evidence summary written."

**Then:**
```powershell
Get-ChildItem outputs -Recurse | Select-Object FullName, Length
```

> "Everything you see is what an auditor would request: cleaned data, matched items, unmatched items, tax flags, validation report, Excel workpaper, JSON run log."

---

## Block 7 — The Excel workpaper + evidence trail (5 min)

**Open:** `outputs/excel/bank_reconciliation_workpaper_jan2026.xlsx`

Walk through the 10 tabs in this order — ~25 seconds each:

1. **README** — "Cover page: who, when, what."
2. **Bank Statement Clean** — "Source-traceable."
3. **SAP Cash GL Clean** — "Same."
4. **Reconciliation Summary** — *Click a total cell.* "Notice this is a **formula**, not a hardcoded number. An auditor can re-tick the math."
5. **Matched Items** — "Each match has a tier — exact, date-tolerant, or check-number."
6. **Unmatched Bank Items** — "The bank-only NSF and wire fee."
7. **Unmatched GL Items** — "The outstanding check #4501."
8. **Tax Review Flags** — "Each row cites the regulation ID."
9. **Validation Report** — "Twelve checks, all green."
10. **Metadata** — "Period, run timestamp, source file hashes."

**Open:** `outputs/evidence/reconciliation_summary.md` briefly.

> "Same content, plain markdown — for the agent's memory, for git diffs, and for anyone who doesn't open Excel."

---

## Block 8 — Wrap: what makes this auditable (2 min)

**Three things to leave them with:**
1. **Determinism under AI.** The agent orchestrates; the SKILLs are plain Python. The workflow runs identically with or without the AI in the loop.
2. **Fail closed.** Validation failures block downstream steps. No silent bad outputs.
3. **Every output cites a source.** Source file → metadata field dictionary → SKILL → regulation cache. Full chain of custody.

> "This pattern isn't specific to bank rec. Replace the SAP CSV with a sub-ledger, replace the tax mapping with a revenue recognition model, and you have the same governance story for any close process."

---

## Block 9 — Q&A (20 min)

### Likely questions + 30-second answers

**Q: What happens when the SAP export format changes?**
> Update `skills/sap-cash-gl-cleaning/` — SKILL.md + the cleaner script + a test. Nothing else moves. The contract for the rest of the workflow is the *cleaned* CSV schema, which is in `metadata/field_dictionary.yaml`.

**Q: How does the AI know not to hallucinate balances?**
> It doesn't compute balances from prose — it calls the reconcile script, which reads numbers from the manifest and the cleaned CSVs. Validation check VAL-10 ties adjusted bank to adjusted books — if the agent ever fabricated a number, that check fails.

**Q: Can we use a different LLM?**
> Yes. `AGENTS.md` is vendor-neutral. The SKILLs are Python — they don't care which model invokes them. We've tested in VS Code with Copilot; Codex / Claude / Cursor all work with the same files.

**Q: What about PII / confidential data?**
> Nothing leaves the repo. The agent reads local files, the cache is local, the LLM only sees what you put in the chat. For real prod data, the same pattern runs offline with a local model.

**Q: How long to stand this up for a new client / new ledger?**
> The skeleton is the repo. Net-new work is: one SAP cleaner SKILL per report format, one tax mapping YAML per jurisdiction, and the regulation cache. Days, not weeks.

**Q: What if validation fails?**
> Workflow halts at step 8. No Excel file is produced. The validation report names the failing check ID, the rule, and the offending values. Re-run after fix with `--force`.

**Q: Where's the human in the loop?**
> Two places: (1) preparer/reviewer initials are placeholders in the workpaper — humans sign. (2) Tax flags are *flags*, not conclusions. The SKILL is explicit: "review item requiring human judgment."

**Q: Tests?**
> `tests/test_sap_cleaning.py`, `test_bank_rec.py`, `test_excel_output.py`. Run with `pytest`. These are unit tests around the deterministic core — they don't require the AI.

**Q: Can the agent improve the SKILLs over time?**
> Yes, and that's where governance matters most. Any SKILL change is a git diff a controller can review. The agent proposes; the human merges.

---

## If you only have 30 minutes

Cut to: Block 1 (3) → Block 2 (4) → Block 4 (3) → Block 6 (6) → Block 7 (4) → Block 8 (2) → Q&A (8).
Skip Blocks 3 and 5 entirely — mention them as "ask me in Q&A."

## If you have 90 minutes

Add after Block 6: a 15-min "break the workflow" segment. Edit `data/raw/sap/sap_cash_gl_export_jan2026_raw.csv` to introduce a $0.01 discrepancy, re-run, watch VAL-10 fail, watch the Excel export get blocked. This is the strongest single moment in the demo.
