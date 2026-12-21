"""Replay explicit events. Similarity and timestamps never confer approval."""

import json

from .store import digest, fingerprint
from .vault import read_vault

PILOT = "Bike demand"
TOPIC = "pilot-model"
STEPS = (
    ("approve", "comparison", "Lasso"),
    ("propose", "switchtest", "Forecast switch"),
    ("approve", "b01-decision", "Forecast switch"),
)


def record(db, project, topic, action, data):
    payload = json.dumps(data, sort_keys=True)
    return db.execute(
        "INSERT INTO events(project,topic,action,payload,event_id) VALUES(?,?,?,?,?)",
        (project, topic, action, payload, digest([project, topic, action, data])),
    ).lastrowid


def history(db, project, topic=TOPIC):
    rows = db.execute(
        "SELECT seq,action,payload FROM events WHERE project=? AND topic=? ORDER BY seq",
        (project, topic),
    )
    events = [dict(seq=r[0], action=r[1], **json.loads(r[2])) for r in rows]
    approvals = [e for e in events if e["action"] == "approve"]
    sources = dict(db.execute("SELECT id,digest FROM notes WHERE project=?", (project,)))
    choices = {e["source"]: sources.get(e["source"]) for e in approvals}
    generations = dict(db.execute("SELECT id,generation FROM source_versions"))
    versions = {k: generations.get(k) for k in choices}
    changed = any(
        choices[e["source"]] != e["source_revision"] or versions[e["source"]] != e["generation"]
        for e in approvals
    )
    conflict = (
        digest([project, topic, choices, versions]) if len(approvals) > 1 or changed else None
    )
    review = next((e for e in reversed(events) if e["action"] == "resolve"), None)
    selected = None
    if not approvals:
        status = "unconfirmed"
    elif any(v is None for v in choices.values()):
        status = "missing_source"
    elif review and review["conflict"] == conflict:
        status, selected = "confirmed", review["winner"]
    elif review or changed:
        status = "needs_review"
    elif conflict:
        status = "conflict"
    else:
        status, selected = "confirmed", approvals[0]["source"]
    evidence = [
        dict(id=r[0], title=r[1], text=r[2])
        for r in db.execute(
            "SELECT id,title,body FROM notes WHERE project=? ORDER BY id", (project,)
        )
        if r[0] in choices
    ]
    winner = next((e["choice"] for e in approvals if e["source"] == selected), None)
    return dict(
        topic=topic,
        project=project,
        status=status,
        current=winner,
        source=selected,
        conflict=conflict,
        choices=choices,
        evidence=evidence,
        events=events,
        revision=digest([events, choices, versions]),
    )


def advance(db, project):
    """Advance only the built-in fictional timeline, never infer approval from edits."""
    if project != PILOT:
        raise ValueError("The pilot scenario belongs to Bike demand")
    state = history(db, project)
    step = sum(e["action"] != "resolve" for e in state["events"])
    if step >= len(STEPS):
        raise ValueError("No more scripted events")
    action, key, choice = STEPS[step]
    row = db.execute("SELECT digest FROM notes WHERE id=? AND project=?", (key, project)).fetchone()
    if not row:
        raise ValueError("Missing scenario evidence")
    original = next(r for r in read_vault()[0] if r.note.id == key)
    if fingerprint(original) != row[0]:
        raise ValueError("Scenario source changed. Refusing scripted approval.")
    generation = db.execute("SELECT generation FROM source_versions WHERE id=?", (key,)).fetchone()[
        0
    ]
    record(
        db,
        project,
        TOPIC,
        action,
        dict(source=key, source_revision=row[0], generation=generation, choice=choice),
    )
    return history(db, project)


def resolve(db, project, conflict, winner, expected, reason):
    state = history(db, project)
    if state["revision"] != expected or conflict != state["conflict"]:
        raise ValueError("Stale review. Inspect history again.")
    if (
        not conflict
        or state["status"] not in ("conflict", "needs_review")
        or winner not in state["choices"]
        or not reason.strip()
    ):
        raise ValueError("Choose one current competing source and supply a reason")
    seq = record(
        db,
        project,
        TOPIC,
        "resolve",
        dict(
            conflict=conflict,
            winner=winner,
            sources=state["choices"],
            reason=reason,
            expected=expected,
        ),
    )
    db.execute("INSERT INTO reviews VALUES(?,?,?)", (seq, conflict, winner))
    return history(db, project)
