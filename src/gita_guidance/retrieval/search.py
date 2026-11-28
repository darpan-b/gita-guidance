"""Find the verse(s) that speak to a person's question.

Each verse is represented by its sample questions and a summary (translation + situation +
how it applies). A query is scored against every document:

    verse score = best cosine similarity (bge-base) over the verse's documents
                + BM25_WEIGHT * best keyword score (normalised to the top hit)
                + PRIOR_WEIGHT * weight prior (core teaching up, narrative down)

Cross-encoder rerankers were tested (MiniLM, jina-turbo, bge-reranker-base) and all lowered
accuracy on tests/eval_queries.json while costing 0.6-3.6 s per query, so none is used.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import numpy as np

from gita_guidance import config
from gita_guidance.retrieval.text import BM25, tokens

BM25_WEIGHT = 0.033
PRIOR_WEIGHT = 0.05
WEIGHT_PRIOR = {1: -1.0, 2: 0.0, 3: 0.6}


@dataclass
class Hit:
    verse_id: int
    ref: str
    score: float
    dense: float
    keyword: float


class Searcher:
    def __init__(self) -> None:
        idx = np.load(config.INDEX_PATH, allow_pickle=False)
        if str(idx["model"]) != config.EMBED_MODEL:
            raise RuntimeError(f"index was built with {idx['model']}, config says {config.EMBED_MODEL}; rebuild it")
        self.emb = idx["emb"].astype(np.float32)
        self.doc_vid = idx["verse_ids"]
        self.bm25 = BM25([tokens(str(t)) for t in idx["texts"]])

        db = sqlite3.connect(config.DB_PATH)
        self.ref = dict(db.execute("SELECT id, ref FROM verses"))
        meta = db.execute("SELECT verse_id, weight, sensitive FROM verse_notes WHERE weight > 0").fetchall()
        self.weight = {vid: w for vid, w, _ in meta}
        self.sensitive = {vid for vid, _, s in meta if s}
        db.close()

        from fastembed import TextEmbedding
        self.embedder = TextEmbedding(config.EMBED_MODEL, cache_dir=str(config.MODELS_DIR),
                                      local_files_only=config.OFFLINE)

    def _dense(self, query: str) -> dict[int, float]:
        q = np.array(next(iter(self.embedder.query_embed(query))), dtype=np.float32)
        sims = self.emb @ (q / np.linalg.norm(q))
        best: dict[int, float] = {}
        for vid, s in zip(self.doc_vid.tolist(), sims.tolist()):
            if s > best.get(vid, -1.0):
                best[vid] = s
        return best

    def _keyword(self, query: str) -> dict[int, float]:
        best: dict[int, float] = {}
        for vid, s in zip(self.doc_vid.tolist(), self.bm25.scores(tokens(query))):
            if s > best.get(vid, 0.0):
                best[vid] = s
        top = max(best.values(), default=0.0) or 1.0
        return {v: s / top for v, s in best.items()}

    def search(self, query: str, k: int = 3, exclude_sensitive: bool = False) -> list[Hit]:
        dense, kw = self._dense(query), self._keyword(query)
        scored = {
            v: d + BM25_WEIGHT * kw.get(v, 0.0) + PRIOR_WEIGHT * WEIGHT_PRIOR[self.weight[v]]
            for v, d in dense.items()
            if not (exclude_sensitive and v in self.sensitive)
        }
        ranked = sorted(scored, key=scored.get, reverse=True)[:k]
        return [Hit(v, self.ref[v], round(scored[v], 4), round(dense[v], 4), round(kw.get(v, 0.0), 3))
                for v in ranked]
