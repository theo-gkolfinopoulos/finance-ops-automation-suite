# As-Is Process: Supplier Invoice Handling (Accounts Payable)

> Fictional company: Sonnenkiez GmbH. See [01-company-profile.md](01-company-profile.md) and [02-personas.md](02-personas.md).
> All times and rates are **assumptions** for a fictional company. In a real engagement they would be validated through stakeholder interviews and a two-week time sample of real invoices.

## Scope

| | |
|---|---|
| **Start event** | A supplier invoice arrives (email to `invoices@` or forwarded by an employee) |
| **End event** | Invoice is approved, recorded and ready for the payment run, or rejected and returned to the supplier |
| **In scope** | Receipt, filing, data capture, checks, supplier master data, approval, status tracking, hand-over to tax advisor |
| **Out of scope** | Payment execution in online banking, bookkeeping in DATEV (done by the external tax advisor) |

## Participants (BPMN lanes)

| Lane | Person / role |
|---|---|
| Supplier | External |
| AP Team | Sabine (Senior Accountant) and AP Accountant |
| Budget Owner | e.g. Jonas (Head of Installation Ops) |
| Head of Finance | Mara |
| CEO | Approver above €50,000 |
| Tax Advisor | External, monthly |

## Process steps

Touch time = active work per invoice. Frequency = share of invoices where the step happens. Weighted time = touch time × frequency.

| # | Step | Lane | Touch time | Frequency | Weighted | Pain point |
|---|---|---|---|---|---|---|
| 1 | Open email, download attachment, rename, file in Drive | AP Team | 2.0 min | 100% | 2.0 min | Manual entry |
| 2 | Open XRechnung XML in an online viewer to read it | AP Team | 3.0 min | 40% | 1.2 min | Unreadable e-invoices |
| 3 | Check mandatory fields, totals and VAT treatment | AP Team | 2.5 min | 100% | 2.5 min | Invoice errors |
| 4 | Search the register for a possible duplicate | AP Team | 1.0 min | 50% (often skipped) | 0.5 min | Duplicates |
| 5 | Create new supplier: collect master data by email; VAT ID rarely checked | AP Team | 10.0 min | 5% | 0.5 min | Unverified suppliers |
| 6 | Type invoice data into the AP register | AP Team | 3.0 min | 100% | 3.0 min | Manual entry |
| 7 | Identify the budget owner and forward the invoice for approval | AP Team | 1.5 min | 100% | 1.5 min | Approval chasing |
| 8 | Remind approver by email or Slack (avg. 1 reminder) | AP Team | 2.0 min | 100% | 2.0 min | Approval chasing |
| 9 | Forward to Head of Finance (and CEO) for higher-value invoices | AP Team | 1.0 min | 15% | 0.15 min | Approval chasing |
| 10 | Record approval (who, when) in the register | AP Team | 1.0 min | 100% | 1.0 min | No audit trail |
| 11 | Handle rejection or clarification with supplier | AP Team | 15.0 min | 8% | 1.2 min | Invoice errors |
| 12 | Select invoice for the payment run | AP Team | 1.0 min | 100% | 1.0 min | No visibility |
| 13 | Prepare documents for the tax advisor at month end | AP Team | 0.5 min | 100% | 0.5 min | Manual entry |
| | **Total AP touch time per invoice** | | | | **≈ 17 min** | |

Approver touch time (reading, deciding, replying) is not included above: ≈ 2 min per approval.

## Waiting times (cycle time drivers)

| Wait | Typical duration |
|---|---|
| Invoice sits in inbox before AP picks it up | 1 working day |
| Waiting for budget owner approval | 3–5 working days (field staff) |
| Waiting for Head of Finance approval (≥ €10,000) | +2 working days |
| Waiting for CEO approval (≥ €50,000) | +2 working days |
| Waiting for the next payment run (twice weekly) | up to 2 working days |

**Average cycle time from receipt to approved:** ≈ 6 working days; ≈ 10 working days for invoices above €50,000, which are exactly the large wholesale orders that carry a 10–14 day Skonto window.

## Baseline KPIs (as-is)

| KPI | Baseline (assumption) |
|---|---|
| Invoices per month | ~600 |
| AP touch time per invoice | ≈ 17 min |
| AP effort per month | ≈ 170 hours (≈ 1 FTE) |
| Average cycle time (receipt → approved) | ≈ 6 working days |
| Straight-through rate (no manual touch) | 0% |
| Invoices needing rework or clarification | ~8% |
| Skonto capture rate on eligible invoices | ~40% |
| New suppliers with verified VAT ID | ~0% |
| Approvals with a complete audit trail | ~30% (only those recorded in the register) |
| Duplicates detected before payment | unknown, not measured |

## Waste analysis (Lean view)

| Type of waste | Where it shows up |
|---|---|
| **Over-processing** | E-invoices are already structured data but are opened in a viewer and retyped (steps 2 and 6) |
| **Waiting** | Approvals wait days in inboxes; large invoices pass through up to three approvers in sequence |
| **Defects / rework** | Subcontractor invoices with errors are caught late (step 11) |
| **Motion** | Constant switching between inbox, Drive, viewer, register and Slack |
| **Missing control** | Duplicate checks skipped under time pressure; VAT IDs and bank-detail changes not verified |

## Key insight

The biggest cost is not the typing. It is the **waiting**. About 17 minutes of work per invoice turns into 6–10 working days of cycle time, and that delay is what loses the Skonto on the largest invoices. The to-be design must therefore attack waiting time (automatic routing, reminders, escalation) at least as much as data entry.
