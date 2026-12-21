"""Operate only on an explicitly initialized fictional workspace."""

import argparse
import json
import sqlite3
from pathlib import Path

from . import decisions, tasks, vault
from .embeddings import Encoder, setup
from .routing import Recorder, route
from .scope import Scope
from .search import Search
from .store import create, opened, require_fresh, sync, transaction


def parser():
    cli = argparse.ArgumentParser(prog="atlas-workspace", description=__doc__)
    cli.add_argument("--json", action="store_true", help="machine-readable output")
    commands = cli.add_subparsers(dest="command", required=True)
    for name in (
        "init",
        "export",
        "sync",
        "setup-model",
        "search",
        "compare",
        "history",
        "advance",
        "resolve",
        "tasks",
        "complete",
        "brief",
        "replay",
    ):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
        if name == "sync":
            sub.add_argument("--rebuild", action="store_true")
        if name in ("init", "export", "sync", "setup-model"):
            continue
        sub.add_argument("--project", action="append", required=True)
        if name in ("advance", "resolve", "complete"):
            sub.add_argument("--write-project", required=True)
        if name in ("resolve", "complete", "replay"):
            sub.add_argument("--expect-revision", required=True)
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
            sub.add_argument("--provider", choices=("local", "auto", "simulated"), default="local")
            sub.add_argument("--simulate-failure", action="store_true")
            sub.add_argument("--cancel", action="store_true")
    return cli


def execute(args):
    cmd, root = args.command, args.root
    if cmd == "setup-model":
        setup(root)
        return {"status": "model_ready"}
    if cmd == "export":
        vault.export(root)
        return {"status": "exported"}
    if cmd == "init":
        create(root)
    with opened(root) as db:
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
        with transaction(db):
            if cmd == "history":
                return route(db, root, scope, "review")
            if cmd == "tasks":
                return route(db, root, scope, "tasks")
            require_fresh(db, root, scope)
            if cmd in ("advance", "resolve", "complete"):
                project = scope.writer(args.write_project)
                if cmd == "advance":
                    return decisions.advance(db, project)
                if cmd == "resolve":
                    return decisions.resolve(
                        db, project, args.conflict, args.winner, args.expect_revision, args.reason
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
                    mode=args.provider,
                    provider=Recorder(args.simulate_failure),
                )
                return dict(reply, revision=search.revision)
            return result


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        output = execute(args)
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
