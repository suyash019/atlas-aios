"""Deterministic scheduling against a fictional clock and availability."""

import json
from datetime import date, datetime, timedelta

from .decisions import PILOT, TOPIC, history, record
from .store import digest

DAY = date(2025, 4, 21)
BUSY = ((570, 600), (720, 780))


def depend(db, task, prerequisite):
    projects = dict(db.execute("SELECT id,project FROM tasks"))
    if (
        task not in projects
        or prerequisite not in projects
        or projects[task] != projects[prerequisite]
    ):
        raise ValueError("Dependencies must belong to one project")
    reachable = db.execute(
        """WITH RECURSIVE chain(id) AS (
        SELECT ? UNION SELECT d.prerequisite FROM dependencies d JOIN chain c ON d.task=c.id
    ) SELECT 1 FROM chain WHERE id=?""",
        (prerequisite, task),
    ).fetchone()
    if reachable:
        raise ValueError("Circular dependency")
    db.execute("INSERT INTO dependencies VALUES(?,?)", (task, prerequisite))


def seed(db):
    for row in db.execute("SELECT id,project FROM notes WHERE kind='task' ORDER BY id"):
        key, project = row
        number = int(key[1:3])
        target = DAY + timedelta(days=number - 1)
        db.execute(
            "INSERT INTO tasks VALUES(?,?,?,?,?,?)",
            (
                key,
                project,
                None,
                target.isoformat(),
                (target + timedelta(days=2)).isoformat(),
                15 + 15 * (number % 3),
            ),
        )
    db.execute(
        "INSERT INTO tasks VALUES(?,?,?,?,?,?)",
        ("deploy", PILOT, TOPIC, DAY.isoformat(), "2025-04-23", 45),
    )
    depend(db, "deploy", "b01-task")
    for a, b in [("s09-task", "s06-task"), ("q09-task", "q02-task"), ("v07-task", "v04-task")]:
        depend(db, a, b)


def schedule(db, project):
    state = history(db, project)
    docs = dict(db.execute("SELECT id,digest FROM notes WHERE project=?", (project,)))
    titles = dict(db.execute("SELECT id,title FROM notes WHERE project=?", (project,)))
    generations = dict(db.execute("SELECT id,generation FROM source_versions"))
    done = {
        r[0]: json.loads(r[1])["revision"]
        for r in db.execute(
            "SELECT topic,payload FROM events WHERE project=? AND action='complete' ORDER BY seq",
            (project,),
        )
    }
    tasks = {
        r["id"]: dict(r)
        for r in db.execute(
            "SELECT * FROM tasks WHERE project=? ORDER BY deadline,target,id", (project,)
        )
    }
    requirements = {k: [] for k in tasks}
    for task, prior in db.execute(
        "SELECT task,prerequisite FROM dependencies ORDER BY prerequisite"
    ):
        if task in tasks:
            requirements[task].append(prior)

    def evaluate(key):
        task = tasks[key]
        if "status" in task:
            return task
        task["title"] = "Deploy the reviewed pilot policy" if key == "deploy" else titles.get(key)
        task["source"] = state["source"] if task["topic"] else key
        blockers = []
        prior = [evaluate(k) for k in requirements[key]]
        blockers.extend(t["id"] for t in prior if t["status"] != "complete")
        if task["topic"]:
            if state["status"] != "confirmed":
                blockers.append(state["status"])
            evidence = state["revision"]
        else:
            evidence = docs.get(key)
            if not evidence:
                blockers.append("missing_source")
        rev = digest([key, evidence, generations.get(key), [t["revision"] for t in prior]])
        task.update(
            blockers=blockers,
            revision=rev,
            status="blocked" if blockers else "complete" if done.get(key) == rev else "ready",
        )
        return task

    cursor = 9 * 60
    for key in tasks:
        task = evaluate(key)
        if task["status"] != "ready":
            continue
        minutes = task["minutes"]
        for start, end in BUSY:
            if cursor < end and cursor + minutes > start:
                cursor = end
        if cursor + minutes > 17 * 60:
            task["reason"] = "No remaining slot today"
            continue
        task["slot"] = (
            datetime.combine(DAY, datetime.min.time()) + timedelta(minutes=cursor)
        ).isoformat()
        cursor += minutes
    return list(tasks.values())


def complete(db, project, key, expected):
    task = next((t for t in schedule(db, project) if t["id"] == key), None)
    if not task or task["status"] != "ready" or task["revision"] != expected:
        raise ValueError("Task is stale, blocked, completed or outside the write project")
    record(db, project, key, "complete", dict(revision=expected))
    return dict(id=key, status="complete")
