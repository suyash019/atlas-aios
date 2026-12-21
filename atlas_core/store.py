"""A rebuildable local index and a durable, separately versioned event stream."""

import hashlib
import json
import sqlite3
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from .corpus import Note
from .normalization import tokens
from .vault import PROJECTS, export, read_vault, regular

SCHEMA = """
CREATE TABLE workspace_meta(version INTEGER, sync INTEGER);
INSERT INTO workspace_meta VALUES(1,0);
CREATE TABLE projects(name TEXT PRIMARY KEY);
CREATE TABLE notes(id TEXT PRIMARY KEY, project TEXT REFERENCES projects, kind TEXT,
                   day TEXT, alias TEXT, title TEXT, body TEXT, digest TEXT);
CREATE TABLE links(source TEXT REFERENCES notes ON DELETE CASCADE,
                   target TEXT REFERENCES notes ON DELETE CASCADE, PRIMARY KEY(source,target));
CREATE INDEX reverse_links ON links(target);
CREATE TABLE passages(note TEXT REFERENCES notes ON DELETE CASCADE, start INTEGER,
                      body TEXT, PRIMARY KEY(note,start));
CREATE TABLE postings(note TEXT REFERENCES notes ON DELETE CASCADE,
                      start INTEGER, term TEXT, count INTEGER, PRIMARY KEY(note,start,term));
CREATE INDEX by_term ON postings(term);
CREATE TABLE vectors(key TEXT PRIMARY KEY, note TEXT REFERENCES notes ON DELETE CASCADE, data BLOB);
-- No foreign keys to the disposable index: missing evidence must remain auditable.
CREATE TABLE source_versions(id TEXT PRIMARY KEY, generation INTEGER);
CREATE TABLE events(seq INTEGER PRIMARY KEY, project TEXT REFERENCES projects, topic TEXT,
                    action TEXT, payload TEXT, event_id TEXT UNIQUE);
CREATE TABLE reviews(seq INTEGER PRIMARY KEY REFERENCES events, conflict TEXT, winner TEXT);
CREATE TABLE tasks(id TEXT PRIMARY KEY, project TEXT REFERENCES projects, topic TEXT,
                   target TEXT, deadline TEXT, minutes INTEGER);
CREATE TABLE dependencies(task TEXT REFERENCES tasks, prerequisite TEXT REFERENCES tasks,
                          PRIMARY KEY(task,prerequisite));
"""


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def create(root):
    root = Path(root)
    root.mkdir(mode=0o700)
    export(root / "vault")
    marker = root / ".atlas-synthetic"
    marker.write_text("atlas-synthetic-v1\n", encoding="utf-8")
    db = sqlite3.connect(root / "workspace.sqlite")
    try:
        db.executescript("PRAGMA foreign_keys=ON; BEGIN;" + SCHEMA)
        db.executemany("INSERT INTO projects VALUES(?)", [(p,) for p in PROJECTS.values()])
        db.commit()
    finally:
        db.close()


@contextmanager
def opened(root):
    root = Path(root)
    if (
        root.is_symlink()
        or regular(root / ".atlas-synthetic").read_bytes() != b"atlas-synthetic-v1\n"
    ):
        raise ValueError("Expected an initialized fictional workspace")
    path = regular(root / "workspace.sqlite")
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(path) + suffix).is_symlink():
            raise ValueError("Redirected database sidecar")
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        row = db.execute("SELECT version FROM workspace_meta").fetchone()
        if not row or row[0] != 1:
            raise ValueError("Unsupported schema. No migration applied.")
        yield db
    finally:
        db.close()


def chunks(body, limit=253):
    """Split preferentially at paragraphs, sentences and spaces, retaining offsets."""
    start = 0
    while start < len(body):
        # Reserve two special tokens plus a title separator in MiniLM's
        # 256-token window. UTF-8 bytes conservatively bound WordPiece count.
        if limit < 4:
            raise ValueError("Title too long for a passage")
        end = min(start + limit, len(body))
        while len(body[start:end].encode()) > limit:
            end -= 1
        if end < len(body):
            for delim in ("\n", ". ", " "):
                cut = body.rfind(delim, start, end)
                if cut > start:
                    end = cut + len(delim)
                    break
        yield start, body[start:end]
        start = end


def fingerprint(record):
    data = asdict(record)
    data["note"].pop("links")
    return digest(data)


def sync(db, root, rebuild=False):
    with transaction(db):
        return update_index(db, root, rebuild)


def update_index(db, root, rebuild=False):
    """Refresh inside a caller-owned transaction, optionally alongside worker state."""
    if not db.in_transaction:
        raise ValueError("Index updates require a transaction")
    records, broken = read_vault(Path(root) / "vault")
    if not records:
        raise ValueError("Refusing an empty import")
    old = dict(db.execute("SELECT id,digest FROM notes"))
    new = {r.note.id: fingerprint(r) for r in records}
    removed = old.keys() - new.keys()
    changed = {k for k in new if new[k] != old.get(k)}
    # Keep a generation even through deletion and restoration of identical bytes.
    for key in sorted(removed | changed):
        db.execute("INSERT OR IGNORE INTO source_versions VALUES(?,0)", (key,))
        db.execute("UPDATE source_versions SET generation=generation+1 WHERE id=?", (key,))
    refresh = new.keys() if rebuild else changed
    old_edges = {tuple(row) for row in db.execute("SELECT source,target FROM links")}
    edges = {(r.note.id, target) for r in records for target in r.note.links}
    db.executemany("DELETE FROM links WHERE source=? AND target=?", sorted(old_edges - edges))
    db.executemany("DELETE FROM notes WHERE id=?", [(k,) for k in removed | set(refresh)])
    for r in records:
        n = r.note
        if n.id not in refresh:
            continue
        db.execute(
            "INSERT INTO notes VALUES(?,?,?,?,?,?,?,?)",
            (n.id, n.project, r.kind, r.day, r.alias, n.title, n.text, new[n.id]),
        )
        pieces = list(chunks(n.text, 253 - len(n.title.encode())))
        db.executemany(
            "INSERT INTO passages VALUES(?,?,?)",
            [(n.id, offset, text) for offset, text in pieces],
        )
        for start, passage in pieces:
            counts = Counter(tokens(n.title + " " + passage))
            db.executemany(
                "INSERT INTO postings VALUES(?,?,?,?)",
                [(n.id, start, word, count) for word, count in counts.items()],
            )
    db.executemany("INSERT OR IGNORE INTO links VALUES(?,?)", sorted(edges))
    db.execute("UPDATE workspace_meta SET sync=sync+1")
    return dict(
        notes=len(new),
        added=sorted(new.keys() - old.keys()),
        removed=sorted(removed),
        updated=sorted(changed & old.keys()),
        reindexed=len(refresh),
        links_changed=len(edges ^ old_edges),
        broken=broken,
    )


def snapshot(db, scope):
    selected = {
        r["id"]: r
        for p in scope.projects
        for r in db.execute("SELECT * FROM notes WHERE project=? ORDER BY id", (p,))
    }
    links = {k: [] for k in selected}
    for source, target in db.execute("SELECT source,target FROM links ORDER BY source,target"):
        if source in selected and target in selected:
            links[source].append(target)
    notes = [
        Note(k, r["project"], r["title"], r["body"], tuple(links[k])) for k, r in selected.items()
    ]
    events = [
        tuple(r)
        for p in scope.projects
        for r in db.execute(
            "SELECT event_id,payload FROM events WHERE project=? ORDER BY seq", (p,)
        )
    ]
    generations = dict(db.execute("SELECT id,generation FROM source_versions"))
    revision = digest(
        [
            scope.projects,
            [(k, r["digest"], generations[k], links[k]) for k, r in selected.items()],
            events,
        ]
    )
    return notes, revision


def require_fresh(db, root, scope):
    """Check the on-disk source before a sensitive operation, even without sync."""
    records, _ = read_vault(Path(root) / "vault")
    current = {r.note.id: r for r in records if r.note.project in scope.projects}
    stored, _ = snapshot(db, scope)
    if set(current) != {n.id for n in stored}:
        raise ValueError("Stale source set. Run sync.")
    for n in stored:
        r = current[n.id]
        if (
            tuple(k for k in r.note.links if k in current) != n.links
            or fingerprint(r)
            != db.execute("SELECT digest FROM notes WHERE id=?", (n.id,)).fetchone()[0]
        ):
            raise ValueError("Stale source. Run sync.")
