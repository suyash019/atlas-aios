"""Conservative English fact checks shared by context selection and generation."""

import re
from dataclasses import dataclass

from .evidence import NUMBER, requirement
from .normalization import tokens, variant

WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
VALUES = {word: str(n) for n, word in enumerate(WORDS)}
VALUE = re.compile(r"(?<!\w)[+-]?\d+(?:\.\d+)?|" + NUMBER, re.I)
BOUNDARY = re.compile(
    r"[,;.!?]|\b(?:and|but|or|while|until|instead|after|before|versus|for|per|with|in|on|at|from|to|of|by|as|were|was|are|is|did|does|do|had|has|have|can|will|should|would)\b"
)
TIME = re.compile(
    r"\b(?:today|yesterday|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday|morning|evening|afternoon|night|\d{4}-\d\d-\d\d|\d{1,2}:\d\d)\b"
)
NEGATION = re.compile(r"\b(?:no|never|not|without|neither|cannot)\b|n['’]t\b")
NEGATIVE_CLAUSE = re.compile(r"\b(?:and|but|while|until|or)\b|[;,]|\.(?!\d)")
UNITS = {
    "cm": "centimeter",
    "mm": "millimeter",
    "km": "kilometer",
    "kg": "kilogram",
    "min": "minute",
    "hr": "hour",
    "metre": "meter",
    "centimetre": "centimeter",
}


def normalize(word):
    word = word.casefold()
    singular = variant(word) or (
        word[:-1] if word.endswith("s") and len(word) > 2 and not word.endswith("ss") else word
    )
    return UNITS.get(singular, singular)


@dataclass(frozen=True)
class Quantity:
    value: str
    terms: tuple


def quantities(text):
    """Stop a number's noun phrase at the next value or a clause boundary."""
    text = text.casefold()
    for match in VALUE.finditer(text):
        tail = BOUNDARY.split(text[match.end() :], 1)[0]
        tail = VALUE.split(tail, 1)[0]
        terms = tuple(normalize(w) for w in re.findall(r"[a-z]+|%", tail)[:4])
        currency = text[max(0, match.start() - 1) : match.start()]
        if currency and currency in "$€£":
            terms = ({"$": "dollar", "€": "euro", "£": "pound"}[currency],) + terms
        yield Quantity(VALUES.get(match[0], match[0]), terms)


def count_target(question):
    match = re.search(r"\bhow many\s+(.+)", question.casefold())
    if not match:
        return None
    phrase = BOUNDARY.split(match[1], 1)[0]
    words = re.findall(r"[a-z]+", phrase)
    # A finite verb may immediately follow the counted noun.
    for i, w in enumerate(words):
        if i and (
            w.endswith("ed")
            or w
            in {
                "remain",
                "occur",
                "arrive",
                "fit",
                "appear",
                "take",
                "reach",
                "move",
                "need",
                "go",
                "went",
                "came",
                "left",
                "fell",
                "rose",
                "ran",
            }
        ):
            words = words[:i]
            break
    return normalize(words[-1]) if words else None


def identifiers(text):
    # Keep location qualifiers and explicit labels attached to the subject.
    return set(
        re.findall(
            r"\b(?:north|east|south|west|upper|lower|indoor|outdoor|[a-z]+-?\d+[a-z]*)\b",
            text.casefold(),
        )
    )


def supports_request(question, body):
    """Reject missing attributes and unsupported time constraints before dispatch."""
    q = question.casefold()
    text = body.casefold()
    if not identifiers(q).issubset(identifiers(text)):
        return False
    if not set(TIME.findall(q)).issubset(TIME.findall(text)):
        return False
    if re.search(r"(?:^|\band\s+)when\b", q.strip()):
        if not (TIME.search(text) or re.search(r"\b(?:ago|during|before|after|until)\b", text)):
            return False
        if any(w.endswith("ed") and w not in text for w in tokens(q)):
            return False
    if re.search(r"\bwho\b", q):
        # A named actor or a documented role must be present in the passage.
        if not re.search(
            r"\b(?:reviewer|analyst|operator|driver|mechanic|technician|engineer|manager|team)\b",
            text,
        ) and not re.search(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b", body):
            return False
    if re.search(r"\btemperature\b", q) and not re.search(
        r"\btemperature\b|°|celsius|fahrenheit", text
    ):
        return False
    target = count_target(q)
    if target and not any(target in n.terms for n in quantities(text)):
        return False
    return True


def negative_for(text, terms):
    return any(
        NEGATION.search(clause) and terms.intersection(normalize(w) for w in tokens(clause))
        for clause in NEGATIVE_CLAUSE.split(text.casefold())
    )


def supported(question, answer, quote, passage=None):
    if not supports_request(question, quote):
        return False
    required = requirement(question)
    if required and not required[0].search(quote):
        return False
    evidence = list(quantities(quote))
    claims = list(quantities(answer))
    target = count_target(question)
    if target and not any(target in n.terms for n in claims):
        return False
    # Match the entity and unit on the same number. Two individually
    # correct numbers cannot be swapped between subjects.
    for claim in claims:
        anchors = identifiers(question) | identifiers(answer)
        if anchors and not any(
            anchors.issubset(identifiers(part))
            and any(
                n.value == claim.value and set(claim.terms).issubset(n.terms)
                for n in quantities(part)
            )
            for part in NEGATIVE_CLAUSE.split(quote.casefold())
        ):
            return False
        if not claim.terms or not any(
            claim.value == n.value
            and claim.terms[0] in n.terms
            and set(claim.terms).issubset(n.terms)
            for n in evidence
        ):
            return False

    def terms(text):
        return {normalize(w) for w in tokens(VALUE.sub(" ", text))} - {"not", "no", "only"}

    words = terms(answer)
    if not words or not words.issubset(terms(quote)):
        return False
    # A model must not clip a negative qualifier off the front of a quote.
    if passage and quote != passage:
        prefix = passage.partition(quote)[0]
        if NEGATION.search(NEGATIVE_CLAUSE.split(prefix.casefold())[-1]):
            return False
    if bool(NEGATION.search(answer.casefold())) != negative_for(quote, words):
        return False
    return True
