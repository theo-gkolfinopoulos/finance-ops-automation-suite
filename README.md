# Finance Ops Automation Suite

**An end-to-end accounts payable automation built in n8n for the German B2B e-invoicing mandate (XRechnung / EN 16931).**
Built for the fictional Berlin company Sonnenkiez GmbH. All data is synthetic.

An invoice arrives by email. It is parsed, validated and routed with no manual step:
- **XRechnung XML** is parsed deterministically. PDFs go through an LLM with a fixed schema.
- **14 business rules** are checked, and new suppliers are verified against **EU VIES**.
- **Clean invoices** go to amount-based approvals with one-tap buttons, reminders and escalation.
- **Everything else** goes to AP with all the reasons in plain English.

A Telegram assistant answers questions over the data. Error handling, a watchdog, a weekly KPI email and a dashboard cover operations.

> **For reviewers (2 minutes)**
> - **What:** accounts payable from inbox to "ready for payment", built around German e-invoicing rules.
> - **Measured:** 99/99 invoices routed correctly, 75 % straight-through, 99.4 % PDF key-field accuracy, median 27 s, €0 AI cost.
> - **Where to look:** [See it in action](#see-it-in-action) (five 15-second clips) · [Under the hood](#under-the-hood-the-workflows-in-n8n) (the workflows in n8n) · [Results](#results-measured-not-estimated) · [Decisions log](docs/decisions-log.md) · [How this was built](#how-this-was-built) (AI-assisted business analysis and delivery)
>
> **Live:** [dashboard](https://datastudio.google.com/reporting/fbc3b9cd-89b6-4311-baec-1e9f132dc33c) (synthetic data) · [case study on Notion](https://mature-zenith-26f.notion.site/Automating-accounts-payable-for-Germany-s-e-invoicing-mandate-430bd00b801e80c48aebda6cfb8f6a6e)

**Kurzfassung auf Deutsch.** Dieses Projekt automatisiert die Eingangsrechnungen eines fiktiven Berliner Unternehmens, passend zur E-Rechnungspflicht (XRechnung, EN 16931). Rechnungen kommen per E-Mail an, werden ausgelesen, nach 14 Regeln geprüft und zur Freigabe geschickt. Problemfälle gehen mit einer klaren Begründung an die Buchhaltung. In einem Test mit 98 E-Mails wurden alle Rechnungen richtig zugeordnet. Die Analyse habe ich mit KI erstellt und die Lösung mit einem KI-Agenten gebaut; die Entscheidungen und die Prüfung lagen bei mir.

## See it in action

Recorded on the running system with synthetic data. Each clip loops in about 10–17 seconds.

### 1. An invoice arrives and is processed end to end
Email → capture → Gemini extraction → 14 rules → approval request, in about a minute, with no manual step.

![Invoice intake](docs/media/01-intake.gif)

### 2. An exception goes to AP and is resolved with a justification
The IBAN fails the check digits and differs from the supplier master data. AP corrects it in a pre-filled form, and every change lands in the audit log.

![Exception handling](docs/media/02-exception.gif)

### 3. The budget owner approves from the email
Amount-based routing (below €10,000: one level). One click, an optional comment, and the invoice is ready for payment.

![Approval](docs/media/03-approval.gif)

### 4. The Head of Finance asks the Telegram assistant
Answers come from the live data through read-only tools. Asked to approve an invoice, the assistant refuses.

![Telegram assistant](docs/media/04-telegram.gif)

### 5. The dashboard shows where invoices wait, and why
Data Studio on top of the same Google Sheets.

![Dashboard](docs/media/05-dashboard.gif)

## Results (measured, not estimated)

Evaluation on 98 synthetic emails (99 attachments) through the live pipeline, against a generated ground truth. Full method and every mismatch: [docs/evaluation-results.md](docs/evaluation-results.md).

| Measure | Target | Result |
|---|---|---|
| Correct routing (approval / exception / duplicate) | – | **99 / 99** |
| Exceptions detected with the right reason codes | – | **34 / 34** |
| Straight-through rate, realistic mix (Set A) | ≥ 60 % | **75 %** |
| Key-field accuracy, PDF extraction (LLM) | ≥ 95 % | **99.4 %** (510 / 513) |
| Field accuracy, XRechnung (no LLM) | – | **100 %** (578 / 578) |
| Time from email to final status | ≈ 3 min | **median 27 s** |
| LLM cost | ≤ €5 / month | **€0** (Gemini free tier, ≈ 960 tokens per PDF) |

The run found two real bugs (an intra-EU VAT rule checked in the wrong order and a boolean type error in the reminders). Both were fixed and re-tested: [D-74, D-75](docs/decisions-log.md). The results are on synthetic layouts; real supplier PDFs will score lower (see limitations).

## The business problem

Sonnenkiez receives ~600 supplier invoices a month: ~40 % e-invoices, ~55 % PDFs, ~5 % scans. Today AP keys them in by hand:
- ≈ 17 min per invoice and ≈ 170 h a month.
- About 6 working days to approval.
- Only ~40 % of early-payment discounts (Skonto) captured.

Analysis, requirements and business case: [docs/ba/](docs/ba/)

| Document | What it answers |
|---|---|
| [01 Company profile](docs/ba/01-company-profile.md) · [02 Personas](docs/ba/02-personas.md) | Who has the problem |
| [03 As-is](docs/ba/03-as-is-process.md) · [04 To-be](docs/ba/04-to-be-process.md) + BPMN diagrams | How the process changes |
| [05 Requirements and user stories](docs/ba/05-requirements-user-stories.md) | What must be true (BR-01…BR-14, acceptance criteria) |
| [06 ROI](docs/ba/06-roi.md) · [07 Build vs buy](docs/ba/07-build-vs-buy.md) | Whether it is worth it, and whether to build it |
| [08 Power Platform mapping](docs/ba/08-power-platform-mapping.md) | How the same design maps to Power Automate, Dataverse and AI Builder |
| [09 Data model](docs/ba/09-data-model.md) | Tables, status model, IDs, idempotency |

## Architecture

![Architecture](docs/media/architecture.png)

Every step writes its status change to the register and the append-only audit log in Google Sheets. Every workflow names `Handle errors` as its error workflow.

**Design principles**
- **AI only where it adds value.** XML is parsed exactly. The LLM only copies printed values from PDFs, and every derived value (VAT treatment, due date, Skonto, credit note sign) is calculated by deterministic nodes ([D-09](docs/decisions-log.md), D-54).
- **Idempotent.** The invoice ID comes from the file hash and register writes are upserts. A re-run never creates a second row or a second email (D-31, D-44, D-59).
- **Every state is visible.** A status field and an append-only audit log record every change, decision, email and error (D-30, D-67).
- **Humans decide, the system routes.** No invoice is approved or released without a person. Changed bank details are never accepted automatically (D-16).

## Modules

| # | Module | Workflows | What it does | Key decisions |
|---|---|---|---|---|
| 1 | **Intake** | `Capture invoices`, `Parse invoice`, `Validate invoice` | Gmail trigger, file hash and duplicate check, Drive storage, format detection, UBL parsing, Gemini extraction with a response schema, 14 rules (totals, VAT cases §13b / §19 / intra-EU, mandatory fields, IBAN mod-97, duplicates, approval tiers) | D-09, D-31, D-46…D-57, D-63 |
| 2 | **Exceptions and approvals** | `Notify AP`, `Correct invoice`, `Request approval`, `Record decision`, `Remind and escalate` | One email per exception with all reasons and a pre-filled correction form. 1–3 approval levels by amount, Approve / Reject forms, reminders, escalation, Skonto priority | D-59, D-61, D-64, D-65, D-77 |
| 3 | **Supplier validation** | `Check VAT ID (VIES)` | New suppliers are checked against the EU VIES REST API (test service for synthetic IDs) and the result is logged | D-15, D-62 |
| 4 | **Finance assistant** | `Answer Telegram questions` | AI agent (Gemini) with read-only Sheets tools: open invoices, exceptions, single invoice status, totals. Sender allowlist | D-22, D-72 |
| 5 | **Monitoring** | `Handle errors`, `Watchdog stuck invoices`, `Weekly KPI report` | Central error workflow (finds the affected invoice, sets `ERROR`, alerts), hourly watchdog for silent stalls, Monday KPI email | D-67, D-68, D-69 |
| 6 | **Dashboard** | Data Studio (Looker Studio) | KPIs, status mix, exceptions by reason, approvals, audit events, live on the sheets | D-70 |
| 7 | **Evaluation** | `Tool – Send test invoices`, generator | 98 synthetic emails with ground truth, paced sending, field-level scoring | D-35, D-73 |

All workflows are in [workflows/](workflows/), named `FinOps – <Module> – <Purpose>` (D-40), with sticky notes that explain each section. The decisions behind every choice, with the alternatives considered, are in the [decisions log](docs/decisions-log.md) (80 entries).

## Under the hood: the workflows in n8n

Screenshots of the production workflows, taken from the running n8n instance. Each numbered sticky note explains one section and links it to its user story (US-…) or decision (D-…). Click an image for full size; the JSON is in [workflows/](workflows/).

**Capture invoices.** Gmail trigger, one item per attachment, SHA-256 fingerprint, then the idempotency check: a new file, a re-run of the same email (silent skip) or the same file from another email (duplicate).

![Capture invoices workflow](docs/media/workflows/01-capture-invoices.png)

**Parse invoice.** XRechnung XML is mapped with native nodes and no AI. PDFs go to Gemini with a response schema. Corrupt, image-only or unknown files get a plain-English reason and go to AP.

![Parse invoice workflow](docs/media/workflows/02-parse-invoice.png)

**Validate invoice.** Look-ups run once, every business rule runs (nothing stops at the first failure), a new supplier is checked against EU VIES, and the result goes either to AP or to approval.

![Validate invoice workflow](docs/media/workflows/03-validate-invoice.png)

**Request approval.** A guard makes a repeated call harmless, the approver comes from the amount and the cost centre, and the email carries Approve and Reject links.

![Request approval workflow](docs/media/workflows/04-request-approval.png)

**Handle errors.** The error workflow of every other workflow: it finds the affected invoice, sets `ERROR` only for invoices still in flight, writes the audit row before the alert email, and has no error workflow of its own.

![Handle errors workflow](docs/media/workflows/05-handle-errors.png)

## Tech stack (all free, nothing time-limited)

| Layer | Tool |
|---|---|
| Orchestration | n8n Community Edition 2.43.4, self-hosted in Docker |
| Inbox, storage, data | Gmail, Google Drive, Google Sheets (dedicated demo account, D-29) |
| LLM | Google Gemini `gemini-3.5-flash-lite`, free tier (D-28, D-38) |
| VAT check | EU VIES REST API |
| Public webhooks | ngrok free static domain, with a path allowlist that keeps the editor and API private (D-71) |
| Chat | Telegram Bot API |
| Dashboard | Data Studio (formerly Looker Studio) |
| Docs | Markdown, BPMN (bpmn.io) |

## Run it yourself

1. Clone the repo and copy `.env.example` to `.env`. Fill in:
   - `N8N_ENCRYPTION_KEY`: any long random string.
   - Your own ngrok auth token and static domain.
2. `docker compose up -d`, then open `http://localhost:5678`.
3. Create a Google Sheet with the tabs from [09 Data model](docs/ba/09-data-model.md). Load `test-data/suppliers_seed.csv` into `suppliers`, and fill `cost_centres` and `config`. Set `n8n_base_url` and `correction_form_url` in `config` to your tunnel domain, so that the links in the emails work outside the laptop (D-77).
4. Import the workflows from `workflows/`. In each one, select your own credentials, sheet and Drive folder:
   - Gmail, Drive, Sheets
   - Gemini API key
   - n8n API key
   - Telegram bot (and put your chat ID in `telegram_allowed_chat_ids`)
5. Publish the error workflow first, then the others (D-58).
6. Send test invoices with `FinOps – Tool – Send test invoices` (one per minute, D-63).

The exported JSON contains no secrets, only credential names and the IDs of the demo sheet and folder.

## Known limitations

- **Data store.** Google Sheets has no transactions or locking. The pipeline runs one invoice at a time to stay under the API quota (60 reads per minute), so it handles about 2 invoices per minute (D-60, D-63). Production: a database and a queue.
- **Where it runs.** On a laptop: nothing runs while it is off, and that includes the tunnel.
- **Evaluation.**
  - Synthetic invoices from one generator, one run, 57 PDFs.
  - Real supplier layouts will score lower.
  - Known misses: US `MM/DD` dates, and payment terms on PDF credit notes.
- **Formats.** UBL only: CII and prefixed UBL roots go to AP. ZUGFeRD is treated as PDF. Scans have no OCR and go to AP (D-10, D-11, D-12, D-48).
- **Corrections.** A corrected invoice is not re-validated (D-21).
- **Approvals.**
  - The link is the only credential.
  - One person could hold two levels.
  - Working days ignore public holidays (D-64, D-65).
- **Form confirmation pages.** On the free ngrok plan, the page after "Confirm approval" or "Submit decision" keeps loading: its status check is answered by ngrok's browser warning. The decision itself is saved and logged (D-78).
- **Errors.** Retries are fixed (3 × 2 s), not exponential. An invoice in `ERROR` needs a manual status reset before retry. A Sheets quota error can also hit the error workflow (D-67, D-75).
- **Assistant.** Totals are still added up by the model, it takes 20–50 s per answer, and it reads the whole sheet. A Gemini overload (HTTP 503) gives the user a short apology and an ops alert, not an answer (D-72).
- **Not yet done.** The test XRechnung files are not validated with the KoSIT validator, and there is no multi-rate XRechnung in the test data.

## v2 roadmap

1. Postgres or Dataverse instead of Sheets, with a queue: transactions, parallel processing, real uniqueness constraints.
2. Exponential backoff in the error workflow and on Sheets nodes (NFR-03).
3. Extraction: supplier-country date handling, a date sanity check, OCR for scans, ZUGFeRD embedded XML, CII syntax.
4. Re-validation after a correction. Supplier emails in master data for correction requests.
5. Assistant: an aggregation tool so that totals are calculated by the workflow (D-22 fully), plus query tools on a database.
6. KPI history (weekly snapshots) for trends on the dashboard.
7. Evaluation with a second model and with real-looking scanned layouts.
8. A tunnel without a browser warning page (Cloudflare Tunnel on an own domain, or a paid ngrok plan), so that form confirmation pages load (D-78).

## How this was built

AI-assisted business analysis and delivery. This project is also a test of how I want to work as an AI-enabled business analyst and automation specialist: I own the problem, the analysis and the decisions; AI is my drafting partner for the analysis and my co-builder for the automation.

| Area | My part | AI agent's part (Claude) |
|---|---|---|
| Problem and scope | Chose the domain, the company and the personas; set the targets (≥ 60 % straight-through, ≥ 95 % key-field accuracy) | Acted as a sparring partner on scope and options |
| Business analysis ([docs/ba](docs/ba/)) | Framed, reviewed, corrected and approved the whole pack: personas, as-is and to-be BPMN, 14 business rules, user stories with acceptance criteria, ROI, build vs buy, data model | Drafted each document and cross-checked rules, stories and diagrams against each other |
| Design | Approved, changed or rejected every entry in the [decisions log](docs/decisions-log.md), usually after comparing the options it lists | Proposed options with trade-offs |
| Build | Set up Docker, n8n, the Google accounts and the Gemini key, and built the first intake steps myself in n8n with step-by-step guidance. Directed and reviewed everything after that | From December, built and ran the remaining workflows in my n8n instance through the browser and the n8n REST API |
| Test and acceptance | Defined the evaluation method and decided which results to accept, fix or document as limits | Generated the synthetic invoices and ground truth, ran the 98-email evaluation and scored it |
| Security | Created and entered every credential; the agent never saw a key or password | – |

What this shows in practice:
- **Business analysis with AI.** AI made the analysis pack fast to draft; the judgement in it (scope, targets, rules, trade-offs, what not to build) is mine and is traceable in the decisions log.
- **Verification over trust.** The agent's work went through the same evaluation as everything else, and it caught real defects (D-74, D-75). Recording the demo found two more, which are fixed or documented (D-77, D-78).
- **Decisions stay human.** Where the agent's shortcut would have bent a rule (for example re-sending an exception email just to record a demo, D-59), the rule won.
- **Transferable.** The same requirements and decisions map to Power Automate and Dataverse ([08](docs/ba/08-power-platform-mapping.md)).

## Repository

```
docs/                   decisions log, evaluation results
docs/ba/                business analysis pack 01–09 and BPMN diagrams
docs/media/             demo GIFs and architecture diagram used in this README
docs/media/workflows/   screenshots of the main n8n workflows
workflows/              exported n8n workflows (no credentials)
test-data/              synthetic invoices, ground truth, email plan, generator
ngrok/                  tunnel traffic policy
docker-compose.yml      n8n + ngrok
```

---
Portfolio project by a Business Analyst with a Power Platform background (PL-200, PL-300), using AI for the analysis and an AI agent as co-builder ([how](#how-this-was-built)). [08](docs/ba/08-power-platform-mapping.md) shows how the same design maps to Power Automate.
