"""Small, inspectable evidence checks for factual requests.

A nearby passage need not contain the requested value. Require evidence in the
body, never in the title or in a neighboring note's metadata.
"""

import re

NUMBER = r"\b(?:\d+(?:\.\d+)?|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)\b"
MONEY = rf"(?:[$£€]\s*\d|{NUMBER}\s*(?:dollars?|euros?|pounds?|cents?|usd|eur|gbp)\b)"
# Query pattern, required evidence, explanation.
FIELDS = (
    (r"\b(?:price|cost|paid|salary|pay|fare|fee|dollars?|euros?|usd|eur)\b", MONEY, "money amount"),
    (
        r"\b(?:distance|how far)\b",
        rf"{NUMBER}\s*(?:(?:milli|centi|kilo)?met(?:er|re)s?|cm|mm|km|m|miles?|feet|inches)\b",
        "distance",
    ),
    (
        r"\b(?:power draw|power consumption|how much power|wattage)\b",
        rf"{NUMBER}\s*(?:[km]?w(?:atts?)?|[km]?wh)\b",
        "power",
    ),
    (
        r"\bserial (?:number|id|code)\b",
        r"\b(?:serial|s/n)\b\W*(?:number\W*)?(?=[\w-]*\d)[\w-]+",
        "serial identifier",
    ),
    (
        r"\b(?:manufacturer|vendor|supplier|manufactured)\b",
        r"\b(?:manufactur\w+|vendor|supplie[rd]|made by)\b",
        "supplier",
    ),
    (
        r"\b(?:postal|street|mailing) address\b",
        r"\b(?:address|street|road|avenue|boulevard|lane|drive)\b",
        "address",
    ),
    (r"\b(?:how many|how much|what percentage|what fraction)\b", NUMBER, "quantity"),
)


def requirement(query):
    text = query.casefold()
    if not re.search(r"\b(?:how|what|when|who|which|give|show|find|tell)\b", text):
        return None
    for request, pattern, label in FIELDS:
        if re.search(request, text):
            return re.compile(pattern, re.I), label
    return None


def rerank(index, query, passages, scores):
    """Reward literal coverage within otherwise similarly ranked passages."""
    # Separate explicit subquestions. A measurement and the procedure
    # used to collect it often live in different notes.
    parts = re.split(r"\s+and\s+(?=(?:what|how|where|why|which|who|when)\b)", query, flags=re.I)
    if len(parts) > 1 and any(requirement(part) for part in parts):
        combined = {}
        for part in parts:
            terms = index.terms(part)
            candidates = {k: v for k, v in scores.items() if terms & index.terms(passages[k])}
            matched, missing = score_passages(index, part, passages, candidates)
            if missing:
                return {}, missing
            for key, score in matched.items():
                combined[key] = max(score, combined.get(key, 0))
        return combined, None
    return score_passages(index, query, passages, scores)


def score_passages(index, query, passages, scores):
    needed = requirement(query)
    terms = index.terms(query)
    vocabulary = {w for w in terms if len(w) > 1}
    weighted = {}
    counts = {}
    for key, score in scores.items():
        body = passages[key]
        overlap = vocabulary & index.terms(body)
        if needed:
            if not needed[0].search(body) or (vocabulary and not overlap):
                continue
            if re.search(r"\bper\b", query, re.I):
                unit = re.search(r"\bper\s+(\w+)", query, re.I)
                if unit and not re.search(r"\b" + re.escape(unit[1]) + r"s?\b", body, re.I):
                    continue
        counts[key] = len(overlap)
        coverage = len(overlap) / max(len(vocabulary), 1)
        weighted[key] = score * (1 + 0.20 * coverage)
    if needed and weighted:
        # Among passages with the right kind of value, prefer those with
        # the strongest subject overlap. A nearby count can belong to a different entity.
        best = max(counts.values())
        weighted = {k: v for k, v in weighted.items() if counts[k] == best}
    reason = needed[1] if needed and not weighted else None
    return weighted, reason
