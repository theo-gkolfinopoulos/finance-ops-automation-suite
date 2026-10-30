# Decisions Log

> Why the project is built the way it is. Each entry records the decision, the alternatives considered and the reason. New decisions are appended; a changed decision gets a new entry that references the one it replaces.
> BA documents: [docs/ba/](ba/)

## Open questions

IDs never change. A closed question stays in the table and points to the decision that closed it.

| ID | Question | Options | Decide by | Status |
|---|---|---|---|---|
| OPEN-01 | LLM provider for PDF extraction | Claude Haiku via API, or Gemini free tier | Start of Week 2 | **Closed** → D-28 |
| OPEN-02 | Public URL for approval buttons and Telegram webhooks | ngrok free static domain, or Cloudflare Tunnel | Week 4 | Open |
| OPEN-03 | How synthetic VAT IDs are checked against VIES (the VIES test service only accepts fixed test numbers) | Map each test VAT ID to a VIES test number in `TEST` mode; or stub the VIES response from `ground_truth.csv` | Week 4 | Open |
| OPEN-04 | Reason codes when a key field is legitimately absent or null: invoice number and VAT on small-amount invoices (BR-14), IBAN on non-EU invoices, invoice number genuinely missing (`MISSING_FIELD` vs `LOW_CONFIDENCE`) | Apply BR-14 and the currency rule before the null check, and raise only `MISSING_FIELD` for mandatory fields; or always raise both | Week 3 (validation build) | Open |

## Scope and context

| ID | Date | Decision | Alternatives considered | Rationale | Ref |
|---|---|---|---|---|---|
| D-01 | 2026-10-13 | Domain: finance operations (accounts payable) | RevOps, customer support automation | Builds on prior invoice and approval automation experience; the German B2B e-invoicing mandate gives a timely, concrete problem; fewer comparable portfolio projects | 01 |
| D-02 | 2026-10-13 | Fictional company: Berlin climate-tech installer (Sonnenkiez GmbH) | Grocery delivery startup | Many German VAT edge cases (§13b, §19, intra-EU, mixed rates), high invoice values that make approvals and Skonto matter | 01 |
| D-03 | 2026-10-13 | Synthetic data only | Anonymised real invoices | No personal or company data anywhere in the project | — |

## Platform and setup

| ID | Date | Decision | Alternatives considered | Rationale | Ref |
|---|---|---|---|---|---|
| D-04 | 2026-10-13 | n8n Community Edition, self-hosted in Docker | npm install, n8n Cloud | Reproducible, isolated, production-like; free and not time-limited | `docker-compose.yml` |
| D-05 | 2026-10-13 | Pin the n8n image version | `latest` tag | Reproducible builds; upgrades are deliberate | `docker-compose.yml` |
| D-06 | 2026-10-13 | Bind n8n to `127.0.0.1`, no firewall exceptions | Expose on the local network | Minimal attack surface; public webhooks later through a tunnel (OPEN-02) | `docker-compose.yml` |
| D-07 | 2026-10-13 | Secrets in a git-ignored `.env`; `.env.example` committed | Credentials in compose file or workflows | No credential ever reaches GitHub | `.env.example` |
| D-08 | 2026-10-13 | Do not use n8n's built-in AI Assistant | Use it for building | Paid feature and sends workflow data to a third party | — |
| D-28 | 2026-10-13 | Gemini free tier for PDF extraction (closes OPEN-01) | Claude Haiku via the Anthropic API | Zero cost, as required by the project constraints: a Claude chat subscription does not include API access, which is billed separately. Native n8n node, no code. Free tiers may use inputs to improve the provider's products; acceptable only because all data is synthetic (D-03). Optional Gemini vs Claude comparison on the same test set in Week 7 | 05 US-INT-04 |
| D-29 | 2026-10-15 | Dedicated demo Google account (`finops.theo.demo@gmail.com`); all people simulated with Gmail plus addresses | Personal account; one account per persona | OAuth access to Gmail covers the whole inbox, so the automation must only ever see synthetic data; one inbox can play AP, approvers and suppliers | 09 §5.6 |
| D-37 | 2026-10-16 | Google OAuth app published to production (unverified), with homepage and privacy policy on public Notion pages owned by the demo account | Testing mode with weekly re-authentication | Testing-mode refresh tokens expire after 7 days, which would silently stop intake and the Gmail-based alerts; acceptable because only the demo account with synthetic data uses the app (D-29) | 09 §5.6 |
| D-38 | 2026-10-16 | PDF extraction model pinned to `gemini-3.5-flash-lite` (free tier: 15 RPM, 500 RPD) | `gemini-3.1-flash-lite` (same limits, older); `gemini-3.6-flash` / `gemini-3.8-flash` (5 RPM, 20 RPD); `-latest` aliases; preview models | The 20/day limit of the Flash models cannot cover development plus evaluation; a pinned stable version keeps the Week 7 accuracy measurement reproducible; the accuracy risk of a Lite model is measured against the ≥95% target, with 3.6 Flash as comparison. Refines D-28 | 05 US-INT-04, NFR-07 |
| D-39 | 2026-10-16 | `test-data/` mounted read-only into the n8n container at `/home/node/.n8n-files/test-data` | Upload test files to Google Drive | Regenerated test data (date-sensitive Skonto cases) is visible to n8n immediately, with no manual sync; read-only mount means the automation cannot alter its own test data; no API quota used for reading | `docker-compose.yml` |
| D-40 | 2026-10-16 | Workflow naming: `FinOps – <Module> – <Purpose>`; helper tools `FinOps – Tool – <Purpose>`; nodes named by what they do (e.g. `Filter emails to send`) | Default n8n names | Workflows group together in the list and read as a system; node names make executions and error alerts understandable | NFR-08 |

## Process and solution design

| ID | Date | Decision | Alternatives considered | Rationale | Ref |
|---|---|---|---|---|---|
| D-09 | 2026-10-13 | Parse XRechnung XML deterministically; use an LLM only for PDFs | LLM for all formats | Deterministic is cheaper, faster and exact for structured data | 04 |
| D-10 | 2026-10-13 | v1 parses XRechnung in UBL syntax; CII is a *Should* | Both syntaxes in v1 | Halves the mapping effort; both are valid EN 16931 syntaxes | 05 |
| D-11 | 2026-10-13 | ZUGFeRD treated as PDF in v1 | Extract the embedded XML | Extraction needs code; listed on the roadmap | 04 |
| D-12 | 2026-10-13 | Credit notes and scans without text go to AP as exceptions in v1 | Process them automatically | Low volume, high risk of wrong handling; keeps v1 focused | 05 |
| D-13 | 2026-10-13 | `LOW_CONFIDENCE` raised by deterministic signals (missing field, schema failure, arithmetic checks), not by a model self-score | Ask the LLM for a confidence score | Self-reported LLM confidence is poorly calibrated | 05 US-INT-04 |
| D-14 | 2026-10-13 | Two duplicate levels: exact file → automatic `DUPLICATE`; same supplier + invoice number → `POSSIBLE_DUPLICATE` for a human | Block all matches automatically | Automatic blocking only when certain; a corrected invoice can legitimately reuse a number | 05 US-INT-02, US-VAL-03 |
| D-15 | 2026-10-13 | New suppliers always go to AP once (`NEW_SUPPLIER`), after the VIES check | Let verified new suppliers flow straight through | No default cost centre yet, so no budget owner can be derived | 05 US-SUP-02 |
| D-16 | 2026-10-13 | Changed IBAN on a known supplier is never updated automatically; release needs a written justification | Update master data from the invoice | Changed bank details are a common invoice-fraud pattern | 05 US-SUP-01 |
| D-17 | 2026-10-13 | Approval thresholds use "≥ €10,000" and "≥ €50,000" | "Above" wording in the text of 04 | The to-be BPMN gateways and Mara's persona use "≥"; the BPMN is the source of truth for routing | 05 BR-11 |
| D-18 | 2026-10-13 | Escalation notifies the Head of Finance but does not transfer approval authority | Reassign the approval | Keeps segregation of duties | 05 US-APR-03 |
| D-19 | 2026-10-13 | Thresholds and approver addresses live in a configuration sheet | Hard-coded in workflows | Policy changes without editing workflows | 05 US-APR-01 |
| D-20 | 2026-10-13 | Corrections only through a pre-filled n8n Form; every changed field logged | Edit the register sheet directly | Direct edits would be invisible to the workflow ("never silently change data") | 05 US-EXC-02 |
| D-21 | 2026-10-13 | No re-validation after correction in v1 (known limitation) | Loop corrected invoices back to validation | Keeps the to-be BPMN unchanged; mitigated by the change log and mandatory justification; v2 roadmap item | 05 §7 |
| D-22 | 2026-10-13 | Telegram assistant is read-only; numbers are calculated by the workflow, never by the LLM | Let the agent calculate | Financial figures must match the register exactly | 05 US-AST-02 |
| D-42 | 2026-10-16 | Intake order: fingerprint → idempotency check → save to Drive only if the file is new | Save to Drive first, then fingerprint (order of to-be steps 1–2 and US-INT-01) | Saving first would upload a second copy to Drive on every re-run or duplicate; checking first keeps Drive and the register in step. Refines the step order only; 04 and US-INT-01 stay unchanged | 04 steps 1–2, 09 §4 |
| D-43 | 2026-10-23 | Drive layout `Invoices/YYYY-MM`, month folder found first and created only if missing; stored file named `<invoice_id>_<original name>` | One flat folder; create the month folder on every run; keep the original file name only | Drive allows duplicate folder names, so find-or-create avoids a new folder per run; the month comes from `received_at`, so a retry after midnight files into the right month; the `invoice_id` prefix links each file to its register row and avoids clashes between suppliers' file names | 05 US-INT-01, 09 §4 |
| D-45 | 2026-10-30 | Emails with no PDF or XML attachment get the Gmail label `no-invoice`: no register row, no Drive upload, no audit-log entry. Attachments are filtered by MIME type, with the file extension as fallback, before fingerprinting | Log a `NO_INVOICE` event in `audit_log`; let format detection reject non-invoice files later | No invoice means no `invoice_id` and no status change to log; the label is the trace and is harmless on re-run. Filtering before fingerprinting keeps signature logos out of Drive, the register and the AP exception queue | 05 US-INT-01, 09 §5.5 |
| D-46 | 2026-10-30 | Format detection and parsing run in a separate sub-workflow `FinOps – Intake – Parse invoice`, called with `invoice_id` only. It reads the register row, downloads the stored file from Drive, and parses only invoices still in `RECEIVED`; an unknown `invoice_id` stops with an error | Continue in the capture workflow; pass the file binary from the caller | Keeps each workflow small (NFR-08); any invoice stuck in `RECEIVED` can be re-run by ID alone (watchdog in US-MON-01, manual retry); a re-run on an already parsed invoice is skipped, so no repeated LLM calls (NFR-01); parsing always runs on the stored original | 04 step 3, 05 US-MON-01, NFR-01, NFR-08 |
| D-47 | 2026-10-30 | A truncated or malformed XML is caught by two signals: the error output of `Parse XML`, and an `XML parsed?` check on an empty result (`Parse XML` has Always Output Data ON). Both lead to `UNSUPPORTED_FORMAT` | Rely on the error output only; validate the XML in a Code node | The edge-case test with B22 (truncated XRechnung) showed that n8n's XML node returns no item and no error, so the invoice stayed in `RECEIVED` silently. The empty-result check closes the gap with native nodes; the stuck invoice was then recovered by re-running the parse sub-workflow with its ID (D-46) | 05 US-INT-03, D-32 |
| D-48 | 2026-10-30 | A PDF whose trimmed text is shorter than `min_pdf_text_chars` (config sheet, value 50) is treated as an image-only scan → `UNSUPPORTED_FORMAT`. A PDF that cannot be opened goes to the same reason through the error output of `Extract PDF text` | OCR before extraction; send every PDF to the LLM and let it fail; hard-coded threshold | v1 routes scans to AP (D-12) and the free stack has no OCR; sending scans to Gemini would spend free-tier quota on files it cannot read; a real invoice has hundreds of characters and a scan close to zero, so 50 leaves a wide margin; the threshold lives in the config sheet (D-19) | 05 §1, D-12, D-19 |
| D-49 | 2026-10-30 | The capture workflow calls the parse sub-workflow once per new file (inside its existing per-file loop) with Wait For Sub-Workflow Completion OFF | Wait for completion; a separate scheduled workflow that picks up `RECEIVED` invoices | Capture succeeds on its own once the file is stored and registered; a slow or failed parse cannot mark capture as failed; files from one email are parsed in parallel. Trade-off: parse failures do not show in the capture execution; covered by the parse workflow's own error workflow (Week 6) and the `RECEIVED` watchdog (US-MON-01). "Run once for each item" is deprecated in n8n 2.43.4, so the call uses "Run once with all items" inside the loop (one item per call) | D-46, 05 US-MON-01, NFR-06 |

## Measurement and business case

| ID | Date | Decision | Alternatives considered | Rationale | Ref |
|---|---|---|---|---|---|
| D-23 | 2026-10-13 | Straight-through target ≥ 60% | Higher target | Under-promise; correctly flagged exceptions are good outcomes, not failures | 04 |
| D-24 | 2026-10-13 | Measure straight-through rate on a realistic invoice mix and exception detection on an edge-case set, separately | One combined test set | An edge-case-heavy set would understate straight-through; a realistic set would under-test the rules | 04 |
| D-25 | 2026-10-13 | ROI uses a fully loaded cost of €45/h; labour saving framed as capacity; payback reported instead of ROI % | Salary only; headcount reduction; ROI % | More realistic; matches the goal of scaling without hiring; ROI % is misleading with a small build cost | 06 |
| D-26 | 2026-10-13 | Build-vs-buy recommends the build as proof of value and a likely buy for the production AP core | Argue for building everything | Honest comparison: cost is similar, a vendor covers DATEV and audit-proof archiving | 07 |
| D-27 | 2026-10-13 | Power Platform version documented as a mapping, not built | Build both | Shows transferability without doubling the build effort | 08 |

## Data model

| ID | Date | Decision | Alternatives considered | Rationale | Ref |
|---|---|---|---|---|---|
| D-30 | 2026-10-15 | Google Sheets as data store, six tables, including separate `approvals` and `cost_centres` tables | Postgres or Airtable; approval-level columns on `invoices`; approver emails in workflows | Free, visible to reviewers, native n8n node, feeds Looker Studio. One row per approval request lets the reminder workflow find overdue requests with a single filter. Limits (no transactions, no locking) documented; production would use Postgres or Dataverse | 09 |
| D-31 | 2026-10-15 | Deterministic IDs derived from the file hash; no counters | Sequential invoice numbers | A counter in Sheets breaks when two executions run at once; a hash-based ID makes retries update the same row (idempotency, NFR-01) | 09 §4 |
| D-32 | 2026-10-15 | Unreadable files go `RECEIVED → EXCEPTION` with `UNSUPPORTED_FORMAT`, not `ERROR` | `ERROR`, as the 04 status table implies | `ERROR` is for technical failures a retry can fix; a corrupt file needs a person. Refines 04 without editing it | 09 §7 R-1 |
| D-33 | 2026-10-15 | Re-run of the same email → silent skip; same file in a different email → own row with status `DUPLICATE` | Discard duplicate files without a row | Matches US-INT-02, and makes "duplicates caught" measurable in the evaluation | 09 §4, R-2 |
| D-34 | 2026-10-15 | Credit note amounts stored negative | Store as shown and derive the sign from `document_type` | "How much do we owe?" becomes a plain sum in the assistant and dashboard | 09 §3, R-3 |
| D-44 | 2026-10-23 | Writes to `invoices` are upserts (Append or update) keyed on `invoice_id`; `audit_log` stays plain append | Plain append everywhere | A retry or a failed idempotency check then updates the same row instead of creating a second one (defence in depth, shown when a lookup bug was caught by the re-run test); the audit log must keep every event, so it is never updated | 09 §4, §6, NFR-01 |

## Test data

| ID | Date | Decision | Alternatives considered | Rationale | Ref |
|---|---|---|---|---|---|
| D-35 | 2026-10-15 | Test invoices produced by a seeded generator script kept in the repo, with `ground_truth.csv` and `email_plan.csv`; 60 realistic-mix + 38 edge-case files | Hand-made invoices; one combined set | Reproducible from a seed and a base date; ground truth makes the Week 7 accuracy table measurable; two sets as in D-24. The script is test tooling, not part of the automation | `test-data/README.md` |
| D-36 | 2026-10-15 | Invoices are sent to the plus address `+invoices`; the intake trigger listens only to it | Trigger on the whole inbox | Approval and exception emails land in the same demo inbox and must never be read as invoices | 09 §5.6 |
| D-41 | 2026-10-16 | Intake trigger filter `to:finops.theo.demo+invoices@gmail.com` | `deliveredto:` (stricter) | The demo account sends test invoices to itself, and self-sent emails carry no plus address in Delivered-To, so `deliveredto:` finds nothing. Safe because every system email goes to another plus address. With external suppliers in production, `deliveredto:` would be the stricter choice. Refines D-36 | 09 §5.6 |
