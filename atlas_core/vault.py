"""Read a closed set of fictional notes. A wiki link is never a file path."""

import re
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

from .corpus import Note, load_notes

FOLDER = Path(__file__).parent / "data" / "vault"
LINK = re.compile(r"\[\[([^\[\]|\n]+)(?:\|[^\[\]\n]+)?\]\]")
KINDS = ("research", "daily", "decision", "experiment", "task")
PROJECTS = {"b": "Bike demand", "v": "Vision lab", "q": "Queue pilot", "s": "Signal desk"}


@dataclass(frozen=True)
class Record:
    note: Note
    kind: str
    day: str
    alias: str

    def markdown(self, titles):
        n = self.note
        links = "".join(f"- [[{k}|{titles[k]}]]\n" for k in n.links if k in titles)
        return (
            f"---\nid: {n.id}\nproject: {n.project}\nkind: {self.kind}\n"
            f"date: {self.day}\nalias: {self.alias}\n---\n# {n.title}\n\n"
            f"{n.text}\n\n## Related\n\n{links}"
        )


def regular(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"Missing or redirected file: {path.name}")
    return path


def manifest():
    files = {n.id: n.project for n in load_notes()}
    for prefix, project in PROJECTS.items():
        for i in range(1, 12):
            for kind in KINDS:
                key = f"{prefix}{i:02}-{kind}"
                if key in files:
                    raise ValueError(f"Duplicate ID: {key}")
                files[key] = project
    return files


def parse(text, key, project):
    if "![" in text or re.search(r"<(?:iframe|script|img|embed|object)\b", text, re.I):
        raise ValueError(f"Embeds are not allowed: {key}")
    header, sep, body = text.removeprefix("---\n").partition("\n---\n# ")
    fields = dict(line.split(": ", 1) for line in header.splitlines())
    if (
        not sep
        or not text.startswith("---\n")
        or len(header.splitlines()) != 5
        or set(fields) != {"id", "project", "kind", "date", "alias"}
        or fields["id"] != key
        or fields["project"] != project
        or fields["kind"] not in KINDS + ("hub", "note")
    ):
        raise ValueError(f"Invalid metadata: {key}")
    try:
        date.fromisoformat(fields["date"])
    except ValueError:
        # Every project is read, so never quote a note in an error.
        raise ValueError(f"Invalid date: {key}") from None
    title, _, prose = body.partition("\n")
    if not title.strip() or "[[" in title or not fields["alias"].strip():
        raise ValueError(f"Invalid title or alias: {key}")
    refs = tuple(m.group(1).strip() for m in LINK.finditer(prose))
    if any("/" in ref or "\\" in ref or ref in (".", "..") for ref in refs):
        raise ValueError(f"Invalid reference: {key}")
    # Keep references out of passage text, even when a target belongs to another project.
    clean = LINK.sub("", prose.partition("\n## Related")[0]).strip()
    if not clean or "[[" in clean or "]]" in clean:
        raise ValueError(f"Invalid passage: {key}")
    return Record(
        Note(key, project, title, clean, refs), fields["kind"], fields["date"], fields["alias"]
    )


def read_vault(folder=None):
    """Resolve aliases first, then derive backlinks. Missing targets stay diagnostics."""
    root = FOLDER if folder is None else Path(folder)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Invalid vault directory")
    records = {}
    if folder is None:
        records = {n.id: Record(n, "note", "2025-03-01", n.title) for n in load_notes()}
    for key, project in manifest().items():
        if key in records:
            continue
        path = root / (key + ".md")
        if folder is not None and not path.is_symlink() and not path.exists():
            continue
        records[key] = parse(regular(path).read_text(encoding="utf-8"), key, project)
    aliases = {}
    for key, record in records.items():
        for name in (key, record.alias, record.note.title):
            owner = aliases.setdefault(name.casefold(), key)
            if owner != key:
                raise ValueError(f"Ambiguous alias: {owner} and {key}")
    graph = {k: set() for k in records}
    broken = []
    for key, record in records.items():
        for ref in record.note.links:
            target = aliases.get(ref.casefold())
            if target is None:
                broken.append((key, ref))
            else:
                graph[key].add(target)
                graph[target].add(key)
    resolved = [
        replace(r, note=replace(r.note, links=tuple(sorted(graph[k])))) for k, r in records.items()
    ]
    return resolved, sorted(broken)


def export(folder):
    records, broken = read_vault()
    if broken:
        raise ValueError("Broken packaged links")
    titles = {r.note.id: r.note.title for r in records}
    folder.mkdir(mode=0o700)
    # Export the original forward links. Backlinks are derived on each
    # import so removing a link in one place actually removes the edge.
    for note in load_notes():
        record = Record(note, "note", "2025-03-01", note.title)
        with (folder / (note.id + ".md")).open("x", encoding="utf-8") as fp:
            fp.write(record.markdown(titles))
    for record in records:
        if record.kind != "note":
            name = record.note.id + ".md"
            with (folder / name).open("xb") as fp:
                fp.write(regular(FOLDER / name).read_bytes())
