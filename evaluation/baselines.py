"""Compare against project-scoped controls with the same three-source cap."""

from atlas_core.context import assemble
from atlas_core.retrieval import Index


def predictions(notes, project, queries):
    for method in ("keyword", "bm25"):
        index = Index(notes, project, method=method, normalize=False, title_boost=1)
        yield method, [[m.note.id for m in index.search(q)[:3]] for q in queries]

    for method in ("weighted", "bm25"):
        index = Index(notes, project, method=method)
        for name, options in [
            ("normalized", {"check_overlap": False, "floor": 0.4}),
            ("no links", {"link_boost": 1}),
            ("full", {}),
        ]:
            yield method + " " + name, [
                [c.match.note.id for c in assemble(index, q, **options)] for q in queries
            ]
