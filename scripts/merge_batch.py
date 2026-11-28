"""Merge a batch of enriched verses (a JSON list) into data/enrichment/chNN.json.

Usage:  ./uvw run python scripts/merge_batch.py path/to/batch.json [--replace]

Verses already present are rejected unless --replace is given. The chapter file is
kept sorted by verse number.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENRICH = ROOT / "data" / "enrichment"
KEY_ORDER = ["ref", "speaker", "weight", "sensitive", "translation", "explanation",
             "situation", "krishna_advice", "advice_refs", "for_you", "what_to_do",
             "themes", "questions"]


def verse_no(ref: str) -> int:
    return int(ref.split(".")[1])


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    replace = "--replace" in sys.argv
    batch = json.loads(Path(args[0]).read_text(encoding="utf-8"))

    chapters = {int(v["ref"].split(".")[0]) for v in batch}
    if len(chapters) != 1:
        sys.exit(f"batch spans several chapters: {sorted(chapters)}")
    ch = chapters.pop()
    path = ENRICH / f"ch{ch:02d}.json"
    doc = (json.loads(path.read_text(encoding="utf-8")) if path.exists()
           else {"chapter": ch, "status": "draft", "verses": []})

    existing = {v["ref"]: v for v in doc["verses"]}
    clashes = [v["ref"] for v in batch if v["ref"] in existing]
    if clashes and not replace:
        sys.exit(f"already present (use --replace): {clashes}")
    for v in batch:
        existing[v["ref"]] = {k: v[k] for k in KEY_ORDER if k in v}

    doc["verses"] = sorted(existing.values(), key=lambda v: verse_no(v["ref"]))
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{path.name}: {len(batch)} merged, {len(doc['verses'])} verses total")


if __name__ == "__main__":
    main()
