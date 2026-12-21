"""Select intact passages, preserving caveats and project boundaries."""

from dataclasses import dataclass
from typing import Optional

from .retrieval import Index, Match


@dataclass(frozen=True)
class Citation:
    match: Match
    linked_from: Optional[str] = None

    @property
    def reason(self) -> str:
        parts = ["Matched " + ", ".join(self.match.words)]
        if self.match.title_words:
            parts.append("title match on " + ", ".join(self.match.title_words))
        if self.linked_from:
            parts.append("linked from " + self.linked_from)
        return " · ".join(parts)


def passage_key(text: str) -> str:
    # Preserve numbers, punctuation and negation. A single digit can reverse a decision.
    return " ".join(text.casefold().split())


def assemble(index: Index, query: str, *, limit: int = 3, max_bytes: Optional[int] = None,
             link_boost: float = 1.25, floor: float = 0.25,
             check_overlap: bool = True) -> list[Citation]:
    """Count UTF-8 bytes of quoted text only. Never truncate a note to fit."""
    if limit < 1 or (max_bytes is not None and max_bytes < 1):
        raise ValueError("Excerpt and byte limits must be positive")
    hits = index.search(query)
    if not hits:
        return []
    # One common word alone is weak evidence for a longer question.
    if check_overlap and len(index.terms(query)) >= 3 and len(hits) > 1:
        if all(len(hit.words) == 1 for hit in hits):
            return []
    best = hits[0]
    neighbors = set(best.note.links)

    def adjusted_score(hit: Match) -> float:
        boost = link_boost if hit.note.id in neighbors else 1.0
        return hit.score * boost

    result = []
    seen = set()
    remaining = max_bytes
    # Only consider hits from the same index, even for cross-project edges.
    others = sorted(hits[1:], key=lambda h: (-adjusted_score(h), h.note.id))
    for hit in [best] + others:
        if len(result) >= limit:
            break
        key = passage_key(hit.note.text)
        if adjusted_score(hit) < floor * best.score or key in seen:
            continue
        if remaining is not None:
            size = len(hit.note.text.encode("utf-8"))
            if size > remaining:
                if hit is best:
                    return []  # Never detach a neighbor from its primary evidence.
                continue
            remaining -= size
        parent = best.note.id if hit is not best and hit.note.id in neighbors else None
        result.append(Citation(hit, parent))
        seen.add(key)
    return result
