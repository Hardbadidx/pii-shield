"""The browser demo must give the same answer as the Python package on every labelled text."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from metrics import ROOT, load
from piishield import PIIShield

EXTRA = ["", "   ", "1234", "Привет, как дела?", "naïve café déjà vu, José Müller", "MY NAME: AHMAD BIN ISMAIL",
         "Ji-woo O'Brien and McDonald", "Mr. Tan Sri said hi", "[EMAIL_1] already here, write to a@b.co",
         "call me on +49 (0)30 1234 5678 or 1-800-12-3456", "my name's priya a/p kumar and i live here",
         "jo at mail dot com, x(at)y(dot)z, Room 12 at 10.30"]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")
def test_python_and_javascript_agree():
    texts = EXTRA + [r["text"] for s in ("dev", "holdout") if (ROOT / "data" / f"{s}.jsonl").exists() for r in load(s)]
    run = subprocess.run(["node", str(Path(__file__).with_name("parity.js"))], input=json.dumps(texts).encode(),
                         capture_output=True, check=True)
    shield = PIIShield()
    for text, js in zip(texts, json.loads(run.stdout), strict=True):
        py = shield.redact(text)
        assert js["text"] == py.text, text
        assert [tuple(e) for e in js["entities"]] == [(e.type, e.value, e.rule) for e in py.entities], text
        assert js["mapping"] == py.mapping, text
