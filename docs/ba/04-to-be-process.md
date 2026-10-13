# To-Be Process: Automated Supplier Invoice Handling

> Fictional company: Sonnenkiez GmbH. Builds on [03-as-is-process.md](03-as-is-process.md).
> Target values are **design targets**. Where possible they are measured in the evaluation phase against a labelled test set; the rest are estimates and are marked as such.

## Design principles

1. **Deterministic first, AI only where needed.** Structured e-invoices (XRechnung XML) are parsed directly, with no AI. The LLM is used only to extract data from PDFs.
2. **Humans handle exceptions, not routine.** Clean invoices flow through without anyone touching them; people see only what needs a decision.
3. **Every decision is explainable.** Each invoice carries a status and, when flagged, the exact reason (e.g. `VAT_MISMATCH`, `IBAN_CHANGED`).
4. **Nothing is processed twice.** Every incoming file is fingerprinted; a re-sent email or re-run workflow never creates a second record.
5. **Everything is logged.** Every status change is written to an audit log with timestamp and actor (system or person).
6. **Attack the waiting, not just the typing.** Automatic routing, reminders and escalation are as important as data extraction (see the key insight in the as-is analysis).

## To-be process steps

| # | Step | Actor | How | Replaces as-is step |
|---|---|---|---|---|
| 1 | Detect new invoice email, save attachments to Drive, fingerprint each file | System | Gmail trigger, Google Drive | 1 |
| 2 | Skip files already processed | System | Fingerprint lookup | (new control) |
| 3 | Detect format: XRechnung XML, PDF, or unsupported / corrupt | System | File type and content check | (new) |
| 4a | Parse XRechnung XML directly into structured fields | System | XML parsing, no AI | 2, 6 |
| 4b | Extract fields from PDF with an LLM using a fixed output schema | System + AI | LLM with structured output | 6 |
| 5 | Validate business rules: mandatory fields, totals, VAT treatment, IBAN format, currency, duplicate check, due date and Skonto deadline | System | Rule set | 3, 4 |
| 6 | Check supplier: known supplier → compare bank details with master data; new supplier → verify VAT ID with EU VIES | System | Supplier master, VIES | 5 |
| 7 | Route: all checks passed → approval; any check failed → exception queue with reasons | System | Status + reason codes | (new) |
| 8 | Resolve exception: correct and release, or reject and send correction request to supplier | Sabine (AP) | Exception email with reasons and link to record | 11 |
| 9 | Determine approval chain from cost centre and amount | System | Approval matrix | 7, 9 |
| 10 | Request approval by email with Approve / Reject buttons, key facts and Skonto deadline in the email | System → Approver | Human-in-the-loop | 7 |
| 11 | Remind after 1 working day; escalate to Head of Finance after 2 working days | System | Timers | 8 |
| 12 | Record each approval with approver, timestamp and decision | System | Audit log | 10 |
| 13 | Mark approved invoice as ready for payment, ordered by Skonto / due date | System | AP register view | 12 |
| 14 | Answer questions on demand ("what is pending?", "spend with supplier X?") | System + AI | Telegram assistant | (new) |
| 15 | Report weekly KPIs; alert on technical errors | System | Monitoring workflow | (new) |

## Approval matrix

| Invoice gross amount | Approval chain (sequential) |
|---|---|
| up to €10,000 | Budget owner |
| €10,000 to €50,000 | Budget owner → Head of Finance |
| above €50,000 | Budget owner → Head of Finance → CEO |

The budget owner is derived from the supplier's default cost centre in the supplier master data. Invoices with a Skonto deadline are marked as priority in the approval email.

## Invoice status model

| Status | Meaning | Next possible status |
|---|---|---|
| `RECEIVED` | File saved and fingerprinted | `PARSED`, `DUPLICATE`, `ERROR` |
| `DUPLICATE` | Same file or same invoice already exists | (final) |
| `PARSED` | Fields extracted from XML or PDF | `VALIDATED`, `EXCEPTION` |
| `EXCEPTION` | One or more checks failed; reason codes attached | `VALIDATED` (after correction), `REJECTED` |
| `VALIDATED` | All checks passed | `PENDING_APPROVAL` |
| `PENDING_APPROVAL` | Waiting for approver (level 1, 2 or 3) | `APPROVED`, `REJECTED` |
| `APPROVED` | All required approvals given | `READY_FOR_PAYMENT` |
| `REJECTED` | Rejected by AP or an approver; supplier informed | (final) |
| `READY_FOR_PAYMENT` | Hand-over to payment run | (final in scope) |
| `ERROR` | Technical failure; handled by error workflow and retried | previous status |

## Exception reason codes (examples)

| Code | Trigger |
|---|---|
| `MISSING_FIELD` | A mandatory invoice field is missing |
| `TOTAL_MISMATCH` | Net + VAT ≠ gross, or line items do not sum to the total |
| `VAT_MISMATCH` | VAT rate or treatment is inconsistent (e.g. no VAT and no legal note for reverse charge or small-business rule) |
| `INVALID_IBAN` | IBAN fails the format or checksum test |
| `IBAN_CHANGED` | Known supplier, bank details differ from master data (fraud risk) |
| `VAT_ID_INVALID` | New supplier's VAT ID not confirmed by VIES |
| `FOREIGN_CURRENCY` | Invoice not in EUR; needs manual check |
| `LOW_CONFIDENCE` | AI extraction reports low confidence on a key field |
| `UNSUPPORTED_FORMAT` | File cannot be read (corrupt, image without text, unknown type) |

## Target KPIs

| KPI | As-is baseline | To-be target | How it is verified |
|---|---|---|---|
| AP touch time per invoice (average) | ≈ 17 min | ≈ 3 min | Estimate: ~0.5 min for clean invoices, ~6 min per exception |
| AP effort per month | ≈ 170 h | ≈ 30 h | Estimate from touch time × volume |
| Straight-through rate (no AP touch before approval) | 0% | ≥ 60% | **Measured** on the test set |
| Field-level extraction accuracy (PDF) | n/a | ≥ 95% on key fields | **Measured** on the test set |
| Average cycle time (receipt → approved) | ≈ 6 working days | ≤ 2 working days | Estimate from reminder and escalation rules |
| Skonto capture rate | ~40% | ≥ 90% | Estimate |
| New suppliers with verified VAT ID | ~0% | 100% | By design, every new supplier is checked |
| Approvals with complete audit trail | ~30% | 100% | By design, every decision is logged |
| Duplicates caught before approval | not measured | 100% of exact duplicates | **Measured** on the test set |

## Human touchpoints after automation

| Persona | What they still do | What they no longer do |
|---|---|---|
| Sabine (AP) | Resolve exceptions, spot-check, oversee payment runs | File, retype, chase approvals, search for duplicates |
| Jonas (budget owner) | One-tap approve or reject on phone | Dig through inboxes, open attachments to find the amount |
| Mara (Head of Finance) | Approve high-value invoices, read weekly KPIs, ask the assistant | Ask Sabine for status, estimate lost Skonto |

## Out of scope (v1) and roadmap candidates

- Payment execution in online banking (manual hand-over remains).
- Booking export to DATEV for the tax advisor.
- Purchase order matching (two- and three-way match).
- Reading the embedded XML inside ZUGFeRD hybrid PDFs (v1 treats them as PDFs and extracts with the LLM).
