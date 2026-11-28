"""Print reference translations for a chapter (authoring aid). Usage: show_refs.py CH [FROM] [TO]"""
import sqlite3, sys
from pathlib import Path
d = sqlite3.connect(Path(__file__).resolve().parent.parent / "data/processed/gita.sqlite")
ch = int(sys.argv[1]); lo = int(sys.argv[2]) if len(sys.argv) > 2 else 1; hi = int(sys.argv[3]) if len(sys.argv) > 3 else 999
for vid, ref in d.execute("SELECT id, ref FROM verses WHERE chapter=? AND verse BETWEEN ? AND ?", (ch, lo, hi)):
    t = dict(d.execute("SELECT translator, text FROM translations WHERE verse_id=? AND translator IN ('Swami Sivananda','Swami Gambirananda')", (vid,)))
    print(f"{ref} | S: {t['Swami Sivananda']} | G: {t['Swami Gambirananda'][:200]}")
