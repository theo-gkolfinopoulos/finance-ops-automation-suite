# Test Data

Synthetic invoices for the Finance Ops Automation Suite. **All data is fictional** (D-03): companies, VAT IDs, IBANs and addresses are invented; email domains use `.example`.

## Contents

| Path | What it is |
|---|---|
| `set-a-realistic/` | 60 files in the format mix of the company profile: 24 XRechnung (UBL), 33 PDF, 3 image-only scans. Used to measure the **straight-through rate** |
| `set-b-edge-cases/` | 38 files, at least one per business rule and edge case. Used to measure **exception detection** |
| `ground_truth.csv` | One row per email attachment: the key fields as printed on the document, expected route (`APPROVAL`, `EXCEPTION`, `DUPLICATE`, `NO_ROW`), expected reason codes, approval levels, VIES result |
| `email_plan.csv` | Which file is sent in which email, in which order, to `finops.theo.demo+invoices@gmail.com` |
| `suppliers_seed.csv` | Master data for the `suppliers` tab (16 known suppliers) |
| `generator/` | The script that produces everything above |

Two sets, measured separately (D-24): a realistic mix would under-test the rules, and an edge-case set would understate straight-through.

## Expected results (base date 2026-10-15)

| | Set A | Set B |
|---|---|---|
| Files | 60 | 38 (39 email attachments: one file is sent twice) |
| Expected straight-through | 45 / 60 = **75%** (target ≥ 60%) | not measured here |
| Expected exceptions | 15: foreign currency 4, new supplier 3, unreadable 3, credit note 1, total, VAT, IBAN, possible duplicate 1 each | 19, plus 1 duplicate and 1 no-row case |

## How ground truth is read

- Key fields are what is **printed on the document**, not what is "correct". A wrong total is recorded as printed; the validation must catch it.
- Credit note amounts are negative (D-34).
- `acceptable_extra_codes`: codes that may appear in addition to the expected ones without failing the test (open design question OPEN-04).
- `date_sensitive = TRUE`: Skonto expectations depend on the receipt date. Regenerate with the real send date before an evaluation run.

## Edge cases in set B

| Case | Scenario | Expected |
|---|---|---|
| B01 / B02 | Reverse charge §13b with / without note | pass / `VAT_MISMATCH` |
| B03 / B04 | §19 small business with / without note | pass / `VAT_MISMATCH` |
| B05 / B06 | Intra-EU supply correct / buyer VAT ID missing | pass / `VAT_MISMATCH` |
| B07 | Hotel, 7% room + 19% breakfast and parking | pass |
| B08 | Small-amount invoice ≤ €250, no number, no VAT ID | pass (OPEN-04) |
| B09 | USD vendor | `FOREIGN_CURRENCY` |
| B10 / B11 | Wrong gross / VAT calculated at the wrong rate | `TOTAL_MISMATCH` |
| B12 | VAT off by €0.01, inside the tolerance | pass |
| B13 | Invoice number missing (> €250) | `MISSING_FIELD` |
| B14 / B15 | IBAN checksum wrong / valid IBAN changed vs master | `INVALID_IBAN` / `IBAN_CHANGED` |
| B16 / B17 | Credit note as XML (UBL CreditNote 381) / as PDF | `CREDIT_NOTE` |
| B18a / B18b | Same file in two emails | pass / `DUPLICATE` |
| B19a / B19b | Same invoice as XML and as a PDF copy | pass / `POSSIBLE_DUPLICATE` |
| B21 / B22 / B23 | Corrupt PDF / malformed XML / image-only scan | `UNSUPPORTED_FORMAT` |
| B24 | Email with only a JPG photo | no row, Gmail label `no-invoice` |
| B25a / B25b | Two invoices in one email | two rows, both pass |
| B26 / B27 / B28 | New supplier: VIES valid / invalid / no VAT ID | `NEW_SUPPLIER` (+ `VAT_ID_INVALID`) |
| B29–B32 | Gross €9,999.99 / €10,000.00 / €49,999.99 / €50,000.00 | 1 / 2 / 2 / 3 approval levels (BR-11) |
| B33 | High value with Skonto | 3 levels, priority subject |
| B34 / B35 | Skonto already lost / deadline within 3 working days | `skonto_lost_on_receipt` / faster reminder |
| B36 | No due date and no payment terms | due = invoice date + 30, `due_date_assumed` |
| B37 | Two errors on one invoice | both codes reported (US-EXC-01) |

**Not a file:** re-running the workflow on an already processed email must create nothing (US-INT-02, NFR-01). Tested by deliberate re-runs.

## Realism choices worth knowing

- PDFs use German formats (`1.234,56 €`, `15.10.2026`) and three different label layouts; the US vendor uses `MM/DD/YYYY` and `$`. The LLM has to normalise them.
- XRechnung files follow XRechnung 3.0 in UBL syntax, including the German Skonto notation `#SKONTO#TAGE=10#PROZENT=2.00#`. They have **not yet** been checked with the official KoSIT validator (roadmap).
- IBANs pass the ISO 13616 mod-97 check unless a case is meant to fail it.

## Regenerate

```
pip install -r generator/requirements.txt
python generator/generate_test_data.py --base-date 2026-10-20 --out .
```

Same seed and base date produce the same files and hashes.
