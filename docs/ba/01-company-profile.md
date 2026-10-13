# Company Profile: Sonnenkiez GmbH

> **Fictional company.** Created for this portfolio project. All names, numbers and data are synthetic. Any resemblance to a real company is coincidental.

## Snapshot

| | |
|---|---|
| **Business** | Climate-tech: residential solar (PV), battery storage and heat pumps, sold online and installed end-to-end |
| **Founded** | 2020, Berlin |
| **Employees** | ~200 (70 HQ: sales, planning, operations, tech, finance; ~130 in-house installation crews) |
| **Partners** | ~60 active subcontractors (roofers, electricians, plumbers), mostly small craft businesses |
| **Volume** | ~1,800 installations per year across Berlin and Brandenburg |
| **Revenue (2025)** | ~€45M |
| **Legal form** | GmbH, standard VAT-registered German company |

## Finance team (AP-relevant)

| Role | Involvement in invoice process |
|---|---|
| Head of Finance | Owns the process; second approver above €10,000 |
| Senior Accountant (AP lead) | Receives, checks and records all invoices; chases approvals; prepares payment runs |
| AP Accountant | Data entry, filing, supplier master data |
| CEO | Third approver above €50,000 |
| Budget owners (Procurement, Installation Ops, Marketing, Tech, People) | First approver for invoices in their cost centre |
| External tax advisor (*Steuerberater*) | Monthly bookkeeping in DATEV from the documents Finance provides |

## Invoice landscape (incoming, accounts payable)

| Metric | Assumption |
|---|---|
| Volume | ~600 supplier invoices / month |
| Format mix | ~40% structured e-invoices (XRechnung / ZUGFeRD), ~55% PDF, ~5% scans or photos of paper invoices |
| Currencies | ~94% EUR, ~6% USD (non-EU hardware and software vendors) |
| Value range | from €30 (tools, parking) to €180,000 (bulk orders of solar modules) |
| Payment terms | Typically 14–30 days; wholesalers often offer **2% Skonto** for payment within 10–14 days |
| Channel | Shared mailbox `invoices@sonnenkiez.example`, plus invoices forwarded by employees |

## Supplier categories

| Category | Typical format | VAT treatment | Why it matters |
|---|---|---|---|
| Electrical wholesalers (modules, inverters, cables) | XRechnung / ZUGFeRD | 19% | High value, Skonto, frequent |
| Heat pump manufacturer in another EU country | PDF | No German VAT: intra-EU supply, both VAT IDs on invoice | VAT ID must be valid (VIES) |
| Non-EU hardware and software vendors | PDF, USD | No German VAT (import VAT via customs / reverse charge) | Foreign currency |
| Construction subcontractors (roofers, electricians) | PDF, sometimes photos | Often **reverse charge** (§13b UStG): no VAT on invoice, mandatory note | Frequent errors, many new suppliers |
| Small craft businesses under the small-business rule | PDF | No VAT, mandatory note (§19 UStG) | Must not be flagged as an error |
| Scaffolding and equipment rental | PDF / XRechnung | 19% | Recurring |
| Fleet (vans, leasing, fuel) | XRechnung | 19% | Recurring monthly |
| Marketing and lead-gen agencies | PDF | 19% | Approval often slow |
| Business travel (hotels for crews outside Berlin) | PDF | **7% room + 19% breakfast** on one invoice | Mixed VAT rates |

## Current tools (as-is)

- **Gmail** shared inbox for invoice receipt
- **Google Drive** for filing PDFs
- **Google Sheets** as the AP register (manual entry)
- **Email and Slack** for approvals (informal, no audit trail)
- **Online banking** for payment runs
- **DATEV** used by the external tax advisor

## Approval policy (as documented, inconsistently applied)

| Invoice gross amount | Required approvals |
|---|---|
| up to €10,000 | Budget owner |
| €10,000 to €50,000 | Budget owner + Head of Finance |
| above €50,000 | Budget owner + Head of Finance + CEO |

## Known pain points (hypotheses, to be quantified in the as-is analysis)

1. **Manual data entry** of every invoice into the AP register.
2. **E-invoices are hard to read.** XRechnung arrives as XML, which is not human-readable without a viewer, so the team opens it in an online tool and retypes the data.
3. **Approval chasing.** Approvers, often site managers in the field, are reminded by hand; invoices sit for days.
4. **Missed Skonto.** Slow approvals mean the 2% early-payment discount on large wholesale orders is regularly lost.
5. **Subcontractor invoice errors.** Missing reverse-charge notes, missing mandatory fields, wrong totals; the team catches some of them, late.
6. **Duplicates.** The same invoice arrives twice (by email and as a forwarded photo, or original plus reminder).
7. **New and changed suppliers are not verified.** VAT IDs are not checked before the first payment, and a changed IBAN on a known supplier's invoice is not flagged (a common invoice fraud pattern).
8. **No visibility.** Nobody can quickly answer "what is pending?" or "how much did we spend with supplier X?".

## Why this company (design rationale)

Climate-tech installation was chosen deliberately: it combines high invoice values, many small and new suppliers, and Germany-specific VAT cases (reverse charge for construction services, intra-EU supply, small-business exemption, mixed VAT rates on hotel invoices). The automation therefore has to be genuinely rule-aware, the approval tiers carry real financial weight, and lost Skonto turns slow processing into a measurable cost.

## Regulatory context

Since 1 January 2025, every German business must be able to **receive** structured B2B e-invoices (EN 16931, e.g. XRechnung or ZUGFeRD). The obligation to **issue** them phases in until 2028, so during the transition companies like Sonnenkiez receive a mix of e-invoices and PDFs and need to process both.
