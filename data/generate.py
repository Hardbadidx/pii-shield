"""Build the labelled JSONL files.  python data/generate.py dev | holdout"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from common import build  # noqa: E402

SPLITS = {"dev": ("pool_a", 7, 11), "holdout": ("pool_b", 7, 2026)}


def main(split: str) -> Path:
    module, n, seed = SPLITS[split]
    pool = __import__(module)
    rows = build(pool.TEMPLATES, pool.GEN, n, seed, split)
    for r in rows:  # labels must point at real text
        for s in r["spans"]:
            assert r["text"][s["start"]:s["end"]].strip() == r["text"][s["start"]:s["end"]]
    out = HERE / f"{split}.jsonl"
    with out.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{split}: {len(rows)} texts, {sum(len(r['spans']) for r in rows)} PII values -> {out.name}")
    return out


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
