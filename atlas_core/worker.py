"""An opt-in polling worker over one initialized, fictional workspace."""

import json
import sqlite3
import time

from . import decisions, memory
from .scope import Scope
from .search import Search
from .store import opened, require_fresh, transaction, update_index
from .vault import PROJECTS

# Additive and independent of the rebuildable index. Existing workspaces can
# use the worker without changing the meaning of any version-one record.
SCHEMA = """CREATE TABLE IF NOT EXISTS worker_runs(
    id INTEGER PRIMARY KEY, started TEXT DEFAULT CURRENT_TIMESTAMP,
    finished TEXT, status TEXT NOT NULL, report TEXT
)"""


def log(db, limit=20):
    if not db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='worker_runs'"
    ).fetchone():
        return []
    return [
        dict(dict(row), report=json.loads(row["report"] or "{}"))
        for row in db.execute("SELECT * FROM worker_runs ORDER BY id DESC LIMIT ?", (limit,))
    ]


def suggestions(db):
    """Derive a current review queue. Never promote note prose to a decision."""
    items = []
    reviewed = set()
    for project in PROJECTS.values():
        for group in memory.candidates(db, project):
            if group["status"] in ("pending", "conflict"):
                items.append(
                    dict(
                        action="review_memory",
                        project=project,
                        topic=group["topic"],
                        revision=group["revision"],
                        status=group["status"],
                        conflicts=group["conflicts"],
                        items=len(group["items"]),
                    )
                )
        for topic in decisions.topics(db, project):
            state = decisions.history(db, project, topic)
            reviewed.update(state["choices"])
            if state["status"] in ("missing_source", "conflict", "needs_review"):
                items.append(
                    dict(
                        project=project,
                        topic=topic,
                        action="review",
                        status=state["status"],
                        sources=sorted(state["choices"]),
                        revision=state["revision"],
                    )
                )
            for event in reversed(state["events"]):
                if event["action"] in ("approve", "resolve"):
                    break
                if event["action"] in ("correct", "propose"):
                    items.append(
                        dict(
                            project=project,
                            topic=topic,
                            action="consider",
                            event=event["seq"],
                            source=event["source"],
                        )
                    )
                    break
    for key, project, revision in db.execute("""SELECT id,project,digest FROM notes
        JOIN source_versions USING(id) WHERE kind='decision' AND generation>1 ORDER BY id"""):
        if key not in reviewed:
            items.append(
                dict(project=project, source=key, action="propose", source_revision=revision)
            )
    return items


def tick(db, root, encoder=None):
    """Journal intent first. Either commit the complete cycle or retry from disk."""
    with transaction(db):
        db.execute(SCHEMA)
        run = db.execute("INSERT INTO worker_runs(status) VALUES('pending')").lastrowid
    try:
        with transaction(db):
            # A prior process may have stopped after journaling or during sync.
            # SQLite serializes writers. A superseded concurrent poll exits here.
            if (
                db.execute("SELECT status FROM worker_runs WHERE id=?", (run,)).fetchone()[0]
                != "pending"
            ):
                return dict(id=run, status="superseded")
            recovered = db.execute(
                """UPDATE worker_runs SET status='interrupted',
                finished=CURRENT_TIMESTAMP WHERE status='pending' AND id<?""",
                (run,),
            ).rowcount
            changes = update_index(db, root)
            scope = Scope(tuple(PROJECTS.values()))
            before = db.total_changes
            if encoder is not None:
                Search(db, scope, encoder)
            written = db.total_changes - before
            require_fresh(db, root, scope)
            queue = suggestions(db)
            report = dict(
                reindexed=changes["reindexed"],
                removed=len(changes["removed"]),
                broken=len(changes["broken"]),
                vectors=written,
                suggestions=len(queue),
                recovered=recovered,
            )
            db.execute(
                """UPDATE worker_runs SET status='complete',finished=CURRENT_TIMESTAMP,
                          report=? WHERE id=?""",
                (json.dumps(report), run),
            )
            return dict(id=run, status="complete", report=report, queue=queue)
    except Exception as exc:
        # Keep raw errors, note bodies and filesystem paths out of the audit log.
        with transaction(db):
            db.execute(
                """UPDATE worker_runs SET status='failed',finished=CURRENT_TIMESTAMP,
                          report=? WHERE id=? AND status='pending'""",
                (json.dumps({"error": type(exc).__name__}), run),
            )
        raise


def watch(root, encoder, interval):
    """Yield one report per cycle, closing SQLite between polls."""
    if interval < 1:
        raise ValueError("Choose a polling interval of at least one second")
    while True:
        try:
            with opened(root) as db:
                result = tick(db, root, encoder)
        except (ValueError, OSError, sqlite3.Error) as exc:
            result = dict(status="failed", error=type(exc).__name__)
        yield result
        time.sleep(interval)
