# Evaluation Results

> Week 7 evaluation of the Finance Ops Automation Suite on 98 synthetic test emails (99 attachments).
> Run date: 8 December 2026. Method and set design: D-24, D-35, D-73. All data is synthetic.

## Summary

| Measure | Target (04 to-be) | Result |
|---|---|---|
| Straight-through rate, Set A (realistic mix) | ≥ 60 % | **75 % (45 / 60)**, exactly the expected share of clean invoices in Set A |
| Correct routing, all files | – | **99 / 99** (Set A 60 / 60, Set B 39 / 39) |
| Exceptions detected with the right reason codes | – | **34 / 34** (Set A 15 / 15, Set B 19 / 19) |
| Approval levels (amount tiers, BR-11) | – | **63 / 63** |
| Key-field accuracy, PDF extraction (LLM) | ≥ 95 % | **99.4 % (510 / 513)** |
| All 17 fields, PDF extraction (LLM) | – | **99.2 % (961 / 969)** |
| All 17 fields, XRechnung (no LLM) | – | **100 % (578 / 578)** |
| Processing time, email received → final status | ≈ 3 min (vs ≈ 17 min manual) | **median 27 s**, max 1.8 min |
| LLM cost | ≤ €5 / month | **€0** (Gemini free tier); ≈ 960 tokens per PDF |

Straight-through here means: the invoice reached `PENDING_APPROVAL` with no exception and no human touch in AP. Approval itself is a human step by design and is not part of the measure.

## Test sets

| Set | Purpose | Files | Formats | Expected |
|---|---|---|---|---|
| A, realistic mix | straight-through rate | 60 | 33 PDF, 24 XRechnung, 3 image-only scans | 45 approval, 15 exception |
| B, edge cases | exception detection | 38 emails, 39 attachments | 24 PDF, 11 XRechnung, 4 unsupported or corrupt | 18 approval, 19 exception, 1 duplicate, 1 no row |

Set B covers credit notes, foreign currency, §13b reverse charge, §19 small business, intra-EU supply, small-amount invoices (§33 UStDV), mixed VAT rates, wrong totals, wrong VAT, missing fields, invalid and changed IBANs, duplicates (same file twice, same supplier and number), new suppliers with valid and invalid VAT IDs (VIES test service), a JPG, scanned PDFs, a truncated PDF, a truncated XML and an email with two attachments.

Ground truth: `test-data/ground_truth.csv`, written by the generator at the same time as the files (D-35). Date-sensitive Skonto cases were regenerated with the run date (base date 2026-12-08).

## Method

1. Test rows cleared from `invoices`, `approvals` and `audit_log`; master data and config kept.
2. All 98 emails sent by `FinOps – Tool – Send test invoices`, one per minute, to the intake inbox. The live pipeline processed them with no manual step (capture → parse → validate → exception email or approval request).
3. The `invoices` sheet was exported and compared with the ground truth row by row. The invoice is found by its ID (`INV-` + first 12 hex of the file hash, D-31).
4. Field values are normalised before comparison: amounts to 2 decimals, dates to `YYYY-MM-DD`, IBAN and VAT IDs without spaces, supplier names case- and space-insensitive. Empty, `null` and missing count as the same value.
5. Reason codes: the expected codes must all be present; extra codes are allowed only if the ground truth lists them as acceptable.
6. Time = `last_updated_at − received_at` on the invoice row.

Key fields (the 9 fields AP needs to pay correctly): supplier name, invoice number, invoice date, due date, currency, net, VAT, gross, IBAN.

## Field-level accuracy

| Field | PDF (LLM), 57 files | XRechnung (XML), 34 files |
|---|---|---|
| document_type | 57 / 57 | 34 / 34 |
| supplier_name | 57 / 57 | 34 / 34 |
| supplier_vat_id | 57 / 57 | 34 / 34 |
| supplier_tax_number | 57 / 57 | 34 / 34 |
| buyer_vat_id | 57 / 57 | 34 / 34 |
| invoice_number | 57 / 57 | 34 / 34 |
| invoice_date | 56 / 57 | 34 / 34 |
| due_date | 55 / 57 | 34 / 34 |
| currency | 57 / 57 | 34 / 34 |
| net_amount | 57 / 57 | 34 / 34 |
| vat_amount | 57 / 57 | 34 / 34 |
| gross_amount | 57 / 57 | 34 / 34 |
| iban | 57 / 57 | 34 / 34 |
| vat_treatment | 55 / 57 | 34 / 34 |
| skonto_rate | 56 / 57 | 34 / 34 |
| skonto_deadline | 56 / 57 | 34 / 34 |
| skonto_amount | 56 / 57 | 34 / 34 |
| **Total** | **961 / 969 (99.2 %)** | **578 / 578 (100 %)** |

Not compared: the 7 unsupported files (expected `UNSUPPORTED_FORMAT`, no fields) and the duplicate copy (B18b).

## Every mismatch

| Case | Field | Expected | Got | Cause | Effect on routing |
|---|---|---|---|---|---|
| B09 | invoice_date | 2026-12-02 | 2026-02-12 | US invoice with `MM/DD/YYYY` dates read as day/month | None: routed to `EXCEPTION` (`FOREIGN_CURRENCY`) as expected. A wrong date on a EUR invoice would move the due date |
| B09 | due_date | 2027-01-01 | 2026-03-14 | Same date-format problem, then due date derived from the wrong invoice date | Same |
| B17 | due_date | 2027-01-02 | empty | PDF credit note: the model left payment terms empty | None: credit notes always go to AP (`CREDIT_NOTE`) |
| B17 | skonto_rate, skonto_deadline, skonto_amount | 3 %, 2026-12-10, 10.32 | empty | Same credit note | None |
| B08 | vat_treatment | STANDARD | empty | Small-amount invoice (§33 UStDV) with no separate VAT line; the rule cannot derive a treatment | None: BR-14 handles small amounts before the VAT check (D-56) |
| B06 | vat_treatment | empty | INTRA_EU | Ground-truth convention: the case is an invalid intra-EU invoice (buyer VAT ID missing), so the generator leaves the treatment blank. The system reads the intra-EU note and flags the VAT problem | None: `VAT_MISMATCH` raised as expected |

The 3 key-field misses are B09 (2) and B17 (1).

## Defects found and fixed during the run

| # | Found on | Problem | Fix | Re-test |
|---|---|---|---|---|
| 1 | A25, A26, B05, B06 | Intra-EU PDFs that also mention the recipient owing the tax were classed `REVERSE_CHARGE_13B`. B06 (intra-EU without buyer VAT ID) therefore passed validation instead of raising `VAT_MISMATCH` | Intra-EU check moved before the §13b check in `Derive VAT and Skonto (PDF)` (D-74) | Rows deleted and the 4 emails sent again: A25, A26, B05 → `INTRA_EU`, `PENDING_APPROVAL`; B06 → `INTRA_EU`, `EXCEPTION` with `VAT_MISMATCH`. All as ground truth |
| 2 | Hourly run | `Remind and escalate` failed with a type error: a boolean field received `''` from a short-circuit `'' && …` | Boolean expressions wrapped in `!!( … )` (D-75) | Next hourly run (execution 628) succeeded over all pending approvals of the run |
| 3 | B26 | Google Sheets returned HTTP 429 (60 reads per minute) during validation; the error workflow then hit the same limit while writing its audit row | Invoice recovered with `FinOps – Tool – Notify AP backfill` | Recovered invoice correct. The missing `PARSED → EXCEPTION` audit row is left as evidence. Open: retry with wait in the error workflow (D-75) |

The table above reports the results after the re-test. Before fix 1, Set B routing was 38 / 39 and exception detection 33 / 34.

## Processing time and cost

| Measure | Set A | Set B |
|---|---|---|
| Median, received → final status | 27 s | 27 s |
| Maximum | 48 s | 1.8 min |

- Files are processed one at a time with a 15 s pause between them (D-63), so the pipeline handles about 2 invoices per minute, enough for ~600 invoices a month.
- LLM: 57 PDF extractions, 54,628 tokens in total (≈ 960 per PDF), Gemini `gemini-3.5-flash-lite` on the free tier: €0. The 4 re-test extractions are not counted.
- XRechnung files use no LLM (D-09).

## What the numbers mean

- **Routing is the strong result:** every invoice ended in the right place with the right reasons, including corrupt files, duplicates and VIES checks. For Sabine (AP) this means the exception queue holds only invoices that really need her.
- **PDF extraction meets the 95 % key-field target with margin**, but the misses cluster on two formats the model has seen least: US date order and credit notes. Both are routed to a person anyway in v1, which is why no wrong payment could result.
- **Straight-through 75 % on Set A** matches the share of clean invoices in that set by construction. It shows the system does not raise false exceptions; it does not prove the rate on real invoices, where the mix is unknown.

## Limits of this evaluation

- Synthetic invoices from one generator: layouts are cleaner and more uniform than real supplier PDFs. Real-world accuracy will be lower.
- One run, one model, temperature 0. No repeat runs to measure variance.
- 57 PDFs is a small sample: one more miss moves key-field accuracy by about 0.2 points.
- Only the 4 affected invoices were re-run after fix 1; the other 94 results come from the first run (the fix only changes the order of two checks on intra-EU notes).
- Approval decisions, reminders and escalation were tested separately (D-64, D-65), not as part of this run.
- Time is measured in the system, not against a real AP clerk.

## Next improvements (v2)

1. Prompt and schema: state the supplier country and ask the model to resolve `MM/DD` dates for US suppliers; add a date sanity check (invoice date not more than 60 days from receipt).
2. Credit notes: extract payment terms from the original invoice reference, or accept empty terms for credit notes in the evaluation.
3. Error workflow: retry with increasing wait on HTTP 429 so a quota error does not lose the audit row.
4. Repeat the evaluation with a second model (optional, costs a few dollars) and with a few real-looking scanned layouts.
