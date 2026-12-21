"""Consolidate fictional meeting notes into reviewable, source-bound records."""

import json
import re
from collections import defaultdict

from .decisions import record
from .store import digest

HEADING = re.compile(r"^## Meeting\s*[:–—-]\s*(.+)$", re.I)
CUES = (
    (
        "proposal",
        r"(?:we (?:propose|suggest|recommend)|proposal:|proposed decision:|we decided to|decision:)",
    ),
    ("commitment", r"(?:we (?:will|commit to|agreed to)|commitment:|action(?: item)?:)"),
    ("observation", r"(?:we (?:observed|measured|found|saw)|observation:|finding:)"),
    ("correction", r"(?:correction:|we corrected|updated finding:)"),
)
SLOT = re.compile(r"^(.{1,80}?)\s+(?:is|are|was|were|should be|must be|=)\s+(.+)$", re.I)


def canonical(text):
    return " ".join(text.casefold().strip(" .!").split())


def extract(body):
    """Recognize explicit cues under a meeting heading, keeping exact offsets."""
    topic = None
    fence = None
    for line in re.finditer(r"[^\n]+", body):
        text = line[0].strip()
        if text.startswith(("\x60" * 3, "~~~")):
            if fence is None:
                fence = text[:3]
            elif text.startswith(fence):
                fence = None
            continue
        if fence:
            continue
        if text.startswith("#"):
            heading = HEADING.match(text)
            topic = canonical(heading[1]) if heading else None
            continue
        if not topic or text.startswith((">", "\x60")):
            continue
        for sentence in re.finditer(r".+?(?:[.!?](?=\s|$)|$)", line[0]):
            content = sentence[0].strip().lstrip("-* ").strip()
            if content.endswith("?"):
                continue
            for kind, cue in CUES:
                match = re.match(cue + r"\s+(.+)", content, re.I)
                if match:
                    statement = match[1].strip()
                    offset = line.start() + sentence.start() + sentence[0].index(content)
                    yield topic, kind, statement, offset, offset + len(content)
                    break


def consolidate(project, topic, rows):
    """A later explicit correction replaces earlier values of its own field only."""
    active = {}
    superseded = []
    for row in rows:
        key = canonical(row["text"])
        match = SLOT.match(key)
        field = match[1].removeprefix("the ") if match else None
        kind = row["kind"]
        if kind == "correction" and field:
            for k, old in list(active.items()):
                if (
                    old["field"] == field
                    and old["kind"] in ("observation", "correction")
                    and old["latest"] < row["day"]
                ):
                    superseded.append(active.pop(k))
        entry = active.setdefault(
            (kind, key),
            dict(
                kind=kind,
                text=row["text"],
                field=field,
                value=match[2] if match else key,
                sources=[],
            ),
        )
        entry["sources"].append(
            dict(id=row["id"], day=row["day"], start=row["start"], end=row["end"])
        )
        entry["latest"] = row["day"]
    values = defaultdict(set)
    for entry in active.values():
        if entry["field"] and entry["kind"] in ("observation", "correction"):
            values[entry["field"]].add(entry["value"])
    conflicts = sorted(k for k, v in values.items() if len(v) > 1)
    return dict(
        project=project,
        topic=topic,
        revision=digest([project, topic, rows]),
        status="conflict" if conflicts else "pending",
        conflicts=conflicts,
        items=list(active.values()),
        superseded=superseded,
    )


def candidates(db, project):
    groups = defaultdict(list)
    for key, day, body, revision, generation in db.execute(
        """SELECT id,day,body,digest,generation FROM notes JOIN source_versions USING(id)
           WHERE project=? AND lower(body) LIKE '%## meeting%' ORDER BY day,id""",
        (project,),
    ):
        for topic, kind, text, start, end in extract(body):
            groups[topic].append(
                dict(
                    id=key,
                    day=day,
                    start=start,
                    end=end,
                    kind=kind,
                    text=text,
                    revision=revision,
                    generation=generation,
                )
            )
    reviews = {r["revision"]: r for r in history(db, project)}
    result = []
    for topic, rows in sorted(groups.items()):
        group = consolidate(project, topic, rows)
        review = reviews.get(group["revision"])
        if review and (review["outcome"] == "dismissed" or not group["conflicts"]):
            group["status"] = review["outcome"]
        result.append(group)
    return result


def history(db, project):
    events = db.execute(
        """SELECT seq,topic,payload FROM events
                         WHERE action='memory' AND project=? ORDER BY seq""",
        (project,),
    )
    return [
        dict(seq=seq, topic=topic, project=project, **json.loads(payload))
        for seq, topic, payload in events
    ]


def review(db, project, expected, outcome, reason):
    """Accepting a summary never approves a decision or schedules a task."""
    item = next((g for g in candidates(db, project) if g["revision"] == expected), None)
    if not item or item["status"] in ("accepted", "dismissed"):
        raise ValueError("Stale memory review. Read the current candidate.")
    if outcome not in ("accepted", "dismissed") or not reason.strip():
        raise ValueError("Supply a review outcome and reason")
    if item["conflicts"] and outcome == "accepted":
        raise ValueError("Correct conflicting observations before accepting memory")
    sources = sorted({s["id"] for e in item["items"] for s in e["sources"]})
    seq = record(
        db,
        project,
        item["topic"],
        "memory",
        dict(revision=expected, outcome=outcome, reason=reason.strip(), sources=sources),
    )
    return dict(status=outcome, topic=item["topic"], project=project, seq=seq)


def approved_passages(db, project):
    """Only accepted current observations may reach an assistant from a meeting."""
    allowed = {
        key: []
        for (key,) in db.execute(
            "SELECT id FROM notes WHERE project=? AND lower(body) LIKE '%## meeting%'", (project,)
        )
    }
    if allowed:
        for group in candidates(db, project):
            if group["status"] != "accepted":
                continue
            for item in group["items"]:
                if item["kind"] in ("observation", "correction"):
                    for s in item["sources"]:
                        allowed[s["id"]].append((s["start"], s["end"]))
    return allowed
