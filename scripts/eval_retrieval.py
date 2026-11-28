"""Score retrieval against tests/eval_queries.json.

Usage:  ./uvw run python scripts/eval_retrieval.py [-v]

Only queries with at least one acceptable verse that is already enriched are counted.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import time

from gita_guidance import config
from gita_guidance.retrieval.search import Searcher


def main() -> None:
    verbose = "-v" in sys.argv
    s = Searcher()
    db = sqlite3.connect(config.DB_PATH)
    enriched = {r for (r,) in db.execute(
        "SELECT v.ref FROM verses v JOIN verse_notes n ON n.verse_id=v.id WHERE n.weight>0")}
    cases = json.loads((config.ROOT / "tests" / "eval_queries.json").read_text())
    h1 = h3 = n = 0
    rr = 0.0
    t0 = time.time()
    for c in cases:
        ok = set(c["ok"]) & enriched
        if not ok:
            continue
        hits = s.search(c["q"], k=5, exclude_sensitive=c.get("crisis", False))
        refs = [h.ref for h in hits]
        n += 1
        h1 += refs[0] in ok
        h3 += bool(set(refs[:3]) & ok)
        rr += next((1 / (i + 1) for i, r in enumerate(refs) if r in ok), 0)
        if verbose or not set(refs[:3]) & ok:
            mark = "✓" if refs[0] in ok else ("~" if set(refs[:3]) & ok else "✗")
            print(f"{mark} {c['q'][:70]:70s} -> {refs[:3]}  (want {sorted(ok)[:4]})")
    dt = (time.time() - t0) / max(n, 1)
    print(f"\n{n} queries | hit@1 {h1/n:.0%} | hit@3 {h3/n:.0%} | MRR {rr/n:.2f} | {dt*1000:.0f} ms/query")


if __name__ == "__main__":
    main()
