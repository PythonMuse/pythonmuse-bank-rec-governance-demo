---
source_id: irs_form_8300
source_url: https://www.irs.gov/businesses/small-businesses-self-employed/form-8300-and-reporting-cash-payments-of-over-10000
publication: IRS Form 8300 and Instructions
fetched_on: 2026-01-01
fetched_by: PythonMuse Demo
reviewer_initials: TBD
review_frequency: quarterly
last_reviewed: 2026-01-01
next_review_due: 2026-04-01
status: active
notes: Synthetic demo cache. Replace with verbatim agency text before relying on this in production.
---

# IRS Form 8300 Rules — Cached Guidance
*Source: IRS Form 8300 and Reporting Cash Payments Over $10,000*
*URL: https://www.irs.gov/businesses/small-businesses-self-employed/form-8300-and-reporting-cash-payments-of-over-10000*
*Cached for demo: 2026-01-01 | Review frequency: Quarterly*

---

## Key Rule: Who Must File

A person in a trade or business who receives **more than $10,000 in cash** in one transaction
or two or more related transactions must file **Form 8300** with the IRS by the **15th day**
after the date of the transaction.

## Critical Definition: What Is "Cash" for Form 8300?

Under **IRC Section 6050I**, "cash" means:
- **U.S. coin and currency** (physical bills and coins)
- **Foreign currency**
- **Certain monetary instruments** received in a "designated reporting transaction":
  - Cashier's checks
  - Bank drafts
  - Traveler's checks
  - Money orders

### What Is NOT "Cash" for Form 8300:

- **Personal checks** — not reportable
- **Standard ACH transfers** — not reportable
- **Wire transfers** — not reportable
- **Credit card payments** — not reportable (separate reporting under IRC §6050W)

> A large bank deposit alone does **not** automatically mean Form 8300 applies.
> The nature of the payment (coin/currency vs. electronic) must be determined.

## Related Transaction Rule

Transactions are "related" if they occur within a 24-hour period, OR if the recipient knows
(or has reason to know) they are related. Multiple payments from the same customer in the
same transaction or in a series of connected transactions must be aggregated.

## Written Statement Requirement

If Form 8300 is filed, the business must also provide a **written statement** to each person
named on the form by **January 31 of the following year** (IRC §6050I(e)).

## Penalties

Failure to file Form 8300 can result in penalties of $250 per return, up to $3,000,000 per year.
Intentional disregard penalties are higher.

---

## Demo Application

The workflow in this repo flags transactions with:
- Positive amounts exceeding $10,000
- Descriptions containing "cash", "deposit", "customer payment", or similar terms

**These flags require human review.** A tax professional must determine whether the payment
method qualifies as "cash" under IRC 6050I before concluding that Form 8300 applies.

---

*This is a summary of publicly available IRS guidance for demonstration purposes.
It is not tax advice. Consult a qualified tax professional.*
