"""Phase 1: build data/processed/gita.sqlite from the gita/gita open dataset.

Usage:  ./uvw run python scripts/build_db.py

The raw dataset lives in data/raw/gita-gita (cloned from github.com/gita/gita,
repository licence: Unlicense). The repository's licence covers the maintainers'
compilation; individual modern translations remain the work of their authors and
publishers, so each translation row records a `rights` note and whether it is
cleared for public display (`display_ok`). See data/SOURCES.md.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "gita-gita" / "data"
OUT = ROOT / "data" / "processed" / "gita.sqlite"

# Rights / neutrality notes per translator. display_ok=1 means safe to show in a
# publicly distributed build; 0 means "reference only" until rights are cleared.
PROJECT = "Gita Guidance (project)"

TRANSLATORS = {
    # Project-authored, neutral, shown in the app (from data/enrichment/*.json)
    PROJECT: dict(
        lang="en", display_ok=1, tradition="neutral; cross-checked against all references",
        rights="Written for this project. Draft until reviewed.",
    ),
    # English
    "Shri Purohit Swami": dict(
        lang="en", display_ok=1, tradition="non-sectarian, poetic",
        rights="Published 1935; translator died 1941. Public domain in India and most "
               "life+70 countries.",
    ),
    "Swami Sivananda": dict(
        lang="en", display_ok=0, tradition="Advaita-leaning, literal",
        rights="(c) The Divine Life Society. Freely distributed but not formally licensed.",
    ),
    "Swami Gambirananda": dict(
        lang="en", display_ok=0, tradition="Advaita (translates Shankara's reading)",
        rights="(c) Advaita Ashrama.",
    ),
    "Swami Adidevananda": dict(
        lang="en", display_ok=0, tradition="Vishishtadvaita (Ramanuja's reading)",
        rights="(c) Sri Ramakrishna Math.",
    ),
    "Dr. S. Sankaranarayan": dict(
        lang="en", display_ok=0, tradition="Kashmir Shaiva (Abhinavagupta's reading)",
        rights="Modern translation; rights holder unverified.",
    ),
    # Hindi
    "Swami Ramsukhdas": dict(
        lang="hi", display_ok=0, tradition="devotional, Gita Press",
        rights="(c) Gita Press, Gorakhpur.",
    ),
    "Swami Tejomayananda": dict(
        lang="hi", display_ok=0, tradition="Advaita, Chinmaya Mission",
        rights="(c) Central Chinmaya Mission Trust.",
    ),
}

VERSE_MARK = re.compile(r"[।|]{1,2}\s*\d+\.\d+\s*[।|]{1,2}")


def clean_sanskrit(text: str) -> str:
    """Drop the trailing ||ch.v|| marker and collapse blank lines between padas."""
    text = VERSE_MARK.sub("", text)
    text = re.sub(r"।\s*", "।\n", text)  # some verses lack the line break after a half-verse
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return "\n".join(lines)


def clean_translation(text: str) -> str:
    text = VERSE_MARK.sub("", text)
    return re.sub(r"\s+", " ", text).strip(" ।|")


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE chapters (
    number              INTEGER PRIMARY KEY,
    name_sa             TEXT NOT NULL,
    name_translit       TEXT NOT NULL,
    name_en             TEXT NOT NULL,
    verses_count        INTEGER NOT NULL,
    summary_en          TEXT,
    summary_hi          TEXT
);

CREATE TABLE verses (
    id                  INTEGER PRIMARY KEY,         -- global order 1..701
    chapter             INTEGER NOT NULL REFERENCES chapters(number),
    verse               INTEGER NOT NULL,
    ref                 TEXT NOT NULL UNIQUE,        -- "2.47"
    sanskrit            TEXT NOT NULL,               -- Devanagari, padas on separate lines
    transliteration     TEXT NOT NULL,               -- IAST-style
    word_meanings       TEXT,
    audio_path          TEXT,                        -- relative to data/raw/gita-gita/data
    UNIQUE (chapter, verse)
);

CREATE TABLE translators (
    name                TEXT PRIMARY KEY,
    lang                TEXT NOT NULL,               -- en | hi | bn
    tradition           TEXT,
    rights              TEXT,
    display_ok          INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE translations (
    verse_id            INTEGER NOT NULL REFERENCES verses(id),
    translator          TEXT NOT NULL REFERENCES translators(name),
    lang                TEXT NOT NULL,
    text                TEXT NOT NULL,
    PRIMARY KEY (verse_id, translator)
);

CREATE INDEX idx_translations_lang ON translations(lang);

-- ---- Enrichment (data/enrichment) ----
CREATE TABLE themes (
    slug                TEXT PRIMARY KEY,
    label               TEXT NOT NULL,
    description         TEXT NOT NULL
);

CREATE TABLE verse_notes (
    verse_id            INTEGER NOT NULL REFERENCES verses(id),
    lang                TEXT NOT NULL DEFAULT 'en',
    speaker             TEXT,                        -- Krishna | Arjuna | Sanjaya | Dhritarashtra
    weight              INTEGER NOT NULL,            -- 0 context only, 1 narrative, 2 supporting, 3 core teaching
    sensitive           INTEGER NOT NULL DEFAULT 0,  -- 1 = never show for crisis / self-harm queries
    explanation         TEXT NOT NULL,
    -- the four-part answer (see data/enrichment/STYLE.md)
    situation           TEXT NOT NULL,               -- the moment in the Gita
    krishna_advice      TEXT NOT NULL,               -- what Krishna told Arjuna
    advice_refs         TEXT NOT NULL,               -- JSON list of verse refs the advice comes from
    for_you             TEXT NOT NULL,               -- how it applies to the reader
    what_to_do          TEXT NOT NULL,               -- JSON list of 2-3 concrete steps
    status             TEXT NOT NULL,               -- draft | reviewed
    PRIMARY KEY (verse_id, lang)
);

CREATE TABLE verse_themes (
    verse_id            INTEGER NOT NULL REFERENCES verses(id),
    theme               TEXT NOT NULL REFERENCES themes(slug),
    PRIMARY KEY (verse_id, theme)
);

CREATE TABLE questions (
    id                  INTEGER PRIMARY KEY,
    verse_id            INTEGER NOT NULL REFERENCES verses(id),
    lang                TEXT NOT NULL DEFAULT 'en',
    text                TEXT NOT NULL
);
CREATE INDEX idx_questions_verse ON questions(verse_id);
"""

ENRICH = ROOT / "data" / "enrichment"
SPEAKERS = {"Krishna", "Arjuna", "Sanjaya", "Dhritarashtra", "Duryodhana"}
ANSWER_FIELDS = ("situation", "krishna_advice", "advice_refs", "for_you", "what_to_do")
BANNED = re.compile(
    r"\b(journey|navigat\w*|embrac\w*|it'?s important to|remember that|ultimately|"
    r"you'?ve got this|self-care|in conclusion|it'?s okay to not be okay|validate)\b", re.I)


def cited_refs(text: str) -> set[str]:
    """Verse refs cited in prose: '(2.47)', '(2.11–2.13)' expands to 2.11, 2.12, 2.13."""
    refs = set(re.findall(r"\b\d{1,2}\.\d{1,2}\b", text))
    for ch, a, b in re.findall(r"\b(\d{1,2})\.(\d{1,2})[–-]\1\.(\d{1,2})\b", text):
        refs |= {f"{ch}.{i}" for i in range(int(a), int(b) + 1)}
    return refs


def load_enrichment(db: sqlite3.Connection) -> list[str]:
    """Load themes + per-chapter files. Returns a list of validation problems."""
    problems: list[str] = []
    themes = json.loads((ENRICH / "themes.json").read_text(encoding="utf-8"))
    db.executemany("INSERT INTO themes VALUES (?,?,?)",
                   [(t["slug"], t["label"], t["description"]) for t in themes])
    theme_slugs = {t["slug"] for t in themes}
    ref_to_id = dict(db.execute("SELECT ref, id FROM verses"))

    for path in sorted(ENRICH.glob("ch*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        status = doc.get("status", "draft")
        for v in doc["verses"]:
            ref = v["ref"]
            where = f"{path.name} {ref}"
            vid = ref_to_id.get(ref)
            if vid is None:
                problems.append(f"{where}: no such verse")
                continue
            if v.get("speaker") not in SPEAKERS:
                problems.append(f"{where}: unknown speaker {v.get('speaker')!r}")
            weight = v.get("weight")
            if weight not in (0, 1, 2, 3):
                problems.append(f"{where}: weight must be 0, 1, 2 or 3")
            bad = [t for t in v.get("themes", []) if t not in theme_slugs]
            if bad:
                problems.append(f"{where}: unknown themes {bad}")
            context_only = weight == 0  # e.g. lists of warriors: translated, never an answer
            if not context_only:
                want = 3 if weight == 1 else 5
                if len(v.get("questions", [])) < want:
                    problems.append(f"{where}: only {len(v.get('questions', []))} questions (want >= {want})")
                missing = [k for k in ANSWER_FIELDS if not v.get(k)]
                if missing:
                    problems.append(f"{where}: missing answer fields {missing}")
                    continue
                bad_refs = [r for r in v["advice_refs"] if r not in ref_to_id]
                if bad_refs:
                    problems.append(f"{where}: advice_refs not found {bad_refs}")
                if not 2 <= len(v["what_to_do"]) <= 3:
                    problems.append(f"{where}: what_to_do should have 2-3 steps")
                cited = cited_refs(v["krishna_advice"])
                if cited != set(v["advice_refs"]):
                    problems.append(f"{where}: advice cites {sorted(cited)} but advice_refs is {v['advice_refs']}")
                prose = " ".join([v["situation"], v["krishna_advice"], v["for_you"], *v["what_to_do"]])
                if m := BANNED.search(prose):
                    problems.append(f"{where}: banned phrase {m.group()!r} (see STYLE.md)")

            db.execute("INSERT INTO translations VALUES (?,?,?,?)",
                       (vid, PROJECT, "en", v["translation"].strip()))
            db.execute("INSERT INTO verse_notes VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                       (vid, "en", v.get("speaker"), v.get("weight", 2), int(bool(v.get("sensitive"))),
                        v["explanation"].strip(), v.get("situation", "").strip(),
                        v.get("krishna_advice", "").strip(), json.dumps(v.get("advice_refs", [])),
                        v.get("for_you", "").strip(), json.dumps(v.get("what_to_do", []), ensure_ascii=False),
                        status))
            db.executemany("INSERT INTO verse_themes VALUES (?,?)",
                           [(vid, t) for t in dict.fromkeys(v.get("themes", [])) if t in theme_slugs])
            db.executemany("INSERT INTO questions (verse_id, lang, text) VALUES (?,?,?)",
                           [(vid, "en", q.strip()) for q in v.get("questions", [])])
    return problems


def main() -> None:
    verses = json.loads((RAW / "verse.json").read_text(encoding="utf-8"))
    chapters = json.loads((RAW / "chapters.json").read_text(encoding="utf-8"))
    translations = json.loads((RAW / "translation.json").read_text(encoding="utf-8"))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.unlink(missing_ok=True)
    db = sqlite3.connect(OUT)
    db.executescript(SCHEMA)

    db.executemany(
        "INSERT INTO chapters VALUES (?,?,?,?,?,?,?)",
        [
            (
                c["chapter_number"], c["name"], c["name_transliterated"],
                c["name_meaning"], c["verses_count"],
                c.get("chapter_summary"), c.get("chapter_summary_hindi"),
            )
            for c in sorted(chapters, key=lambda c: c["chapter_number"])
        ],
    )

    rows = []
    for v in sorted(verses, key=lambda v: v["id"]):
        ch, vn = v["chapter_number"], v["verse_number"]
        audio = RAW / "verse_recitation" / str(ch) / f"{vn}.mp3"
        rows.append((
            v["id"], ch, vn, f"{ch}.{vn}",
            clean_sanskrit(v["text"]),
            v["transliteration"].strip(),
            (v.get("word_meanings") or "").strip() or None,
            str(audio.relative_to(RAW)) if audio.exists() else None,
        ))
    db.executemany("INSERT INTO verses VALUES (?,?,?,?,?,?,?,?)", rows)

    db.executemany(
        "INSERT INTO translators VALUES (?,?,?,?,?)",
        [(n, m["lang"], m["tradition"], m["rights"], m["display_ok"]) for n, m in TRANSLATORS.items()],
    )

    unknown = set()
    trows = []
    for t in translations:
        name = t["authorName"]
        if name not in TRANSLATORS:
            unknown.add(name)
            continue
        text = clean_translation(t["description"])
        if text:
            trows.append((t["verse_id"], name, TRANSLATORS[name]["lang"], text))
    db.executemany("INSERT INTO translations VALUES (?,?,?,?)", trows)
    problems = load_enrichment(db)
    db.commit()

    # ---- validation report ----
    q = lambda sql: db.execute(sql).fetchall()
    n_verses = q("SELECT COUNT(*) FROM verses")[0][0]
    per_ch = dict(q("SELECT chapter, COUNT(*) FROM verses GROUP BY chapter"))
    expected = dict(q("SELECT number, verses_count FROM chapters"))
    mismatched = {c: (per_ch.get(c), e) for c, e in expected.items() if per_ch.get(c) != e}
    empty_skt = q("SELECT ref FROM verses WHERE length(sanskrit) < 10")
    no_audio = q("SELECT COUNT(*) FROM verses WHERE audio_path IS NULL")[0][0]
    coverage = q("SELECT translator, COUNT(*) FROM translations GROUP BY translator ORDER BY translator")

    print(f"verses: {n_verses}")
    print(f"chapters with count mismatch: {mismatched or 'none'}")
    print(f"verses with missing sanskrit: {[r[0] for r in empty_skt] or 'none'}")
    print(f"verses without audio: {no_audio}")
    print("translation coverage:")
    for name, n in coverage:
        print(f"  {name:24s} {n}")
    if unknown:
        print(f"skipped unknown translators: {sorted(unknown)}")

    enriched = q("SELECT COUNT(*) FROM verse_notes")[0][0]
    n_q = q("SELECT COUNT(*) FROM questions")[0][0]
    print(f"enrichment: {enriched}/{n_verses} verses, {n_q} questions")
    for p in problems:
        print(f"  PROBLEM: {p}")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
