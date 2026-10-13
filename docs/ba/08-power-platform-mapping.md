# n8n → Power Platform Mapping

> Shows how the Finance Ops Automation Suite would be built on Microsoft Power Platform. Nothing here is built; the purpose is to show that the design (status model, business rules, approvals, error handling) is **tool-independent**, and to make the trade-offs between the two platforms explicit.
> Builds on [04-to-be-process.md](04-to-be-process.md), [05-requirements-user-stories.md](05-requirements-user-stories.md) and [07-build-vs-buy.md](07-build-vs-buy.md) (option C).

## 1. Architecture at a glance

| Layer | This project (n8n) | Power Platform equivalent |
|---|---|---|
| Orchestration | n8n workflows and sub-workflows | Power Automate cloud flows and child flows, in a solution |
| Invoice inbox | Gmail | Office 365 Outlook (shared mailbox) |
| File storage | Google Drive | SharePoint document library |
| AP register, supplier master, audit log | Google Sheets | **Dataverse** tables |
| PDF extraction | LLM with fixed JSON schema | **AI Builder** prebuilt invoice processing model, or an AI Builder prompt with JSON output |
| Approvals | Email with Approve / Reject buttons (Send and Wait) | **Approvals** connector (Outlook actionable messages, Teams, mobile app) |
| Exception correction | n8n Form (pre-filled) | Model-driven or canvas Power App on Dataverse |
| Finance assistant | Telegram bot with AI agent | Copilot Studio agent in Teams |
| Dashboard | Looker Studio | Power BI |
| Secrets and configuration | n8n credentials, config sheet | Connection references, environment variables (Azure Key Vault for secrets) |
| Deployment and versioning | Exported workflow JSON in GitHub | Solutions (unmanaged → managed), Power Platform pipelines or Git integration |

## 2. Component mapping by module

### Module 1: Invoice intake and validation

| Step (to-be) | n8n | Power Automate | Note |
|---|---|---|---|
| 1. New invoice email | Gmail Trigger | *When a new email arrives in a shared mailbox (V2)* | |
| 1. Save attachment | Google Drive: Upload | SharePoint: *Create file* | |
| 1. Fingerprint file | Crypto node (SHA-256) | No native hash action | Use a Dataverse **alternate key** on message ID + attachment ID instead, or a small Azure Function if a content hash is required |
| 2. Skip already processed | Sheets lookup + If | Dataverse alternate key | Stronger in Power Platform: uniqueness is enforced by the database, not by a lookup step |
| 3. Detect format | Switch on MIME type / extension | *Switch* on file extension | |
| 4a. Parse XRechnung | XML node (XML → JSON) + Edit Fields | `xml()` and `xpath()` expressions in *Compose* | XPath reads the UBL fields directly, still no AI |
| 4b. Extract PDF fields | LLM node with structured output | AI Builder invoice processing model | See section 4 on confidence scores |
| 5. Business rules | If / Switch / Edit Fields | *Condition*, *Switch*, expressions | Rule thresholds in environment variables |
| 5. IBAN checksum (mod 97) | Small Code node | No native action | Chunked mod-97 in expressions (clumsy), a Dataverse low-code plug-in (Power Fx), or an Azure Function |
| 6. VIES check | HTTP Request | HTTP action or custom connector | **Premium** |
| 7. Set status + reason codes | Sheets: Update row | Dataverse: *Update a row* (choice column for status) | |

### Module 2: Exceptions and approvals

| Step (to-be) | n8n | Power Automate | Note |
|---|---|---|---|
| 8. Exception email to AP | Gmail: Send | Outlook: *Send an email (V2)* | |
| 8. Correct and release | n8n Form, pre-filled | Model-driven app form on the invoice table | Dataverse auditing records old and new values automatically |
| 9. Approval chain by amount | Switch on amount, config sheet | *Switch* or conditions, thresholds in environment variables | |
| 10. Approval request | Send and Wait for Response (Approve / Reject) | *Start and wait for an approval* | Sequential levels = one approval action per level |
| 11. Reminder and escalation | Wait node + timers | Approval action **timeout** + *Configure run after: has timed out* → reminder / escalation branch | Working-day logic needs extra expressions in both platforms |
| 12. Record decision | Sheets: Append (audit log) | Dataverse: *Add a new row* (audit table); approval history is also kept by the Approvals service | |
| 13. Ready for payment | Sheets view sorted by Skonto deadline | Dataverse view sorted by Skonto deadline | |

### Modules 4–6: Assistant, monitoring, dashboard

| Capability | n8n | Power Platform | Note |
|---|---|---|---|
| Ask "what is pending?" | Telegram Trigger + AI Agent with tools | Copilot Studio agent with flows as actions | Same principle: the agent chooses the query, the flow calculates the numbers |
| Error handling | Error Trigger workflow | *Scope* blocks as Try / Catch / Finally with *Configure run after*; `result()` for the error details | |
| Retries | Node setting "Retry on fail" | Action **retry policy** (exponential by default) | |
| Weekly KPI report | Schedule Trigger + Sheets + Gmail | *Recurrence* trigger + Dataverse + Outlook | |
| Run history | Executions list | Flow run history, Power Automate analytics | |
| Dashboard | Looker Studio on Sheets | Power BI on Dataverse | |

## 3. Where each platform is stronger

| Power Platform is stronger | n8n is stronger |
|---|---|
| Uniqueness and data integrity enforced in Dataverse (alternate keys, choice columns, relationships) | Free and self-hosted; no per-user licensing |
| Field-level audit history built into Dataverse | Fits a Google Workspace company with no migration |
| Approvals are native and work in Outlook, Teams and the mobile app with no public webhook or tunnel | Code-light escape hatch (Code node) for small gaps such as hashing or mod-97 |
| Enterprise ALM: solutions, environments, managed deployments, DLP policies | Full control over the LLM: provider, prompt, schema and cost |
| Governance and identity through Entra ID | Workflow JSON is portable and easy to version in Git |

## 4. Design choices that would change on Power Platform

| Topic | In this project | On Power Platform | Why |
|---|---|---|---|
| Extraction confidence | `LOW_CONFIDENCE` from deterministic signals; no model self-score (05, US-INT-04) | Use the **per-field confidence scores** returned by the AI Builder invoice model, with a threshold | A trained extraction model returns confidence scores designed for this purpose, unlike a general LLM's self-assessment |
| Idempotency | Fingerprint lookup in Sheets | Dataverse alternate key | Enforced by the data layer |
| Correction audit | Old/new values written by the workflow | Dataverse auditing | Built in |
| Re-validation after correction | Not in v1 (known limitation in 05) | A flow triggered *when a row is modified* can re-run the rules with little extra effort | The platform makes the v2 roadmap item cheaper |
| Public URL for approvals | Tunnel needed (open item) | Not needed | Approvals are cloud-native |

## 5. Licensing notes

No prices are given, because Microsoft licensing changes frequently and depends on the agreement. The relevant points for a cost estimate:
- **Standard** connectors (Office 365 Outlook, SharePoint, Approvals) are included with many Microsoft 365 plans.
- **Premium** features used by this design: Dataverse, the HTTP action and custom connectors (VIES). These require Power Automate Premium (per user) or Process (per flow) licensing.
- **AI Builder** consumes capacity (credits); invoice volume determines how much is needed.
- **Copilot Studio** is licensed separately.

For Sonnenkiez, these costs come on top of a Microsoft 365 migration, which is why option C is not recommended in 07.
