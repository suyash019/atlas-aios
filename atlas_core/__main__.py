"""Command line for the offline, synthetic-only Atlas index."""

import argparse

from .context import assemble
from .corpus import load_notes
from .retrieval import Index, terms


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m atlas_core",
        description="Find cited excerpts in one fictional Atlas project, offline.",
        epilog="Exact words only. Rare words and title matches count more. "
               "Paraphrases may be missed. See atlas_core/USAGE.md for examples.",
    )
    parser.add_argument("--project", required=True,
                        help="Bike demand, Vision lab, Queue pilot or Signal desk")
    parser.add_argument("query", help="words or a quoted question")
    args = parser.parse_args()
    try:
        index = Index(load_notes(), args.project)
        results = assemble(index, args.query)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    if not results:
        print("No matching evidence in this project.")
        return

    print(f"{results[0].match.note.project} — source excerpts")
    covered = set()
    for citation in results:
        note = citation.match.note
        covered.update(citation.match.words)
        print(f"\n[{note.id}] {note.title}")
        print(citation.reason)
        print(note.text)
    unmatched = terms(args.query) - covered
    if unmatched:
        print("\nUnmatched query words in these excerpts: " + ", ".join(sorted(unmatched)))


if __name__ == "__main__":
    main()
