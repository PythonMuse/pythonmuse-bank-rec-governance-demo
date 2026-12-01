# SKILL: bank-reconciliation

**Use Case ID:** UC-003
**Skill directory:** `skills/bank-reconciliation/`
**Script:** `skills/bank-reconciliation/scripts/reconcile_bank_to_gl.py`

---

## Purpose

Reconcile bank statement transactions to SAP cash G/L line items.
Identify matched items, deposits in transit, outstanding checks, and unmatched items requiring human review.

---

## When to use this skill

Use this skill after both clean files are confirmed:
- `data/processed/bank_statement_transactions_clean.csv`
- `data/processed/sap_cash_gl_clean.csv`

---

## Inputs

| File | Location | Notes |
|------|----------|-------|
| Clean bank transactions | `data/processed/bank_statement_transactions_clean.csv` | Output of pdf-to-markdown + parsing step |
| Clean SAP G/L | `data/processed/sap_cash_gl_clean.csv` | Output of sap-cash-gl-cleaning SKILL |
| Matching rules | `data/reference/bank_rec_rules.yaml` | Defines match tiers and tolerances |

## Outputs

| File | Location | Notes |
|------|----------|-------|
| Matched items | `data/processed/bank_rec_matches.csv` | All matched pairs with tier and confidence |
| Reconciliation summary | `outputs/evidence/reconciliation_summary.md` | Human-readable summary with balances |

---

## Match tiers (in priority order)

| Tier | Logic | Confidence |
|------|-------|-----------|
| 1 | Same amount + same date + same reference | High |
| 2 | Same amount + date within 3 days + similar text (≥60%) | Medium |
| 3 | Sum of G/L debits = bank deposit amount within 3 days (batch) | Medium |
| 4 | Check number in G/L assignment = check number in bank description | High if amount also matches |
| 5 | No match — move to unmatched bucket for human review | — |

---

## Steps

1. Load clean bank transactions and clean SAP G/L file.
2. Normalize amount signs: bank debits (payments) = negative; bank credits (deposits) = positive.
3. Attempt Tier 1 matching. Mark matched pairs. Remove from unmatched pool.
4. Attempt Tier 2 matching on remaining items.
5. Attempt Tier 3 batch deposit matching on remaining items.
6. Attempt Tier 4 check number matching on remaining items.
7. All remaining items become Tier 5 (unmatched — manual review).
8. Run the reconciliation script:
   ```bash
   python skills/bank-reconciliation/scripts/reconcile_bank_to_gl.py
   ```
9. Review the reconciliation summary for balance tie-out.
10. Confirm: Adjusted Bank Balance = Adjusted Book Balance (formula below). Difference must be 0.00.

---

## Reconciliation formula

```
Bank Ending Balance
  + Deposits in Transit (deposits in G/L not yet credited by bank)
  - Outstanding Checks (payments in G/L not yet cleared at bank)
= Adjusted Bank Balance

G/L Ending Balance
  ± Bank-only items not yet on books (bank fees, NSF items, interest, posting errors)
= Adjusted Book Balance

Adjusted Bank Balance - Adjusted Book Balance = 0.00  ← must agree
```

---

## Validation checks (after running)

- [ ] Every bank transaction is in exactly one bucket (matched, deposit-in-transit, outstanding-check, or unmatched)
- [ ] Every G/L transaction is in exactly one bucket
- [ ] Bank ending balance reconciles to G/L ending balance using the formula above
- [ ] No transaction appears in more than one match group

---

## Notes

- Deposits in transit and outstanding checks are expected timing differences. They do not require a journal entry unless they are aged beyond the policy threshold (typically 30–90 days depending on entity policy).
- Unmatched items may indicate posting errors, duplicate entries, or fraud. All unmatched items require human investigation before the reconciliation is signed off.
