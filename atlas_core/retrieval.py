"""Explainable word matching. Statistics and postings belong to one project."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterable

from .corpus import Note, project_notes, revision
from .normalization import tokens, variant, vocabulary_map
from .ranking import bm25, rarity


DEFAULT_METHOD = "bm25"
TITLE_BOOST = 1.5


@dataclass(frozen=True)
class Match:
    note: Note
    score: float
    words: tuple[str, ...]
    title_words: tuple[str, ...]


class Index:
    def __init__(self, notes: Iterable[Note], project: str, *, method: str = DEFAULT_METHOD,
                 normalize: bool = True, title_boost: float = TITLE_BOOST, counts=None):
        if method not in {"weighted", "bm25", "keyword"}:
            raise ValueError(f"Unknown ranking method: {method}")
        self.method = method
        self.normalize = normalize
        self.title_boost = title_boost
        self._notes = project_notes(notes, project)
        self.project = next(iter(self._notes.values())).project
        self.revision = revision(self._notes.values())
        documents = {k: counts[k] if counts is not None else
                     Counter(tokens(n.title + " " + n.text, normalize=normalize))
                     for k,n in self._notes.items()}
        vocabulary = {w for words in documents.values() for w in words}
        self._aliases = vocabulary_map(vocabulary) if normalize else {}
        self._vocabulary = vocabulary
        self._postings: dict[str, dict[str, int]] = defaultdict(dict)
        self._titles = {k: self.terms(n.title) for k, n in self._notes.items()}
        self._lengths = {k: sum(words.values()) for k, words in documents.items()}
        self._mean = sum(self._lengths.values()) / len(documents)
        for key, words in documents.items():
            for word, count in words.items():
                posting = self._postings[self._aliases.get(word, word)]
                posting[key] = posting.get(key, 0) + count

    def terms(self, text: str) -> set[str]:
        words = tokens(text, normalize=self.normalize)
        if not self.normalize:
            return set(words)
        normalized = set()
        for word in words:
            root = variant(word)
            if root in self._vocabulary:
                normalized.add(root)
            else:
                normalized.add(self._aliases.get(word, word))
        return normalized

    def search(self, query: str) -> list[Match]:
        if not query.strip():
            raise ValueError("Enter a nonempty query")
        scores: dict[str, float] = defaultdict(float)
        matched: dict[str, list[str]] = defaultdict(list)
        for word in sorted(self.terms(query)):
            postings = self._postings.get(word, {})
            for key, count in postings.items():
                if self.method == "bm25":
                    weight = bm25(len(self._notes), len(postings), count,
                                  self._lengths[key], self._mean)
                elif self.method == "weighted":
                    weight = rarity(len(self._notes), len(postings))
                else:
                    weight = 1.0
                scores[key] += weight * (self.title_boost if word in self._titles[key] else 1)
                matched[key].append(word)

        return [
            Match(self._notes[key], scores[key], tuple(matched[key]),
                  tuple(w for w in matched[key] if w in self._titles[key]))
            for key in sorted(scores, key=lambda k: (-scores[k], k))
        ]
