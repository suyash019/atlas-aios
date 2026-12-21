"""Benchmark the expanded fictional corpus without changing the legacy suite."""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from time import perf_counter

from atlas_core.embeddings import REVISION, Encoder
from atlas_core.scope import Scope
from atlas_core.search import Search
from atlas_core.store import create, digest, opened, snapshot, sync, transaction
from atlas_core.vault import PROJECTS

CASES = Path(__file__).with_name("workspace_queries.json")


def load(split, owners):
    rows = json.loads(CASES.read_text(encoding="utf-8"))
    if Counter(r["split"] for r in rows) != {"dev": 32, "test": 48}:
        raise ValueError("Expected 32 development and 48 reserved questions")
    if len({r["query"] for r in rows}) != len(rows):
        raise ValueError("Repeated question")
    for r in rows:
        if r["split"] not in ("dev", "test"):
            raise ValueError("Unknown split")
        scope = Scope(tuple(r["projects"]))
        if r["expected"] and {owners[k] for k in r["expected"]} != set(scope.projects):
            raise ValueError("Missing or out-of-scope labels")
    return [r for r in rows if r["split"] == split]


def grade(case, results, owners):
    targets = set(case["expected"])
    keys = [s["id"] for s in results["sources"]]
    if (
        len(keys) > 3
        or len(set(keys)) != len(keys)
        or sum(len(s["text"].encode()) for s in results["sources"]) > 1200
    ):
        raise ValueError("Citation limit exceeded or duplicate evidence")
    if any(
        owners[s["id"]] not in case["projects"] or s["project"] != owners[s["id"]]
        for s in results["sources"]
    ):
        raise ValueError("Evidence outside scope")
    rank = next((i for i, k in enumerate(keys, 1) if k in targets), None)
    covered = {owners[k] for k in targets.intersection(keys)}
    return dict(
        query=case["query"],
        ids=keys,
        expected=sorted(targets),
        recall=len(targets.intersection(keys)) / len(targets) if targets else None,
        reciprocal=1 / rank if rank else 0,
        comparison=len(case["projects"]) > 1 and bool(targets),
        complete=covered == set(case["projects"]),
    )


def summary(rows):
    positive = [r for r in rows if r["expected"]]
    negative = [r for r in rows if not r["expected"]]
    multi = [r for r in rows if r["comparison"]]
    times = sorted(r["ms"] for r in rows)
    return dict(
        recall=mean(r["recall"] for r in positive),
        mrr=mean(r["reciprocal"] for r in positive),
        empty=sum(not r["ids"] for r in negative),
        negative=len(negative),
        complete=sum(r["complete"] for r in multi),
        comparisons=len(multi),
        median_ms=median(times),
        p95_ms=times[math.ceil(len(times) * 0.95) - 1],
        outside=0,
    )


def run(db, split, encoder=None, guarded=False):
    owners = dict(db.execute("SELECT id,project FROM notes"))
    cases = (
        json.loads(CASES.with_name("evidence_cases.json").read_text(encoding="utf-8"))
        if split == "pairs"
        else load(split, owners)
    )
    rows = defaultdict(list)
    indices = {}
    started = perf_counter()
    for case in cases:
        scope = Scope(tuple(case["projects"]))
        if scope not in indices:
            indices[scope] = Search(db, scope, encoder)
    build = perf_counter() - started
    methods = ["bm25", "semantic", "hybrid"] if encoder else ["bm25"]
    for case in cases:
        index = indices[Scope(tuple(case["projects"]))]
        for method in methods:
            started = perf_counter()
            result = index.rank(
                case["query"], method, compare=len(case["projects"]) > 1, guarded=guarded
            )
            elapsed = (perf_counter() - started) * 1000
            row = grade(case, result, owners)
            rows[method].append(dict(row, ms=elapsed))
    return dict(
        split=split,
        guarded=guarded,
        cases=len(cases),
        model=REVISION if encoder else None,
        semantic="measured" if encoder else "skipped (no model requested)",
        corpus=snapshot(db, Scope(tuple(PROJECTS.values())))[1],
        labels=digest(cases),
        build_seconds=build,
        metrics={m: summary(r) for m, r in rows.items()},
        rows=rows,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--split", choices=("dev", "test", "pairs"), default="dev")
    cli.add_argument("--model", type=Path, help="require local semantic and hybrid runs")
    cli.add_argument("--check", action="store_true")
    cli.add_argument(
        "--guarded",
        action="store_true",
        help="evaluate current evidence checks instead of the original ranker",
    )
    args = cli.parse_args()
    if args.check and (args.guarded or args.split == "pairs"):
        cli.error("--check verifies the frozen dev/test baseline only")
    started = perf_counter()
    encoder = Encoder(args.model) if args.model else None
    load_time = perf_counter() - started
    with TemporaryDirectory() as temp:
        root = Path(temp) / "benchmark"
        started = perf_counter()
        create(root)
        with opened(root) as db:
            sync(db, root)
            setup = perf_counter() - started
            with transaction(db):
                report = run(db, args.split, encoder, args.guarded)
    if args.check:
        expected = json.loads(CASES.with_name("workspace_baseline.json").read_text())[args.split]
        actual = dict(
            labels=report["labels"],
            corpus=report["corpus"],
            rankings=[r["ids"] for r in report["rows"]["bm25"]],
        )
        if actual != expected:
            raise SystemExit(
                "Changed labels, sources or BM25 rankings. Review the expanded benchmark."
            )
    print(json.dumps(dict(report, model_seconds=load_time, setup_seconds=setup), indent=2))


if __name__ == "__main__":
    main()
