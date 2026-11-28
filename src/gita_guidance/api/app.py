"""HTTP API + static frontend. Everything is served from this one process, fully offline."""

from __future__ import annotations

import datetime as dt
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from gita_guidance import config, safety
from gita_guidance.retrieval.search import Searcher
from gita_guidance.store import Store

# Below this similarity the best match is probably not about the question at all
# (e.g. "what's the capital of France"). Tuned on tests/eval_queries.json + off-topic probes.
MIN_CONFIDENCE = 0.62

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["store"] = Store()
    state["search"] = Searcher()
    yield
    state.clear()


app = FastAPI(title="Gita Guidance", version="1.0.0", lifespan=lifespan)


class Ask(BaseModel):
    question: str = Field(min_length=2, max_length=600)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "verses": len(state["store"].ref_to_id)}


@app.post("/api/ask")
def ask(body: Ask) -> dict:
    q = " ".join(body.question.split())
    store: Store = state["store"]
    crisis = safety.is_crisis(q)
    hits = state["search"].search(q, k=4, exclude_sensitive=crisis)
    top = hits[0]
    low_confidence = top.dense < MIN_CONFIDENCE and not crisis
    answer = store.verse(top.verse_id)
    related = [store.verse(h.verse_id, full=False) for h in hits[1:]
               if abs(h.verse_id - top.verse_id) > 1][:2]
    return {
        "question": q,
        "crisis": crisis,
        "support": safety.helplines() if crisis else None,
        "low_confidence": low_confidence,
        "answer": answer,
        "related": related,
        "score": top.score,
    }


@app.get("/api/verse/{ref}")
def verse(ref: str) -> dict:
    v = state["store"].by_ref(ref)
    if v is None:
        raise HTTPException(404, f"No verse {ref}")
    return v


@app.get("/api/verse/{ref}/context")
def verse_context(ref: str, radius: int = 2) -> list[dict]:
    store: Store = state["store"]
    if ref not in store.ref_to_id:
        raise HTTPException(404, f"No verse {ref}")
    return store.context(ref, max(1, min(radius, 5)))


@app.get("/api/chapters")
def chapters() -> list[dict]:
    return state["store"].chapters()


@app.get("/api/chapters/{n}")
def chapter(n: int) -> dict:
    c = state["store"].chapter(n)
    if c is None:
        raise HTTPException(404, f"No chapter {n}")
    return c


@app.get("/api/daily")
def daily() -> dict:
    """Verse of the day: a core teaching, the same for everyone on a given date."""
    store: Store = state["store"]
    ids = store.core_verse_ids()
    return store.verse(ids[dt.date.today().toordinal() % len(ids)])


@app.get("/api/audio/{ref}")
def audio(ref: str) -> FileResponse:
    rel = state["store"].audio_path(ref)
    if not rel:
        raise HTTPException(404, "No recitation for this verse")
    path = (config.AUDIO_DIR / rel).resolve()
    if not path.is_relative_to(config.AUDIO_DIR.resolve()) or not path.exists():
        raise HTTPException(404, "No recitation for this verse")
    return FileResponse(path, media_type="audio/mpeg")


# ---- frontend (built static files) ----
if config.FRONTEND_DIR.exists():
    if (config.FRONTEND_DIR / "assets").exists():
        app.mount("/assets", StaticFiles(directory=config.FRONTEND_DIR / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Unknown API route")
        f = (config.FRONTEND_DIR / path).resolve()
        if path and f.is_file() and f.is_relative_to(config.FRONTEND_DIR.resolve()):
            return FileResponse(f)
        return FileResponse(config.FRONTEND_DIR / "index.html")
