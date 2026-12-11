"""Scoring shared by run_dev.py, run_holdout.py and the tests."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from piishield import TYPES, PIIShield  # noqa: E402

FROZEN_FILES = ["piishield/shield.py", "piishield/config.json", "docs/shield.js"]


def fingerprint() -> str:
    h = hashlib.sha256()
    for f in FROZEN_FILES:
        h.update(f.encode())
        h.update((ROOT / f).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def load(split: str) -> list[dict]:
    with (ROOT / "data" / f"{split}.jsonl").open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _overlap(a, b) -> bool:
    return a["start"] < b["end"] and b["start"] < a["end"]


def _prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f, 4)}


def evaluate(rows: list[dict], shield: PIIShield | None = None) -> dict:
    """Entity-level scores per type, plus the safety view: was every value fully hidden?

    A prediction is correct (TP) when it has the right type and overlaps a labelled value.
    A value is "fully hidden" when every character of it is inside some redaction (any type).
    A "false redaction" is a redaction that touches no labelled value at all.
    """
    shield = shield or PIIShield()
    counts = {t: {"tp": 0, "fp": 0, "fn": 0} for t in TYPES}
    hidden = {t: [0, 0] for t in TYPES}
    mistakes = []
    texts_with_pii = texts_clean = 0
    false_redactions = 0
    neg_texts = neg_texts_untouched = 0
    for r in rows:
        gold = r["spans"]
        pred = [{"start": e.start, "end": e.end, "type": e.type, "value": e.value} for e in shield.detect(r["text"])]
        used = set()
        for g in gold:
            match = next((i for i, p in enumerate(pred) if i not in used and p["type"] == g["type"] and _overlap(p, g)), None)
            if match is None:
                counts[g["type"]]["fn"] += 1
            else:
                used.add(match)
                counts[g["type"]]["tp"] += 1
        for i, p in enumerate(pred):
            if i not in used:
                counts[p["type"]]["fp"] += 1
        leaked_here = False
        for g in gold:
            covered = all(any(p["start"] <= c < p["end"] for p in pred) for c in range(g["start"], g["end"]))
            hidden[g["type"]][1] += 1
            if covered:
                hidden[g["type"]][0] += 1
            else:
                leaked_here = True
                mistakes.append({"kind": "missed", "id": r["id"], "group": r["group"], "type": g["type"],
                                 "value": r["text"][g["start"]:g["end"]], "text": r["text"]})
        for p in pred:
            if not any(_overlap(p, g) for g in gold):
                false_redactions += 1
                mistakes.append({"kind": "false_redaction", "id": r["id"], "group": r["group"], "type": p["type"],
                                 "value": p["value"], "text": r["text"]})
        if gold:
            texts_with_pii += 1
            texts_clean += not leaked_here
        if r["group"] == "negative":
            neg_texts += 1
            neg_texts_untouched += not pred
    per_type = {t: {**_prf(**counts[t]), "values": hidden[t][1], "fully_hidden": hidden[t][0]} for t in TYPES}
    tot = {k: sum(counts[t][k] for t in TYPES) for k in ("tp", "fp", "fn")}
    n_values = sum(h[1] for h in hidden.values())
    n_hidden = sum(h[0] for h in hidden.values())
    return {
        "n_texts": len(rows),
        "n_values": n_values,
        "per_type": per_type,
        "micro": _prf(**tot),
        "fully_hidden": {"hidden": n_hidden, "values": n_values, "rate": round(n_hidden / n_values, 4) if n_values else 0.0},
        "texts_with_pii": texts_with_pii,
        "texts_with_no_leak": texts_clean,
        "false_redactions": false_redactions,
        "negative_texts": neg_texts,
        "negative_texts_untouched": neg_texts_untouched,
        "mistakes": mistakes,
    }
