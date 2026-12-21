"""Explainable word matching. Statistics and postings belong to one project."""

import math
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

from .corpus import Note, project_notes


TITLE_BOOST = 1.5
_FILLER = frozenset("""
    a an and are as at be by can could did do does for from had has have how i
    in is it of on or our should the their this to was we were what when where
    which who why will with would you
""".split())


def terms(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", text.casefold())) - _FILLER


@dataclass(frozen=True)
class Match:
    note: Note
    score: float
    words: tuple[str, ...]
    title_words: tuple[str, ...]


class Index:
    def __init__(self, notes: Iterable[Note], project: str):
        self._notes = project_notes(notes, project)
        self._postings: dict[str, set[str]] = defaultdict(set)
        self._titles: dict[str, set[str]] = {}
        for key, note in self._notes.items():
            self._titles[key] = terms(note.title)
            for word in self._titles[key] | terms(note.text):
                self._postings[word].add(key)

    def search(self, query: str) -> list[Match]:
        if not query.strip():
            raise ValueError("Enter a nonempty query")
        scores: dict[str, float] = defaultdict(float)
        matched: dict[str, list[str]] = defaultdict(list)
        # Stable addition order also makes equivalent queries tie identically.
        for word in sorted(terms(query)):
            ids = self._postings.get(word)
            if not ids:
                continue
            weight = 1 + math.log((1 + len(self._notes)) / (1 + len(ids)))
            for key in ids:
                scores[key] += weight * (TITLE_BOOST if word in self._titles[key] else 1)
                matched[key].append(word)

        return [
            Match(self._notes[key], scores[key], tuple(matched[key]),
                  tuple(w for w in matched[key] if w in self._titles[key]))
            for key in sorted(scores, key=lambda k: (-scores[k], k))
        ]
