"""Read-only access to gita.sqlite, shaped for the API."""

from __future__ import annotations

import json
import sqlite3
from functools import lru_cache

from gita_guidance import config

PROJECT = "Gita Guidance (project)"


def _connect() -> sqlite3.Connection:
    db = sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True, check_same_thread=False)
    db.row_factory = sqlite3.Row
    return db


class Store:
    def __init__(self) -> None:
        self.db = _connect()
        self.ref_to_id = {r["ref"]: r["id"] for r in self.db.execute("SELECT id, ref FROM verses")}
        self.theme_label = dict(self.db.execute("SELECT slug, label FROM themes").fetchall())

    # ---- verses ----
    def _row(self, vid: int) -> sqlite3.Row | None:
        return self.db.execute("""
            SELECT v.id, v.ref, v.chapter, v.verse, v.sanskrit, v.transliteration, v.audio_path,
                   c.name_translit AS chapter_name, c.name_en AS chapter_meaning,
                   t.text AS translation,
                   n.speaker, n.weight, n.sensitive, n.explanation, n.situation, n.krishna_advice,
                   n.advice_refs, n.for_you, n.what_to_do
            FROM verses v
            JOIN chapters c ON c.number = v.chapter
            LEFT JOIN translations t ON t.verse_id = v.id AND t.translator = ?
            LEFT JOIN verse_notes n ON n.verse_id = v.id
            WHERE v.id = ?""", (PROJECT, vid)).fetchone()

    def verse(self, vid: int, full: bool = True) -> dict | None:
        r = self._row(vid)
        if r is None:
            return None
        out = {
            "ref": r["ref"], "chapter": r["chapter"], "verse": r["verse"],
            "chapter_name": r["chapter_name"], "chapter_meaning": r["chapter_meaning"],
            "speaker": r["speaker"], "sanskrit": r["sanskrit"], "transliteration": r["transliteration"],
            "translation": r["translation"], "explanation": r["explanation"],
            "audio": f"/api/audio/{r['ref']}" if r["audio_path"] else None,
        }
        if not full:
            return out
        themes = [self.theme_label[t] for (t,) in
                  self.db.execute("SELECT theme FROM verse_themes WHERE verse_id=?", (vid,))]
        refs = json.loads(r["advice_refs"] or "[]")
        out.update({
            "weight": r["weight"],
            "themes": themes,
            "guidance": None if not r["situation"] else {
                "situation": r["situation"],
                "krishna_advice": r["krishna_advice"],
                "advice_refs": [self.brief(x) for x in refs if x in self.ref_to_id],
                "for_you": r["for_you"],
                "what_to_do": json.loads(r["what_to_do"] or "[]"),
            },
        })
        return out

    def brief(self, ref: str) -> dict:
        vid = self.ref_to_id[ref]
        r = self.db.execute("""SELECT v.ref, t.text FROM verses v
            LEFT JOIN translations t ON t.verse_id=v.id AND t.translator=? WHERE v.id=?""",
                            (PROJECT, vid)).fetchone()
        return {"ref": r["ref"], "translation": r["text"]}

    def by_ref(self, ref: str, full: bool = True) -> dict | None:
        vid = self.ref_to_id.get(ref)
        return self.verse(vid, full) if vid else None

    def context(self, ref: str, radius: int = 2) -> list[dict]:
        vid = self.ref_to_id[ref]
        ch = self.db.execute("SELECT chapter FROM verses WHERE id=?", (vid,)).fetchone()[0]
        ids = [i for (i,) in self.db.execute(
            "SELECT id FROM verses WHERE chapter=? AND id BETWEEN ? AND ? ORDER BY id",
            (ch, vid - radius, vid + radius))]
        return [self.verse(i, full=False) for i in ids]

    def audio_path(self, ref: str) -> str | None:
        vid = self.ref_to_id.get(ref)
        if not vid:
            return None
        (p,) = self.db.execute("SELECT audio_path FROM verses WHERE id=?", (vid,)).fetchone()
        return p

    # ---- chapters ----
    @lru_cache(maxsize=1)
    def chapters(self) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT number, name_sa, name_translit, name_en, verses_count FROM chapters ORDER BY number")]

    def chapter(self, n: int) -> dict | None:
        row = self.db.execute("SELECT * FROM chapters WHERE number=?", (n,)).fetchone()
        if row is None:
            return None
        verses = [self.verse(i, full=False) for (i,) in
                  self.db.execute("SELECT id FROM verses WHERE chapter=? ORDER BY id", (n,))]
        return {**dict(row), "verses": verses}

    def core_verse_ids(self) -> list[int]:
        return [i for (i,) in self.db.execute(
            "SELECT verse_id FROM verse_notes WHERE weight=3 AND sensitive=0 ORDER BY verse_id")]
