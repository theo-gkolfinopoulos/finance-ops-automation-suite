# Build vs Buy

> Fictional company: Sonnenkiez GmbH. Builds on [05-requirements-user-stories.md](05-requirements-user-stories.md) and [06-roi.md](06-roi.md).
> Vendor information comes from public listings, checked in October 2026, and may be out of date. Capabilities marked *not verified* were not confirmed from public sources and would be checked in a vendor demo.

## Summary

Cost does **not** decide this: over three years, building and buying cost roughly the same. The decision depends on **compliance coverage** (DATEV export, audit-proof archive) and **who carries the maintenance risk**.

**Recommendation for Sonnenkiez:**
1. **Now:** build on n8n as a low-cost **proof of value**. It quantifies the process, turns the requirements into tested rules and produces a labelled test set.
2. **Before scaling to production:** run a short vendor evaluation of AP tools (e.g. Candis), using the requirements in 05 as selection criteria and the Week 7 test set to benchmark each vendor's extraction accuracy.
3. **Likely outcome:** buy the AP core if a vendor covers the Must requirements, and keep n8n only for logic the vendor does not cover (e.g. IBAN fraud check, Telegram assistant, KPI reporting).

Automation is not the goal; a reliable, compliant AP process is.

## 1. Options

| | Option | Description |
|---|---|---|
| A | **Build on n8n** | This project: self-hosted n8n, Google Workspace, LLM for PDFs |
| B | **Buy an AP SaaS** | A German accounts-payable tool. Benchmark: **Candis** (Berlin, AP and invoice approval, DATEV integration) |
| C | **Build on Power Platform** | Same design in Power Automate, AI Builder and Dataverse or SharePoint |
| D | **Hybrid** | SaaS for the AP core, n8n for the gaps |

## 2. Comparison

| Criterion | A: n8n build | B: AP SaaS (Candis) | C: Power Platform |
|---|---|---|---|
| E-invoice and PDF capture | Strong (XML parsed deterministically, LLM for PDF) | Strong (automatic import, OCR, e-invoices) | Strong (AI Builder) |
| Multi-level approval on mobile | Strong (email buttons) | Strong (app approvals, substitution rules) | Strong (Approvals, Teams) |
| German VAT checks with reason codes (§13b, §19, intra-EU) | Strong (explicit business rules, see BR-03 to BR-06) | *Not verified* | Strong (same rules, rebuilt) |
| IBAN-change fraud check, VIES on new suppliers | Strong | *Not verified* | Strong |
| DATEV export | **Weak** (out of scope v1) | **Strong** (DATEV interfaces) | Weak (custom) |
| Audit-proof archive (GoBD) | **Weak** (Google Drive is not a revision-safe archive; v1 relies on the existing hand-over to the tax advisor) | **Strong** (audit-proof document archive) | Partial (SharePoint retention, needs configuration) |
| Payment file (SEPA XML) | Weak (out of scope) | Strong (Plus plan and above) | Weak (custom) |
| Custom reporting, Telegram assistant | Strong | Partial (built-in reports only) | Strong (Power BI, Copilot Studio) |
| Fit with current tools (Google Workspace) | Strong | Strong (email-based intake) | **Weak** (needs Microsoft 365) |
| Time to value | ~8 weeks | Weeks (vendor onboarding included) | ~8 weeks |
| Maintenance and bus-factor risk | **Weak** (depends on one builder) | Strong (vendor support) | Partial (needs Power Platform skills in-house) |
| Vendor lock-in, data control | Strong (self-hosted, exportable) | Partial | Partial |

## 3. Three-year cost

| | A: n8n build | B: AP SaaS (Candis) | C: Power Platform |
|---|---|---|---|
| One-off | €7,200 (build, from 06) | Onboarding included in listed plans; internal setup time not counted | Similar build effort to A |
| Recurring | €2,580 per year (from 06) | From €369 (Basis) or €549 (Plus) per month, listed prices; scales with document volume | Microsoft 365 plus Power Platform licences per user, premium features (HTTP, AI Builder) at extra cost |
| **3-year total** | **≈ €15,000** | **≈ €13,000 (Basis) to €20,000 (Plus), likely more at 600 invoices/month** | Not estimated: would require a licensing quote and a Microsoft 365 migration |

Listed Candis prices are "from" prices excluding VAT and depend on document volume. A real quote for ~600 invoices per month is needed.

## 4. When each option is right

| Choose… | …if |
|---|---|
| **A: Build (n8n)** | The company needs logic no vendor covers, has someone to maintain it, wants full data control, or needs a fast, cheap proof of value before procurement |
| **B: Buy** | DATEV export and an audit-proof archive are required now, the team prefers vendor support, and a vendor covers the Must requirements in 05 |
| **C: Power Platform** | The company already runs on Microsoft 365 and has Power Platform skills in-house. Not the case at Sonnenkiez |
| **D: Hybrid** | A vendor covers the AP core but misses specific controls (e.g. IBAN change, VIES) or reporting needs, and offers an API or webhooks to connect n8n |

## 5. Why the build still makes sense here

Even if Sonnenkiez later buys an AP tool, the build is not wasted:

| Build output | Reuse in a vendor decision |
|---|---|
| Requirements and business rules (05) | Selection criteria and demo script for vendors |
| Labelled test set with edge cases (Week 7) | Benchmark for each vendor's extraction accuracy on the same invoices |
| Measured straight-through rate and touch time | Realistic baseline to check vendor claims |
| ROI model (06) | Same model, re-run with vendor pricing |

The proof of value (€7,200 one-off) costs about as much as one year of a SaaS plan at listed entry prices (≈ €4,400 to €6,600 per year) and reduces the risk of committing to the wrong tool for several years.

## 6. Note on Power Platform (option C)

The design in this project transfers directly to Power Automate; the mapping is documented in `08-power-platform-mapping.md`. For Sonnenkiez, option C is not recommended only because the company runs on Google Workspace: it would add a Microsoft 365 migration and per-user licensing to an otherwise similar build.
