# Data Model: Google Sheets AP Store

> Fictional company: Sonnenkiez GmbH. Builds on [04-to-be-process.md](04-to-be-process.md) and [05-requirements-user-stories.md](05-requirements-user-stories.md).
> This document is the source of truth for table structure, field formats and ID rules. Where it refines 04, the refinement is listed in [§7](#7-refinements-to-04).

## 1. Storage choice

All workflow data lives in one Google Sheets spreadsheet, **`Sonnenkiez AP`**, in the Drive folder `Sonnenkiez Finance Ops`.

**Why Sheets:** free, visible to non-technical reviewers, native n8n node, and a direct data source for Looker Studio.

**Known limits (accepted for a demo of ~100–200 invoices):** no transactions, no row locking, no foreign keys, slows down beyond a few thousand rows. In production this would be Postgres, or Dataverse on Power Platform (relationships, row-level security, auditing built in). Mitigations used here: deterministic IDs, a single writer per table where possible (§6), and an append-only audit log.

**Spreadsheet settings:** locale *United Kingdom* (decimal point, not comma), time zone *Europe/Berlin*.

## 2. Entity overview

```mermaid
erDiagram
    suppliers ||--o{ invoices : "supplier_id"
    cost_centres ||--o{ suppliers : "default_cost_centre"
    cost_centres ||--o{ invoices : "cost_centre"
    invoices ||--o{ approvals : "invoice_id"
    invoices ||--o{ audit_log : "invoice_id"
    invoices ||--o| invoices : "duplicate_of"
```

`config` is a key/value table with no relations.

## 3. Conventions

| Topic | Rule | Example |
|---|---|---|
| Column names | `snake_case` | `gross_amount` |
| Enum values | `UPPER_SNAKE_CASE` | `PENDING_APPROVAL` |
| Dates | ISO 8601 date, stored as text | `2026-10-15` |
| Timestamps | ISO 8601 with offset, Europe/Berlin, stored as text | `2026-10-15T09:30:00+02:00` |
| Amounts | Number, decimal point, 2 decimals, no currency symbol, no thousands separator | `11900.00` |
| Credit notes | Amounts stored **negative**, whatever sign the document shows; `document_type = CREDIT_NOTE` | `-238.00` |
| Percentages | Fraction | `0.02` (= 2% Skonto) |
| Multiple reason codes | Comma-separated, no spaces | `VAT_MISMATCH,NEW_SUPPLIER` |
| IDs, IBANs, VAT IDs, invoice numbers | Plain text (never let Sheets reformat them) | `DE89370400440532013000` |
| Empty values | Empty cell, never `N/A` or `-` | |

## 4. ID rules (idempotency)

IDs are **deterministic**: re-running a workflow on the same input produces the same ID, so a retry updates the existing row instead of creating a second one. No counters are used, because a counter in Sheets is not safe when two executions run at once.

| ID | Rule | Example |
|---|---|---|
| `invoice_id` | `INV-` + first 12 hex characters of the file's SHA-256 hash | `INV-3f9a1c07be42` |
| `approval_id` | `invoice_id` + `-L` + approval level | `INV-3f9a1c07be42-L2` |
| `supplier_id` | Seeded suppliers: `SUP-` + 3 digits. Created by workflow: `SUP-` + first 8 hex of SHA-256 of the normalised VAT ID (or normalised name + country if no VAT ID) | `SUP-001`, `SUP-a41f09d2` |
| `log_id` | UUID generated per event | `5b1e…` |

**Re-runs and duplicates (three cases, following US-INT-02, BR-10 and D-14):**

| Case | Detected by | Result |
|---|---|---|
| Same email processed again (re-run, retry) | Same `file_hash` **and** same `source_message_id` | Silent skip: no row, no email; `RERUN_SKIPPED` written to `audit_log` |
| Same file received in a different email | Same `file_hash`, different `source_message_id` | New row with status `DUPLICATE` and `duplicate_of` set; goes no further. The row is kept so duplicates can be counted |
| Same invoice, different file (e.g. original PDF plus forwarded photo) | Same `supplier_id` + `invoice_number`, different `file_hash` | `EXCEPTION` with `POSSIBLE_DUPLICATE` and a link to the earlier record; a person decides, because a corrected invoice can legitimately reuse a number |

Because `invoice_id` comes from the file hash, a re-sent file maps to an existing ID. The duplicate row therefore gets the suffix `-D` + first 6 hex characters of the Gmail message ID (e.g. `INV-3f9a1c07be42-D8c21aa`), so the ID stays deterministic and unique.

## 5. Tables

### 5.1 `invoices` (one row per received file)

| Column | Type | Description |
|---|---|---|
| `invoice_id` | text | Deterministic ID (§4) |
| `status` | enum | Status model from 04, refined in §7 |
| `reason_codes` | text | Comma-separated exception reasons, empty if none |
| `reason_details` | text | Plain-English explanation per reason code (NFR-09), e.g. `TOTAL_MISMATCH: net 100.00 + VAT 19.00 = 119.00, invoice shows 120.00` |
| `received_at` | timestamp | When the email was detected |
| `last_updated_at` | timestamp | Last change to this row |
| `updated_by` | text | Workflow name or person email |
| `source_message_id` | text | Gmail message ID |
| `file_name` | text | Original attachment name |
| `file_hash` | text | SHA-256 of the file content |
| `drive_file_url` | text | Link to the filed copy in Drive |
| `format` | enum | `XRECHNUNG`, `PDF`, `UNSUPPORTED` (ZUGFeRD is treated as `PDF` in v1) |
| `extraction_method` | enum | `XML`, `LLM`, `NONE` |
| `llm_model` | text | Model name used for extraction (US-INT-04); empty for XML |
| `llm_tokens` | integer | Total tokens used, to estimate cost per invoice (NFR-07); empty for XML |
| `duplicate_of` | text | `invoice_id` of the original, if a duplicate |
| `document_type` | enum | `INVOICE`, `CREDIT_NOTE` |
| `supplier_id` | text | Link to `suppliers` |
| `supplier_name` | text | As shown on the invoice |
| `supplier_vat_id` | text | As shown on the invoice |
| `supplier_tax_number` | text | German tax number (*Steuernummer*) as shown; used when there is no VAT ID, e.g. §19 small businesses (BR-01) |
| `buyer_vat_id` | text | Sonnenkiez's VAT ID as shown on the invoice; required for intra-EU supply (BR-06) |
| `invoice_number` | text | Supplier's invoice number |
| `invoice_date` | date | |
| `due_date` | date | Stated or calculated from payment terms (BR-12) |
| `due_date_assumed` | boolean | `TRUE` if the 30-day default was used (BR-12) |
| `currency` | text | ISO 4217 (`EUR`, `USD`) |
| `net_amount` | number | |
| `vat_amount` | number | |
| `gross_amount` | number | |
| `vat_breakdown` | text | JSON list per VAT rate, e.g. `[{"rate":0.07,"net":100.00,"vat":7.00},{"rate":0.19,"net":20.00,"vat":3.80}]` |
| `vat_treatment` | enum | `STANDARD`, `REDUCED`, `MIXED`, `REVERSE_CHARGE_13B`, `INTRA_EU`, `SMALL_BUSINESS_19`, `NON_EU` |
| `vat_note` | text | Legal VAT note as found on the invoice (reverse charge, §19, intra-EU), so AP can see why it passed |
| `iban` | text | As shown on the invoice |
| `skonto_rate` | number | e.g. `0.02`; empty if none |
| `skonto_deadline` | date | Last day to pay with Skonto (BR-13) |
| `skonto_amount` | number | Skonto rate × gross (BR-13) |
| `skonto_lost_on_receipt` | boolean | `TRUE` if the deadline had already passed on arrival (feeds the KPI report) |
| `cost_centre` | text | Link to `cost_centres` |
| `required_approval_levels` | integer | 1, 2 or 3 from the approval matrix |
| `current_approval_level` | integer | Level currently waiting; 0 before approval starts |

### 5.2 `suppliers` (master data)

| Column | Type | Description |
|---|---|---|
| `supplier_id` | text | §4 |
| `supplier_name` | text | |
| `vat_id` | text | |
| `tax_number` | text | *Steuernummer*, for suppliers without a VAT ID |
| `vat_id_status` | enum | `VALID`, `INVALID`, `NOT_CHECKED`, `SERVICE_UNAVAILABLE` |
| `vat_id_checked_at` | timestamp | Last VIES check |
| `vies_name` | text | Company name returned by VIES (US-SUP-02) |
| `iban` | text | Verified bank details; reference for `IBAN_CHANGED` |
| `country` | text | ISO 3166-1 alpha-2 |
| `default_cost_centre` | text | Drives the budget owner |
| `default_vat_treatment` | enum | Expected treatment, same values as in `invoices` |
| `status` | enum | `ACTIVE`, `PENDING_VERIFICATION`, `BLOCKED` |
| `created_at` | timestamp | |
| `updated_at` | timestamp | |

### 5.3 `approvals` (one row per approval request per level)

| Column | Type | Description |
|---|---|---|
| `approval_id` | text | §4 |
| `invoice_id` | text | Link to `invoices` |
| `level` | integer | 1 budget owner, 2 Head of Finance, 3 CEO |
| `approver_role` | text | `BUDGET_OWNER`, `HEAD_OF_FINANCE`, `CEO` |
| `approver_email` | text | |
| `status` | enum | `PENDING`, `APPROVED`, `REJECTED`. Escalation does **not** change the status (D-18): the approver of record stays the same |
| `requested_at` | timestamp | |
| `reminder_count` | integer | |
| `last_reminder_at` | timestamp | |
| `escalated_at` | timestamp | When the escalation notice was sent |
| `escalated_to` | text | Head of Finance, or the AP lead if the Head of Finance is the waiting approver (US-APR-03) |
| `decided_at` | timestamp | |
| `comment` | text | Reason given on rejection |

A separate table (instead of level columns on `invoices`) lets one scheduled workflow find overdue requests with a single filter: `status = PENDING` and `requested_at` older than the reminder threshold.

### 5.4 `cost_centres`

| Column | Type | Description |
|---|---|---|
| `cost_centre` | text | e.g. `CC-INST` |
| `name` | text | |
| `budget_owner_name` | text | |
| `budget_owner_email` | text | Gmail plus address in the demo |

### 5.5 `audit_log` (append-only)

| Column | Type | Description |
|---|---|---|
| `log_id` | text | §4 |
| `timestamp` | timestamp | |
| `invoice_id` | text | Empty for non-invoice events |
| `event` | enum | `FILE_RECEIVED`, `RERUN_SKIPPED`, `STATUS_CHANGED`, `FIELD_CORRECTED`, `APPROVAL_REQUESTED`, `REMINDER_SENT`, `ESCALATED`, `APPROVAL_DECIDED`, `SUPPLIER_CREATED`, `VAT_ID_CHECKED`, `ERROR` |
| `from_status` | enum | |
| `to_status` | enum | |
| `actor` | text | `system:<workflow name>` or a person's email |
| `details` | text | Short human-readable explanation; for `FIELD_CORRECTED`: field, old value, new value and justification (US-EXC-02) |

**Rule:** workflows only append to this table. No workflow updates or deletes rows here.

### 5.6 `config` (key / value / description)

Holds every threshold and address the workflows use, so nothing is hardcoded in a workflow: the invoice inbox address, VIES mode (`TEST` / `LIVE`), approval thresholds, reminder and escalation timing (including the Skonto priority rule), rounding tolerance, default payment term, small-amount invoice limit, minimum PDF text length for detecting image-only scans (`min_pdf_text_chars`, D-48), watchdog interval, base currency, time zone, and the emails of Head of Finance, CEO, AP team and the technical alert recipient.

In the demo, all people are simulated with Gmail plus addresses on one account (e.g. `finops.theo.demo+jonas@gmail.com`), so one inbox can play every role. Invoices are sent to `finops.theo.demo+invoices@gmail.com`; the intake trigger listens only to that address, so approval and exception emails landing in the same inbox are never mistaken for invoices.

### 5.7 Field names in 05 vs this model

The key fields in 05 §2 use logical names; the store uses `*_amount`. Mapping: `net_total` = `net_amount`, `vat_total` = `vat_amount`, `gross_total` = `gross_amount`. All other key fields have the same name.

## 6. Write ownership

| Table | Written by | Operation |
|---|---|---|
| `invoices` | Intake, Approval, Exception handling | Append (intake), update by `invoice_id` |
| `suppliers` | Supplier validation; manual seed | Append, update by `supplier_id` |
| `approvals` | Approval workflow, Reminder workflow | Append, update by `approval_id` |
| `cost_centres`, `config` | Humans only | Workflows read only |
| `audit_log` | All workflows | **Append only** |

Final workflow names are fixed when the workflows are built.

## 7. Refinements to 04

| # | Refinement | Reason |
|---|---|---|
| R-1 | `RECEIVED → EXCEPTION` with `UNSUPPORTED_FORMAT` for unreadable files (04 lists only `PARSED`, `DUPLICATE`, `ERROR` after `RECEIVED`) | `ERROR` is for technical failures that a retry can fix. A corrupt file will not fix itself; a person must act. |
| R-2 | Duplicate files get their own row with status `DUPLICATE` | Makes "duplicates caught" measurable for the evaluation. |
| R-3 | Credit note amounts are stored negative | "How much do we owe?" becomes a plain sum in the assistant and the dashboard. Credit notes still go to AP as `CREDIT_NOTE` exceptions in v1 (D-12). |

## 8. Known limitations

- No referential integrity: a wrong `supplier_id` or `cost_centre` is not blocked by the store; workflows must validate.
- Concurrent updates to the same row can overwrite each other; mitigated by single-writer ownership and deterministic IDs, not eliminated.
- No model confidence score is stored: `LOW_CONFIDENCE` comes from deterministic signals only (D-13).
- Free-tier Google API quotas limit throughput; acceptable at demo volume.
