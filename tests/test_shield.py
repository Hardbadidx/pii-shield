"""Behaviour tests for the detector and the reversible placeholder mode."""
import subprocess
import sys

import pytest

from metrics import ROOT, load
from piishield import PIIShield, luhn_ok, restore

shield = PIIShield()


def found(text):
    return [(e.type, e.value) for e in shield.detect(text)]


@pytest.mark.parametrize("text,expected", [
    ("Write to sarah.lee@gmail.com today", [("EMAIL", "sarah.lee@gmail.com")]),
    ("mail me: jo.tan [at] uni.edu [dot] my", [("EMAIL", "jo.tan [at] uni.edu [dot] my")]),
    ("Call me on +60 12-345 6789", [("PHONE", "+60 12-345 6789")]),
    ("tel 012.345.6789", [("PHONE", "012.345.6789")]),
    ("Card 4111 1111 1111 1111 please", [("CARD", "4111 1111 1111 1111")]),
    ("Amex 3782 822463 10005", [("CARD", "3782 822463 10005")]),
    ("IC 880101-14-5566", [("ID", "880101-14-5566")]),
    ("SSN 123-45-6789", [("ID", "123-45-6789")]),
    ("passport no. A12345678", [("ID", "A12345678")]),
    ("Regards,\nNur Aisyah binti Ahmad", [("NAME", "Nur Aisyah binti Ahmad")]),
    ("Please ask Dr Okonkwo", [("NAME", "Okonkwo")]),
    ("Meeting with Lim Mei Ling", [("NAME", "Lim Mei Ling")]),
    ("my name is ravi a/l kumar and I need help", [("NAME", "ravi a/l kumar")]),
])
def test_detects_each_type(text, expected):
    assert found(text) == expected


@pytest.mark.parametrize("text", [
    "Order 85131377 shipped on 2026-03-14 via MY1234567890. Total RM 129.90.",
    "Test number 4111 1111 1111 1112 fails the checksum.",        # Luhn-invalid
    "Firmware v2.14.3, build 20260314, released 14/03/2026.",
    "Ticket #0123456789 was merged into case 012345678.",          # negative context beats the 0 prefix
    "We flew from Jordan to Florence and saw Victoria Station.",
    "Grace period ends in May. Please Mark the box.",
    "Hotline 1-300-88-1234 is open on Monday.",                   # toll-free business number
])
def test_leaves_non_personal_data_alone(text):
    assert found(text) == []


def test_luhn():
    assert luhn_ok("4111111111111111") and luhn_ok("378282246310005")
    assert not luhn_ok("4111111111111112")


def test_placeholders_are_consistent_and_reversible():
    text = "Sarah Lee (sarah@x.com) wrote. Later sarah@x.com and Sarah Lee wrote again; Tom Brown cc'd."
    r = shield.redact(text)
    assert r.text == "[NAME_1] ([EMAIL_1]) wrote. Later [EMAIL_1] and [NAME_1] wrote again; [NAME_2] cc'd."
    assert r.mapping == {"[NAME_1]": "Sarah Lee", "[EMAIL_1]": "sarah@x.com", "[NAME_2]": "Tom Brown"}
    assert restore(r.text, r.mapping) == text


def test_phone_and_card_keys_ignore_formatting():
    r = shield.redact("Call 012-345 6789 or 0123456789")
    assert r.text == "Call [PHONE_1] or [PHONE_1]"


def test_llm_reply_with_placeholders_is_restored():
    r = shield.redact("Hi, I'm Priya Nair, email priya@example.com. Draft a reply to my landlord.")
    reply = "Dear landlord,\n...\nBest,\n[NAME_1] ([EMAIL_1])"
    assert restore(reply, r.mapping) == "Dear landlord,\n...\nBest,\nPriya Nair (priya@example.com)"


def test_existing_placeholder_text_is_never_reused():
    text = "The template says [EMAIL_1]; my real email is jo@x.com"
    r = shield.redact(text)
    assert r.text == "The template says [EMAIL_1]; my real email is [EMAIL_2]"
    assert restore(r.text, r.mapping) == text


def test_unknown_placeholders_are_left_alone():
    assert restore("[NAME_7] and [EMAIL_1]", {"[EMAIL_1]": "a@b.co"}) == "[NAME_7] and a@b.co"


def test_mask_mode():
    r = shield.redact("Sarah Lee, 4111 1111 1111 1111", mode="mask")
    assert r.text == "[NAME], [CARD]" and r.mapping == {}
    with pytest.raises(ValueError):
        shield.redact("x", mode="hash")


@pytest.mark.parametrize("split", ["dev", "holdout"])
def test_round_trip_on_every_labelled_text(split):
    if not (ROOT / "data" / f"{split}.jsonl").exists():
        pytest.skip("held-out set not written yet")
    for row in load(split):
        r = shield.redact(row["text"])
        assert restore(r.text, r.mapping) == row["text"]


def test_cli(tmp_path):
    f = tmp_path / "note.txt"
    f.write_text("Contact Emily Brown on +44 20 7946 0123", encoding="utf-8")
    run = subprocess.run([sys.executable, "-m", "piishield", "--file", str(f)], capture_output=True, text=True, cwd=ROOT)
    assert run.returncode == 1 and run.stdout.strip() == "Contact [NAME_1] on [PHONE_1]"
    run = subprocess.run([sys.executable, "-m", "piishield", "--mask", "nothing personal here"], capture_output=True, text=True, cwd=ROOT)
    assert run.returncode == 0 and run.stdout.strip() == "nothing personal here"
