"""Run every ranking policy on the same labeled queries without network access."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

from atlas_core.corpus import load_notes
from atlas_core.retrieval import DEFAULT_METHOD
from .baselines import predictions
from .metrics import Result, summarize


CURRENT = DEFAULT_METHOD + " full"
HERE = Path(__file__).parent


def evaluate():
    notes = load_notes()
    projects = {note.id: note.project for note in notes}
    cases = json.loads((HERE / "queries.json").read_text(encoding="utf-8"))
    previous = json.loads((HERE / "previous.json").read_text(encoding="utf-8"))
    results = defaultdict(list)
    for project, rows in cases.items():
        queries = [q for _, q, _ in rows]
        if len(set(queries)) != len(rows) or set(queries) != set(previous[project]):
            raise ValueError(f"Duplicate or unpaired queries for {project}")
        for kind, query, expected in rows:
            if ((kind == "missing") != (not expected) or len(set(expected)) != len(expected)
                    or any(projects[key] != project for key in expected)):
                raise ValueError(f"Invalid target for {query}")
        old = [previous[project][q] for q in queries]
        for name, rankings in [("previous", old), *predictions(notes, project, queries)]:
            for (kind, query, expected), keys in zip(rows, rankings):
                results[name].append(Result(project, kind, query, tuple(expected), tuple(keys)))
    return results, {name: summarize(rows, projects) for name, rows in results.items()}


def report(results, scores):
    lines = [
        "# Retrieval results",
        "",
        "Run `python3 -m evaluation.evaluate` from the repository root to reproduce this file.",
        "See [method and limits](../docs/retrieval.md) and [queries](queries.json).",
        "",
        "| Policy | Recall@3 | MRR@3 | Correct empty results | Outside project |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    current = results[CURRENT]
    missing = sum(not r.expected for r in current)
    for name, m in scores.items():
        lines.append(f"| {name} | {m['recall']:.2%} | {m['mrr']:.3f} | "
                     f"{m['abstained']}/{missing} | {m['outside']} |")
    lines.extend(["", "## Current misses and partial matches", "",
                  "| Project | Question | Expected IDs | Returned IDs |", "| --- | --- | --- | --- |"])
    for row in current:
        if (not row.expected and row.retrieved) or (row.expected and row.recall < 1):
            lines.append(f"| {row.project} | {row.query} | {', '.join(row.expected) or 'none'} "
                         f"| {', '.join(row.retrieved) or 'none'} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail on drift or a quality regression")
    args = parser.parse_args()
    results, scores = evaluate()
    output = report(results, scores)
    print(output, end="")
    if args.check:
        if (HERE / "RESULTS.md").read_text(encoding="utf-8") != output:
            raise SystemExit("Results changed. Inspect the ranking changes before refreshing RESULTS.md.")
        reference = scores["previous"]
        current = scores[CURRENT]
        if current["outside"] or any(current[k] < reference[k] for k in ("recall", "mrr", "abstained")):
            raise SystemExit("Retrieval regressed relative to the recorded baseline.")


if __name__ == "__main__":
    main()
