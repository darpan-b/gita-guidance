"""Tokenising and a small in-memory BM25 (the corpus is a few thousand short documents)."""

from __future__ import annotations

import math
import re
from collections import Counter

STOP = set("""
a an the and or but if then so of to in on at for from by with about as into over after before
is am are was were be been being do does did doing have has had having i me my mine myself we
us our you your yours he him his she her it its they them their this that these those what which
who whom how why when where can could should would will shall may might must not no very just
too also than there here all any some such only own same up down out off again once more most
other each few both nor get got feel feeling really im ive dont cant
""".split())

TOKEN = re.compile(r"[a-z]+")


def tokens(text: str) -> list[str]:
    out = []
    for t in TOKEN.findall(text.lower()):
        if t in STOP or len(t) < 2:
            continue
        # crude stemming: enough to match "worrying"/"worry", "failed"/"fail"
        for suf in ("ing", "ed", "es", "s", "ly"):
            if len(t) > len(suf) + 3 and t.endswith(suf):
                t = t[: -len(suf)]
                break
        out.append(t)
    return out


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.4, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(d) for d in docs]
        self.lens = [len(d) for d in docs]
        self.avg = sum(self.lens) / max(len(docs), 1)
        df = Counter(t for d in self.docs for t in d)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for d, ln in zip(self.docs, self.lens):
            s = 0.0
            for t in query:
                f = d.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg))
            out.append(s)
        return out
