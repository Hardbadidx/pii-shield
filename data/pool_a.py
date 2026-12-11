"""Pool A: templates and values used for the DEV set (what the rules were developed against)."""
from __future__ import annotations

from common import bad_card_number, card_number, group

FIRST = ["Aisyah", "Ahmad", "Farah", "Hafiz", "Nurul", "Siti", "Amir", "Liyana", "Priya", "Ravi", "Arjun", "Kavitha",
         "Deepa", "Sanjay", "Wei Ming", "Mei Ling", "Jia Hui", "Kok Wai", "Sarah", "James", "Emily", "Daniel", "Olivia",
         "Thomas", "Laura", "Lukas", "Hannah", "Stefan", "Sophie", "Matteo", "Lucia", "Yuki", "Kenji", "Omar", "Layla",
         "Chidi", "Thandiwe", "Bjorn", "Ingrid", "Rafael", "Zara"]
LAST = ["Tan", "Lim", "Lee", "Wong", "Ng", "Chan", "Rahman", "Ismail", "Abdullah", "Kumar", "Nair", "Pillai", "Sharma",
        "Smith", "Johnson", "Brown", "Taylor", "Wilson", "Müller", "Schmidt", "Fischer", "Weber", "Rossi", "Garcia",
        "Tanaka", "Sato", "Haddad", "Okafor"]
CHINESE = {"Wei Ming", "Mei Ling", "Jia Hui", "Kok Wai"}
DOMAINS = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "company.com.my", "mail.example.org", "uni.edu.my", "web.de"]
CITIES = ["Kuala Lumpur", "Penang", "Berlin", "Munich", "London", "Singapore", "Johor Bahru", "Hamburg"]
PRODUCTS = ["Galaxy Tab", "Model X2 Router", "Office Chair Pro", "AirFlow Fan", "Nova Phone", "Summit Backpack"]


def full_name(rng, cache):
    first, last = rng.choice(FIRST), rng.choice(LAST)
    cache["_first"], cache["_last"] = first, last
    if first in CHINESE and rng.random() < 0.6:
        cache["_last"] = rng.choice(["Tan", "Lim", "Lee", "Wong", "Ng", "Chan"])
        return f"{cache['_last']} {first}"
    return f"{first} {last}"


def first_only(rng, cache):
    if "NAME" in cache and "_first" in cache:
        return cache["_first"]
    first = rng.choice(FIRST)
    cache["_first"] = first
    return first


MALAY_M = ["Ahmad", "Muhammad Hafiz", "Amir", "Syafiq", "Khairul Anuar", "Zulkifli"]
MALAY_F = ["Nur Aisyah", "Siti Nurhaliza", "Farah", "Nurul Izzah", "Liyana"]
MALAY_FATHER = ["Ismail", "Abdullah", "Rahman", "Yusof", "Hassan", "Osman"]
INDIAN = ["Ravi", "Arjun", "Saravanan", "Ganesh", "Priya", "Kavitha", "Meena"]
INDIAN_FATHER = ["Kumar", "Muthu", "Raman", "Subramaniam", "Krishnan"]


def malay_name(rng, cache):
    if rng.random() < 0.5:
        first, rel = rng.choice(MALAY_M), "bin"
    else:
        first, rel = rng.choice(MALAY_F), "binti"
    if rng.random() < 0.3:
        first, rel = rng.choice(INDIAN), rng.choice(["a/l", "a/p"])
        father = rng.choice(INDIAN_FATHER)
    else:
        father = rng.choice(MALAY_FATHER)
    cache["_first"], cache["_last"] = first, father
    return f"{first} {rel} {father}"


def upper_name(rng, cache):
    return (malay_name(rng, cache) if rng.random() < 0.5 else full_name(rng, cache)).upper()


def lower_name(rng, cache):
    return full_name(rng, cache).lower()


def obf_email(rng, cache):
    e = email(rng, cache)
    user, dom = e.split("@")
    host, tld = dom.rsplit(".", 1)
    return rng.choice([f"{user} [at] {host} [dot] {tld}", f"{user}(at){host}(dot){tld}", f"{user} at {host} dot {tld}"])


def dot_phone(rng, cache):
    return rng.choice([f"01{rng.choice('2345679')}.{digits(rng, 3)}.{digits(rng, 4)}", f"+60 1{rng.choice('2345679')} {digits(rng, 3)} {digits(rng, 4)}"])


def email(rng, cache):
    first = cache.get("_first") or rng.choice(FIRST)
    last = cache.get("_last") or rng.choice(LAST)
    f, l = first.lower().replace(" ", ""), last.lower().replace("ü", "ue")
    user = rng.choice([f"{f}.{l}", f"{f[0]}{l}", f"{f}{rng.randint(1, 99)}", f"{l}.{f}", f"{f}_{l}"])
    return f"{user}@{rng.choice(DOMAINS)}"


def digits(rng, n):
    return "".join(rng.choice("0123456789") for _ in range(n))


def phone(rng, cache):
    kind = rng.randrange(7)
    if kind == 0:
        return f"+60 1{rng.choice('2345679')}-{digits(rng, 3)} {digits(rng, 4)}"
    if kind == 1:
        return f"01{rng.choice('2345679')}-{digits(rng, 3)} {digits(rng, 4)}"
    if kind == 2:
        return f"+44 20 {digits(rng, 4)} {digits(rng, 4)}"
    if kind == 3:
        return f"+49 30 {digits(rng, 8)}"
    if kind == 4:
        return f"(03) {digits(rng, 4)} {digits(rng, 4)}"
    if kind == 5:
        return f"+1 415-555-{digits(rng, 4)}"
    return f"01{rng.choice('2345679')}{digits(rng, 7)}"


def card(rng, cache):
    kind = rng.randrange(4)
    if kind == 0:
        return group(card_number(rng, "4", 16), [4, 4, 4, 4], " ")
    if kind == 1:
        return group(card_number(rng, rng.choice(["51", "53", "55"]), 16), [4, 4, 4, 4], "-")
    if kind == 2:
        return card_number(rng, "4", 16)
    return group(card_number(rng, rng.choice(["34", "37"]), 15), [4, 6, 5], " ")


def mykad(rng, cache):
    return f"{rng.randint(60, 99):02d}{rng.randint(1, 12):02d}{rng.randint(1, 28):02d}-{rng.choice(['01', '05', '07', '08', '10', '14'])}-{digits(rng, 4)}"


def ssn(rng, cache):
    return f"{rng.randint(100, 665):03d}-{rng.randint(10, 99):02d}-{rng.randint(1000, 9999):04d}"


def passport(rng, cache):
    return f"{rng.choice('AHK')}{digits(rng, 8)}"


GEN = {
    "NAME": full_name, "FIRST": first_only, "EMAIL": email, "PHONE": phone, "CARD": card,
    "MALAY": malay_name, "UPNAME": upper_name, "LNAME": lower_name, "OBFEMAIL": obf_email, "DOTPHONE": dot_phone,
    "MYKAD": mykad, "SSN": ssn, "PASSPORT": passport,
    # hard negatives: look like PII to a careless regex, but are not personal data
    "ORDER": lambda r, c: f"{r.randint(10000000, 99999999)}",
    "TRACK": lambda r, c: f"MY{digits(r, 10)}",
    "DATE": lambda r, c: r.choice([f"2026-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}", f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/2026"]),
    "AMOUNT": lambda r, c: f"RM {r.randint(10, 4999)}.{r.choice(['00', '50', '90'])}",
    "BADCARD": lambda r, c: group(bad_card_number(r, "4", 16), [4, 4, 4, 4], " "),
    "VERSION": lambda r, c: f"v{r.randint(1, 9)}.{r.randint(0, 20)}.{r.randint(0, 9)}",
    "CITY": lambda r, c: r.choice(CITIES),
    "PRODUCT": lambda r, c: r.choice(PRODUCTS),
    "TIME": lambda r, c: f"{r.randint(8, 18)}:{r.choice(['00', '15', '30', '45'])}",
    "TICKET": lambda r, c: f"{r.randint(100000, 999999)}",
}

TEMPLATES = [
    ("support", "Hi, my name is {NAME} and my order {ORDER} has not arrived. You can reach me at {PHONE} or {EMAIL}."),
    ("support", "Dear Support,\nI was charged twice ({AMOUNT}) on my card {CARD}. Please refund one payment.\nRegards,\n{NAME}"),
    ("support", "Customer: {NAME}\nEmail: {EMAIL}\nPhone: {PHONE}\nIssue: {PRODUCT} stopped charging after update {VERSION}."),
    ("support", "Ticket #{TICKET}: {FIRST} says the parcel {TRACK} was left at the wrong door in {CITY}. Call back on {PHONE}."),
    ("support", "Hello, this is {NAME}. I changed my email to {EMAIL}, please update order {ORDER}."),
    ("support", "Please cancel booking {TICKET} made on {DATE}. The card used was {CARD}. Thanks, {FIRST}"),
    ("hr", "Employee: {NAME}\nIC: {MYKAD}\nStart date: {DATE}\nPersonal email: {EMAIL}"),
    ("hr", "Reminder for Mr {NAME}: please bring your passport ({PASSPORT}) to the {TIME} visa appointment."),
    ("hr", "Dr {NAME} approved the leave request for {FIRST2} on {DATE}. Contact HR at {EMAIL} with questions."),
    ("hr", "New hire in {CITY}: {NAME}, SSN {SSN}, mobile {PHONE}."),
    ("hr", "Ms {NAME} asked to update her bank details before payroll on {DATE}."),
    ("crm", "Lead from the {CITY} fair: {NAME} ({EMAIL}), interested in {PRODUCT}. Follow up on {DATE}."),
    ("crm", "Spoke to {NAME} today. Prefers WhatsApp: {PHONE}. Budget about {AMOUNT}."),
    ("crm", "Call summary: {FIRST} from {CITY} wants a quote for 20 units of {PRODUCT}. Email {EMAIL}."),
    ("chat", "hey can you check why my payment failed? card is {CARD} exp 09/28"),
    ("chat", "it's {FIRST} again, my number changed to {PHONE}"),
    ("chat", "Thanks {FIRST}! I'll send the invoice to {EMAIL} by {TIME}."),
    ("booking", "Booking for {NAME}, passport {PASSPORT}, flight on {DATE} at {TIME}. Contact: {PHONE}."),
    ("booking", "Guest {NAME} checked in to room 1204 on {DATE}. Card on file: {CARD}."),
    ("medical", "Patient: {NAME}, IC {MYKAD}, appointment {DATE} {TIME}. Next of kin: {NAME2}, {PHONE}."),
    ("medical", "Hello Dr {NAME}, please send the lab results for {FIRST2} to {EMAIL}."),
    ("signature", "Best regards,\n{NAME}\nSenior Analyst\nTel: {PHONE}\n{EMAIL}"),
    ("signature", "Cheers,\n{FIRST}\nSent from {PRODUCT}"),
    ("mixed", "{NAME} ({MYKAD}) paid {AMOUNT} with {CARD}; receipt sent to {EMAIL}."),
    ("form", "NAME: {UPNAME}\nIC NO: {MYKAD}\nTEL: {PHONE}\nEMAIL: {EMAIL}"),
    ("hr", "Application from {MALAY}, IC {MYKAD}. Interview with {NAME2} on {DATE}."),
    ("chat", "my name is {LNAME} and my email is {OBFEMAIL}"),
    ("chat", "ping me on {DOTPHONE} or mail {OBFEMAIL} pls"),
    ("crm", "{FIRST}'s flight was moved to {DATE}; {NAME2} will drive {FIRST} to the airport."),
    ("support", "The refund for {NAME} was approved by {NAME2}. Card ending used: {CARD}."),
    # negatives only: numbers and capitalised words that are NOT personal data
    ("negative", "Order {ORDER} shipped on {DATE} via tracking {TRACK}. Total {AMOUNT}."),
    ("negative", "Firmware {VERSION} for the {PRODUCT} is out. Release date {DATE}, build 20260314."),
    ("negative", "Invoice {ORDER} for {AMOUNT} is due on {DATE}. Reference number 4111 2222 3333 4444 is not a card."),
    ("negative", "Test card numbers like {BADCARD} fail the checksum and should be rejected."),
    ("negative", "The {CITY} office opens at {TIME} on Monday. Grace period for returns is 30 days."),
    ("negative", "Ticket #{TICKET} was merged into case {ORDER}. Meeting in Room 12 at {TIME}."),
    ("negative", "Our support team in {CITY} answered 1250 tickets in March. May sales rose by 12 percent."),
    ("negative", "We flew from Jordan to Florence Italy and then took the train to Victoria Station in {CITY}."),
    ("negative", "Call our hotline 1-300-88-1234 or visit Jalan Ampang 12. IBAN-like code DE89 3704 0044 0532 0130 00 is a sample."),
    ("negative", "Please Mark the box and Will it be shipped by {DATE}? Ask the Sales Team in {CITY}."),
]
