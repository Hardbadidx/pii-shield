"""Command line: python -m piishield "text"  |  python -m piishield --file notes.txt [--mask] [--json]"""
import argparse
import json
import sys

from .shield import PIIShield


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="piishield", description="Redact personal data from text.")
    p.add_argument("text", nargs="?", help="text to redact (or use --file / stdin)")
    p.add_argument("--file", help="read text from this file")
    p.add_argument("--mask", action="store_true", help="use [EMAIL] style masks instead of reversible [EMAIL_1] placeholders")
    p.add_argument("--json", action="store_true", help="print redacted text, entities and mapping as JSON")
    a = p.parse_args(argv)
    if a.file:
        with open(a.file, encoding="utf-8") as f:
            text = f.read()
    elif a.text is not None:
        text = a.text
    else:
        text = sys.stdin.read()
    r = PIIShield().redact(text, mode="mask" if a.mask else "placeholder")
    if a.json:
        print(json.dumps({"text": r.text, "entities": [{"type": e.type, "value": e.value, "placeholder": e.placeholder} for e in r.entities],
                          "mapping": r.mapping}, ensure_ascii=False, indent=2))
    else:
        print(r.text)
    return 1 if r.entities else 0


if __name__ == "__main__":
    sys.exit(main())
