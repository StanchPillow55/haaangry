"""Answers for /recommend and /recipes when Claude is unavailable or returns too little."""
import re
from typing import Dict, List, Tuple
from urllib.parse import quote_plus

_WORD = re.compile(r"[a-z]{3,}")
_IGNORED = {"the", "and", "for", "with", "from", "this", "that", "you", "your", "food", "review", "video", "shorts"}


def _words(text: str) -> set:
    # "tacos" and "taco" should match.
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in _WORD.findall(text.lower())} - _IGNORED


def rank_restaurants(title: str, description: str, catalog: dict) -> List[Tuple[str, List[str]]]:
    """Every restaurant as (id, its 3 closest dishes), closest restaurant first, by shared words."""
    wanted = _words(f"{title} {description}")
    ranked = []
    for r in catalog.get("restaurants") or []:
        dishes = []
        for m in r.get("menu") or []:
            text = " ".join([str(m.get("name") or ""), *map(str, m.get("tags") or [])])
            dishes.append((len(wanted & _words(text)), m.get("name")))
        dishes.sort(key=lambda d: -d[0])  # stable: ties keep menu order
        best = dishes[:3]
        score = sum(s for s, _ in best) + len(wanted & _words(str(r.get("name") or "")))
        ranked.append((score, r.get("id"), [name for _, name in best if name]))
    ranked.sort(key=lambda r: -r[0])
    return [(rid, names) for _, rid, names in ranked if rid]


def recipe_search_links(query: str) -> List[Dict[str, str]]:
    """Search pages, labeled as such, instead of recipes that were never looked up."""
    q = quote_plus(f"{query[:100]} recipe")
    return [
        {"title": "Read: Search the web for this recipe", "url": f"https://www.google.com/search?q={q}"},
        {"title": "Watch: Search YouTube for this recipe", "url": f"https://www.youtube.com/results?search_query={q}"},
    ]
