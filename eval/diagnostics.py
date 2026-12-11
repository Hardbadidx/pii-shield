"""Post-hoc analysis of the recorded held-out run (does not change the detector).

Answers two questions about the misses:
  1. Names: are the misses the names the word lists do not know?
  2. Numbers: which written formats of cards, IDs and phones were missed?
Writes eval/diagnostics.json.
"""
import json
import re
from collections import defaultdict

from metrics import ROOT, load
from piishield import PIIShield


def fmt(kind: str, v: str) -> str:
    if kind == "CARD":
        if "  " in v: return "groups split by two spaces"
        if "." in v: return "groups split by dots"
        if "-" in v: return "groups split by dashes"
        if " " in v: return "groups split by spaces"
        return "no separators"
    if kind == "ID":
        if re.fullmatch(r"[0-9]{6}-[0-9]{2}-[0-9]{4}", v): return "MyKad with dashes"
        if re.fullmatch(r"[0-9]{12}", v): return "MyKad without separators"
        if re.fullmatch(r"[0-9]{6} [0-9]{2} [0-9]{4}", v): return "MyKad with spaces"
        if re.fullmatch(r"S[0-9]{7}[A-Z]", v): return "Singapore NRIC style"
        if re.fullmatch(r"[0-9]{3} [0-9]{2} [0-9]{4}", v): return "SSN with spaces"
        if re.fullmatch(r"[A-Z][0-9]{7}", v): return "letter + 7 digits"
        return "other"
    if kind == "PHONE":
        if v.startswith("(+"): return "(+60) style country code"
        if v.startswith("00"): return "00 international prefix"
        if v.startswith("+"): return "+country code"
        return "local, leading 0"
    return ""


def main() -> dict:
    shield = PIIShield()
    words = shield.first | shield.ambiguous
    rec = json.loads((ROOT / "eval" / "holdout_first_run.json").read_text(encoding="utf-8"))
    missed = {(m["id"], m["value"]) for m in rec["mistakes"] if m["kind"] == "missed"}
    names = defaultdict(lambda: [0, 0])
    formats = defaultdict(lambda: [0, 0])
    for row in load("holdout"):
        for s in row["spans"]:
            v = row["text"][s["start"]:s["end"]]
            ok = (row["id"], v) not in missed
            if s["type"] == "NAME":
                toks = re.findall(r"[A-Za-zÀ-ÿ'-]+", v)
                known = any(t[:1].upper() + t[1:].lower() in words for t in toks)
                key = ("lower-case" if v == v.lower() else "capitalised") + (", has a word from the name lists" if known else ", no word from the name lists")
                names[key][1] += 1
                names[key][0] += ok
            else:
                key = f"{s['type']}: {fmt(s['type'], v)}"
                formats[key][1] += 1
                formats[key][0] += ok
    out = {
        "note": "Post-hoc analysis of the recorded held-out run. 'hidden' = every character redacted.",
        "names": {k: {"hidden": a, "n": b} for k, (a, b) in sorted(names.items())},
        "formats": {k: {"hidden": a, "n": b} for k, (a, b) in sorted(formats.items())},
        "groups": {},
    }
    by_group = defaultdict(lambda: [0, 0])
    for row in load("holdout"):
        for s in row["spans"]:
            v = row["text"][s["start"]:s["end"]]
            by_group[row["group"]][1] += 1
            by_group[row["group"]][0] += (row["id"], v) not in missed
    out["groups"] = {k: {"hidden": a, "n": b} for k, (a, b) in sorted(by_group.items())}
    (ROOT / "eval" / "diagnostics.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    d = main()
    for section in ("names", "formats", "groups"):
        print(section.upper())
        for k, v in d[section].items():
            print(f"  {k:55} {v['hidden']}/{v['n']}")
