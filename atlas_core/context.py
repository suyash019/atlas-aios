"""Select a small set of attributable passages, without synthesizing an answer."""

from dataclasses import dataclass
from typing import Optional

from .retrieval import Index, Match


MAX_EXCERPTS = 3
MIN_RELATIVE_SCORE = 0.4
LINK_BOOST = 1.25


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


def assemble(index: Index, query: str) -> list[Citation]:
    """Keep the direct hit first. A link can promote but never create a match."""
    hits = index.search(query)
    if not hits:
        return []
    best = hits[0]
    # Intersect the anchor's outgoing edges with project-scoped search hits.
    # No full-workspace ID lookup is needed, even for cross-project links.
    neighbors = set(best.note.links)

    def priority(hit: Match) -> tuple[float, str]:
        boost = LINK_BOOST if hit.note.id in neighbors else 1.0
        return (-hit.score * boost, hit.note.id)

    result = [Citation(best)]
    seen = {best.note.text}
    for hit in sorted(hits[1:], key=priority):
        if len(result) >= MAX_EXCERPTS:
            break
        if hit.score < MIN_RELATIVE_SCORE * best.score or hit.note.text in seen:
            continue
        parent = best.note.id if hit.note.id in neighbors else None
        result.append(Citation(hit, parent))
        seen.add(hit.note.text)
    return result
