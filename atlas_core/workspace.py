"""Operate only on an explicitly initialized fictional workspace."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from . import decisions, memory, nli, ollama, tasks, vault, worker
from .embeddings import Encoder, setup
from .routing import Recorder, route
from .scope import Scope
from .search import Search
from .store import create, opened, require_fresh, snapshot, sync, transaction


def parser():
    cli = argparse.ArgumentParser(prog="atlas-workspace", description=__doc__)
    cli.add_argument("--json", action="store_true", help="machine-readable output")
    commands = cli.add_subparsers(dest="command", required=True)
    for name in (
        "init",
        "export",
        "sync",
        "setup-model",
        "setup-nli",
        "search",
        "compare",
        "history",
        "advance",
        "resolve",
        "tasks",
        "complete",
        "brief",
        "replay",
        "memory",
        "review-memory",
        "decide",
        "due",
        "keep",
        "worker",
        "runs",
    ):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
        if name == "worker":
            sub.add_argument("--model", type=Path)
            sub.add_argument("--watch", type=int, metavar="SECONDS")
        if name == "sync":
            sub.add_argument("--rebuild", action="store_true")
        if name in ("init", "export", "sync", "setup-model", "setup-nli", "worker", "runs"):
            continue
        sub.add_argument("--project", action="append", required=True)
        if name in ("advance", "resolve", "complete", "decide", "keep", "review-memory"):
            sub.add_argument("--write-project", required=True)
        if name in ("resolve", "complete", "replay", "decide", "keep", "review-memory"):
            sub.add_argument("--expect-revision", required=True)
        if name in ("decide", "keep", "resolve", "history"):
            sub.add_argument("--topic", required=name in ("decide", "keep"))
        if name in ("decide", "due", "keep"):
            # The caller names the day. Atlas never reads the clock to judge a decision.
            sub.add_argument("--on", required=name != "decide", metavar="YYYY-MM-DD")
        if name in ("decide", "keep"):
            sub.add_argument("--look-again", required=name == "keep", metavar="YYYY-MM-DD")
        if name == "review-memory":
            sub.add_argument("--outcome", choices=("accepted", "dismissed"), required=True)
            sub.add_argument("--reason", required=True)
        if name == "decide":
            sub.add_argument("--action", choices=("propose", "correct", "approve"), required=True)
            sub.add_argument("--source", required=True)
            sub.add_argument("--choice", required=True)
            sub.add_argument("--replaces", type=int)
            sub.add_argument("--reason")
            sub.add_argument("--would-change")
        if name == "resolve":
            for arg in ("conflict", "winner", "reason"):
                sub.add_argument("--" + arg, required=True)
        if name == "complete":
            sub.add_argument("--task", required=True)
        if name in ("search", "compare", "brief", "replay"):
            sub.add_argument("query")
            sub.add_argument("--method", choices=("bm25", "semantic", "hybrid"), default="bm25")
            sub.add_argument("--model", type=Path)
            sub.add_argument("--limit", type=int, default=3)
            sub.add_argument("--max-bytes", type=int, default=1200)
        if name in ("brief", "replay"):
            sub.add_argument(
                "--provider", choices=("local", "auto", "simulated", "ollama"), default="local"
            )
            sub.add_argument("--nli", type=Path, help="require a local entailment check")
            sub.add_argument("--llm", metavar="NAME:TAG")
            sub.add_argument("--stream", action="store_true", help="emit verified claims on stderr")
            sub.add_argument("--simulate-failure", action="store_true")
            sub.add_argument("--cancel", action="store_true")
    return cli


def execute(args):
    cmd, root = args.command, args.root
    if cmd == "setup-nli":
        nli.prepare(root)
        return {"status": "nli_ready"}
    if cmd == "setup-model":
        setup(root)
        return {"status": "model_ready"}
    if cmd == "export":
        vault.export(root)
        return {"status": "exported"}
    if cmd == "init":
        create(root)
    if cmd == "worker" and args.watch is not None:
        if args.watch < 1:
            raise ValueError("Choose a positive polling interval")
        with opened(root):
            pass  # Reject an invalid destination before entering the retry loop.
        encoder = Encoder(args.model) if args.model else None
        for line in worker.watch(root, encoder, args.watch):
            print(json.dumps(line), flush=True)
    with opened(root) as db:
        if cmd == "worker":
            return worker.tick(db, root, Encoder(args.model) if args.model else None)
        if cmd == "runs":
            return {"runs": worker.log(db)}
        if cmd in ("init", "sync"):
            summary = sync(db, root, getattr(args, "rebuild", False))
            if cmd == "init":
                with transaction(db):
                    tasks.seed(db)
                    decisions.advance(db, decisions.PILOT)
                summary["added"] = len(summary["added"])
            return summary
        scope = Scope(tuple(args.project))
        if cmd == "compare" and len(scope.projects) < 2:
            raise ValueError("Select at least two projects to compare")
        if getattr(args, "cancel", False):
            return {"status": "canceled"}
        encoder = Encoder(args.model) if getattr(args, "method", "bm25") != "bm25" else None
        generate = cmd in ("brief", "replay") and (
            args.provider == "ollama" or (args.provider == "auto" and args.llm)
        )
        if cmd in ("brief", "replay") and (
            (args.stream or args.llm or args.nli)
            and not generate
            or (generate and args.simulate_failure)
        ):
            raise ValueError(
                "Use --provider ollama or --provider auto --llm NAME:TAG for live generation"
            )
        with transaction(db):
            if cmd == "history":
                return route(db, root, scope, "review", topic=args.topic)
            if cmd == "tasks":
                return route(db, root, scope, "tasks")
            require_fresh(db, root, scope)
            if cmd == "memory":
                return dict(
                    candidates=[c for p in scope.projects for c in memory.candidates(db, p)],
                    reviews=[r for p in scope.projects for r in memory.history(db, p)],
                )
            if cmd == "due":
                return decisions.due(db, scope.projects, args.on)
            if cmd in ("advance", "resolve", "complete", "decide", "keep", "review-memory"):
                project = scope.writer(args.write_project)
                if cmd == "review-memory":
                    return memory.review(
                        db, project, args.expect_revision, args.outcome, args.reason
                    )
                if cmd == "decide":
                    return decisions.submit(
                        db,
                        project,
                        args.topic,
                        args.action,
                        args.source,
                        args.choice,
                        args.expect_revision,
                        replaces=args.replaces,
                        reason=args.reason,
                        would_change=args.would_change,
                        day=args.on,
                        look_again=args.look_again,
                    )
                if cmd == "keep":
                    return decisions.keep(
                        db, project, args.topic, args.on, args.look_again, args.expect_revision
                    )
                if cmd == "advance":
                    return decisions.advance(db, project)
                if cmd == "resolve":
                    return decisions.resolve(
                        db,
                        project,
                        args.conflict,
                        args.winner,
                        args.expect_revision,
                        args.reason,
                        args.topic or decisions.TOPIC,
                    )
                return tasks.complete(db, project, args.task, args.expect_revision)
            search = Search(db, scope, encoder)
            if cmd == "replay" and search.revision != args.expect_revision:
                raise ValueError("Stale briefing. Refresh the sources.")
            result = search.rank(
                args.query, args.method, args.limit, args.max_bytes, cmd == "compare"
            )
            if cmd in ("brief", "replay"):
                reply = route(
                    db,
                    root,
                    scope,
                    cmd,
                    result=result,
                    question=args.query,
                    mode="local" if generate else args.provider,
                    provider=Recorder(args.simulate_failure),
                )
                if not generate or reply["status"] != "local":
                    return dict(reply, revision=search.revision)
            else:
                return result
        # Release the SQLite writer lock before waiting on a model. Recheck
        # the snapshot before emitting claims or returning the final result.
        return answer(db, root, scope, args, reply["brief"], search.revision)


def answer(db, root, scope, args, payload, revision):
    def validate():
        with transaction(db):
            require_fresh(db, root, scope)
            if snapshot(db, scope)[1] != revision:
                raise ValueError("Stale briefing. Refresh the sources.")

    def emit(claim):
        validate()
        print(json.dumps({"claim": claim}), file=sys.stderr, flush=True)

    verifier = nli.Verifier(args.nli) if args.nli else None
    validate()
    try:
        response = ollama.generate(
            args.query,
            payload,
            args.llm or ollama.DEFAULT_MODEL,
            emit=emit if args.stream else None,
            verifier=verifier,
        )
    except ollama.UnsupportedClaim:
        response = dict(status="insufficient_evidence", claims=[], reason="unsupported_claim")
    except ollama.ProviderError:
        if args.provider != "auto":
            raise
        response = dict(status="local_fallback", brief=payload)
    validate()
    return dict(response, revision=revision)


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        output = execute(args)
    except (KeyboardInterrupt, ollama.Canceled):
        print(json.dumps({"status": "canceled"}))
        raise SystemExit(130) from None
    except (ValueError, OSError, sqlite3.Error) as error:
        if args.json:
            print(json.dumps({"status": "error", "error": str(error)}))
            raise SystemExit(2) from None
        cli.error(str(error))
    if not args.json and "sources" in output:
        print(output["status"], "·", output["revision"])
        for s in output["sources"]:
            print(f"\n[{s['project']} / {s['id']}] {s['title']}\n{s['reason']}\n{s['text']}")
        if output["missing_projects"]:
            print("No evidence returned for", ", ".join(output["missing_projects"]))
    else:
        print(json.dumps(output, indent=None if args.json else 2, ensure_ascii=False))


if __name__ == "__main__":
    main()
