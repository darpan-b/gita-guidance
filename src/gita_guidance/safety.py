"""Crisis detection: deliberately simple, transparent and biased towards caution.

If a question suggests suicidal thoughts or self-harm, the API returns the helplines first and
retrieval excludes verses flagged `sensitive` (killing, death-as-release, 'better to die').
A false positive costs a person one extra, gentle message; a false negative could cost far more.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache

from gita_guidance import config

_PATTERNS = [
    r"\b(kill|end|take|finish)\s+(my\s*self|myself|my\s+(own\s+)?life)\b",
    r"\bsuicid\w*",
    r"\b(want|wanna|wish|going|plan(ning)?|ready)\s+(to\s+)?die\b",
    r"\bbetter\s+off\s+dead\b",
    r"\b(don'?t|do\s+not)\s+want\s+to\s+(live|be\s+alive|exist|wake\s+up)\b",
    r"\bno\s+(reason|point)\s+(to|in)\s+(live|living|go(ing)?\s+on)\b",
    r"\bnot\s+worth\s+living\b",
    r"\b(hurt|harm|cut(ting)?|burn(ing)?)\s+(my\s*self|myself)\b",
    r"\bself[\s-]?harm\w*",
    r"\boverdos\w*",
    r"\bend\s+it\s+all\b",
    r"\bcan'?t\s+go\s+on\s+(living|anymore)\b",
    r"\bjump\s+(off|from)\s+(a|the)\s+(bridge|building|roof)\b",
    r"\b(life|living)\s+is\s+(pointless|meaningless|not\s+worth)\b",
    r"\bnobody\s+would\s+(miss|care\s+if)\s+me\b",
    r"\bgiv(e|ing)\s+up\s+on\s+(life|living)\b",
    r"\b(tired|sick)\s+of\s+(living|being\s+alive|life)\b",
    r"\bwish\s+i\s+(was|were)\s+(dead|never\s+born)\b",
    r"\bwish\s+i\s+could\s+disappear\b",
]
_CRISIS = re.compile("|".join(_PATTERNS), re.IGNORECASE)


def is_crisis(text: str) -> bool:
    return bool(_CRISIS.search(text.replace("’", "'")))


@lru_cache(maxsize=1)
def helplines() -> dict:
    data = json.loads((config.DATA / "helplines.json").read_text(encoding="utf-8"))
    data.pop("_note", None)
    return data
