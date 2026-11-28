# Data sources and rights

## gita/gita (github.com/gita/gita)
Cloned into `data/raw/gita-gita` (commit c6fce39, 2023-01-29). Repository licence: **Unlicense**.
The Unlicense covers the maintainers' compilation. It does not override the copyright of the
modern translators whose work is included, so each piece is assessed separately:

| Content | Status | Use |
|---|---|---|
| Sanskrit verses (701, Devanagari) | Ancient text, public domain | Display |
| Transliteration (IAST-style) | Mechanical rendering | Display |
| Word-by-word meanings | Provenance unclear (style matches holygita.org / Swami Mukundananda) | Reference only, not displayed |
| Chapter names / summaries | Repo-authored | Display |
| Verse recitation MP3s (701) | Licence unstated | Personal use; verify before distributing |
| Shri Purohit Swami (English, 1935) | Translator d. 1941: public domain in India | Display |
| Sivananda, Gambirananda, Adidevananda, Sankaranarayan (English) | Copyright held by publishers | Reference only |
| Ramsukhdas, Tejomayananda (Hindi) | Copyright held by publishers | Reference only |

The `translators` table in `gita.sqlite` records `rights` and `display_ok` for each translator.

## Numbering
This dataset has **701** verses. Chapter 13 opens with Arjuna's question (13.1, "prakṛtiṁ puruṣaṁ
caiva..."), which some editions leave out. Those editions number the chapter 13.1–13.34; this one numbers it 13.1–13.35.

## Bengali
No open, verse-aligned, machine-readable Bengali translation was found.
- "From Shloka to Shobda" (Mendeley, CC BY 4.0) has 5,885 Gita sentence pairs, but they are
  sentence-aligned (not chapter.verse) and the Bengali translator is not named.

## Project-authored neutral translations and guidance
The app shows **its own English translations** of all 701 verses, written from the Sanskrit and
cross-checked against the seven reference translations so that no single sampradāya's reading
dominates. They are stored with `translator = 'Gita Guidance (project)'`, together with the
explanations, guidance, themes and sample questions in `data/enrichment/`. Status: `draft`,
to be reviewed by a human before public release. (Hindi and Bengali are deferred.)

## Other bundled assets
| Asset | Source | Licence |
|---|---|---|
| Noto Serif Devanagari (`frontend/web/fonts/`) | github.com/google/fonts | SIL OFL 1.1 (licence file included) |
| EB Garamond (`frontend/web/fonts/`) | Georg Duffner, via Debian `fonts-ebgaramond` | SIL OFL 1.1 (licence file included) |
| bge-base-en-v1.5, ONNX quantised (`models/`) | BAAI, via Qdrant/fastembed | MIT |
| Crisis helplines (`data/helplines.json`) | public service numbers | facts; review periodically |
