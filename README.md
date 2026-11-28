# Gita Guidance

Describe a problem in your own words, for example *"I failed an exam and feel like giving up"* or
*"I can't stop worrying about what people think of me"*. Gita Guidance finds the verse of the
Bhagavad Gita that speaks most directly to it and shows you:

1. **The scripture**: the verse in Sanskrit (Devanagari), its transliteration, an English translation
   and a recitation.
2. **The guidance**:
   - the moment in the Gita where Arjuna faced something similar;
   - what Krishna advised him, with the verses cited;
   - what that means for your situation;
   - two or three concrete things you can do.

It runs **entirely on your own computer, with no internet connection and no accounts**. What you
type is never sent anywhere.

## What it is for (right now)

- **Personal reflection.** A calm place to bring a worry and read what the Gita says about it.
- **Exploring the Gita by theme.** You can browse all 18 chapters and 701 verses. Every verse has a
  plain-English explanation and links to related verses.
- **A base for others to build on.** All content lives in readable JSON files, and the search and
  interface are small enough to change easily.

It is **not** a counsellor, a religious authority, or a replacement for professional help. If the
app detects that someone may be in crisis, it shows helpline numbers before anything else. It also
leaves out verses about death or war that could be misread in that moment.

## How it works

```
your question ─► safety check ──(crisis?)──► helplines first, sensitive verses excluded
              └► search over ~3,600 short texts: real-life sample questions written for each verse
                 + a summary of each verse (meaning-based search + keyword search)
              └► best verse ─► scripture ─► guidance
```

- **No AI model writes anything while you use it.** All translations and guidance were written in
  advance, one verse at a time, and checked by a validator. The Sanskrit always comes unchanged
  from the source dataset.
- The only model involved is a small search model (BAAI/bge-base-en-v1.5, ~210 MB). It matches
  your question to the right verse and runs on an ordinary CPU in about 50 ms per question.

## Caveats: please read before relying on it

- **The content is an unreviewed draft.** The project wrote its own English translations and
  guidance for all 701 verses (published translations are copyrighted). None of it has been reviewed
  by a Sanskrit scholar or anyone from a teaching tradition yet. Treat it as a careful first draft,
  not an authoritative translation.
- **English only.** Questions must be in English. Verses are shown in Sanskrit and English.
- **It picks one verse; it doesn't hold a conversation.** Each question gets its best-matching verse
  and up to two related ones. It can't ask a follow-up question or remember earlier ones.
- **Matching is good, not perfect.** On a 65-question test set, the right verse is the top answer
  88% of the time and in the top three 97% of the time. The test questions were written by the same
  author as the content, so real-world accuracy is probably lower. Questions with nothing to do with
  the Gita (say, "what's the capital of France") get a gentle "this may not be a close match" note.
- **Crisis detection is simple keyword matching.** It catches common phrasings, but it can miss
  indirect ones. The helpline numbers (India, US, UK/Ireland) were correct when added; check them
  before relying on them.
- **Recitation audio has an unclear licence.** The MP3s come from the
  [gita/gita](https://github.com/gita/gita) repository, which doesn't state an audio licence. They
  are downloaded during setup, not stored in this repository. Don't redistribute them until that's
  resolved.
- **It's built to run on one computer, not as a hosted website.** There is no Docker image, rate
  limiting or user accounts. You can open it from your phone on the same Wi-Fi (see below), but
  putting it on the public internet needs more work.
- **First-time setup needs the internet** (about 15 minutes in total) to download Python
  packages, the verse dataset and the search model. After that it works fully offline.

## Setup (once, needs internet)

Requires Linux or macOS with `python3` and `git`. Everything installs inside the project folder;
nothing is installed system-wide.

```bash
git clone https://github.com/darpan-b/gita-guidance.git && cd gita-guidance
python3 -m venv .bootstrap && .bootstrap/bin/pip install uv            # project-local package manager
./uvw sync                                                             # Python 3.12 + dependencies
git clone --depth 1 https://github.com/gita/gita.git data/raw/gita-gita # verses + recitations
./uvw run python scripts/build_db.py                                   # builds the verse database
GITA_OFFLINE=0 ./uvw run python -m gita_guidance.retrieval.index       # downloads the search model, builds the index (~10 min)
```

## Run it

```bash
./uvw run gita-guidance                    # then open http://127.0.0.1:8000
./uvw run gita-guidance --port 8080 --open # another port, and try to open a browser for you
./uvw run gita-guidance --host 0.0.0.0     # reachable from other devices on your Wi-Fi
```

The first start takes a few seconds while the search model loads. Press `Ctrl+C` to stop.

## Project layout

| Path | What |
|---|---|
| `data/enrichment/chNN.json` | translation, explanation, guidance, themes and sample questions for every verse |
| `data/enrichment/STYLE.md` | the writing rules all of that content follows |
| `data/enrichment/themes.json` | the 35 life-situation themes |
| `data/SOURCES.md` | where each piece of data comes from and its rights status |
| `data/helplines.json` | crisis helplines shown offline |
| `scripts/build_db.py` | builds and **validates** the database (banned phrases, citations, counts) |
| `scripts/eval_retrieval.py` | measures search accuracy on `tests/eval_queries.json` |
| `src/gita_guidance/retrieval/` | index building and search |
| `src/gita_guidance/safety.py` | crisis detection |
| `src/gita_guidance/api/app.py` | the local web server (FastAPI); also serves the interface |
| `frontend/web/` | the interface: plain HTML/CSS/JS, fonts bundled, no build step |

## Improving the content

Corrections to translations and guidance are the most valuable contribution.

1. Edit the verse in `data/enrichment/chNN.json`, following `data/enrichment/STYLE.md`.
2. `./uvw run python scripts/build_db.py` and fix any `PROBLEM:` lines it prints.
3. `./uvw run python -m gita_guidance.retrieval.index` to rebuild search (~10 min on CPU).
4. `./uvw run python scripts/eval_retrieval.py` and `./uvw run pytest -q` to check nothing got worse.

## Sources and rights

- Sanskrit text and transliteration: [gita/gita](https://github.com/gita/gita) (Unlicense).
- English translations and guidance: written for this project.
- Fonts: Noto Serif Devanagari and EB Garamond (SIL Open Font License).
- Search model: BAAI/bge-base-en-v1.5 (MIT).

Full details in [`data/SOURCES.md`](data/SOURCES.md).
