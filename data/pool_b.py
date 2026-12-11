"""Pool B: HELD-OUT templates and values, written after the detector was frozen (see eval/FROZEN.txt).

New names (several not in the detector's word lists), new phone, email, card and ID formats,
new kinds of text and new look-alike numbers. Nothing here was used to develop the rules.
"""
from __future__ import annotations

from common import bad_card_number, card_number, group

FIRST = ["Chukwuemeka", "Aroha", "Siddharth", "Meera", "Farid", "Yasmin", "Kwame", "Sebastian", "Mathilde", "Elif",
         "Mehmet", "Haruto", "Norhayati", "Thilaga", "Jun Wei", "Xin Yi", "Carlos", "Emma", "Noah", "Charlotte",
         "Benjamin", "Lena", "Felix", "Ingrid", "Amara", "Tomasz", "Freya", "Rizwan", "Anh", "Kiri"]
LAST = ["Okoye", "Mensah", "Nguyen", "Yilmaz", "Kowalski", "Novak", "Andersson", "Jensen", "Fernandes", "Chandran",
        "Govindasamy", "Zainal", "Hashim", "Teoh", "Kwan", "Brennan", "O'Connor", "Schäfer", "Becker", "Lambert",
        "Morel", "Tan", "Kumar", "Smith"]
DOMAINS = ["posteo.de", "proton.me", "firm.co.uk", "student.apu.edu.my", "gmx.net", "icloud.com", "startup.io"]


def digits(rng, n):
    return "".join(rng.choice("0123456789") for _ in range(n))


def full_name(rng, cache):
    first, last = rng.choice(FIRST), rng.choice(LAST)
    cache["_first"], cache["_last"] = first, last
    return f"{first} {last}"


def first_only(rng, cache):
    if "_first" in cache:
        return cache["_first"]
    cache["_first"] = rng.choice(FIRST)
    return cache["_first"]


def lower_first(rng, cache):
    return first_only(rng, cache).lower()


def malay_name(rng, cache):
    first = rng.choice(["Wan Ahmad Faiz", "Norhayati", "Mohd Syahmi", "Nur Izzati", "Tengku Hafiz", "Siti Aminah"])
    rel = "binti" if first in ("Norhayati", "Nur Izzati", "Siti Aminah") else "bin"
    father = rng.choice(["Hashim", "Zainal", "Othman", "Kassim", "Mahmud"])
    cache["_first"], cache["_last"] = first, father
    return f"{first} {rel} {father}"


def email(rng, cache):
    f = (cache.get("_first") or rng.choice(FIRST)).lower().replace(" ", "")
    l = (cache.get("_last") or rng.choice(LAST)).lower().replace("'", "").replace("ä", "ae")
    kind = rng.randrange(5)
    if kind == 0:
        return f"{f}+shop@{rng.choice(DOMAINS)}"
    if kind == 1:
        return f"{f[0].upper()}.{l.capitalize()}@Firm.CO.UK"
    if kind == 2:
        return f"{f}.{l}@mail.{rng.choice(DOMAINS)}"
    if kind == 3:
        return f"{l}{rng.randint(1990, 2004)}@{rng.choice(DOMAINS)}"
    return f"{f}-{l}@{rng.choice(DOMAINS)}"


def obf_email(rng, cache):
    f = (cache.get("_first") or rng.choice(FIRST)).lower().replace(" ", "")
    dom = rng.choice(DOMAINS)
    host, tld = dom.rsplit(".", 1)
    return rng.choice([f"{f} (at) {host} (dot) {tld}", f"{f} AT {host} DOT {tld}", f"{f}[at]{host}.{tld}", f"{f} at {dom}"])


def phone(rng, cache):
    kind = rng.randrange(8)
    if kind == 0:
        return f"+65 9{digits(rng, 3)} {digits(rng, 4)}"
    if kind == 1:
        return f"+49 (0)151 {digits(rng, 4)} {digits(rng, 4)}"
    if kind == 2:
        return f"+60-3-{digits(rng, 4)} {digits(rng, 4)}"
    if kind == 3:
        return f"011-{digits(rng, 4)} {digits(rng, 4)}"
    if kind == 4:
        return f"+91 98{digits(rng, 3)} {digits(rng, 5)}"
    if kind == 5:
        return f"(+60) 12 {digits(rng, 3)} {digits(rng, 4)}"
    if kind == 6:
        return f"+33 6 {digits(rng, 2)} {digits(rng, 2)} {digits(rng, 2)} {digits(rng, 2)}"
    return f"0049 30 {digits(rng, 7)}"


def card(rng, cache):
    kind = rng.randrange(5)
    if kind == 0:
        return group(card_number(rng, "6011", 16), [4, 4, 4, 4], " ")
    if kind == 1:
        return group(card_number(rng, "35", 16), [4, 4, 4, 4], "-")
    if kind == 2:
        return group(card_number(rng, "4", 16), [4, 4, 4, 4], ".")
    if kind == 3:
        return card_number(rng, rng.choice(["2221", "2500", "2720"]), 16)
    return group(card_number(rng, "4", 16), [4, 4, 4, 4], "  ")


def id_number(rng, cache):
    yymmdd = f"{rng.randint(70, 99):02d}{rng.randint(1, 12):02d}{rng.randint(1, 28):02d}"
    kind = rng.randrange(5)
    if kind == 0:
        return f"{yymmdd}{rng.choice(['10', '14', '08'])}{digits(rng, 4)}"   # MyKad, no dashes
    if kind == 1:
        return f"{yymmdd} {rng.choice(['10', '14', '08'])} {digits(rng, 4)}"  # MyKad with spaces
    if kind == 2:
        return f"S{digits(rng, 7)}{rng.choice('ABCDEFGHIZJ')}"              # Singapore NRIC style
    if kind == 3:
        return f"{rng.randint(100, 665):03d} {rng.randint(10, 99):02d} {rng.randint(1000, 9999):04d}"  # SSN with spaces
    return f"{rng.choice('CFGHJK')}{digits(rng, 7)}"                       # passport-style, 1 letter + 7 digits


GEN = {
    "NAME": full_name, "FIRST": first_only, "LFIRST": lower_first, "MALAY": malay_name,
    "EMAIL": email, "OBFEMAIL": obf_email, "PHONE": phone, "CARD": card, "ID": id_number,
    "ORDER": lambda r, c: f"INV-2026-{digits(r, 5)}",
    "IP": lambda r, c: f"192.168.{r.randint(0, 255)}.{r.randint(1, 254)}",
    "IBAN": lambda r, c: f"DE{digits(r, 2)} {digits(r, 4)} {digits(r, 4)} {digits(r, 4)} {digits(r, 4)} {digits(r, 2)}",
    "DATE": lambda r, c: f"{r.randint(1, 28):02d}.{r.randint(1, 12):02d}.2026",
    "AMOUNT": lambda r, c: f"EUR {r.randint(1, 9)}.{digits(r, 3)},{r.choice(['00', '50'])}",
    "TRACK": lambda r, c: f"1Z {digits(r, 3)} AA1 {digits(r, 2)} {digits(r, 4)} {digits(r, 3)}",
    "ISBN": lambda r, c: f"978-3-{digits(r, 2)}-{digits(r, 6)}-{digits(r, 1)}",
    "BADCARD": lambda r, c: bad_card_number(r, "5", 16),
    "MASKED": lambda r, c: f"**** **** **** {digits(r, 4)}",
    "HOURS": lambda r, c: f"{r.choice(['0900', '0830', '1000'])}-{r.choice(['1730', '1800', '2200'])}",
    "BOOKREF": lambda r, c: f"{digits(r, 4)} {digits(r, 4)} {digits(r, 2)}",
}

TEMPLATES = [
    ("support", "Subject: refund\nFrom: {NAME} <{EMAIL}>\nI returned the item on {DATE} but no refund yet. Invoice {ORDER}."),
    ("support", "hi its {LFIRST}, cant log in. my mobile is {PHONE} if easier"),
    ("support", "Please update the delivery contact to {NAME}, {PHONE}. Tracking {TRACK}."),
    ("support", "Payment failed for card {CARD}, holder {NAME}. Amount {AMOUNT}."),
    ("support", "Can someone from billing email {OBFEMAIL}? Thanks!"),
    ("hr", "Onboarding checklist for {NAME}: ID {ID}, laptop issued, badge pending."),
    ("hr", "{NAME} will cover for {NAME2} during leave ({DATE} to {DATE2})."),
    ("hr", "Candidate {MALAY} accepted the offer. Personal email: {EMAIL}."),
    ("hr", "Payslip query raised by {FIRST}. Reach {FIRST} at {PHONE}."),
    ("table", "Name | Phone | Email\n{NAME} | {PHONE} | {EMAIL}\n{NAME2} | {PHONE2} | {EMAIL2}"),
    ("table", "full_name,id_number,card\n{NAME},{ID},{CARD}"),
    ("crm", "Met {NAME} at the Berlin expo. Wants a demo next week; prefers {OBFEMAIL}."),
    ("crm", "Deal owner: {NAME}. Customer contact {NAME2} ({EMAIL2}). Value {AMOUNT}."),
    ("chat", "ok so {LFIRST} said to send it to {EMAIL} lol"),
    ("chat", "new number!! {PHONE} - {FIRST}"),
    ("chat", "can u pay with my card {CARD} exp 11/29 cvv on the back"),
    ("travel", "Traveller {NAME}, passport {ID}, seat 14C on {DATE}. Emergency contact {NAME2} {PHONE}."),
    ("travel", "Hotel guest list: {NAME}; {NAME2}; {NAME3}."),
    ("medical", "Referral: {NAME} (DOB {DATE}), ID {ID}. GP contact {PHONE}."),
    ("medical", "{FIRST} missed the {DATE} appointment, please call {PHONE}."),
    ("multilingual", "Saya {MALAY}, nombor telefon saya {PHONE}."),
    ("multilingual", "Ich heiße {NAME} und meine E-Mail ist {EMAIL}."),
    ("multilingual", "Hola, soy {NAME}. Mi tarjeta es {CARD}."),
    ("signature", "Kind regards\n\n{NAME} | Data Protection Officer | {PHONE} | {EMAIL}"),
    ("signature", "--\n{NAME}\nM: {PHONE}"),
    ("notes", "Interview notes: {FIRST} has 3 years of Python. {FIRST} asked about remote work."),
    # negatives only (new look-alikes)
    ("negative", "Invoice {ORDER} for {AMOUNT} was paid on {DATE} from IBAN {IBAN}."),
    ("negative", "Server {IP} restarted; office hours {HOURS}; parcel {TRACK} is in transit."),
    ("negative", "Booking reference {BOOKREF} confirmed. ISBN {ISBN} is out of stock."),
    ("negative", "Card ending {MASKED} was charged. Code {BADCARD} failed validation."),
    ("negative", "The Grace Hopper Award and the Paris Agreement were discussed on Jalan Tun Razak."),
    ("negative", "Apple Watch, Johnson & Johnson and Victoria Secret reported results in June and August."),
    ("negative", "Release Notes: Smart Reply now drafts answers. Support Hours are {HOURS} on weekdays."),
    ("negative", "Order no. {BOOKREF} ships from Hamburg on {DATE}; customs code 8471.30.00."),
]
