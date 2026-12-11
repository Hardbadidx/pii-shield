"""Run the frozen detector ONCE on the held-out set and record the result.

  python eval/run_holdout.py            first and only run: writes eval/holdout_first_run.json
  python eval/run_holdout.py --verify   recompute and check it matches the recorded run
"""
import hashlib
import json
import sys
from datetime import datetime, timezone

from metrics import ROOT, evaluate, fingerprint, load
from run_dev import show

OUT = ROOT / "eval" / "holdout_first_run.json"
COMPARED = ("n_texts", "n_values", "per_type", "micro", "fully_hidden", "texts_with_pii", "texts_with_no_leak",
            "false_redactions", "negative_texts", "negative_texts_untouched", "mistakes")


def frozen_hash() -> str:
    for line in (ROOT / "eval" / "FROZEN.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("sha256:"):
            return line.split(":", 1)[1].strip()
    raise SystemExit("FROZEN.txt has no sha256 line")


def main(argv) -> int:
    if fingerprint() != frozen_hash():
        print("Detector files changed since the freeze; the held-out result would not be a first run.")
        return 2
    data = (ROOT / "data" / "holdout.jsonl").read_bytes().replace(b"\r\n", b"\n")
    res = evaluate(load("holdout"))
    if "--verify" in argv:
        rec = json.loads(OUT.read_text(encoding="utf-8"))
        same = all(rec[k] == res[k] for k in COMPARED) and rec["data_sha256"] == hashlib.sha256(data).hexdigest()
        print("held-out run reproduces the recorded first run" if same else "MISMATCH with the recorded first run")
        return 0 if same else 1
    if OUT.exists():
        print(f"{OUT.name} already exists: the held-out set has been used. Use --verify to reproduce it.")
        return 3
    res = {"recorded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "fingerprint": fingerprint(),
           "data_sha256": hashlib.sha256(data).hexdigest(), **res}
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    show(res, "HELD-OUT (first run)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
