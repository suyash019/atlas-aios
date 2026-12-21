"""Command line for the offline, synthetic-only Atlas index."""

import argparse
import json

from .context import assemble
from .corpus import load_notes
from .retrieval import DEFAULT_METHOD, Index


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m atlas_core",
        description="Find cited excerpts in one fictional Atlas project, offline.",
        epilog="Lexical search can miss paraphrases. See atlas_core/USAGE.md for examples.",
    )
    parser.add_argument("--project", required=True,
                        help="Bike demand, Vision lab, Queue pilot or Signal desk")
    parser.add_argument("--method", choices=("bm25", "weighted"), default=DEFAULT_METHOD)
    parser.add_argument("--limit", type=int, default=3, help="maximum number of excerpts")
    parser.add_argument("--max-bytes", type=int, help="UTF-8 budget for whole passages")
    parser.add_argument("--expect-revision", help="reject changed project data")
    parser.add_argument("--json", action="store_true", help="include scores and source revision")
    parser.add_argument("query", help="words or a quoted question")
    args = parser.parse_args()
    try:
        index = Index(load_notes(), args.project, method=args.method)
        if args.expect_revision and args.expect_revision != index.revision:
            parser.error("Project revision changed. Refresh the source excerpts.")
        results = assemble(index, args.query, limit=args.limit, max_bytes=args.max_bytes)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    covered = {word for c in results for word in c.match.words}
    unmatched = sorted(index.terms(args.query) - covered)
    status = "ok" if results else "no_match"
    if not results and args.max_bytes and assemble(index, args.query, limit=1):
        status = "budget_too_small"
    if args.json:
        print(json.dumps({
            "project": index.project,
            "revision": index.revision,
            "method": index.method,
            "status": status,
            "unmatched": unmatched,
            "sources": [{
                "id": c.match.note.id,
                "title": c.match.note.title,
                "text": c.match.note.text,
                "score": round(c.match.score, 6),
                "terms": c.match.words,
                "title_terms": c.match.title_words,
                "linked_from": c.linked_from,
                "reason": c.reason,
            } for c in results],
        }, indent=2))
        return

    if status == "budget_too_small":
        print("The top passage exceeds the byte budget. Increase --max-bytes.")
    elif not results:
        print("No matching evidence in this project.")
    else:
        print(f"{index.project} — source excerpts")
        for citation in results:
            note = citation.match.note
            print(f"\n[{note.id}] {note.title}")
            print(citation.reason)
            print(note.text)
        if unmatched:
            print("\nUnmatched query words in these excerpts: " + ", ".join(unmatched))


if __name__ == "__main__":
    main()
