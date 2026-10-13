# Requirements and User Stories

> Fictional company: Sonnenkiez GmbH. Derived from [04-to-be-process.md](04-to-be-process.md) and the design implications in [02-personas.md](02-personas.md).
> Every story traces back to a to-be step and forward to a KPI, so each rule built in n8n has a business reason and a way to be tested.

## At a glance

22 user stories (18 Must, 4 Should), 14 business rules, 10 non-functional requirements.

| ID | Story | Persona | Priority |
|---|---|---|---|
| US-INT-01 | Automatic capture of invoice attachments | Sabine | Must |
| US-INT-02 | No double processing | Sabine | Must |
| US-INT-03 | Format detection and XRechnung parsing without AI | Sabine | Must (UBL) / Should (CII) |
| US-INT-04 | PDF extraction with an LLM | Sabine | Must |
| US-VAL-01 | Completeness and arithmetic checks | Sabine | Must |
| US-VAL-02 | VAT treatment checks (German rules) | Mara | Must |
| US-VAL-03 | Possible duplicates | Sabine | Must |
| US-VAL-04 | Due date and Skonto deadline | Sabine | Must |
| US-SUP-01 | Changed bank details (fraud check) | Mara | Must |
| US-SUP-02 | New supplier verification (EU VIES) | Mara | Must |
| US-EXC-01 | Exception notification with all reasons | Sabine | Must |
| US-EXC-02 | Correct and release, or reject (pre-filled form) | Sabine | Must |
| US-APR-01 | Approval chain by amount | Mara | Must |
| US-APR-02 | One-tap approval on the phone | Jonas | Must |
| US-APR-03 | Reminders and escalation | Sabine | Must / Should (Skonto rule) |
| US-APR-04 | Approval audit trail | Mara | Must |
| US-APR-05 | Ready-for-payment queue | Sabine | Must |
| US-AST-01 | "What is pending?" in Telegram | Mara | Should |
| US-AST-02 | Spend questions in Telegram | Mara | Should |
| US-MON-01 | Error handling and alerts | Sabine | Must |
| US-MON-02 | Weekly KPI report | Mara | Should |
| US-MON-03 | Live dashboard | Mara | Should |

## How to read this document

| Element | Convention |
|---|---|
| Story ID | `US-<MODULE>-<nn>`: INT intake, VAL validation, SUP supplier, EXC exceptions, APR approval, AST assistant, MON monitoring |
| Business rule ID | `BR-<nn>`, defined once in [section 4](#4-business-rules) and referenced by stories |
| Priority (MoSCoW) | **Must** = the process does not work without it. **Should** = planned for this build, but the core process works without it. **Could** = only if time allows. |
| Acceptance criteria | Given / When / Then. Each criterion is a test case for the evaluation phase (Week 7). |
| Trace | To-be step number and the status transition the story produces |

## 1. Scope (v1)

**In scope:** invoice capture from the `invoices@` mailbox, XRechnung parsing, PDF extraction with an LLM, rule validation, supplier checks (master data and EU VIES), exception handling, multi-level approval with reminders and escalation, Telegram assistant (read-only), monitoring, weekly KPI report, dashboard.

**Out of scope (v1), see roadmap in 04:**
- Payment execution, DATEV export, purchase order matching.
- Reading the embedded XML in ZUGFeRD PDFs (treated as PDF).
- XRechnung in **CII** syntax (v1 parses **UBL**; CII is a *Should*, see US-INT-03).
- Scans and photos without a text layer: routed to AP as `UNSUPPORTED_FORMAT` (≈5% of volume, counted against straight-through).
- Credit notes: recognised and routed to AP as `CREDIT_NOTE`, not processed automatically.
- German public holidays in working-day calculations (Mon–Fri only).

## 2. Key invoice fields

These nine fields define the **≥95% field-level accuracy** KPI for PDF extraction.

| Field | Example | Notes |
|---|---|---|
| `supplier_name` | Elektro Großhandel Nord GmbH | |
| `supplier_vat_id` | DE123456789 | May be empty for §19 small businesses (tax number instead) |
| `invoice_number` | RE-2026-0412 | |
| `invoice_date` | 2026-10-05 | ISO format |
| `currency` | EUR | ISO 4217 |
| `net_total` | 12,400.00 | Sum over all VAT rates |
| `vat_total` | 2,356.00 | Sum over all VAT rates |
| `gross_total` | 14,756.00 | |
| `iban` | DE89 3704 0044 0532 0130 00 | Stored without spaces |

Additional fields captured but not part of the accuracy KPI: VAT breakdown per rate, due date, payment terms, Skonto rate and days, VAT notes (reverse charge, §19, intra-EU), buyer reference.

## 3. User stories

### Module 1: Invoice intake

#### US-INT-01 Automatic capture
**As** Sabine, **I want** invoice attachments sent to `invoices@` to be saved and registered automatically, **so that** I no longer download, rename and file them by hand.
*Priority: Must · Trace: to-be step 1 · → `RECEIVED`*

- **Given** an email with one or more PDF or XML attachments, **when** it arrives, **then** each attachment is saved to Drive in a `YYYY-MM` folder and gets its own register row with status `RECEIVED`, a SHA-256 file fingerprint, the Gmail message ID and the received timestamp.
- **Given** an email with two invoices attached, **when** it is processed, **then** two independent rows are created.
- **Given** an email with no PDF or XML attachment, **when** it arrives, **then** no row is created and the email is labelled `no-invoice` for AP to review.
- The original file in Drive is never modified.

#### US-INT-02 No double processing
**As** Sabine, **I want** a re-sent email or a re-run workflow never to create a second record, **so that** nobody can pay the same invoice twice.
*Priority: Must · Trace: to-be step 2 · → `DUPLICATE`*

- **Given** a Gmail message that was already processed, **when** the workflow runs on it again, **then** nothing new is created and no email is sent (silent skip, logged).
- **Given** a file whose fingerprint already exists, received in a **different** email, **when** it is captured, **then** a row is created with status `DUPLICATE` and a reference to the original invoice, and it goes no further.
- Business duplicates (same invoice, different file) are handled in US-VAL-03.

#### US-INT-03 Format detection and XRechnung parsing without AI
**As** Sabine, **I want** XRechnung files to be read directly into the register, **so that** I no longer open them in a viewer and retype them.
*Priority: Must (UBL) / Should (CII) · Trace: to-be steps 3, 4a · → `PARSED` or `EXCEPTION`*

- **Given** a valid XRechnung UBL file, **when** it is processed, **then** all key fields are filled, `extraction_method = XML`, no LLM is called, and status becomes `PARSED`.
- **Given** a PDF, **when** it is processed, **then** it is passed to US-INT-04.
- **Given** a corrupt file, an unknown type or an image without text, **when** it is processed, **then** status becomes `EXCEPTION` with `UNSUPPORTED_FORMAT`.
- **Given** an XML with invoice type code 381 (credit note) or a negative gross total, **then** status becomes `EXCEPTION` with `CREDIT_NOTE`.
- *Should:* XRechnung in CII syntax is parsed with the same result.

#### US-INT-04 PDF extraction with an LLM
**As** Sabine, **I want** the key fields of PDF invoices extracted automatically into a fixed structure, **so that** I only check flagged cases instead of typing every invoice.
*Priority: Must · Trace: to-be step 4b · → `PARSED` or `EXCEPTION`*

- **Given** a text-based PDF, **when** it is processed, **then** the LLM returns JSON that matches the fixed schema, `extraction_method = LLM`, the model name is stored, and status becomes `PARSED`.
- The model is instructed to return `null` for any field it cannot find, **never to guess**.
- **Given** a key field returned as `null`, **then** status becomes `EXCEPTION` with `LOW_CONFIDENCE` naming the field.
- **Given** a response that does not match the schema, **when** one retry also fails, **then** status becomes `EXCEPTION` with `LOW_CONFIDENCE`.
- Design note: the extraction "reports low confidence" (04) by returning a key field as `null` or failing the schema. We deliberately do **not** ask the model for a numeric confidence score, because self-reported LLM confidence is poorly calibrated; wrong-but-plausible values are caught by the arithmetic checks in US-VAL-01 instead.

### Module 1b: Validation

#### US-VAL-01 Completeness and arithmetic
**As** Sabine, **I want** missing fields and wrong totals caught on arrival, **so that** errors are not discovered weeks later by the tax advisor.
*Priority: Must · Trace: to-be step 5 · Rules: BR-01, BR-02, BR-07, BR-08, BR-14*

- **Given** an invoice missing a mandatory field (BR-01), **then** `MISSING_FIELD` with the field name.
- **Given** net + VAT ≠ gross beyond the tolerance (BR-02), **then** `TOTAL_MISMATCH` showing expected and actual values.
- **Given** an IBAN that fails format or checksum (BR-08), **then** `INVALID_IBAN`.
- **Given** a currency other than EUR (BR-07), **then** `FOREIGN_CURRENCY`.
- **Given** a gross total ≤ €250, **then** the reduced mandatory field set applies (BR-14) and the invoice is not flagged for fields that small invoices may omit.

#### US-VAL-02 VAT treatment
**As** Mara, **I want** every invoice's VAT treatment checked against German rules, **so that** we never deduct VAT wrongly or reject a legally correct invoice.
*Priority: Must · Trace: to-be step 5 · Rules: BR-03 to BR-06*

- **Given** a hotel invoice with 7% (room) and 19% (breakfast), **then** it passes and both rates are stored.
- **Given** a subcontractor invoice with 0% VAT **and** a reverse-charge note, **then** it passes with `vat_treatment = REVERSE_CHARGE_13B`.
- **Given** 0% VAT and **no** legal note, **then** `VAT_MISMATCH`.
- **Given** a §19 small-business invoice with the required note, **then** it passes with `vat_treatment = SMALL_BUSINESS_19` (must not be flagged).
- **Given** an intra-EU supply missing the buyer's VAT ID or the note, **then** `VAT_MISMATCH`.

#### US-VAL-03 Possible duplicates
**As** Sabine, **I want** to be warned when an invoice looks like one we already have, **so that** an original plus a forwarded photo or a reminder is not paid twice.
*Priority: Must · Trace: to-be step 5 · Rule: BR-10*

- **Given** an invoice with the same supplier and invoice number as an existing record, but a different file, **then** `EXCEPTION` with `POSSIBLE_DUPLICATE` and a link to the earlier record.
- Exact file duplicates are blocked automatically (US-INT-02). Business duplicates go to a human, because they may be legitimate (e.g. a corrected invoice).

#### US-VAL-04 Due date and Skonto
**As** Sabine, **I want** the due date and Skonto deadline calculated for every invoice, **so that** large invoices are paid in time to take the discount.
*Priority: Must · Trace: to-be step 5 · Rules: BR-12, BR-13*

- **Given** payment terms "2% Skonto within 10 days", **then** `skonto_deadline` = invoice date + 10 days and `skonto_amount` = 2% of gross are stored.
- **Given** no due date and no payment terms, **then** due date = invoice date + 30 days and `due_date_assumed = true`.
- **Given** a Skonto deadline that has already passed on receipt, **then** the invoice is processed normally and `skonto_lost_on_receipt = true` is stored (feeds the KPI report).

### Module 3: Supplier validation

#### US-SUP-01 Changed bank details
**As** Mara, **I want** any invoice whose IBAN differs from the supplier master to be stopped, **so that** we are protected against invoice fraud.
*Priority: Must · Trace: to-be step 6 · Rule: BR-09*

- **Given** a known supplier (matched by VAT ID, otherwise by exact name) and an IBAN different from the master data, **then** `EXCEPTION` with `IBAN_CHANGED` showing both IBANs.
- The system **never** updates the master IBAN automatically. Only AP can release, with a mandatory note on how the change was verified (US-EXC-02).

#### US-SUP-02 New supplier verification
**As** Mara, **I want** every new supplier's VAT ID checked against EU VIES before their first invoice is approved, **so that** we only pay verified businesses.
*Priority: Must · Trace: to-be step 6 · → `EXCEPTION` (`NEW_SUPPLIER`)*

- **Given** a supplier not in the master data with a VAT ID, **when** the invoice is validated, **then** VIES is queried and the result, returned name and timestamp are logged.
- **Given** VIES confirms the VAT ID, **then** `EXCEPTION` with `NEW_SUPPLIER` and the VIES result attached, so AP can complete the master data (default cost centre) once.
- **Given** VIES rejects the VAT ID, **then** `NEW_SUPPLIER` and `VAT_ID_INVALID`.
- **Given** no VAT ID (e.g. §19 small business or non-EU vendor), **then** `NEW_SUPPLIER` with `vies_result = NOT_CHECKED`.
- **Given** VIES is unavailable, **then** the check is retried (see NFR-03). An invoice from a new supplier **never** reaches approval without a VIES result or an AP decision.
- Why new suppliers always go to AP: the budget owner is derived from the supplier's default cost centre, which a new supplier does not yet have. This is a one-time touch per supplier (≈5% of invoices).

### Module 1c: Exception handling

#### US-EXC-01 Exception notification
**As** Sabine, **I want** to receive only the invoices that need a decision, with all reasons listed, **so that** I can resolve each one without investigating.
*Priority: Must · Trace: to-be steps 7, 8*

- **Given** an invoice that fails one or more checks, **then** **all** failing reason codes are attached (not only the first) with a plain-English explanation each.
- **Given** an invoice in `EXCEPTION`, **then** Sabine receives one email with supplier, amount, reasons, a link to the file and a link to the correction form for that invoice (US-EXC-02).
- **Given** an invoice that passes all checks, **then** Sabine receives nothing.

#### US-EXC-02 Correct and release, or reject
**As** Sabine, **I want** to correct an invoice in a form and release it, or reject it with a correction request to the supplier, **so that** exceptions are closed quickly and every change is traceable.
*Priority: Must · Trace: to-be step 8 · → `VALIDATED` or `REJECTED`*

- **Given** Sabine opens the correction link, **then** a form shows the reason codes and all key fields **pre-filled** with the current values.
- **Given** she changes one or more fields and releases the invoice, **then** status becomes `VALIDATED` and the invoice continues to the approval chain, as in the to-be BPMN.
- **Given** a release, **then** every changed field is written to the audit log with old value, new value, actor and timestamp. Data is never changed outside the form, so no change is silent.
- **Given** `IBAN_CHANGED` or `POSSIBLE_DUPLICATE`, **then** release requires a mandatory free-text justification (e.g. "IBAN change confirmed by phone with supplier, 2026-10-14").
- **Given** Sabine rejects, **then** status becomes `REJECTED` and the supplier receives a correction request listing the reasons in plain language.

### Module 2: Approval workflow

#### US-APR-01 Approval chain by amount
**As** Mara, **I want** each invoice routed to the right approvers based on amount and cost centre, **so that** the approval policy is applied consistently, not "as documented, inconsistently applied".
*Priority: Must · Trace: to-be step 9 · Rule: BR-11 · → `PENDING_APPROVAL`*

- **Given** a validated invoice, **then** the chain is set from the gross amount in EUR using the exact boundaries in BR-11, and the budget owner from the supplier's default cost centre.
- **Given** a chain with more than one level, **then** levels run **sequentially**: level 2 is asked only after level 1 approves.
- **Given** any approver rejects, **then** status becomes `REJECTED`, the chain stops, and AP and the supplier are informed with the approver's reason.
- Thresholds and approver emails are read from a configuration sheet, not hard-coded, so Mara can change policy without editing a workflow.

#### US-APR-02 One-tap approval on the phone
**As** Jonas, **I want** to approve or reject from my phone in one tap, with the key facts in the email, **so that** I don't have to open attachments or a laptop on site.
*Priority: Must · Trace: to-be step 10*

- **Given** an approval request, **then** the email shows supplier, invoice number, gross amount, cost centre, due date, Skonto deadline and a link to the PDF, plus **Approve** and **Reject** buttons.
- **Given** an invoice with a Skonto deadline, **then** the subject line is marked `[PRIORITY – Skonto until DD.MM.]`.
- **Given** Jonas taps Reject, **then** he must enter a short reason.
- The email is readable on a phone without downloading anything.

#### US-APR-03 Reminders and escalation
**As** Sabine, **I want** the system to chase approvers for me, **so that** I no longer keep a mental list of who hasn't answered.
*Priority: Must (base rule) / Should (Skonto rule) · Trace: to-be step 11*

- **Given** no response after 1 working day, **then** the approver receives one reminder.
- **Given** no response after 2 working days, **then** the Head of Finance receives an escalation notice (if the Head of Finance is the waiting approver, the notice goes to the AP lead). The approval stays with the original approver.
- *Should:* **Given** a Skonto deadline within 3 working days, **then** the first reminder is sent after 4 working hours.
- Every reminder and escalation is written to the audit log.

#### US-APR-04 Approval audit trail
**As** Mara, **I want** every approval decision recorded with who, when and what, **so that** we are audit-ready without relying on Slack or email threads.
*Priority: Must · Trace: to-be step 12*

- **Given** any approval decision, **then** the audit log stores invoice ID, approval level, approver email, decision, reason (if rejected) and timestamp.
- **Given** an invoice in `APPROVED`, **then** the log contains one approval entry for every level its amount requires (100% completeness, checked in the KPI report).

#### US-APR-05 Ready-for-payment queue
**As** Sabine, **I want** approved invoices listed in payment priority order, **so that** I prepare the twice-weekly payment run in minutes and never miss a Skonto deadline.
*Priority: Must · Trace: to-be step 13 · → `READY_FOR_PAYMENT`*

- **Given** all required approvals, **then** status moves `APPROVED` → `READY_FOR_PAYMENT`.
- The payment view is sorted by Skonto deadline first, then due date, and shows the Skonto amount to be gained.

### Module 4: Finance assistant (Telegram)

#### US-AST-01 What is pending?
**As** Mara, **I want** to ask in Telegram which invoices are pending, **so that** I get status without asking Sabine.
*Priority: Should · Trace: to-be step 14*

- **Given** the question "what is pending?", **then** the answer lists the count and total of invoices per open status, the oldest pending approval and who it is waiting for.
- Every answer states the data basis (e.g. "Based on 14 invoices with status PENDING_APPROVAL as of 14 Oct 2026, 09:12").

#### US-AST-02 Spend questions
**As** Mara, **I want** to ask how much we paid a supplier in a period, **so that** I can answer spend questions in seconds.
*Priority: Should · Trace: to-be step 14*

- **Given** "how much did we pay supplier X in September?", **then** the total matches the register **exactly**: the LLM chooses the filters, but the sum is calculated by a deterministic workflow step, never by the model.
- **Given** an ambiguous supplier name, **then** the assistant asks which supplier is meant instead of guessing.
- The assistant is **read-only**, answers only whitelisted Telegram user IDs, and ignores everyone else.

### Module 5–6: Monitoring, reporting, dashboard

#### US-MON-01 Error handling and alerts
**As** Sabine, **I want** to be alerted when a workflow fails, **so that** no invoice disappears silently.
*Priority: Must · Trace: to-be step 15 · → `ERROR`*

- **Given** a technical failure on an invoice, **then** status becomes `ERROR` and an alert names the workflow, node, invoice ID and error message.
- **Given** a transient failure (timeout, rate limit, VIES unavailable), **then** the step is retried before `ERROR` is set (NFR-03).
- **Given** an invoice stuck in `RECEIVED` or `PARSED` for more than 1 hour, **then** a watchdog alert is sent.

#### US-MON-02 Weekly KPI report
**As** Mara, **I want** a KPI email every Monday morning, **so that** I see process performance without asking anyone.
*Priority: Should · Trace: to-be step 15*

- **Given** Monday 08:00 Europe/Berlin, **then** an email reports for the previous week: invoices received, straight-through rate, exceptions by reason code, average cycle time, Skonto captured vs lost (€), approvals pending longer than 2 working days, technical errors.

#### US-MON-03 Live dashboard
**As** Mara, **I want** a live dashboard of open liabilities and bottlenecks, **so that** I can answer "how much do we owe right now?" myself.
*Priority: Should · Trace: persona design implication (Mara)*

- The dashboard shows open liabilities by status, due-date ageing, pending approvals by approver, exceptions by reason and the KPI trend, refreshed from the register.

## 4. Business rules

| ID | Rule | On failure |
|---|---|---|
| BR-01 | Mandatory fields (simplified from §14 UStG): supplier name, supplier VAT ID **or** tax number, invoice number, invoice date, currency, net total, VAT amount **or** a VAT exemption note, gross total | `MISSING_FIELD` |
| BR-02 | Σ net per rate + Σ VAT = gross, and VAT per rate = net × rate, each within ±€0.02 (rounding tolerance) | `TOTAL_MISMATCH` |
| BR-03 | Domestic VAT rates allowed: 19%, 7%, or both on one invoice | `VAT_MISMATCH` |
| BR-04 | 0% VAT is valid only with a legal note: reverse charge §13b ("Steuerschuldnerschaft des Leistungsempfängers"), §19 small business, or intra-EU supply | `VAT_MISMATCH` |
| BR-05 | §19 small-business invoices: no VAT and the §19 note present → valid | (pass) |
| BR-06 | Intra-EU supply: supplier VAT ID with a non-DE EU prefix, buyer VAT ID on the invoice, no German VAT, note present | `VAT_MISMATCH` |
| BR-07 | Currency must be EUR for straight-through processing | `FOREIGN_CURRENCY` |
| BR-08 | IBAN passes country-length check and ISO 13616 mod-97 checksum | `INVALID_IBAN` |
| BR-09 | Known supplier: invoice IBAN = master data IBAN | `IBAN_CHANGED` |
| BR-10 | No other record with the same supplier + invoice number | `POSSIBLE_DUPLICATE` |
| BR-11 | Approval tiers on gross EUR, matching the gateways in the to-be BPMN: < €10,000.00 → budget owner; ≥ €10,000.00 → + Head of Finance; ≥ €50,000.00 → + CEO | (routing) |
| BR-12 | Due date: from invoice; else invoice date + payment-term days; else invoice date + 30 days with `due_date_assumed = true` | (calculated) |
| BR-13 | Skonto deadline = invoice date + Skonto days; Skonto amount = rate × gross | (calculated) |
| BR-14 | Small-amount invoice (gross ≤ €250, §33 UStDV): VAT ID / tax number, invoice number and separate VAT amount not required; VAT rate still required | (relaxes BR-01) |

**Reason codes in addition to the examples in 04:** `POSSIBLE_DUPLICATE`, `NEW_SUPPLIER`, `CREDIT_NOTE`. All of them lead to the "No" branch of the *All checks passed?* gateway in the to-be BPMN. An invoice can carry several reason codes at once.

## 5. Non-functional requirements

| ID | Requirement | Acceptance criterion |
|---|---|---|
| NFR-01 | **Idempotency** | Re-running any workflow on the same input creates no new rows, emails or approval requests (tested by deliberate re-runs). |
| NFR-02 | **Audit log** | Every status change is appended (never edited) with timestamp, invoice ID, from-status, to-status, actor (system or person) and reason. 100% coverage. |
| NFR-03 | **Error handling** | Every workflow has an error workflow attached. External calls (LLM, VIES, Google APIs) retry 3 times with increasing wait before `ERROR`. |
| NFR-04 | **Security** | No credentials in exported workflow JSON or on GitHub. n8n bound to localhost. Telegram assistant restricted to whitelisted user IDs. |
| NFR-05 | **Data** | Synthetic data only. The LLM receives only the invoice document and the extraction prompt. Original files are never modified. |
| NFR-06 | **Timeliness** | A clean invoice reaches the approver within 10 minutes of arrival. |
| NFR-07 | **Cost** | LLM spend capped by a provider-side monthly limit (≤ $5); cost per invoice logged. |
| NFR-08 | **Maintainability** | Consistent naming, a sticky note per section, sub-workflows per module, thresholds and addresses in a configuration sheet. |
| NFR-09 | **Explainability** | Every `EXCEPTION` has at least one reason code and a plain-English message. |
| NFR-10 | **Working days** | Mon–Fri, Europe/Berlin. Public holidays are a known v1 limitation. |

## 6. KPI traceability

| KPI (target) | Delivered by |
|---|---|
| AP touch time ≈ 3 min | US-INT-01, US-INT-03, US-INT-04, US-EXC-01, US-APR-03, US-APR-05 |
| Straight-through rate ≥ 60% | US-INT-03, US-INT-04, US-VAL-01–04, US-SUP-01 |
| PDF key-field accuracy ≥ 95% | US-INT-04 (measured on the 9 key fields in section 2) |
| Cycle time ≤ 2 working days | US-APR-01, US-APR-02, US-APR-03 |
| Skonto capture ≥ 90% | US-VAL-04, US-APR-02 (priority flag), US-APR-03 (Skonto rule), US-APR-05 |
| New suppliers verified 100% | US-SUP-02 |
| Approval audit trail 100% | US-APR-04, NFR-02 |
| Exact duplicates caught 100% | US-INT-02, NFR-01 |

## 7. Assumptions and decisions taken in this document

| Topic | Decision | Why |
|---|---|---|
| New suppliers | Always routed to AP once (`NEW_SUPPLIER`), as a failed check at the *All checks passed?* gateway | No default cost centre yet, so no budget owner can be derived; one-time touch per supplier |
| Duplicates | Exact file → status `DUPLICATE` at intake; same supplier + number found during validation → `EXCEPTION` with `POSSIBLE_DUPLICATE` | Automatic blocking is safe only when it is certain; a corrected invoice can legitimately reuse a number. Matches the BPMN, where duplicates are part of *Validate business rules* |
| Approval boundaries | "≥" at €10,000 and €50,000 | Matches the BPMN gateways and Mara's persona ("from €10,000 upwards") |
| LLM confidence | Missing field or schema failure, not a model self-score | Self-reported LLM confidence is poorly calibrated |
| XRechnung syntax | UBL first, CII as Should | Halves mapping effort for v1; both are valid EN 16931 syntaxes |
| Escalation | Notifies, does not transfer authority | Keeps segregation of duties; the approver of record stays the same |
| Assistant arithmetic | Sums computed in the workflow, never by the LLM | Financial numbers must match the register exactly |
| Corrections | Made only through a pre-filled n8n Form, every changed field logged | Prevents silent edits in the register (Sabine's persona: "never silently change data") |
| Re-validation after correction | **Not in v1.** A released invoice goes straight to approval, as in the to-be BPMN | Known limitation: a typing error during correction is not re-checked. Mitigated by the change log and the mandatory justification for sensitive codes. Roadmap v2: loop corrected invoices back to *Validate business rules* |
