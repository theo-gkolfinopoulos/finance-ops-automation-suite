# Personas

> Fictional people at the fictional company Sonnenkiez GmbH. See [01-company-profile.md](01-company-profile.md).

The automation suite serves three personas. **Sabine** is the primary persona: the process is designed around her day. **Jonas** and **Mara** are secondary personas whose behaviour determines whether the process is fast and controlled.

---

## Primary persona: Sabine Krüger, Senior Accountant (AP lead)

| | |
|---|---|
| **Age / background** | 41, trained *Bilanzbuchhalterin*, 12 years in accounting, 3 at Sonnenkiez |
| **Reports to** | Mara (Head of Finance) |
| **Works with** | AP Accountant, budget owners, external tax advisor, suppliers |
| **Tools today** | Gmail shared inbox, Google Sheets AP register, Google Drive, online banking, Slack |
| **Tech comfort** | High with Excel and Sheets; not a developer; open to automation if she can trust and check it |

**A typical week**
- Starts every day by working through the `invoices@` inbox: opens each email, downloads attachments, renames and files them in Drive.
- Types invoice data into the AP register: supplier, invoice number, dates, net, VAT, gross, IBAN, cost centre.
- Opens XRechnung XML files in an online viewer because she cannot read them directly, then retypes the same data.
- Forwards invoices to budget owners for approval and keeps a mental list of who has not answered yet.
- Twice a week prepares the payment run; before month end collects documents for the tax advisor.

**Goals**
- Close each month on time without overtime.
- Pay suppliers correctly and on time, and capture Skonto on large wholesale invoices.
- Have every invoice traceable: who approved it, when, and why.

**Frustrations**
- "Half my day is typing numbers that are already in a file somewhere."
- Chasing approvers in the field who answer days later, after the Skonto deadline has passed.
- Subcontractor invoices with missing reverse-charge notes or wrong totals, found only when the tax advisor asks.
- Duplicates she only notices when a supplier calls about a double payment.
- Being asked "what is still open?" and having to filter a spreadsheet by hand.

**What success looks like for her**
- Clean invoices arrive already recorded and routed; she only handles the exceptions.
- She trusts the system because she can see why it flagged something.

> **Design implication:** the system must explain its decisions (clear status and reason fields), never silently change data, and send her only the exceptions.

---

## Secondary persona: Jonas Becker, Head of Installation Operations (budget owner / approver)

| | |
|---|---|
| **Age / background** | 36, electrician by trade, now manages 15 installation crews |
| **Where he works** | Mostly on construction sites; uses his phone, rarely a laptop |
| **Approves** | Subcontractor, scaffolding and equipment invoices for his cost centre |

**Goals**
- Keep crews and subcontractors working; pay partners on time so they stay loyal.
- Spend as little time on admin as possible.

**Frustrations**
- Approval requests get lost in a crowded inbox.
- Long email threads with PDFs he cannot open properly on his phone.
- Being chased by Finance and by subcontractors at the same time.

> **Design implication:** approvals must work in one tap on a phone, show the key facts in the email itself (supplier, amount, due date, Skonto deadline), and remind him automatically instead of a person chasing him.

---

## Secondary persona: Mara Hoffmann, Head of Finance (process owner / second approver)

| | |
|---|---|
| **Age / background** | 44, former audit senior, joined Sonnenkiez to build a scalable finance function |
| **Approves** | Invoices from €10,000 upwards |
| **Cares about** | Control, cash, audit readiness, team capacity |

**Goals**
- Scale invoice volume with the business without hiring more AP staff.
- Strong controls: correct VAT treatment, verified suppliers, no fraud through changed bank details.
- Real-time visibility on open liabilities and approval bottlenecks.

**Frustrations**
- No reliable answer to "how much do we owe right now?" without asking Sabine.
- No audit trail for approvals given in Slack or by email reply.
- Knows Skonto is being lost but cannot quantify it.

> **Design implication:** every step must be logged (audit trail), KPIs must be reported automatically, and she must be able to query the data herself.

---

## Persona-to-module map

| Module | Main persona served | Problem solved |
|---|---|---|
| 1. Invoice intake agent | Sabine | Manual entry, unreadable XML, invoice errors, duplicates |
| 2. Approval workflow | Jonas, Mara | Lost approvals, chasing, missed Skonto, no audit trail |
| 3. Supplier validation | Mara | Unverified VAT IDs, changed bank details |
| 4. Finance assistant (Telegram) | Mara, Sabine | "What is pending?", "How much did we pay X?" |
| 5. Monitoring and KPI report | Mara | Visibility, reliability, weekly reporting |
| 6. Dashboard | Mara | Real-time view of open liabilities and bottlenecks |
