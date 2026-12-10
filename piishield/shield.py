"""PII Shield: find and redact personal data in text before it is sent to an LLM.

Five entity types: EMAIL, PHONE, ID (ID-like numbers), CARD (card-like numbers that
pass the Luhn checksum) and NAME. Everything is rule-based and configured in
config.json, so it runs offline with no packages. docs/shield.js is a line-by-line
port for the browser; tests/test_js_parity.py checks that both agree.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.json")
TYPES = ("CARD", "ID", "EMAIL", "PHONE", "NAME")  # also the priority order when spans overlap

UP = "A-ZÀ-ÖØ-Þ"
LO = "a-zß-öø-ÿ"
CAP = f"[{UP}](?:'[{UP}])?[{LO}]+(?:[{UP}][{LO}]+)?(?:-[{UP}]?[{LO}]+)?"
TOKEN_RE = re.compile(f"(?<![{UP}{LO}0-9'])(?:{CAP}|[{UP}]{{2,}}(?:-[{UP}]{{2,}})?)(?![{UP}{LO}0-9])")
LOWER_CUE_RE = re.compile(f"(?:^|[^A-Za-z])(?:my name is|my name's|name:)[ \\t]+([{LO}]+(?: [{LO}/]+){{0,4}})", re.IGNORECASE)

OBF_EMAIL_RE = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+ ?(?:\[at\]|\(at\)| at ) ?[A-Za-z0-9-]+(?: ?(?:\[dot\]|\(dot\)| dot |\.) ?[A-Za-z0-9-]+)+(?![A-Za-z0-9-])", re.IGNORECASE)
EMAIL_RE = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![A-Za-z0-9-])")
CARD_RE = re.compile(r"(?<![0-9])[0-9](?:[ -]?[0-9]){12,18}(?![0-9])")
MYKAD_RE = re.compile(r"(?<![0-9A-Za-z-])([0-9]{2})([0-9]{2})([0-9]{2})-([0-9]{2})-([0-9]{4})(?![0-9A-Za-z])")
ID12_RE = re.compile(r"(?<![0-9A-Za-z])([0-9]{2})([0-9]{2})([0-9]{2})([0-9]{6})(?![0-9A-Za-z])")
SSN_RE = re.compile(r"(?<![0-9A-Za-z-])([0-9]{3})-([0-9]{2})-([0-9]{4})(?![0-9A-Za-z-])")
PASSPORT_RE = re.compile(r"(?<![0-9A-Za-z])[A-Z]{1,2}[0-9]{6,8}(?![0-9A-Za-z])")
PHONE_RE = re.compile(r"(?<![A-Za-z0-9+/.-])(?:\+[0-9]{1,3}[ .-]?)?(?:\([0-9]{1,4}\)[ .-]?)?[0-9]{1,5}(?:[ .-]?[0-9]{2,5}){0,5}(?![0-9])")
DATE_RE = re.compile(r"^(?:[0-9]{4}[-./][0-9]{1,2}[-./][0-9]{1,2}|[0-9]{1,2}[-./][0-9]{1,2}[-./][0-9]{4})$")
PLACEHOLDER_RE = re.compile(r"\[(CARD|ID|EMAIL|PHONE|NAME)_([0-9]+)\]")


def luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _norm(tok: str) -> str:
    """AHMAD -> Ahmad, so upper-case form fields use the same word lists."""
    return tok[0] + tok[1:].lower() if len(tok) > 1 and tok.isupper() else tok


def _word_list_re(words: list[str]) -> re.Pattern:
    alts = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    return re.compile(f"(?<![a-z0-9])(?:{alts})(?![a-z0-9])")


def _last_end(pattern: re.Pattern, text: str) -> int:
    """End index of the last match of pattern in text, or -1."""
    last = -1
    for m in pattern.finditer(text):
        last = m.end()
    return last


@dataclass
class Entity:
    type: str
    start: int
    end: int
    value: str
    placeholder: str = ""
    rule: str = ""


@dataclass
class RedactResult:
    text: str
    entities: list[Entity] = field(default_factory=list)
    mapping: dict[str, str] = field(default_factory=dict)

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for e in self.entities:
            out[e.type] = out.get(e.type, 0) + 1
        return out


class PIIShield:
    def __init__(self, config: dict | None = None):
        cfg = config or json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        self.cfg = cfg
        self.first = set(cfg["first_names"])
        self.ambiguous = set(cfg["ambiguous_first_names"])
        self.surnames = set(cfg["surnames"])
        self.non_name = set(cfg["non_name_words"])
        self.connectors = set(cfg["name_connectors"])
        self.name_like = self.surnames | self.first | self.ambiguous
        self.stop_words = set(cfg["stop_words"])
        self.lower_non_name = {w.lower() for w in cfg["non_name_words"]}
        hon = "|".join(re.escape(h) for h in sorted(cfg["honorifics"], key=len, reverse=True))
        self.honorific_re = re.compile(f"(?:^|[^A-Za-z])(?:{hon})\\.?\\s+$")
        cues = "|".join(re.escape(c) for c in sorted(cfg["name_cues"], key=len, reverse=True))
        self.cue_re = re.compile(f"(?:^|[^A-Za-z])(?:{cues})[,:]?\\s*$", re.IGNORECASE)
        self.phone_ctx = _word_list_re(cfg["phone_context"])
        self.phone_neg = _word_list_re(cfg["phone_negative_context"])
        self.id_ctx = _word_list_re(cfg["id_context"])
        self.passport_ctx = _word_list_re(cfg["passport_context"])
        self.card_prefixes = cfg["card_prefixes"]

    # ---------------------------------------------------------------- detectors
    def _card_prefix_ok(self, digits: str) -> bool:
        for p in self.card_prefixes:
            if "-" in p:
                lo, hi = p.split("-")
                if lo <= digits[: len(lo)] <= hi:
                    return True
            elif digits.startswith(p):
                return True
        return False

    def find_cards(self, text: str) -> list[Entity]:
        out = []
        for m in CARD_RE.finditer(text):
            digits = re.sub(r"[^0-9]", "", m.group())
            if 13 <= len(digits) <= 19 and luhn_ok(digits) and self._card_prefix_ok(digits):
                out.append(Entity("CARD", m.start(), m.end(), m.group(), rule="luhn"))
        return out

    @staticmethod
    def _date_ok(yy: str, mm: str, dd: str) -> bool:
        return 1 <= int(mm) <= 12 and 1 <= int(dd) <= 31

    def find_ids(self, text: str) -> list[Entity]:
        out = []
        for m in MYKAD_RE.finditer(text):
            if self._date_ok(m.group(1), m.group(2), m.group(3)):
                out.append(Entity("ID", m.start(), m.end(), m.group(), rule="mykad"))
        for m in ID12_RE.finditer(text):
            pre = text[max(0, m.start() - 30): m.start()].lower()
            if self._date_ok(m.group(1), m.group(2), m.group(3)) and _last_end(self.id_ctx, pre) >= 0:
                out.append(Entity("ID", m.start(), m.end(), m.group(), rule="mykad_nodash"))
        for m in SSN_RE.finditer(text):
            area, group, serial = m.group(1), m.group(2), m.group(3)
            if area not in ("000", "666") and not area.startswith("9") and group != "00" and serial != "0000":
                out.append(Entity("ID", m.start(), m.end(), m.group(), rule="ssn"))
        for m in PASSPORT_RE.finditer(text):
            pre = text[max(0, m.start() - 40): m.start()].lower()
            if _last_end(self.passport_ctx, pre) >= 0:
                out.append(Entity("ID", m.start(), m.end(), m.group(), rule="passport"))
        return out

    def find_emails(self, text: str) -> list[Entity]:
        out = [Entity("EMAIL", m.start(), m.end(), m.group(), rule="email") for m in EMAIL_RE.finditer(text)]
        for m in OBF_EMAIL_RE.finditer(text):
            tld = re.split(r" ?(?:\[dot\]|\(dot\)| dot |\.) ?", m.group(), flags=re.IGNORECASE)[-1]
            if "@" not in m.group() and len(tld) >= 2 and tld.isalpha():
                out.append(Entity("EMAIL", m.start(), m.end(), m.group(), rule="email_obfuscated"))
        return out

    def find_phones(self, text: str) -> list[Entity]:
        out = []
        for m in PHONE_RE.finditer(text):
            s = m.group()
            digits = re.sub(r"[^0-9]", "", s)
            if not 8 <= len(digits) <= 15 or DATE_RE.match(s):
                continue
            if len(digits) == 10 and digits[:4] in ("1300", "1800", "1700"):
                continue  # Malaysian toll-free business lines are not personal data
            pre = text[max(0, m.start() - 30): m.start()].lower()
            neg = _last_end(self.phone_neg, pre)
            if "#" in pre[-3:]:
                neg = len(pre)
            ctx = _last_end(self.phone_ctx, pre)
            shape = s[0] == "(" or (s[0] == "0" and len(digits) >= 9)
            if s[0] == "+" or ctx > neg or (shape and neg < 0):
                out.append(Entity("PHONE", m.start(), m.end(), s, rule="phone"))
        return out

    def _runs(self, text: str):
        """Group capitalised words into runs that could be one person's name."""
        runs, cur = [], []
        for m in TOKEN_RE.finditer(text):
            tok = _norm(m.group())
            if tok in self.non_name:
                if cur:
                    runs.append(cur)
                cur = []
                continue
            if cur:
                gap = text[cur[-1].end(): m.start()]
                inner = gap[1:-1] if len(gap) >= 2 else ""
                joined = gap == " " or (gap.startswith(" ") and gap.endswith(" ") and inner.lower() in self.connectors) \
                    or gap.lower() in (" al-", " el-")
                if joined and len(cur) < 5:
                    cur.append(m)
                    continue
                runs.append(cur)
            cur = [m]
        if cur:
            runs.append(cur)
        return runs

    def find_names(self, text: str) -> list[Entity]:
        out = []
        for run in self._runs(text):
            words = [_norm(m.group()) for m in run]
            pre = text[max(0, run[0].start() - 40): run[0].start()]
            if self.honorific_re.search(pre):
                rule, first = "honorific", 0
            elif self.cue_re.search(pre):
                rule, first = "cue", 0
            else:
                idx = [i for i, w in enumerate(words) if w in self.first]
                amb = [i for i, w in enumerate(words) if w in self.ambiguous]
                sur = [i for i, w in enumerate(words) if w in self.surnames]
                if idx:
                    first, rule = idx[0], "first_name"
                elif amb and len(words) >= 2 and len(set(amb) | set(sur)) >= 2:
                    first, rule = min(amb + sur), "first_name"  # "Will Smith", "Tan Wei Ming" but not "Florence Italy"
                elif len(words) >= 2 and sur and sur[-1] == len(words) - 1:
                    first, rule = 0, "surname"  # "Rafael Rossi": unknown first name + known surname
                else:
                    continue
                while first > 0 and words[first - 1] in self.name_like:
                    first -= 1  # surname-first names such as "Tan Wei Ming"
            m0, m1 = run[first], run[-1]
            out.append(Entity("NAME", m0.start(), m1.end(), text[m0.start(): m1.end()], rule=rule))
        for m in LOWER_CUE_RE.finditer(text):  # "my name is sarah lee"
            words = m.group(1).split(" ")
            keep = []
            for w in words:
                if w.lower() in self.stop_words or w.lower() in self.lower_non_name:
                    break
                keep.append(w)
            while keep and keep[-1].lower() in self.connectors:
                keep.pop()
            if keep and len(keep[0]) >= 2:
                start = m.start(1)
                value = " ".join(keep)
                out.append(Entity("NAME", start, start + len(value), value, rule="lowercase_cue"))
        return out

    def find_repeated_names(self, text: str, found: list[Entity]) -> list[Entity]:
        """A word already used in a detected name is a name wherever else it appears in the same text."""
        known = set()
        for e in found:
            for tok in TOKEN_RE.findall(e.value):
                tok = _norm(tok)
                if len(tok) >= 3 and tok not in self.non_name:
                    known.add(tok)
        out = []
        for run in self._runs(text):
            if any(run[0].start() < e.end and e.start < run[-1].end() for e in found):
                continue
            words = [_norm(m.group()) for m in run]
            hits = [i for i, w in enumerate(words) if w in known or w in self.name_like]
            if any(w in known for w in words):
                m0 = run[hits[0]]
                out.append(Entity("NAME", m0.start(), run[-1].end(), text[m0.start(): run[-1].end()], rule="repeat"))
        return out

    # ---------------------------------------------------------------- pipeline
    def detect(self, text: str) -> list[Entity]:
        names = self.find_names(text)
        names += self.find_repeated_names(text, names)
        cands = self.find_cards(text) + self.find_ids(text) + self.find_emails(text) + self.find_phones(text) + names
        cands.sort(key=lambda e: (TYPES.index(e.type), -(e.end - e.start), e.start))
        kept: list[Entity] = []
        for e in cands:
            if all(e.end <= k.start or e.start >= k.end for k in kept):
                kept.append(e)
        return sorted(kept, key=lambda e: e.start)

    @staticmethod
    def _key(e: Entity) -> str:
        if e.type in ("PHONE", "CARD", "ID"):
            return e.type + ":" + re.sub(r"[^0-9A-Za-z]", "", e.value).upper()
        if e.type == "EMAIL":
            return "EMAIL:" + e.value.lower()
        return "NAME:" + e.value

    def redact(self, text: str, mode: str = "placeholder") -> RedactResult:
        """mode="placeholder": reversible tags like [EMAIL_1]; mode="mask": [EMAIL]."""
        if mode not in ("placeholder", "mask"):
            raise ValueError("mode must be 'placeholder' or 'mask'")
        entities = self.detect(text)
        counters = {t: 0 for t in TYPES}
        for m in PLACEHOLDER_RE.finditer(text):  # never reuse a tag that is already in the text
            counters[m.group(1)] = max(counters[m.group(1)], int(m.group(2)))
        seen: dict[str, str] = {}
        mapping: dict[str, str] = {}
        parts, pos = [], 0
        for e in entities:
            if mode == "mask":
                e.placeholder = f"[{e.type}]"
            else:
                key = self._key(e)
                if key not in seen:
                    counters[e.type] += 1
                    seen[key] = f"[{e.type}_{counters[e.type]}]"
                    mapping[seen[key]] = e.value
                e.placeholder = seen[key]
            parts.append(text[pos: e.start])
            parts.append(e.placeholder)
            pos = e.end
        parts.append(text[pos:])
        return RedactResult("".join(parts), entities, mapping)


def restore(text: str, mapping: dict[str, str]) -> str:
    """Put the original values back into text (e.g. an LLM reply) that contains placeholders."""
    return PLACEHOLDER_RE.sub(lambda m: mapping.get(m.group(), m.group()), text)
