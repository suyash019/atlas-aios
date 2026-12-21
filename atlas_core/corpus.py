"""Load the fixed public snapshot and validate the full graph before scoping it."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Note:
    id: str
    project: str
    title: str
    text: str
    links: tuple[str, ...]


def parse_notes(rows: list) -> tuple[Note, ...]:
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty list of notes")

    notes: dict[str, Note] = {}
    fields = {"id", "project", "title", "text"}
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or row.keys() != fields | {"links"}:
            raise ValueError(f"Unexpected fields in note {i}")
        if any(not isinstance(row[k], str) or not row[k].strip() for k in fields):
            raise ValueError(f"Invalid text in note {i}")
        links = row["links"]
        if not isinstance(links, list) or not all(isinstance(link, str) for link in links):
            raise ValueError(f"Invalid links in note {i}")
        key = row["id"]
        if key in notes:
            raise ValueError(f"Duplicate note ID: {key}")
        notes[key] = Note(key, row["project"], row["title"], row["text"], tuple(links))

    for note in notes.values():
        for target in note.links:
            if target not in notes:
                raise ValueError(f"Broken link from {note.id} to {target}")
    return tuple(notes.values())


def load_notes() -> tuple[Note, ...]:
    data = Path(__file__).parent / "data"
    snapshot = data / "notes.json"
    if data.is_symlink() or snapshot.is_symlink() or not snapshot.is_file():
        raise ValueError("Missing or redirected public note snapshot")
    return parse_notes(json.loads(snapshot.read_text(encoding="utf-8")))


def project_notes(notes: Iterable[Note], project: str) -> dict[str, Note]:
    """Only selected IDs can be looked up, even along a cross-project edge."""
    name = project.strip().casefold()
    selected = {n.id: n for n in notes if n.project.casefold() == name}
    if not selected:
        raise ValueError(f"Unknown project: {project}")
    return selected


def revision(notes: Iterable[Note]) -> str:
    """Identify source content independently of file order or export formatting."""
    rows = [(n.id, n.project, n.title, n.text, sorted(n.links)) for n in notes]
    encoded = json.dumps(sorted(rows), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
