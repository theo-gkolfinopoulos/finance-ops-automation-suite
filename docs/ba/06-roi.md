# ROI Estimate

> Fictional company: Sonnenkiez GmbH. Builds on [03-as-is-process.md](03-as-is-process.md), [04-to-be-process.md](04-to-be-process.md) and [05-requirements-user-stories.md](05-requirements-user-stories.md).
> **All figures are assumptions** for a fictional company, except where marked *measured*. Updated 8 Dec 2026 with the results of the evaluation run (D-73, [evaluation-results.md](../evaluation-results.md)): straight-through rate, extraction accuracy and LLM cost per invoice are now measured; touch time, Skonto capture and build hours remain estimates.

## Summary

| | Conservative | **Base** | Optimistic |
|---|---|---|---|
| Annual benefit | €89,400 | **€175,600** | €213,000 |
| Annual running cost | €4,740 | **€2,580** | €1,500 |
| One-off build cost | €10,800 | **€7,200** | €5,400 |
| Net benefit, year 1 | €73,860 | **€165,820** | €206,100 |
| Payback period | 1.5 months | **0.5 months** | 0.3 months |

**Two honest readings of this table:**
1. **Most of the money is Skonto, not labour.** In the base case, recovered Skonto (€100,000) is larger than the labour saving (€75,600). Skonto is also the most uncertain input, so it gets its own sensitivity check below.
2. **The labour saving is capacity, not cash.** Nobody is let go; Sabine's team absorbs growth without a new hire. Even counting **labour only, in the conservative case**, the build pays back in about 2.4 months.

We report payback and net benefit rather than an ROI percentage: with a build cost this small, ROI percentages become very large and say little.

## What the evaluation confirmed (measured)

| Input the estimate depends on | Assumed | Measured (synthetic test set) | Effect on this estimate |
|---|---|---|---|
| Straight-through rate | ≥ 60 % | **75 %** on the realistic mix (45 / 60) | Supports the 3 min base touch time: only 1 in 4 invoices needs AP |
| PDF key-field accuracy | ≥ 95 % | **99.4 %** (510 / 513) | Few extraction-driven exceptions; no change |
| LLM cost per invoice | ≤ €5 per month in total | **€0** on the free tier; ≈ 960 tokens per PDF | Running cost line kept at €60 / year as a budget for a paid tier |
| Processing time, email → final status | – | **median 27 s** | Not counted as a benefit: the saving is AP touch time, not machine time |

The measured rates come from synthetic invoices of one generator. Real supplier PDFs will score lower, so the base case keeps its estimated touch time rather than deriving a lower one from the 75 %.

## 1. Assumptions

| Input | Value | Source |
|---|---|---|
| Invoices per month | 600 | Company profile |
| AP touch time, as-is | 17 min per invoice | As-is analysis |
| AP touch time, to-be | 3 min per invoice (*est.*) | To-be target; consistent with the measured 75 % straight-through rate |
| Fully loaded AP cost | €45 per hour | Assumption: Senior Accountant in Berlin, salary + employer social contributions + overhead |
| Skonto rate | 2% | Company profile (wholesaler terms) |
| Skonto-eligible spend | €10M per year (base) | Assumption: share of hardware purchases from wholesalers that offer Skonto |
| Skonto capture, as-is | 40% | As-is baseline |
| Skonto capture, to-be | 90% (*est.*) | To-be target; depends on approver behaviour, not measurable with synthetic data |
| External build rate | €90 per hour | Assumption: freelance automation consultant in Berlin |
| Build effort | 80 hours (base) | Assumption, based on the 8-week portfolio build |

## 2. Benefits

### 2.1 AP labour (capacity freed)

| | Conservative | Base | Optimistic |
|---|---|---|---|
| To-be touch time per invoice | 6 min | 3 min | 2 min |
| Hours saved per month | 110 h | 140 h | 150 h |
| Hours saved per year | 1,320 h | 1,680 h | 1,800 h |
| Value at €45/h | **€59,400** | **€75,600** | **€81,000** |

Calculation (base): 600 invoices × (17 − 3) min ÷ 60 = 140 h/month; × 12 = 1,680 h; × €45 = €75,600.

140 hours per month is about **0.8 FTE** (1 FTE ≈ 170 h/month, as in the as-is analysis).

**Growth view (Mara's goal: scale without hiring).** At +25% volume (750 invoices/month), the as-is process would need ≈ 212 h/month (1.25 FTE). The to-be process needs ≈ 38 h/month.

### 2.2 Recovered Skonto

| | Conservative | Base | Optimistic |
|---|---|---|---|
| Skonto-eligible spend per year | €5M | €10M | €12M |
| Capture rate, as-is → to-be | 40% → 70% | 40% → 90% | 40% → 95% |
| Additional Skonto captured | **€30,000** | **€100,000** | **€132,000** |

Calculation (base): €10M × (90% − 40%) × 2% = €100,000.

**Sensitivity (base capture rates, 40% → 90%):**

| Skonto-eligible spend | Additional Skonto per year |
|---|---|
| €2M | €20,000 |
| €5M | €50,000 |
| €10M | €100,000 |
| €15M | €150,000 |

Every €1M of Skonto-eligible spend is worth €10,000 per year at these capture rates. The business case holds even at the bottom of this range.

### 2.3 Benefits not counted (not monetised, deliberately)

| Benefit | Why it is not in the numbers |
|---|---|
| Prevented duplicate payments | Not measured in the as-is (see baseline); cannot be estimated credibly. The evaluation caught every duplicate in the test set (exact and same-number cases) |
| Prevented bank-detail fraud (`IBAN_CHANGED`) | A single prevented case could exceed the whole build cost, but frequency is unknown |
| Correct VAT treatment, fewer tax advisor queries | Real but hard to quantify |
| Approver time (≈ 2 min per approval today) | One-tap approval saves time for Jonas and Mara, but approver time is outside the AP baseline |
| 100% audit trail, verified suppliers | Control and audit-readiness value, not cash |

## 3. Costs

### 3.1 One-off

| | Conservative | Base | Optimistic |
|---|---|---|---|
| Build effort | 120 h | 80 h | 60 h |
| Cost at €90/h | **€10,800** | **€7,200** | **€5,400** |

### 3.2 Running (per year)

| Item | Conservative | Base | Optimistic | Note |
|---|---|---|---|---|
| n8n Community Edition licence | €0 | €0 | €0 | Self-hosted, free |
| Server hosting | €360 | €360 | €360 | Small cloud VM (~€30/month); the portfolio build runs on a laptop at €0 |
| LLM extraction (≈330 PDFs/month) | €60 | €60 | €60 | Budget for a paid tier, capped at ≤ €5/month (NFR-07). *Measured:* ≈ 960 tokens per PDF, €0 on the free tier used in the build |
| Maintenance (internal, €45/h) | €4,320 (8 h/mo) | €2,160 (4 h/mo) | €1,080 (2 h/mo) | Rule updates, n8n upgrades, monitoring |
| **Total** | **€4,740** | **€2,580** | **€1,500** | |

Google Workspace (Gmail, Drive, Sheets) is already in use and adds no cost.

## 4. Payback

| | Conservative | Base | Optimistic |
|---|---|---|---|
| Annual benefit (labour + Skonto) | €89,400 | €175,600 | €213,000 |
| − Annual running cost | €4,740 | €2,580 | €1,500 |
| = Net benefit per year | €84,660 | €173,020 | €211,500 |
| Net benefit per month | €7,055 | €14,418 | €17,625 |
| One-off build cost | €10,800 | €7,200 | €5,400 |
| **Payback** | **1.5 months** | **0.5 months** | **0.3 months** |
| *Labour only (no Skonto)* | *2.4 months* | *1.2 months* | *0.8 months* |

## 5. What would make this estimate wrong

| Risk | Effect | Status |
|---|---|---|
| Straight-through rate below 60% | More exceptions, higher touch time, smaller labour saving | **Measured 75 %** on the synthetic realistic mix. Real invoices are likely lower; watch the weekly KPI report after go-live |
| PDF extraction accuracy below 95% | More exceptions, more corrections | **Measured 99.4 %** on synthetic PDFs. Known weak spots: US date order, payment terms on credit notes |
| Approvers still slow despite reminders | Cycle time stays high, Skonto capture stays low | Cannot be tested with synthetic data; tracked in the weekly KPI report after go-live |
| Not enough cash to pay early | Skonto is lost even with fast approvals | Outside the process; noted as a dependency on treasury |
| Skonto-eligible spend smaller than assumed | Smaller Skonto benefit | See sensitivity table; the case holds at €2M |

## 6. What is still an estimate

- **AP touch time (3 min)** and **Skonto capture (90 %)**: they depend on real people and real invoices, so a synthetic test cannot measure them. They are the first numbers to check in a pilot.
- **Build effort (80 h)**: the portfolio build was done part-time over about 8 weeks and its hours were not logged precisely, so the external-rate estimate is kept.
