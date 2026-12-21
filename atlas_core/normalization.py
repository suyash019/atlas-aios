"""Small, inspectable English word normalization shared by notes and queries."""

import re
import unicodedata
from typing import Optional


_FILLER = frozenset("""
    a an and are as at be by can could did do does for from had has have how i
    in is it of on or our should the their this to was we were what when where
    which who why will with would you
""".split())
_EXTRA = frozenset("about during if many much there tell me".split())


def tokens(text: str, *, normalize: bool = True) -> list[str]:
    if normalize:
        text = unicodedata.normalize("NFKC", text)
    words = re.findall(r"[^\W_]+", text.casefold())
    return [w for w in words if w not in _FILLER and (not normalize or w not in _EXTRA)]


def variant(word: str) -> Optional[str]:
    """Propose a variant. The index must confirm it exists in this project."""
    if len(word) < 4 or word.endswith(("ss", "us", "is")):
        return None
    if len(word) > 6 and word.endswith("ful"):
        return word[:-3]
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith(("ches", "shes", "xes", "sses")):
        return word[:-2]
    if word.endswith("s"):
        return word[:-1]
    return None


def vocabulary_map(vocabulary: set[str]) -> dict[str, str]:
    aliases = {}
    for word in sorted(vocabulary):
        root = variant(word)
        if root:
            # Collapse both forms when present. Otherwise the observed form wins.
            if root in vocabulary:
                aliases[word] = root
            elif word.endswith("s"):
                aliases.setdefault(root, word)
    return aliases
