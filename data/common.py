"""Shared helpers for building labelled synthetic texts.

A template is a string with slots such as {NAME} or {ORDER}. render() fills every slot
from a pool's value generators and records the character span of each PII value, so the
labels are exact by construction. Slots in PII_SLOTS are labelled; all other slots are
hard negatives (order numbers, dates, prices ...) that must NOT be redacted.
"""
from __future__ import annotations

import random
import re

PII_SLOTS = {
    "NAME": "NAME", "FIRST": "NAME", "FULLNAME": "NAME", "MALAY": "NAME", "UPNAME": "NAME", "LNAME": "NAME", "LFIRST": "NAME",
    "OBFEMAIL": "EMAIL", "DOTPHONE": "PHONE",
    "EMAIL": "EMAIL", "PHONE": "PHONE", "CARD": "CARD",
    "MYKAD": "ID", "SSN": "ID", "PASSPORT": "ID", "ID": "ID",
}
SLOT_RE = re.compile(r"\{([A-Z0-9_]+)\}")


def luhn_digit(partial: str) -> str:
    total = 0
    for i, ch in enumerate(reversed(partial)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return str((10 - total % 10) % 10)


def card_number(rng: random.Random, prefix: str, length: int) -> str:
    body = prefix + "".join(rng.choice("0123456789") for _ in range(length - len(prefix) - 1))
    return body + luhn_digit(body)


def bad_card_number(rng: random.Random, prefix: str, length: int) -> str:
    good = card_number(rng, prefix, length)
    return good[:-1] + str((int(good[-1]) + rng.randint(1, 9)) % 10)


def group(digits: str, sizes: list[int], sep: str) -> str:
    out, i = [], 0
    for s in sizes:
        out.append(digits[i: i + s])
        i += s
    return sep.join(out)


def render(template: str, rng: random.Random, gen: dict) -> tuple[str, list[dict]]:
    """Fill a template. Values that repeat inside one text (e.g. {FIRST} twice) stay the same."""
    text, spans, pos, cache = [], [], 0, {}
    length = 0
    for m in SLOT_RE.finditer(template):
        lit = template[pos: m.start()]
        text.append(lit)
        length += len(lit)
        slot = m.group(1)
        base = slot.rstrip("0123456789")
        if slot not in cache:
            cache[slot] = gen[base](rng, cache)
        value = cache[slot]
        if base in PII_SLOTS:
            spans.append({"start": length, "end": length + len(value), "type": PII_SLOTS[base]})
        text.append(value)
        length += len(value)
        pos = m.end()
    text.append(template[pos:])
    return "".join(text), spans


def build(templates: list[tuple[str, str]], gen: dict, n_per_template: int, seed: int, prefix: str) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for t_index, (group_name, template) in enumerate(templates):
        for k in range(n_per_template):
            text, spans = render(template, rng, gen)
            rows.append({"id": f"{prefix}-{t_index:03d}-{k}", "group": group_name, "template": t_index,
                         "text": text, "spans": spans})
    return rows
