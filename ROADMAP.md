# Roadmap

中文：[`ROADMAP.zh.md`](ROADMAP.zh.md) · back to the [README](README.md)

What is planned next, in no particular order and with no dates: nothing here is a promise, and an item is crossed out
only when it ships and its [`CHANGELOG.md`](CHANGELOG.md) entry says so. What does not work yet is listed in the README
under [What it does not do](README.md#what-it-does-not-do).

- **A better refusal rule.** A question about something near what the memory holds still gets an answer. The gate was
  analysed twice and no rule beat it: set 14 on LongMemEval, and set 37, which tried 216 coverage rules on LongMemEval,
  LoCoMo and our own sets and found the best refusing only 3 more within a 1-point loss of answers
  ([`NUMBERS.md`](docs/NUMBERS.md)); a different kind of signal is needed.
- **A public side-by-side evaluation.** Take part in a comparison someone else runs, with questions we did not write.
- **Backfill everything after the install.** One command that brings in the whole history and distills it in batches,
  instead of the newest 40 by default.
- **Learning at the end of a session.** Have the session-end hook start the learning step, so it does not depend on the
  agent calling a tool (in real sessions it almost never does).
- **Lookup across languages.** A question in one language finding pages written in another.
- **An optional local semantic layer.** Local embeddings were measured and not shipped
  ([`DENSE-OPTIN.md`](docs/DENSE-OPTIN.md)); the question is whether one can be added without losing the refusals.
- **npm.** Publish the JavaScript client (the Python package is on PyPI as `krouter-memory` since 2.2.1).
- **Windows, by hand: the install and the apps.** The plugin's hooks were run on a real Windows 11 machine (2.2.0); the one-line install and the apps there were not.
- **Fewer tokens on a large vault.** At 1,110 pages the defaults still bring 43 of 48 mentions (set 56), but a message costs the host 2.4 times the input tokens: the session index lists every title.

## Done

- **PyPI** (2.2.1): `pip install krouter-memory`, published from each release by Trusted Publishing.
- **The host decides from the pages** (2.3.0): the lookup's first five pages with their closest passages and the mention hook's candidate names go to the host model, on by default (set 55).
- **Windows plugin hooks** (2.2.0): they reach a Python that runs, not the Store alias; run on a real Windows 11 machine.
- **The knowledge base as a named layer** (2.1.0): `krouter kb add` declares a folder of reference
  material; the receipt lists it apart under `knowledge_base:`, it sets no confidence, and when only it matches the
  first line is `memory: none`; `krouter kb suggest` proposes folders, `krouter kb import` brings in PDF, Word and HTML
  ([`CHANGELOG.md`](CHANGELOG.md)).
