"""Score the detector on the dev set and write eval/dev_results.json."""
import json
from datetime import datetime, timezone

from metrics import ROOT, evaluate, fingerprint, load


def main(write: bool = True) -> dict:
    res = evaluate(load("dev"))
    res["fingerprint"] = fingerprint()
    if write:
        (ROOT / "eval" / "dev_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return res


def show(res: dict, title: str) -> None:
    print(f"{title}: {res['n_texts']} texts, {res['n_values']} PII values")
    print(f"{'type':6} {'P':>6} {'R':>6} {'F1':>6}  fully hidden")
    for t, v in res["per_type"].items():
        print(f"{t:6} {v['precision']:6.3f} {v['recall']:6.3f} {v['f1']:6.3f}  {v['fully_hidden']}/{v['values']}")
    m = res["micro"]
    print(f"{'ALL':6} {m['precision']:6.3f} {m['recall']:6.3f} {m['f1']:6.3f}  {res['fully_hidden']['hidden']}/{res['n_values']}")
    print(f"texts with no leak: {res['texts_with_no_leak']}/{res['texts_with_pii']}; false redactions: {res['false_redactions']}; "
          f"negative texts untouched: {res['negative_texts_untouched']}/{res['negative_texts']}")


if __name__ == "__main__":
    r = main()
    show(r, "DEV")
    for m in r["mistakes"]:
        print(f"  {m['kind']:15} {m['type']:5} {m['value']!r:40} | {m['text'][:110]!r}")
