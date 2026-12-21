"""Replay explicit events. Similarity and timestamps never confer approval."""

import json
import re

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


def topics(db, project):
    return [
        r[0]
        for r in db.execute(
            "SELECT DISTINCT topic FROM events WHERE project=? AND action IN ('propose','correct','approve','resolve') ORDER BY topic",
            (project,),
        )
    ]


def history(db, project, topic=TOPIC):
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,62}", topic):
        raise ValueError("Use a lowercase topic slug")

    rows = db.execute(
        "SELECT seq,action,payload FROM events WHERE project=? AND topic=? AND action IN ('propose','correct','approve','resolve') ORDER BY seq",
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
        digest([project, topic, choices, versions])
        if len({a["choice"].casefold() for a in approvals}) > 1 or changed
        else None
    )
    review = next((e for e in reversed(events) if e["action"] == "resolve"), None)
    selected = None
    if not approvals:
        status = "unconfirmed"
    elif any(v is None for v in choices.values()):
        status = "missing_source"
    elif review and review["conflict"] == conflict:
        status, selected = "confirmed", review["winner"]
    elif changed or (review and conflict):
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
        write_revision=digest(
            [project, topic, events, sources, {k: generations[k] for k in sources}]
        ),
    )


def submit(db, project, topic, action, source, choice, expected, *, replaces=None):
    """Call within a write transaction. Corrections are pending until explicitly approved."""
    state = history(db, project, topic)
    if state["write_revision"] != expected:
        raise ValueError("Stale decision. Inspect history again.")
    if action not in ("propose", "correct", "approve") or not 0 < len(choice.strip()) <= 300:
        raise ValueError("Supply an action and a short decision")
    if action == "correct":
        if not any(e["seq"] == replaces and e["action"] != "resolve" for e in state["events"]):
            raise ValueError("Name an existing event in this topic to correct")
    elif replaces is not None:
        raise ValueError("Only a correction can reference a prior event")
    if action == "approve" and source in state["choices"]:
        raise ValueError("An approved source already exists. Review it or cite a distinct source.")
    row = db.execute(
        """SELECT digest,generation FROM notes JOIN source_versions USING(id)
                      WHERE id=? AND project=?""",
        (source, project),
    ).fetchone()
    if not row:
        raise ValueError("Evidence must belong to the write project")
    data = dict(source=source, source_revision=row[0], generation=row[1], choice=choice.strip())
    if replaces is not None:
        data["replaces"] = replaces
    record(db, project, topic, action, data)
    return history(db, project, topic)


def advance(db, project):
    """Advance only the built-in fictional timeline, never infer approval from edits."""
    if project != PILOT:
        raise ValueError("The pilot scenario belongs to Bike demand")
    state = history(db, project)
    actual = [
        (e["action"], e["source"], e["choice"]) for e in state["events"] if e["action"] != "resolve"
    ]
    step = len(actual)
    if tuple(actual) != STEPS[:step]:
        raise ValueError("Use decision commands for a customized timeline")
    if step >= len(STEPS):
        raise ValueError("No more scripted events")
    action, key, choice = STEPS[step]
    row = db.execute("SELECT digest FROM notes WHERE id=? AND project=?", (key, project)).fetchone()
    if not row:
        raise ValueError("Missing scenario evidence")
    original = next(r for r in read_vault()[0] if r.note.id == key)
    if fingerprint(original) != row[0]:
        raise ValueError("Scenario source changed. Refusing scripted approval.")
    return submit(db, project, TOPIC, action, key, choice, state["write_revision"])


def resolve(db, project, conflict, winner, expected, reason, topic=TOPIC):
    state = history(db, project, topic)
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
        topic,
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
    return history(db, project, topic)
