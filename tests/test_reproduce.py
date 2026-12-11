"""Every recorded number must be reproducible from the code and data in this repository."""
import json

import pytest

import diagnostics
import run_dev
import run_holdout
from metrics import ROOT, fingerprint

DATA = ROOT / "data"


def test_detector_is_still_the_frozen_one():
    assert fingerprint() == run_holdout.frozen_hash()


def test_dev_results_reproduce():
    rec = json.loads((ROOT / "eval" / "dev_results.json").read_text(encoding="utf-8"))
    assert run_dev.main(write=False) == rec


def test_holdout_first_run_reproduces():
    assert run_holdout.main(["--verify"]) == 0


def test_holdout_cannot_be_run_twice():
    assert run_holdout.main([]) == 3


def test_diagnostics_reproduce():
    rec = json.loads((ROOT / "eval" / "diagnostics.json").read_text(encoding="utf-8"))
    assert diagnostics.main() == rec


@pytest.mark.parametrize("split", ["dev", "holdout"])
def test_datasets_regenerate_identically(split, tmp_path, monkeypatch):
    import generate
    before = (DATA / f"{split}.jsonl").read_bytes()
    monkeypatch.setattr(generate, "HERE", tmp_path)
    out = generate.main(split)
    assert out.read_bytes() == before


def test_site_data_matches_results():
    import build_site_data
    assert (ROOT / "docs" / "site_data.js").read_text(encoding="utf-8") == build_site_data.render()
