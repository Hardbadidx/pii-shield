# PII Shield

Removes personal data (names, email addresses, phone numbers, ID-like numbers and card numbers) from text before it is sent to an LLM, and puts the real values back into the model's reply. Readable rules, no packages, no API key; it runs in plain Python or in the browser.

[![CI](https://github.com/Hardbadidx/pii-shield/actions/workflows/ci.yml/badge.svg)](https://github.com/Hardbadidx/pii-shield/actions/workflows/ci.yml)

**Live demo (paste text, see what the model would see):** https://hardbadidx.github.io/pii-shield/

![PII Shield replaces a customer's name, phone, email and card number with placeholders and restores them in the reply](docs/screenshot.png)

## The problem

People paste customer emails, CVs, support tickets and spreadsheets into AI tools every day. Whatever is pasted leaves the company and may be stored or logged by the provider.

- **Sensitive information disclosure is LLM02**, the second entry in the OWASP Top 10 for LLM applications (2025). OWASP lists personal identifiable information (PII) and financial details among the data at risk, and recommends scrubbing or masking sensitive content (OWASP Gen AI Security Project, 2025).
- In LayerX's *Enterprise AI and SaaS Data Security Report 2025*, as reported by The Register, 45% of enterprise employees use generative AI tools, 77% of those users paste data into them, and **22% of those paste operations include PII or payment card data**. 82% of the pastes came from unmanaged personal accounts (Claburn, 2025).

So a team that builds on LLMs needs a cheap step that removes personal data **before** the prompt leaves, keeps the reply useful, and comes with an honest picture of what it misses. This project builds that step and measures the misses.

## What it does

1. **Finds five kinds of personal data** with readable rules:
   - **CARD**: 13–19 digit numbers that pass the **Luhn checksum** and start like a real card (Visa, Mastercard, Amex, Discover, JCB). Look-alike numbers that fail the checksum are left alone.
   - **ID**: Malaysian MyKad numbers (with a date check), US SSN-style numbers, and passport numbers when the word "passport" is close by.
   - **EMAIL**: normal addresses and written-out ones such as `jo [at] mail [dot] com`.
   - **PHONE**: international and local formats, using nearby words ("call", "mobile" vs "order", "invoice", "#") to tell phone numbers from order numbers.
   - **NAME**: capitalised words after a cue ("Dear", "my name is", "Regards,"), after a title (Mr, Dr, Puan, Encik), or matching first-name and surname lists; Malay and Indian name patterns (`bin`, `binti`, `a/l`, `a/p`); upper-case form fields; repeats of a name already found.
2. **Replaces each value with a placeholder**: `[NAME_1]`, `[EMAIL_1]`, ... The same value always gets the same placeholder, so the model can still tell people apart.
3. **Restores the reply**: placeholders in the model's answer are swapped back for the real values, on your side. A **mask mode** (`[EMAIL]`) is available when nothing should come back.

All rules and word lists live in `piishield/config.json`. `docs/shield.js` is a second implementation for the browser, and a test checks that both give identical output on all 518 labelled texts (280 dev + 238 held-out) plus 12 edge cases.

## How to use it

Requires Python 3.10+. No dependencies for the shield itself.

```bash
git clone https://github.com/Hardbadidx/pii-shield
cd pii-shield
python -m piishield "Hi, I'm Sarah Lee, call me on +60 12-345 6789"
# Hi, I'm [NAME_1], call me on [PHONE_1]
python -m piishield --file ticket.txt --json     # text, entities and placeholder map
python -m piishield --mask --file ticket.txt     # [NAME], [PHONE] ... not reversible
```

```python
from piishield import PIIShield, restore

shield = PIIShield()
safe = shield.redact(user_text)            # safe.text goes to the LLM
reply = call_your_llm(safe.text)           # any model or API
print(restore(reply, safe.mapping))        # real values back in the answer
```

Tests and experiments:

```bash
pip install -r requirements.txt
python -m pytest -q                       # 39 tests, no API key, no downloads
python eval/run_dev.py                    # dev results
python eval/run_holdout.py --verify       # reproduce the recorded held-out run
python eval/diagnostics.py                # where the held-out misses come from
```

## How accurate is it?

**Reliable on the formats it was built for, weak on names it has never seen.** Use it as one layer, not as a guarantee.

**Method.** The rules were developed against a **dev set** of 280 generated texts (518 labelled values, plus 70 texts with look-alike numbers and capitalised words that are *not* personal data). The rules were then **frozen** (SHA-256 in `eval/FROZEN.txt`). Only after that was the **held-out set** written (`data/pool_b.py`): 238 texts with 434 values, new first names and surnames, new phone, card and ID formats, tables, chat messages and German, Spanish and Malay sentences. It was run **once** (`eval/holdout_first_run.json`).

Three ways of counting are used:
- **Precision**: of the things it redacted, how many were really that kind of personal data.
- **Recall**: of the labelled values, how many it found (touching the value is enough).
- **Fully hidden**: of the labelled values, how many had *every* character removed. This is the safety number: a half-redacted name still leaks.

| All types | Dev | Held-out (first and only run) |
|---|---|---|
| Values fully hidden | 518/518 (**100%**) | 268/434 (**61.8%**) |
| Precision | 518/518 (**100%**) | 282/292 (**96.6%**) |
| Recall | 518/518 (**100%**) | 282/434 (**65.0%**) |
| Texts with nothing leaked | 210/210 | 59/182 (**32.4%**) |
| Look-alike texts left untouched | 70/70 | 49/56 (87.5%) |

The dev score is 100% because the rules were tuned on it; on its own it proves nothing. The held-out column is the real result.

**Held-out results by type**

| Type | Precision | Recall | Fully hidden |
|---|---|---|---|
| EMAIL | 100% | 100% | 70/70 |
| PHONE | 89.0% | 96.4% | 79/84 |
| CARD | 100% | 71.4% | 20/28 |
| NAME | 100% | 46.4% | 89/224 |
| ID | 100% | 25.0% | 10/28 |

**Where the misses come from** (`eval/diagnostics.py`, run after the held-out run)

| Kind of value | Fully hidden |
|---|---|
| Capitalised name with a word from the name lists | 67/82 |
| Capitalised name with no word from the name lists | **22/128** |
| Lower-case name in chat ("ok so lena said ...") | **0/14** |
| Card with groups split by spaces, dashes or nothing | 20/20 |
| Card with groups split by dots or two spaces | **0/8** |
| MyKad without separators | 6/7 |
| MyKad with spaces, SSN with spaces, letter + 7 digits | 4/16 |
| Singapore NRIC style (`S1234567D`) | **0/5** |
| Phone with `(+60)` in brackets | **0/5** |
| All other phone formats | 79/79 |

**Known misses**

- **Unknown names.** A name whose words are not in the lists and has no cue nearby is not found: "Interview notes: Mehmet has 3 years of Python." Cues in other languages ("Ich heiße", "soy", "Saya") are not known either.
- **Half-hidden names.** If only one word is in the lists, only that word is removed: "Rizwan Kumar" becomes "Rizwan [NAME_1]".
- **Lower-case names** outside "my name is ...": none of 14 were hidden.
- **Number formats it was not written for**: cards split by dots or double spaces, Singapore NRIC numbers, SSNs and MyKad numbers written with spaces, phone numbers with the country code in brackets. Three ID numbers written with spaces were hidden, but only because the phone rule caught them, so they were labelled as phone numbers.
- **False alarm**: "Order no. 7441 5866 27" was redacted as a phone number in all 7 cases, because "no." is on the phone-context list and comes after "Order".

## Limitations

- All data is synthetic and written from templates; each template appears 7 times with different values, so 34 held-out templates give 238 texts. Treat the per-format rows (4–8 values each) as rough signals.
- The same author wrote the rules and the held-out set, so the held-out set is new wording, but not an independent benchmark.
- Names are the hard part. Rules and word lists cannot know every name; a trained named-entity model (for example spaCy or Microsoft Presidio's NER) would find more, at the cost of a model download.
- It covers five entity types. Addresses, dates of birth, bank account and IBAN numbers, health details and free-text descriptions of people are not detected.
- Restoring uses the first spelling of a value: if "012-345 6789" and "0123456789" both appear, both come back as the first one.
- Placeholders tell the model how many people and numbers are in the text, and the text around them can still identify someone. Redaction reduces risk; it does not make data anonymous in the legal sense.

## Project layout

```text
pii-shield/
├── piishield/
│   ├── shield.py        # detectors, overlap rules, redact() and restore()   (frozen)
│   ├── config.json      # word lists, cues and context words                 (frozen)
│   └── __main__.py      # command line
├── data/
│   ├── common.py        # fills templates and records exact labels
│   ├── pool_a.py        # dev templates and values
│   ├── pool_b.py        # held-out templates, written after the freeze
│   ├── generate.py      # builds dev.jsonl and holdout.jsonl
│   └── dev.jsonl, holdout.jsonl
├── eval/
│   ├── metrics.py, run_dev.py, run_holdout.py, diagnostics.py, build_site_data.py
│   ├── FROZEN.txt       # when the rules were frozen + their SHA-256
│   └── dev_results.json, holdout_first_run.json, diagnostics.json
├── docs/                # browser version (shield.js), page data, screenshot  (shield.js frozen)
├── index.html           # live demo (GitHub Pages)
├── tests/               # 39 pytest tests, incl. Python/JavaScript parity and reproduction of every result file
└── .github/workflows/ci.yml
```

## How this was built

I designed and directed this project and built it with Claude (Anthropic's AI assistant) as a coding partner. Every number above comes from the code and data in this repository and can be reproduced with the tests.

Kshitij Gund · [LinkedIn](https://www.linkedin.com/in/kshitijgund22)

## References

Claburn, T. (2025, October 7). Employees regularly paste company secrets into ChatGPT. *The Register*. https://www.theregister.com/2025/10/07/gen_ai_shadow_it_secrets/

OWASP Gen AI Security Project. (2025). *LLM02:2025 sensitive information disclosure*. https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/

## License

MIT, see [LICENSE](LICENSE).
