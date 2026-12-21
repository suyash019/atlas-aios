"""Project-local lexical ranking. All scores are relative to the query."""

import math


def rarity(size: int, frequency: int) -> float:
    return 1 + math.log((1 + size) / (1 + frequency))


def bm25(size: int, frequency: int, occurrences: int, length: int, mean_length: float,
         *, k1: float = 1.2, b: float = 0.75) -> float:
    """Score a single term with saturated frequency and length normalization."""
    weight = math.log1p((size - frequency + 0.5) / (frequency + 0.5))
    penalty = k1 * (1 - b + b * length / mean_length)
    return weight * occurrences * (k1 + 1) / (occurrences + penalty)
