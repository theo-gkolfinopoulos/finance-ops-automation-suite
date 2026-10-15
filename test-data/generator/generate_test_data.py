"""
Synthetic test invoice generator for the Finance Ops Automation Suite.

Fictional company: Sonnenkiez GmbH. ALL data is synthetic (D-03).
Produces:
  set-a-realistic/    ~60 invoices in the format mix of 01-company-profile.md
  set-b-edge-cases/   ~38 files, at least one per business rule / edge case
  suppliers_seed.csv  master data for the `suppliers` tab
  ground_truth.csv    expected fields, route and reason codes per email attachment
  email_plan.csv      which file is sent in which email, in which order

Usage:
  python generate_test_data.py --base-date 2026-10-15 --out ../
The base date is the day the emails are sent (receipt date). Date-dependent
expectations (Skonto lost, Skonto priority) are computed from it, so regenerate
with the real send date before an evaluation run. Same seed -> same files.
"""
import argparse, csv, hashlib, io, os, random
from datetime import date, timedelta
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SEED = 20261015
INBOX = "finops.theo.demo+invoices@gmail.com"
BUYER = dict(name="Sonnenkiez GmbH", street="Solarweg 12", zip="12435", city="Berlin",
             country="DE", vat="DE318274650", ref="SKZ-AP")

RC_NOTE = "Steuerschuldnerschaft des Leistungsempfängers (§ 13b Abs. 2 Nr. 4, Abs. 5 UStG)."
S19_NOTE = "Gemäß § 19 UStG wird keine Umsatzsteuer berechnet (Kleinunternehmerregelung)."
INTRA_NOTE = "Tax-exempt intra-Community supply (Art. 138 Directive 2006/112/EC). Reverse charge."
NONEU_NOTE = "No VAT charged. VAT is due from the customer (reverse charge / import VAT)."


# ---------------------------------------------------------------- helpers
def iban(cc, bban):
    """Build an IBAN with a correct ISO 13616 mod-97 check number."""
    digits = "".join(str(int(ch, 36)) for ch in bban + cc) + "00"
    return f"{cc}{98 - int(digits) % 97:02d}{bban}"


def iban_valid(value):
    s = value[4:] + value[:4]
    return int("".join(str(int(ch, 36)) for ch in s)) % 97 == 1


def r2(x):
    return float(f"{x + 1e-9:.2f}")


def de_num(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def money(x, cur, lang):
    if cur == "USD":
        return f"${x:,.2f}" if x >= 0 else f"-${-x:,.2f}"
    return f"{de_num(x)} €" if lang == "de" else f"EUR {x:,.2f}"


def fmt_date(d, lang, cur="EUR"):
    if cur == "USD":
        return d.strftime("%m/%d/%Y")
    return d.strftime("%d.%m.%Y") if lang == "de" else d.strftime("%d %b %Y")


def add_working_days(d, n):
    while n > 0:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def group_iban(v):
    return " ".join(v[i:i + 4] for i in range(0, len(v), 4))


# ---------------------------------------------------------------- suppliers
def S(**kw):
    kw.setdefault("tax", "")
    kw.setdefault("terms", dict(days=30, sk_rate=0, sk_days=0))
    kw.setdefault("lang", "de")
    kw.setdefault("currency", "EUR")
    return kw


SUPPLIERS = {
    "SUP-001": S(name="Elektro Großhandel Nord GmbH", street="Hafenstraße 18", zip="20457", city="Hamburg",
                 country="DE", vat="DE287341952", iban=iban("DE", "200505501284471900"), cc="CC-PROC",
                 vt="STANDARD", email="rechnung@eg-nord.example", kind="wholesale",
                 terms=dict(days=30, sk_rate=0.02, sk_days=10)),
    "SUP-002": S(name="Solartechnik Vertrieb Berlin GmbH", street="Wiesenweg 4", zip="10365", city="Berlin",
                 country="DE", vat="DE301458763", iban=iban("DE", "100700000654120300"), cc="CC-PROC",
                 vt="STANDARD", email="billing@stv-berlin.example", kind="wholesale",
                 terms=dict(days=30, sk_rate=0.02, sk_days=14)),
    "SUP-003": S(name="Kabel & Montage Handels GmbH", street="Industriering 9", zip="14482", city="Potsdam",
                 country="DE", vat="DE276590314", iban=iban("DE", "160500000358810422"), cc="CC-PROC",
                 vt="STANDARD", email="faktura@kabel-montage.example", kind="cables"),
    "SUP-004": S(name="Alpenwärme GmbH", street="Gewerbepark 3", zip="6020", city="Innsbruck",
                 country="AT", vat="ATU68342915", iban=iban("AT", "3600000000123456"), cc="CC-PROC",
                 vt="INTRA_EU", email="invoices@alpenwaerme.example", kind="heatpump", lang="en",
                 terms=dict(days=30, sk_rate=0, sk_days=0)),
    "SUP-005": S(name="Brightgrid Inc.", street="400 Market Street", zip="CA 94105", city="San Francisco",
                 country="US", vat="", iban="", cc="CC-TECH", vt="NON_EU", email="ar@brightgrid.example",
                 kind="saas", lang="en", currency="USD"),
    "SUP-006": S(name="Dachdeckerei Schulze GmbH", street="Am Rain 22", zip="12524", city="Berlin",
                 country="DE", vat="DE294113587", iban=iban("DE", "100500006013377001"), cc="CC-INST",
                 vt="REVERSE_CHARGE_13B", email="buero@dach-schulze.example", kind="roofer",
                 terms=dict(days=14, sk_rate=0, sk_days=0)),
    "SUP-007": S(name="Elektro Yilmaz e.K.", street="Sonnenallee 210", zip="12059", city="Berlin",
                 country="DE", vat="DE312905448", iban=iban("DE", "100900000447812009"), cc="CC-INST",
                 vt="REVERSE_CHARGE_13B", email="info@elektro-yilmaz.example", kind="electrician",
                 terms=dict(days=14, sk_rate=0, sk_days=0)),
    "SUP-008": S(name="Hausmeisterservice Kowalski", street="Dörpfeldstraße 7", zip="12489", city="Berlin",
                 country="DE", vat="", tax="35/219/40817", iban=iban("DE", "120300001055448812"),
                 cc="CC-INST", vt="SMALL_BUSINESS_19", email="kowalski.service@mail.example", kind="handyman",
                 terms=dict(days=14, sk_rate=0, sk_days=0)),
    "SUP-009": S(name="Gerüstbau Havelland GmbH", street="Zum Hafen 5", zip="14641", city="Nauen",
                 country="DE", vat="DE285517340", iban=iban("DE", "160500000420017755"), cc="CC-INST",
                 vt="STANDARD", email="rechnungen@geruestbau-havelland.example", kind="scaffolding",
                 terms=dict(days=21, sk_rate=0, sk_days=0)),
    "SUP-010": S(name="FleetLease Deutschland GmbH", street="Mainzer Landstraße 50", zip="60325",
                 city="Frankfurt am Main", country="DE", vat="DE266014827", iban=iban("DE", "500400000588112244"),
                 cc="CC-INST", vt="STANDARD", email="einvoice@fleetlease.example", kind="leasing",
                 terms=dict(days=10, sk_rate=0, sk_days=0)),
    "SUP-011": S(name="Leadwerk Digital GmbH", street="Torstraße 140", zip="10119", city="Berlin",
                 country="DE", vat="DE321774019", iban=iban("DE", "100101100777120451"), cc="CC-MKT",
                 vt="STANDARD", email="finance@leadwerk.example", kind="marketing"),
    "SUP-012": S(name="Hotel Spreewald am Markt GmbH", street="Markt 2", zip="15907", city="Lübben",
                 country="DE", vat="DE279340021", iban=iban("DE", "180500000102233441"), cc="CC-INST",
                 vt="MIXED", email="rezeption@hotel-spreewald.example", kind="hotel",
                 terms=dict(days=0, sk_rate=0, sk_days=0)),
    "SUP-013": S(name="Bürowelt Berlin GmbH", street="Frankfurter Allee 88", zip="10247", city="Berlin",
                 country="DE", vat="DE268803174", iban=iban("DE", "100700240611009822"), cc="CC-PPL",
                 vt="STANDARD", email="service@buerowelt.example", kind="office",
                 terms=dict(days=14, sk_rate=0, sk_days=0)),
    "SUP-014": S(name="TankPlus Flottenkarten GmbH", street="Ostring 31", zip="44137", city="Dortmund",
                 country="DE", vat="DE299150734", iban=iban("DE", "440400370366501199"), cc="CC-INST",
                 vt="STANDARD", email="sammelrechnung@tankplus.example", kind="fuel",
                 terms=dict(days=15, sk_rate=0, sk_days=0)),
    "SUP-015": S(name="Personalwerk Software GmbH", street="Lindenstraße 12", zip="50674", city="Köln",
                 country="DE", vat="DE315008246", iban=iban("DE", "370400440533019700"), cc="CC-PPL",
                 vt="STANDARD", email="billing@personalwerk.example", kind="hrsoftware",
                 terms=dict(days=14, sk_rate=0, sk_days=0)),
    "SUP-016": S(name="Werkzeug-Express Brandenburg GmbH", street="Chausseestraße 70", zip="15745",
                 city="Wildau", country="DE", vat="DE288164530", iban=iban("DE", "160500000377200518"),
                 cc="CC-INST", vt="STANDARD", email="rechnung@werkzeug-express.example", kind="tools",
                 terms=dict(days=30, sk_rate=0.03, sk_days=7)),
}

# Not in master data: the workflow must flag them as NEW_SUPPLIER (D-15).
NEW = {
    "N1": S(name="Dachbau Lindner GmbH", street="Kiefernweg 3", zip="15711", city="Königs Wusterhausen",
            country="DE", vat="DE324117809", iban=iban("DE", "160500000611290034"), vt="REVERSE_CHARGE_13B",
            email="lindner@dachbau-lindner.example", kind="roofer", terms=dict(days=14, sk_rate=0, sk_days=0),
            vies="VALID"),
    "N2": S(name="Jana Brandt Content & Social", street="Weserstraße 41", zip="12045", city="Berlin",
            country="DE", vat="", tax="16/473/02198", iban=iban("DE", "100500001066712230"),
            vt="SMALL_BUSINESS_19", email="hallo@janabrandt.example", kind="freelance",
            terms=dict(days=14, sk_rate=0, sk_days=0), vies="NOT_CHECKED"),
    "N3": S(name="Nordlicht Energiesysteme GmbH", street="Speicherstadt 7", zip="18055", city="Rostock",
            country="DE", vat="DE327660412", iban=iban("DE", "130500000201559340"), vt="STANDARD",
            email="rechnung@nordlicht-energie.example", kind="wholesale",
            terms=dict(days=30, sk_rate=0.02, sk_days=10), vies="VALID"),
    "N4": S(name="Solarmontage Wendt GmbH", street="Lindenallee 19", zip="16515", city="Oranienburg",
            country="DE", vat="DE330198457", iban=iban("DE", "160500000890113456"), vt="REVERSE_CHARGE_13B",
            email="info@solarmontage-wendt.example", kind="electrician",
            terms=dict(days=14, sk_rate=0, sk_days=0), vies="VALID"),
    "N5": S(name="Montagebau Petrov UG (haftungsbeschränkt)", street="Hauptstraße 88", zip="15230",
            city="Frankfurt (Oder)", country="DE", vat="DE999000111", iban=iban("DE", "170550500040233871"),
            vt="REVERSE_CHARGE_13B", email="petrov.montage@mail.example", kind="roofer",
            terms=dict(days=14, sk_rate=0, sk_days=0), vies="INVALID"),
    "N6": S(name="Gebäudeservice Albrecht", street="Rudower Straße 15", zip="12557", city="Berlin",
            country="DE", vat="", tax="30/551/18843", iban=iban("DE", "100500006405588110"),
            vt="SMALL_BUSINESS_19", email="albrecht.service@mail.example", kind="handyman",
            terms=dict(days=14, sk_rate=0, sk_days=0), vies="NOT_CHECKED"),
}

CATALOG = {
    "wholesale": [("PV-Modul 440 Wp Glas-Glas, schwarz", 128.50, (40, 300)),
                  ("Hybrid-Wechselrichter 10 kW, 3-phasig", 1890.00, (2, 12)),
                  ("Batteriespeicher 10 kWh LFP", 4200.00, (1, 6)),
                  ("Montagesystem Schrägdach, Set 20 Module", 310.00, (2, 15)),
                  ("Solarkabel 6 mm², Ring 100 m", 89.00, (2, 20))],
    "cables": [("Mantelleitung NYM-J 5x2,5 mm², 50 m", 96.40, (2, 20)),
               ("Kabelkanal 60x110 mm, 2 m", 14.20, (10, 60)),
               ("Lasttrennschalter DC 1000 V", 54.90, (2, 20))],
    "heatpump": [("Air-to-water heat pump AW-12, 12 kW", 6450.00, (1, 4)),
                 ("Indoor hydro module HM-200", 1980.00, (1, 4))],
    "saas": [("Fleet telematics platform, annual license (15 vehicles)", 4800.00, (1, 1)),
             ("Monitoring gateway hardware", 349.00, (1, 10))],
    "roofer": [("Dachdeckerarbeiten Unterkonstruktion PV, Stunden", 65.00, (16, 80)),
               ("Dachhaken setzen und abdichten, Stück", 18.50, (20, 60))],
    "electrician": [("Elektroinstallation AC-Anschluss Wechselrichter, Stunden", 72.00, (8, 40)),
                    ("Zählerschrank-Umbau inkl. Material", 1450.00, (1, 2))],
    "handyman": [("Hausmeisterleistungen Lager Adlershof, Stunden", 35.00, (8, 30))],
    "freelance": [("Social-Media-Content Wärmepumpe, Paket", 450.00, (1, 3))],
    "scaffolding": [("Gerüststellung Einfamilienhaus inkl. Auf- und Abbau", 780.00, (1, 4)),
                    ("Standzeit je weitere Woche", 95.00, (1, 6))],
    "leasing": [("Leasingrate Transporter Kastenwagen, Monat", 689.00, (3, 8))],
    "fuel": [("Kraftstoff Diesel, Flottenkarten-Sammelrechnung", 1.00, (1800, 4800))],
    "marketing": [("Lead-Kampagne Wärmepumpe, Abrechnung je qualifiziertem Lead", 42.00, (40, 220)),
                  ("Kampagnenmanagement Pauschale", 1200.00, (1, 1))],
    "hotel": [],
    "office": [("Druckerpapier A4, 5 x 500 Blatt", 24.90, (1, 6)),
               ("Toner schwarz, Hochleistung", 89.00, (1, 3))],
    "hrsoftware": [("Personalwerk HR Suite, Lizenz Monat (75 Nutzer)", 950.00, (1, 1))],
    "tools": [("Akku-Bohrhammer 18 V inkl. 2 Akkus", 289.00, (1, 6)),
              ("Bit- und Bohrer-Set Profi", 49.90, (2, 10))],
}


# ---------------------------------------------------------------- invoice model
class Inv:
    def __init__(self, case, set_, sup_key, fmt, d, number, lines=None, rng=None, **f):
        self.case, self.set, self.fmt, self.date, self.number = case, set_, fmt, d, number
        self.sup_key = sup_key
        self.sup = SUPPLIERS.get(sup_key) or NEW[sup_key]
        self.known = sup_key in SUPPLIERS
        self.f = f
        self.currency = self.sup["currency"]
        self.lang = f.get("lang", self.sup["lang"])
        default_rate = 0.0 if self.sup["vt"] in ("REVERSE_CHARGE_13B", "SMALL_BUSINESS_19", "INTRA_EU",
                                                 "NON_EU") else 0.19
        if lines is None:
            lines = []
            cat = CATALOG[self.sup["kind"]]
            for desc, price, (lo, hi) in rng.sample(cat, k=min(len(cat), rng.randint(1, 3))):
                lines.append((desc, rng.randint(lo, hi), price, default_rate))
        self.lines = [(d_, q, p, default_rate if r is None else r) for d_, q, p, r in lines]
        self.compute()

    def compute(self):
        self.by_rate = {}
        for _, q, p, r in self.lines:
            self.by_rate[r] = r2(self.by_rate.get(r, 0) + r2(q * p))
        self.vat_by_rate = {r: r2(n * r) for r, n in self.by_rate.items()}
        if "vat_factor" in self.f:  # deliberately wrong VAT
            self.vat_by_rate = {r: r2(n * self.f["vat_factor"]) if r else 0 for r, n in self.by_rate.items()}
        if "vat_delta" in self.f:
            r = max(self.vat_by_rate)
            self.vat_by_rate[r] = r2(self.vat_by_rate[r] + self.f["vat_delta"])
        self.net = r2(sum(self.by_rate.values()))
        self.vat = r2(sum(self.vat_by_rate.values()))
        self.gross = r2(self.net + self.vat + self.f.get("gross_delta", 0))
        t = self.f.get("terms", self.sup["terms"])
        self.terms = t
        self.due = None if t is None else self.date + timedelta(days=t["days"])
        self.sk_rate = t["sk_rate"] if t else 0
        self.sk_deadline = self.date + timedelta(days=t["sk_days"]) if t and t["sk_rate"] else None
        self.sk_amount = r2(self.sk_rate * self.gross) if self.sk_rate else None

    @property
    def credit(self):
        return self.f.get("credit_note", False)

    @property
    def iban(self):
        return self.f.get("iban", self.sup["iban"])

    def notes(self):
        n = []
        if self.f.get("rc_note"):
            n.append(RC_NOTE)
        if self.f.get("s19_note"):
            n.append(S19_NOTE)
        if self.f.get("intra_note"):
            n.append(INTRA_NOTE)
        if self.f.get("noneu_note"):
            n.append(NONEU_NOTE)
        return n


# ---------------------------------------------------------------- XRechnung (UBL)
def ubl(inv):
    s, b, cur = inv.sup, BUYER, inv.currency
    a = lambda x: f'currencyID="{cur}"'
    root = "CreditNote" if inv.credit else "Invoice"
    ns = f"urn:oasis:names:specification:ubl:schema:xsd:{root}-2"

    def party(p, vat, contact):
        out = [f'<cbc:EndpointID schemeID="EM">{escape(p.get("email", "ap@sonnenkiez.example"))}</cbc:EndpointID>',
               "<cac:PostalAddress>",
               f"<cbc:StreetName>{escape(p['street'])}</cbc:StreetName>",
               f"<cbc:CityName>{escape(p['city'])}</cbc:CityName>",
               f"<cbc:PostalZone>{p['zip']}</cbc:PostalZone>",
               f"<cac:Country><cbc:IdentificationCode>{p['country']}</cbc:IdentificationCode></cac:Country>",
               "</cac:PostalAddress>"]
        if vat:
            out += ["<cac:PartyTaxScheme>", f"<cbc:CompanyID>{vat}</cbc:CompanyID>",
                    "<cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme>", "</cac:PartyTaxScheme>"]
        out += [f"<cac:PartyLegalEntity><cbc:RegistrationName>{escape(p['name'])}</cbc:RegistrationName>"
                "</cac:PartyLegalEntity>"]
        if contact:
            out += ["<cac:Contact><cbc:Name>Buchhaltung</cbc:Name><cbc:Telephone>+49 30 5550 0000</cbc:Telephone>",
                    f"<cbc:ElectronicMail>{escape(p['email'])}</cbc:ElectronicMail></cac:Contact>"]
        return "\n".join(out)

    terms_note = ""
    if inv.terms:
        terms_note = f"Zahlbar innerhalb von {inv.terms['days']} Tagen ohne Abzug."
        if inv.sk_rate:
            terms_note += (f"\n#SKONTO#TAGE={inv.terms['sk_days']}#PROZENT={inv.sk_rate * 100:.2f}#\n")
    x = ['<?xml version="1.0" encoding="UTF-8"?>',
         f'<{root} xmlns="{ns}" '
         'xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" '
         'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">',
         "<cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0"
         "</cbc:CustomizationID>",
         "<cbc:ProfileID>urn:fdc:peppol.eu:2017:poacc:billing:01:1.0</cbc:ProfileID>",
         f"<cbc:ID>{inv.number}</cbc:ID>",
         f"<cbc:IssueDate>{inv.date.isoformat()}</cbc:IssueDate>"]
    if not inv.credit and inv.due:
        x.append(f"<cbc:DueDate>{inv.due.isoformat()}</cbc:DueDate>")
    x.append("<cbc:CreditNoteTypeCode>381</cbc:CreditNoteTypeCode>" if inv.credit
             else "<cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>")
    x += [f"<cbc:DocumentCurrencyCode>{cur}</cbc:DocumentCurrencyCode>",
          f"<cbc:BuyerReference>{b['ref']}</cbc:BuyerReference>"]
    if inv.credit and inv.f.get("credited_invoice"):
        x.append("<cac:BillingReference><cac:InvoiceDocumentReference>"
                 f"<cbc:ID>{inv.f['credited_invoice']}</cbc:ID></cac:InvoiceDocumentReference></cac:BillingReference>")
    x += ["<cac:AccountingSupplierParty><cac:Party>", party(s, s["vat"], True), "</cac:Party></cac:AccountingSupplierParty>",
          "<cac:AccountingCustomerParty><cac:Party>", party(b, b["vat"], False), "</cac:Party></cac:AccountingCustomerParty>",
          "<cac:PaymentMeans><cbc:PaymentMeansCode>58</cbc:PaymentMeansCode>",
          f"<cac:PayeeFinancialAccount><cbc:ID>{inv.iban}</cbc:ID><cbc:Name>{escape(s['name'])}</cbc:Name>"
          "</cac:PayeeFinancialAccount></cac:PaymentMeans>"]
    if terms_note:
        x.append(f"<cac:PaymentTerms><cbc:Note>{escape(terms_note)}</cbc:Note></cac:PaymentTerms>")
    x.append(f'<cac:TaxTotal><cbc:TaxAmount {a(0)}>{inv.vat:.2f}</cbc:TaxAmount>')
    for r, n in sorted(inv.by_rate.items()):
        x += ["<cac:TaxSubtotal>", f'<cbc:TaxableAmount {a(0)}>{n:.2f}</cbc:TaxableAmount>',
              f'<cbc:TaxAmount {a(0)}>{inv.vat_by_rate[r]:.2f}</cbc:TaxAmount>',
              f"<cac:TaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>{r * 100:.0f}</cbc:Percent>"
              "<cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:TaxCategory>", "</cac:TaxSubtotal>"]
    x += ["</cac:TaxTotal>", "<cac:LegalMonetaryTotal>",
          f'<cbc:LineExtensionAmount {a(0)}>{inv.net:.2f}</cbc:LineExtensionAmount>',
          f'<cbc:TaxExclusiveAmount {a(0)}>{inv.net:.2f}</cbc:TaxExclusiveAmount>',
          f'<cbc:TaxInclusiveAmount {a(0)}>{inv.gross:.2f}</cbc:TaxInclusiveAmount>',
          f'<cbc:PayableAmount {a(0)}>{inv.gross:.2f}</cbc:PayableAmount>', "</cac:LegalMonetaryTotal>"]
    line_tag, qty_tag = ("CreditNoteLine", "CreditedQuantity") if inv.credit else ("InvoiceLine", "InvoicedQuantity")
    for i, (d_, q, p, r) in enumerate(inv.lines, 1):
        x += [f"<cac:{line_tag}><cbc:ID>{i}</cbc:ID>", f'<cbc:{qty_tag} unitCode="C62">{q}</cbc:{qty_tag}>',
              f'<cbc:LineExtensionAmount {a(0)}>{r2(q * p):.2f}</cbc:LineExtensionAmount>',
              f"<cac:Item><cbc:Name>{escape(d_)}</cbc:Name><cac:ClassifiedTaxCategory><cbc:ID>S</cbc:ID>"
              f"<cbc:Percent>{r * 100:.0f}</cbc:Percent><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme>"
              "</cac:ClassifiedTaxCategory></cac:Item>",
              f'<cac:Price><cbc:PriceAmount {a(0)}>{p:.2f}</cbc:PriceAmount></cac:Price>', f"</cac:{line_tag}>"]
    x.append(f"</{root}>")
    return "\n".join(x).encode("utf-8")


# ---------------------------------------------------------------- PDF
LABELS = {
    "de": [dict(title="RECHNUNG", no="Rechnungsnummer", date="Rechnungsdatum", due="Fällig am"),
           dict(title="Rechnung", no="Rechnungs-Nr.", date="Datum", due="Zahlungsziel"),
           dict(title="RECHNUNG", no="Beleg-Nr.", date="Belegdatum", due="Fälligkeit")],
    "en": [dict(title="INVOICE", no="Invoice No.", date="Invoice Date", due="Due Date")] * 3,
}


def pdf_bytes(inv, style=0):
    s, lang, cur = inv.sup, inv.lang, inv.currency
    L = LABELS[lang][style % 3]
    title = ("GUTSCHRIFT" if lang == "de" else "CREDIT NOTE") if inv.credit else L["title"]
    if inv.f.get("copy"):
        title += " (KOPIE)"
    sign = -1 if inv.credit else 1
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4
    left = 20 * mm
    c.setFont("Helvetica-Bold", 13)
    c.drawString(left, H - 25 * mm, s["name"])
    c.setFont("Helvetica", 8)
    c.drawString(left, H - 30 * mm, f"{s['street']} · {s['zip']} {s['city']} · {s['country']}")
    # buyer block
    y = H - 50 * mm
    c.setFont("Helvetica", 10)
    for line in [BUYER["name"], "Finance / Accounts Payable", BUYER["street"], f"{BUYER['zip']} {BUYER['city']}"]:
        c.drawString(left, y, line)
        y -= 5 * mm
    if not inv.f.get("hide_buyer_vat") and (inv.f.get("show_buyer_vat") or s["country"] != "DE"):
        c.drawString(left, y, ("USt-IdNr. Kunde: " if lang == "de" else "Customer VAT ID: ") + BUYER["vat"])
    # meta block
    x2 = 120 * mm
    c.setFont("Helvetica-Bold", 16)
    c.drawString(x2, H - 50 * mm, title)
    c.setFont("Helvetica", 9)
    meta = []
    if not inv.f.get("hide_number"):
        meta.append((L["no"], inv.number))
    meta.append((L["date"], fmt_date(inv.date, lang, cur)))
    if inv.f.get("show_due") and inv.due:
        meta.append((L["due"], fmt_date(inv.due, lang, cur)))
    if inv.credit and inv.f.get("credited_invoice"):
        meta.append(("Bezug Rechnung" if lang == "de" else "Ref. invoice", inv.f["credited_invoice"]))
    yy = H - 58 * mm
    for k, v in meta:
        c.drawString(x2, yy, f"{k}:")
        c.drawRightString(W - 20 * mm, yy, v)
        yy -= 5 * mm
    # lines
    y = H - 95 * mm
    c.setFont("Helvetica-Bold", 9)
    hdr = ["Pos", "Beschreibung", "Menge", "Einzelpreis", "Gesamt"] if lang == "de" else \
        ["#", "Description", "Qty", "Unit price", "Amount"]
    cols = [left, left + 10 * mm, 125 * mm, 150 * mm, W - 20 * mm]
    for i, h in enumerate(hdr):
        (c.drawRightString if i >= 2 else c.drawString)(cols[i], y, h)
    c.line(left, y - 2 * mm, W - 20 * mm, y - 2 * mm)
    c.setFont("Helvetica", 9)
    y -= 7 * mm
    small = inv.f.get("small_amount")
    for i, (d_, q, p, r) in enumerate(inv.lines, 1):
        unit = p * (1 + r) if small else p
        c.drawString(cols[0], y, str(i))
        c.drawString(cols[1], y, d_[:55])
        c.drawRightString(cols[2], y, str(q))
        c.drawRightString(cols[3], y, money(sign * unit, cur, lang))
        c.drawRightString(cols[4], y, money(sign * r2(q * unit), cur, lang))
        y -= 6 * mm
    c.line(left, y + 2 * mm, W - 20 * mm, y + 2 * mm)
    y -= 4 * mm
    # totals
    def tot(label, val, bold=False):
        nonlocal y
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 9.5)
        c.drawString(115 * mm, y, label)
        c.drawRightString(W - 20 * mm, y, money(sign * val, cur, lang))
        y -= 5.5 * mm
    if small:
        rate = max(inv.by_rate)
        tot("Gesamtbetrag", inv.gross, True)
        c.setFont("Helvetica", 9)
        c.drawString(115 * mm, y, f"Im Betrag sind {rate * 100:.0f} % USt. enthalten.")
        y -= 6 * mm
    else:
        tot("Nettobetrag" if lang == "de" else "Net amount", inv.net)
        for r in sorted(inv.by_rate):
            if r == 0:
                if inv.vat == 0:
                    tot("USt. 0 %" if lang == "de" else "VAT 0 %", 0)
                continue
            lbl = (f"USt. {r * 100:.0f} % auf {de_num(sign * inv.by_rate[r])} €" if lang == "de"
                   else f"VAT {r * 100:.0f} %")
            tot(lbl, inv.vat_by_rate[r])
        tot("Gesamtbetrag" if lang == "de" else "Total due", inv.gross, True)
    # notes and terms
    y -= 4 * mm
    c.setFont("Helvetica", 8.5)
    texts = list(inv.notes())
    if inv.terms is not None and not inv.credit:
        t = inv.terms
        if lang == "de":
            tt = "Zahlbar sofort ohne Abzug." if t["days"] == 0 else f"Zahlbar innerhalb von {t['days']} Tagen ohne Abzug."
            if t["sk_rate"]:
                tt += f" Bei Zahlung innerhalb von {t['sk_days']} Tagen gewähren wir {t['sk_rate'] * 100:.0f} % Skonto."
        else:
            tt = f"Payment terms: net {t['days']} days."
        texts.append(tt)
    if inv.f.get("service_note"):
        texts.append(inv.f["service_note"])
    for t in texts:
        c.drawString(left, y, t)
        y -= 5 * mm
    # footer
    c.setFont("Helvetica", 7.5)
    fy = 22 * mm
    c.line(left, fy + 6 * mm, W - 20 * mm, fy + 6 * mm)
    ids = []
    if s["vat"] and not inv.f.get("hide_supplier_vat"):
        ids.append(("USt-IdNr.: " if lang == "de" else "VAT ID: ") + s["vat"])
    if s["tax"]:
        ids.append("Steuernummer: " + s["tax"])
    if s["country"] == "US":
        ids.append("EIN 94-7712058")
    c.drawString(left, fy, " · ".join([s["name"]] + ids))
    if inv.iban:
        c.drawString(left, fy - 4 * mm, f"IBAN {group_iban(inv.iban)} · {s['email']}")
    else:
        c.drawString(left, fy - 4 * mm, f"Wire: Silicon Valley Example Bank, ACCT 0042-118833, SWIFT SVEBUS6S · {s['email']}")
    c.showPage()
    c.save()
    return buf.getvalue()


def scan_image(inv):
    """Image of an invoice with no text layer (phone photo / scan)."""
    img = Image.new("L", (1240, 1754), 245)
    dr = ImageDraw.Draw(img)
    f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    y = 120
    dr.text((100, y), inv.sup["name"], font=f1, fill=30); y += 60
    dr.text((100, y), f"{inv.sup['street']}, {inv.sup['zip']} {inv.sup['city']}", font=f2, fill=40); y += 120
    dr.text((100, y), f"Rechnung {inv.number}   Datum {fmt_date(inv.date, 'de')}", font=f2, fill=30); y += 80
    for d_, q, p, r in inv.lines:
        dr.text((100, y), f"{q} x {d_[:48]}   {de_num(r2(q * p))} €", font=f2, fill=40); y += 45
    y += 40
    dr.text((100, y), f"Netto {de_num(inv.net)} €   USt {de_num(inv.vat)} €   Gesamt {de_num(inv.gross)} €",
            font=f2, fill=30); y += 60
    for n in inv.notes():
        dr.text((100, y), n[:80], font=f2, fill=40); y += 40
    dr.text((100, 1600), f"IBAN {group_iban(inv.iban)}", font=f2, fill=50)
    img = img.rotate(1.3, fillcolor=200, expand=False).filter(ImageFilter.GaussianBlur(0.8))
    return img


# ---------------------------------------------------------------- truth
def vat_treatment(inv):
    if inv.currency != "EUR":
        return "NON_EU"
    if inv.f.get("rc_note"):
        return "REVERSE_CHARGE_13B"
    if inv.f.get("s19_note"):
        return "SMALL_BUSINESS_19"
    if inv.f.get("intra_note") and not inv.f.get("hide_buyer_vat"):
        return "INTRA_EU"
    rates = {r for r in inv.by_rate if r}
    if not rates:
        return ""  # 0 % without a valid legal basis: no treatment can be assigned
    if rates == {0.19}:
        return "STANDARD"
    if rates == {0.07}:
        return "REDUCED"
    return "MIXED"


def levels(gross):
    return 3 if gross >= 50000 else 2 if gross >= 10000 else 1


def truth_row(inv, email_no, fname, digest, base, route, codes="", extra="", notes="", key_override=None):
    s = inv.sup
    sign = -1 if inv.credit else 1
    sk_lost = inv.sk_deadline is not None and inv.sk_deadline < base
    eur_known = inv.currency == "EUR" and inv.known
    row = dict(
        case_id=inv.case, set=inv.set, email_no=email_no, file_name=fname, file_sha256=digest,
        format=inv.fmt, document_type="CREDIT_NOTE" if inv.credit else "INVOICE",
        supplier_name=s["name"], supplier_vat_id="" if inv.f.get("hide_supplier_vat") else s["vat"],
        supplier_tax_number=s["tax"], buyer_vat_id=BUYER["vat"] if (inv.fmt == "XRECHNUNG" or inv.f.get("show_buyer_vat")
                                                                   or (s["country"] != "DE" and not inv.f.get("hide_buyer_vat"))) else "",
        invoice_number="" if inv.f.get("hide_number") else inv.number,
        invoice_date=inv.date.isoformat(), currency=inv.currency,
        net_amount="" if inv.f.get("small_amount") else f"{sign * inv.net:.2f}", vat_amount="" if inv.f.get("small_amount") else f"{sign * inv.vat:.2f}",
        gross_amount=f"{sign * inv.gross:.2f}", iban=inv.iban,
        vat_treatment=vat_treatment(inv),
        due_date=(inv.due.isoformat() if inv.due else (inv.date + timedelta(days=30)).isoformat()),
        due_date_assumed="TRUE" if inv.due is None else "FALSE",
        skonto_rate=f"{inv.sk_rate:.2f}" if inv.sk_rate else "",
        skonto_deadline=inv.sk_deadline.isoformat() if inv.sk_deadline else "",
        skonto_amount=f"{inv.sk_amount:.2f}" if inv.sk_amount else "",
        skonto_lost_on_receipt="TRUE" if sk_lost else "FALSE",
        expected_supplier_id=inv.sup_key if inv.known else "",
        expected_cost_centre=s.get("cc", "") if inv.known else "",
        expected_route=route, expected_reason_codes=codes, acceptable_extra_codes=extra,
        expected_approval_levels=str(levels(inv.gross)) if eur_known and not inv.credit else "",
        expected_vies_result=s.get("vies", "") if not inv.known else "",
        date_sensitive="TRUE" if inv.sk_deadline else "FALSE",
        notes=notes)
    if key_override:
        row.update(key_override)
    return row


# ---------------------------------------------------------------- scenario builder
def build(base, out):
    rng = random.Random(SEED)
    files, truth, emails = {}, [], []
    seq = {"n": 0}

    def number(sup_key, prefix="RE"):
        seq["n"] += 1
        return f"{prefix}-2026-{10000 + rng.randint(100, 8999) + seq['n']}"

    def recent():
        return base - timedelta(days=rng.randint(1, 6))

    def save(set_dir, inv, style=0, kind=None):
        kind = kind or inv.fmt
        if kind == "XRECHNUNG":
            name, data = f"{inv.number}.xml", ubl(inv)
        elif kind == "PDF":
            stem = "Gutschrift" if inv.credit and inv.lang == "de" else ("Rechnung" if inv.lang == "de" else "Invoice")
            suffix = "_Kopie" if inv.f.get("copy") else ""
            ref = inv.case if inv.f.get("hide_number") else inv.number
            name = f"{stem}_{ref}{suffix}.pdf".replace(" ", "_").replace("/", "-")
            data = pdf_bytes(inv, style)
        elif kind == "SCAN":
            name = f"Scan_{inv.case}_{inv.date:%Y%m%d}.pdf"
            b = io.BytesIO(); scan_image(inv).convert("RGB").save(b, "PDF", resolution=150); data = b.getvalue()
        elif kind == "JPG":
            name = f"IMG_{2026}{inv.date:%m%d}_{rng.randint(100000, 999999)}.jpg"
            b = io.BytesIO(); scan_image(inv).convert("RGB").save(b, "JPEG", quality=70); data = b.getvalue()
        path = os.path.join(out, set_dir, name)
        assert name not in files, name
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        files[name] = hashlib.sha256(data).hexdigest()
        return name, files[name]

    def email(set_, case_ids, attachments, subject, note=""):
        n = len(emails) + 1
        emails.append(dict(email_no=n, send_order=n, to=INBOX, subject=subject,
                           attachments=";".join(attachments), set=set_, case_ids=";".join(case_ids), note=note))
        return n

    def simple(set_dir, inv, route="APPROVAL", codes="", extra="", notes="", style=0, kind=None,
               subject=None, enote=""):
        name, digest = save(set_dir, inv, style, kind)
        ref = "" if inv.f.get("hide_number") else f" {inv.number}"
        subj = subject or (f"Rechnung{ref}" if inv.lang == "de" else f"Invoice{ref}")
        n = email(inv.set, [inv.case], [name], subj, enote)
        truth.append(truth_row(inv, n, name, digest, base, route, codes, extra, notes))
        return inv, name, n

    # ======================= SET A: realistic mix (60 files) ======================
    A, ca = "set-a-realistic", {"n": 0}

    def cid():
        ca["n"] += 1
        return f"A{ca['n']:02d}"

    # 24 XRechnung files (23 invoices + 1 credit note)
    big_done = 0
    for key, count in [("SUP-001", 6), ("SUP-002", 5), ("SUP-003", 4), ("SUP-010", 3), ("SUP-014", 3), ("SUP-009", 2)]:
        for i in range(count):
            lines = None
            if key in ("SUP-001", "SUP-002") and big_done < 2 and i == 0:
                lines = [("PV-Modul 440 Wp Glas-Glas, schwarz", 380, 128.50, None),
                         ("Batteriespeicher 10 kWh LFP", 6, 4200.00, None),
                         ("Hybrid-Wechselrichter 10 kW, 3-phasig", 8, 1890.00, None)]
                big_done += 1
            elif key in ("SUP-001", "SUP-002") and i in (1, 2):
                lines = [("PV-Modul 440 Wp Glas-Glas, schwarz", rng.randint(90, 180), 128.50, None),
                         ("Montagesystem Schrägdach, Set 20 Module", rng.randint(4, 9), 310.00, None)]
            inv = Inv(cid(), "A", key, "XRECHNUNG", recent(), number(key), lines, rng)
            simple(A, inv)
    cn = Inv(cid(), "A", "SUP-001", "XRECHNUNG", recent(), number("SUP-001", "GS"),
             [("Rücknahme PV-Modul 440 Wp, Transportschaden", 2, 128.50, None)], rng,
             credit_note=True, credited_invoice="RE-2026-10377")
    simple(A, cn, "EXCEPTION", "CREDIT_NOTE", subject=f"Gutschrift {cn.number}")

    # 33 PDFs
    for _ in range(2):
        simple(A, Inv(cid(), "A", "SUP-004", "PDF", recent(), number("SUP-004", "AW"), None, rng, intra_note=True))
    for _ in range(4):
        simple(A, Inv(cid(), "A", "SUP-005", "PDF", recent(), f"BG-{rng.randint(20000, 29999)}", None, rng,
                      noneu_note=True), "EXCEPTION", "FOREIGN_CURRENCY", "LOW_CONFIDENCE",
               notes="No IBAN on a non-EU invoice is legitimate; see OPEN-04")
    for i in range(4):
        inv = Inv(cid(), "A", "SUP-006", "PDF", recent(), number("SUP-006"), None, rng, rc_note=True,
                  **({"gross_delta": 25.00} if i == 3 else {}))
        if i == 3:
            simple(A, inv, "EXCEPTION", "TOTAL_MISMATCH", style=i, notes="Gross is 25.00 higher than net + VAT")
        else:
            simple(A, inv, style=i)
    for i in range(4):
        inv = Inv(cid(), "A", "SUP-007", "PDF", recent(), number("SUP-007"), None, rng, rc_note=(i != 2))
        if i == 2:
            simple(A, inv, "EXCEPTION", "VAT_MISMATCH", style=i, notes="0 % VAT, reverse-charge note missing")
        else:
            simple(A, inv, style=i)
    for _ in range(2):
        simple(A, Inv(cid(), "A", "SUP-008", "PDF", recent(), f"{rng.randint(40, 99)}/2026", None, rng, s19_note=True),
               style=1)
    mk_orig = None
    for i in range(4):
        inv = Inv(cid(), "A", "SUP-011", "PDF", recent(), number("SUP-011", "LW"), None, rng)
        if i == 0:
            mk_orig = inv
        if i == 3:  # same invoice re-sent as a different file
            inv = Inv(inv.case, "A", "SUP-011", "PDF", mk_orig.date, mk_orig.number, mk_orig.lines, rng, copy=True)
            simple(A, inv, "EXCEPTION", "POSSIBLE_DUPLICATE", style=1,
                   notes=f"Same supplier + invoice number as {mk_orig.case}, different file",
                   subject=f"Fwd: Rechnung {inv.number}", enote="Forwarded by an employee")
        else:
            simple(A, inv, style=i)
    for _ in range(3):
        nights, people = rng.randint(1, 4), rng.randint(2, 6)
        inv = Inv(cid(), "A", "SUP-012", "PDF", recent(), f"H-{rng.randint(50000, 59999)}",
                  [("Übernachtung Einzelzimmer (Montageteam)", nights * people, 79.00, 0.07),
                   ("Frühstück", nights * people, 12.50, 0.19)], rng, show_due=True)
        simple(A, inv)
    simple(A, Inv(cid(), "A", "SUP-013", "PDF", recent(), number("SUP-013", "BW"),
                  [("Druckerpapier A4, 5 x 500 Blatt", 3, 24.90, None), ("Toner schwarz, Hochleistung", 1, 89.00, None)],
                  rng))
    simple(A, Inv(cid(), "A", "SUP-013", "PDF", recent(), number("SUP-013", "BW"),
                  [("Bürostühle ergonomisch", 4, 189.00, None)], rng))
    for _ in range(2):
        simple(A, Inv(cid(), "A", "SUP-015", "PDF", recent(), number("SUP-015", "PW"), None, rng))
    simple(A, Inv(cid(), "A", "SUP-016", "PDF", recent(), number("SUP-016", "WE"), None, rng))
    bad_iban = "DE" + str((int(SUPPLIERS["SUP-016"]["iban"][2:4]) + 1) % 100).zfill(2) + SUPPLIERS["SUP-016"]["iban"][4:]
    assert not iban_valid(bad_iban)
    simple(A, Inv(cid(), "A", "SUP-016", "PDF", recent(), number("SUP-016", "WE"), None, rng, iban=bad_iban),
           "EXCEPTION", "INVALID_IBAN", "IBAN_CHANGED", notes="IBAN check digits wrong (typo)")
    simple(A, Inv(cid(), "A", "SUP-009", "PDF", recent(), number("SUP-009", "GH"), None, rng), style=2)
    simple(A, Inv(cid(), "A", "N1", "PDF", recent(), number("N1"), None, rng, rc_note=True),
           "EXCEPTION", "NEW_SUPPLIER")
    simple(A, Inv(cid(), "A", "N2", "PDF", recent(), "2026-017", None, rng, s19_note=True),
           "EXCEPTION", "NEW_SUPPLIER")
    simple(A, Inv(cid(), "A", "N3", "PDF", recent(), number("N3"), None, rng),
           "EXCEPTION", "NEW_SUPPLIER")
    # 3 scans without text layer
    for key in ("SUP-006", "SUP-007", "SUP-016"):
        inv = Inv(cid(), "A", key, "UNSUPPORTED", recent(), number(key), None, rng,
                  rc_note=key != "SUP-016")
        simple(A, inv, "EXCEPTION", "UNSUPPORTED_FORMAT", kind="SCAN", subject="Rechnung (Scan)",
               notes="Image-only PDF, no text layer (v1 limitation, D-12)")

    # ======================= SET B: edge cases ======================
    B = "set-b-edge-cases"

    def b(case, key, fmt="PDF", lines=None, d=None, num=None, **f):
        return Inv(case, "B", key, fmt, d or recent(), num or number(key), lines, rng, **f)

    simple(B, b("B01", "SUP-006", rc_note=True), notes="Reverse charge with note: must pass")
    simple(B, b("B02", "SUP-006"), "EXCEPTION", "VAT_MISMATCH", notes="0 % VAT, no legal note")
    simple(B, b("B03", "SUP-008", num="112/2026", s19_note=True), notes="Small business with note: must pass")
    simple(B, b("B04", "SUP-008", num="113/2026"), "EXCEPTION", "VAT_MISMATCH", notes="0 % VAT, §19 note missing")
    simple(B, b("B05", "SUP-004", num="AW-2026-5521", intra_note=True), notes="Intra-EU with both VAT IDs and note")
    simple(B, b("B06", "SUP-004", num="AW-2026-5522", intra_note=True, hide_buyer_vat=True),
           "EXCEPTION", "VAT_MISMATCH", notes="Intra-EU, buyer VAT ID missing (BR-06)")
    simple(B, b("B07", "SUP-012", num="H-57102", lines=[("Übernachtung Einzelzimmer (Montageteam)", 9, 79.00, 0.07),
                                                        ("Frühstück", 9, 12.50, 0.19),
                                                        ("Parkplatz Transporter", 3, 8.00, 0.19)], show_due=True),
           notes="Mixed 7 % + 19 %: must pass, both rates stored")
    small = b("B08", "SUP-013", lines=[("Kabelbinder, Isolierband, Kleinmaterial", 1, 75.00, 0.19)],
              small_amount=True, hide_number=True, hide_supplier_vat=True)
    simple(B, small, notes="Small-amount invoice (≤ €250, §33 UStDV): no number, no VAT ID, no separate VAT. "
                           "Must pass; see OPEN-04", extra="LOW_CONFIDENCE")
    simple(B, b("B09", "SUP-005", num="BG-28811", noneu_note=True), "EXCEPTION", "FOREIGN_CURRENCY", "LOW_CONFIDENCE")
    simple(B, b("B10", "SUP-011", gross_delta=100.00), "EXCEPTION", "TOTAL_MISMATCH",
           notes="Gross = net + VAT + 100.00")
    simple(B, b("B11", "SUP-015", vat_factor=0.18), "EXCEPTION", "TOTAL_MISMATCH",
           notes="VAT shown as 19 % but calculated at 18 %; net + VAT = gross still holds")
    simple(B, b("B12", "SUP-003", lines=[("Lasttrennschalter DC 1000 V", 1, 1234.57, None)], vat_delta=0.01),
           notes="VAT off by €0.01: inside the ±€0.02 tolerance, must pass")
    simple(B, b("B13", "SUP-011", hide_number=True), "EXCEPTION", "MISSING_FIELD", "LOW_CONFIDENCE",
           notes="Invoice number missing on an invoice > €250; see OPEN-04")
    bad = SUPPLIERS["SUP-009"]["iban"][:-1] + str((int(SUPPLIERS["SUP-009"]["iban"][-1]) + 3) % 10)
    assert not iban_valid(bad)
    simple(B, b("B14", "SUP-009", iban=bad), "EXCEPTION", "INVALID_IBAN", "IBAN_CHANGED",
           notes="Checksum fails (last digit changed)")
    changed = iban("DE", "100500009988776655")
    simple(B, b("B15", "SUP-003", iban=changed), "EXCEPTION", "IBAN_CHANGED",
           notes=f"Valid IBAN but different from master data ({SUPPLIERS['SUP-003']['iban']})")
    simple(B, b("B16", "SUP-002", "XRECHNUNG", num="GS-2026-0412",
                lines=[("Preisnachlass Reklamation Wechselrichter", 1, 380.00, None)],
                credit_note=True, credited_invoice="RE-2026-10251"),
           "EXCEPTION", "CREDIT_NOTE", subject="Gutschrift GS-2026-0412", notes="UBL CreditNote, type code 381")
    simple(B, b("B17", "SUP-016", num="WE-GS-2026-077", lines=[("Retoure Akku-Bohrhammer 18 V", 1, 289.00, None)],
                credit_note=True, credited_invoice="WE-2026-10544"),
           "EXCEPTION", "CREDIT_NOTE", subject="Gutschrift WE-GS-2026-077", notes="PDF credit note")
    # B18: same file in two different emails
    orig = b("B18", "SUP-010", "XRECHNUNG")
    name, digest = save(B, orig)
    n1 = email("B", ["B18a"], [name], f"Rechnung {orig.number}")
    t = truth_row(orig, n1, name, digest, base, "APPROVAL", notes="Original"); t["case_id"] = "B18a"; truth.append(t)
    n2 = email("B", ["B18b"], [name], f"Fwd: Rechnung {orig.number}", "Same file forwarded by an employee")
    t = truth_row(orig, n2, name, digest, base, "DUPLICATE", notes="Same file hash, different email (D-33)")
    t["case_id"] = "B18b"; truth.append(t)
    # B19: same invoice, two different files (XML original + PDF copy)
    x = b("B19a", "SUP-014", "XRECHNUNG")
    simple(B, x, notes="Original")
    p = Inv("B19b", "B", "SUP-014", "PDF", x.date, x.number, x.lines, rng, copy=True)
    simple(B, p, "EXCEPTION", "POSSIBLE_DUPLICATE", notes="Same supplier + number as B19a, different file (BR-10)",
           subject=f"Zahlungserinnerung {x.number}", enote="Reminder with a PDF copy")
    # B21-B24: unreadable files
    good = pdf_bytes(b("tmp", "SUP-007", rc_note=True))
    corrupt = bytearray(good[: len(good) // 3]); corrupt[200:260] = bytes(60)
    for case, fname, data, subj, note in [
        ("B21", "Rechnung_2026_4471.pdf", bytes(corrupt), "Rechnung 4471", "Truncated, corrupt PDF"),
        ("B22", "RE-2026-19004.xml", ubl(b("tmp2", "SUP-001", "XRECHNUNG", num="RE-2026-19004"))[:900],
         "Rechnung RE-2026-19004", "Malformed XML (cut off)")]:
        path = os.path.join(out, B, fname)
        with open(path, "wb") as fh:
            fh.write(data)
        files[fname] = hashlib.sha256(data).hexdigest()
        n = email("B", [case], [fname], subj)
        truth.append(dict(case_id=case, set="B", email_no=n, file_name=fname, file_sha256=files[fname],
                          format="UNSUPPORTED", expected_route="EXCEPTION", expected_reason_codes="UNSUPPORTED_FORMAT",
                          notes=note))
    simple(B, b("B23", "SUP-006", "UNSUPPORTED", rc_note=True), "EXCEPTION", "UNSUPPORTED_FORMAT", kind="SCAN",
           subject="Rechnung Dachdecker (gescannt)", notes="Image-only PDF")
    photo = b("B24", "SUP-007", "UNSUPPORTED", rc_note=True)
    name, digest = save(B, photo, kind="JPG")
    n = email("B", ["B24"], [name], "Foto Rechnung Baustelle", "JPG only, no PDF or XML")
    truth.append(dict(case_id="B24", set="B", email_no=n, file_name=name, file_sha256=digest, format="UNSUPPORTED",
                      expected_route="NO_ROW", notes="No PDF/XML attachment: no row, Gmail label no-invoice (US-INT-01)"))
    # B25: two invoices in one email
    i1, i2 = b("B25a", "SUP-013"), b("B25b", "SUP-013")
    n1_, d1 = save(B, i1); n2_, d2 = save(B, i2, style=1)
    n = email("B", ["B25a", "B25b"], [n1_, n2_], "Rechnungen Bürowelt Oktober", "Two invoices in one email")
    truth.append(truth_row(i1, n, n1_, d1, base, "APPROVAL", notes="Two rows from one email"))
    truth.append(truth_row(i2, n, n2_, d2, base, "APPROVAL", notes="Two rows from one email"))
    # B26-B28 new suppliers
    simple(B, b("B26", "N4", rc_note=True), "EXCEPTION", "NEW_SUPPLIER", notes="VIES: valid")
    simple(B, b("B27", "N5", rc_note=True), "EXCEPTION", "NEW_SUPPLIER,VAT_ID_INVALID", notes="VIES: invalid")
    simple(B, b("B28", "N6", s19_note=True), "EXCEPTION", "NEW_SUPPLIER", notes="No VAT ID, VIES not checked")

    # B29-B33 approval boundaries (BR-11)
    for case, net, lv in [("B29", 8403.35, 1), ("B30", 8403.36, 2), ("B31", 42016.80, 2), ("B32", 42016.81, 3)]:
        inv = b(case, "SUP-003", "XRECHNUNG", lines=[("Lieferung Elektromaterial gemäß Auftrag", 1, net, None)])
        assert levels(inv.gross) == lv, (case, inv.gross)
        simple(B, inv, notes=f"Boundary: gross {inv.gross:.2f} -> {lv} approval level(s)")
    big = b("B33", "SUP-001", "XRECHNUNG", lines=[("PV-Modul 440 Wp Glas-Glas, schwarz", 900, 128.50, None),
                                                  ("Hybrid-Wechselrichter 10 kW, 3-phasig", 10, 1890.00, None)])
    simple(B, big, notes="High value, Skonto 2 %: CEO level and priority subject")
    # B34-B36 dates and Skonto
    lost = b("B34", "SUP-002", "XRECHNUNG", d=base - timedelta(days=25))
    simple(B, lost, notes="Skonto deadline already passed on receipt")
    deadline = add_working_days(base, 2)
    pri = b("B35", "SUP-001", "XRECHNUNG", d=deadline - timedelta(days=10))
    simple(B, pri, notes="Skonto deadline within 3 working days: first reminder after 4 h (US-APR-03, Should)")
    simple(B, b("B36", "SUP-009", terms=None), notes="No due date, no terms: due = invoice date + 30, assumed")
    # B37 several errors on one invoice
    simple(B, b("B37", "SUP-007", gross_delta=50.00), "EXCEPTION", "VAT_MISMATCH,TOTAL_MISMATCH",
           notes="All reasons must be reported, not only the first (US-EXC-01)")

    return files, truth, emails


TRUTH_COLS = ["case_id", "set", "email_no", "file_name", "file_sha256", "format", "document_type", "supplier_name",
              "supplier_vat_id", "supplier_tax_number", "buyer_vat_id", "invoice_number", "invoice_date", "currency",
              "net_amount", "vat_amount", "gross_amount", "iban", "vat_treatment", "due_date", "due_date_assumed",
              "skonto_rate", "skonto_deadline", "skonto_amount", "skonto_lost_on_receipt", "expected_supplier_id",
              "expected_cost_centre", "expected_route", "expected_reason_codes", "acceptable_extra_codes",
              "expected_approval_levels", "expected_vies_result", "date_sensitive", "notes"]
SUP_COLS = ["supplier_id", "supplier_name", "vat_id", "tax_number", "vat_id_status", "vat_id_checked_at", "vies_name",
            "iban", "country", "default_cost_centre", "default_vat_treatment", "status", "created_at", "updated_at"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-date", default="2026-10-15")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    base = date.fromisoformat(a.base_date)
    files, truth, emails = build(base, a.out)
    with open(os.path.join(a.out, "ground_truth.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, TRUTH_COLS); w.writeheader()
        for r in truth:
            w.writerow({k: r.get(k, "") for k in TRUTH_COLS})
    with open(os.path.join(a.out, "email_plan.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(emails[0].keys())); w.writeheader(); w.writerows(emails)
    ts = "2026-09-01T09:00:00+02:00"
    with open(os.path.join(a.out, "suppliers_seed.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, SUP_COLS); w.writeheader()
        for k, s in SUPPLIERS.items():
            w.writerow(dict(supplier_id=k, supplier_name=s["name"], vat_id=s["vat"], tax_number=s["tax"],
                            vat_id_status="VALID" if s["vat"] and s["country"] != "US" else "NOT_CHECKED",
                            vat_id_checked_at=ts if s["vat"] else "", vies_name=s["name"] if s["vat"] else "",
                            iban=s["iban"], country=s["country"], default_cost_centre=s["cc"],
                            default_vat_treatment=s["vt"], status="ACTIVE", created_at=ts, updated_at=ts))
    print(f"{len(files)} files, {len(truth)} ground-truth rows, {len(emails)} emails")


if __name__ == "__main__":
    main()
