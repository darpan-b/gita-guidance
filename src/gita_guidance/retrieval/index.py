"""Build the search index: one vector per sample question and one per verse summary.

Run:  ./uvw run python -m gita_guidance.retrieval.index
"""

from __future__ import annotations

import sqlite3
import time

import numpy as np

from gita_guidance import config


def load_docs(db: sqlite3.Connection) -> tuple[list[int], list[str], list[str]]:
    """Return (verse_ids, kinds, texts). kind is 'q' (sample question) or 'v' (verse summary)."""
    labels = dict(db.execute("SELECT slug, label FROM themes"))
    vids, kinds, texts = [], [], []
    rows = db.execute("""
        SELECT n.verse_id, t.text, n.situation, n.for_you
        FROM verse_notes n
        JOIN translations t ON t.verse_id = n.verse_id AND t.translator = 'Gita Guidance (project)'
        WHERE n.weight > 0
        ORDER BY n.verse_id
    """).fetchall()
    for vid, translation, situation, for_you in rows:
        themes = [labels[s] for (s,) in db.execute("SELECT theme FROM verse_themes WHERE verse_id=?", (vid,))]
        vids.append(vid); kinds.append("v")
        texts.append(f"{translation} {situation} {for_you} Themes: {', '.join(themes)}.")
        for (q,) in db.execute("SELECT text FROM questions WHERE verse_id=?", (vid,)):
            vids.append(vid); kinds.append("q"); texts.append(q)
    return vids, kinds, texts


def embedder():
    from fastembed import TextEmbedding
    return TextEmbedding(config.EMBED_MODEL, cache_dir=str(config.MODELS_DIR), local_files_only=config.OFFLINE)


def build() -> None:
    db = sqlite3.connect(config.DB_PATH)
    vids, kinds, texts = load_docs(db)
    t0 = time.time()
    emb = np.array(list(embedder().embed(texts, batch_size=64)), dtype=np.float32)
    emb /= np.linalg.norm(emb, axis=1, keepdims=True)
    np.savez_compressed(
        config.INDEX_PATH,
        emb=emb.astype(np.float16),
        verse_ids=np.array(vids, dtype=np.int32),
        kinds=np.array(kinds),
        texts=np.array(texts),
        model=np.array(config.EMBED_MODEL),
    )
    n_verses = len(set(vids))
    print(f"indexed {len(texts)} docs for {n_verses} verses in {time.time() - t0:.0f}s -> "
          f"{config.INDEX_PATH.relative_to(config.ROOT)} ({config.INDEX_PATH.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    build()
