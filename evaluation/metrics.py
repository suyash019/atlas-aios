"""Macro averages over source IDs. Unanswerable queries have a separate denominator."""

from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class Result:
    project: str
    kind: str
    query: str
    expected: tuple[str, ...]
    retrieved: tuple[str, ...]

    @property
    def recall(self) -> float:
        return len(set(self.expected) & set(self.retrieved[:3])) / len(self.expected)

    @property
    def reciprocal_rank(self) -> float:
        for rank, key in enumerate(self.retrieved[:3], 1):
            if key in self.expected:
                return 1 / rank
        return 0.0


def summarize(rows: list[Result], projects: dict[str, str]) -> dict:
    positive = [r for r in rows if r.expected]
    negative = [r for r in rows if not r.expected]
    return {
        "recall": mean(r.recall for r in positive),
        "mrr": mean(r.reciprocal_rank for r in positive),
        "abstained": sum(not r.retrieved for r in negative),
        "outside": sum(projects[key] != r.project for r in rows for key in r.retrieved),
    }
