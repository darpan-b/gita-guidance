# Gita Guidance

*Created by Darpan Bhattacharya.*

Describe a problem in your own words, for example *"I'm afraid my work will come to nothing"* or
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

## Architecture

Everything runs in one Python process on your machine: a small web server that serves both the
API and the interface. The work splits into a **build step** (run once, during setup) and the
**running app**.

```
 BUILD STEP (once, during setup)
 ───────────────────────────────
  gita/gita dataset ──────┐                         ┌─► data/processed/gita.sqlite
  (Sanskrit, translit,    │                         │   chapters, verses, translations,
   recitation MP3s)       ├─► scripts/build_db.py ──┤   guidance, themes, sample questions
  data/enrichment/*.json ─┘   (validates content)   │
  (translations, guidance,                          └─► retrieval/index.py ──► data/processed/index.npz
   themes, ~3,000 sample                                (embeds every sample     (~3,600 vectors)
   questions)                                            question + verse summary
                                                         with bge-base-en-v1.5)

 RUNNING APP  (./uvw run gita-guidance, fully offline)
 ─────────────────────────────────────────────────────
  Browser (frontend/web: HTML/CSS/JS)
     │  POST /api/ask {question}
     ▼
  FastAPI server (src/gita_guidance/api/app.py)
     │
     ├─► safety.py ── crisis wording? ──► helplines first; sensitive verses excluded from search
     │
     ├─► retrieval/search.py
     │      embed question (bge-base, ONNX on CPU)
     │      score = best cosine over a verse's texts
     │            + small BM25 keyword bonus
     │            + small bonus for core teachings
     │      ──► best verse + up to 2 related verses
     │      (top similarity < 0.62 ──► "may not be a close match" note)
     │
     └─► store.py (read-only SQLite) ──► scripture + guidance ──► JSON ──► browser
```

**Components**

| Part | Technology | Role |
|---|---|---|
| Interface | Plain HTML, CSS and JavaScript; bundled fonts | Ask box, answer page (scripture, then guidance), chapter browser, verse of the day, settings. No build step, no external requests. |
| Server | FastAPI + Uvicorn | JSON API (`/api/ask`, `/api/verse/{ref}`, `/api/chapters`, `/api/daily`, `/api/audio/{ref}`) and static files. |
| Search | fastembed (ONNX Runtime), BAAI/bge-base-en-v1.5 (quantised), BM25 | Matches a question to a verse in ~50 ms on CPU. |
| Data | SQLite, built from JSON | All verse text, translations and guidance, read-only at runtime. |
| Safety | Regular expressions + `data/helplines.json` | Detects crisis wording and changes what is shown. |
| Environment | uv, project-local Python 3.12 (`./uvw`) | Keeps the interpreter, packages and cache inside the project folder. |

**Design choices**

- **No AI model writes anything while you use it.** All translations and guidance were written in
  advance, one verse at a time, and checked by `build_db.py`. The checks catch clichéd phrasing,
  citations that don't match the cited verses, and missing fields. The Sanskrit always comes
  unchanged from the source dataset. Answers are therefore predictable and can be reviewed.
- **Questions are matched to sample questions, not to the scripture itself.** Each verse has
  several first-person sample questions (*"I get crushed when my work doesn't pay off"*), so everyday wording
  lands on verses written in very different language.
- **No reranker.** Three cross-encoder rerankers were tested. All of them lowered accuracy and
  added 0.6–3.6 s per question.
- **Offline by default.** `GITA_OFFLINE=1` (the default) stops the model library from ever
  contacting the internet.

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

## License

- **Code** (everything outside `data/enrichment/` and `frontend/web/fonts/`): [MIT](LICENSE).
- **Written content** in `data/enrichment/` (English translations, explanations, guidance, themes
  and sample questions): [CC BY-SA 4.0](LICENSE-CONTENT). You can share and adapt it, including
  commercially, if you credit the project and release your changes under the same licence.
- **Third-party parts** keep their own licences: the fonts (SIL OFL, licence files in
  `frontend/web/fonts/`), the gita/gita dataset (Unlicense) and the search model (MIT).

© 2026 Darpan Bhattacharya
