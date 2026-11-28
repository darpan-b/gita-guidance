"""Paths and model choices. Everything lives inside the project folder so the app runs offline."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DB_PATH = DATA / "processed" / "gita.sqlite"
INDEX_PATH = DATA / "processed" / "index.npz"
MODELS_DIR = ROOT / "models"
AUDIO_DIR = DATA / "raw" / "gita-gita" / "data"
FRONTEND_DIR = ROOT / "frontend" / "web"

EMBED_MODEL = os.environ.get("GITA_EMBED_MODEL", "BAAI/bge-base-en-v1.5")
# After the one-time model download, run fully offline (never contact the model hub).
OFFLINE = os.environ.get("GITA_OFFLINE", "1") == "1"
