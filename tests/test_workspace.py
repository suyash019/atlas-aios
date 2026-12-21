import sqlite3
import tempfile
import unittest
from pathlib import Path

from atlas_core import decisions, tasks
from atlas_core.routing import Recorder, route
from atlas_core.scope import Scope
from atlas_core.search import Search
from atlas_core.store import create, opened, snapshot, sync, transaction
from atlas_core.vault import read_vault

BIKE = decisions.PILOT
SCOPE = Scope((BIKE,))


class Workspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "example"
        create(self.root)
        self.vault = self.root / "vault"
        with opened(self.root) as db:
            self.assertEqual(sync(db, self.root)["broken"], [])
            with transaction(db):
                tasks.seed(db)
                decisions.advance(db, BIKE)

    def conflict(self, db):
        initial = decisions.history(db, BIKE)
        self.assertEqual(initial["current"], "Lasso")
        proposal = decisions.advance(db, BIKE)
        self.assertEqual(proposal["current"], "Lasso")
        pending = decisions.advance(db, BIKE)
        self.assertIsNone(pending["current"])
        self.assertEqual(pending["status"], "conflict")
        return pending

    def choose(self, db, state):
        return decisions.resolve(
            db, BIKE, state["conflict"], "comparison", state["revision"], "Prefer observed evidence"
        )

    def test_resolution_survives_restart_rebuild_and_rejects_second_writer(self):
        with opened(self.root) as db, opened(self.root) as other:
            pending = self.conflict(db)
            observed = decisions.history(other, BIKE)
            winner = self.choose(db, pending)
            self.assertEqual(winner["current"], "Lasso")
            with self.assertRaisesRegex(ValueError, "Stale"):
                with transaction(other):
                    self.choose(other, observed)
            sync(db, self.root, rebuild=True)
        with opened(self.root) as db:
            self.assertEqual(decisions.history(db, BIKE), winner)
            self.assertEqual(db.execute("SELECT count(*) FROM reviews").fetchone()[0], 1)

    def test_deleted_and_restored_source_requires_fresh_review(self):
        with opened(self.root) as db:
            self.choose(db, self.conflict(db))
            path = self.vault / "comparison.md"
            backup = path.with_suffix(".removed")
            path.rename(backup)
            self.assertTrue(sync(db, self.root)["broken"])
            self.assertEqual(decisions.history(db, BIKE)["status"], "missing_source")
            backup.rename(path)
            sync(db, self.root)
            state = decisions.history(db, BIKE)
            self.assertEqual(state["status"], "needs_review")
            self.assertEqual(self.choose(db, state)["current"], "Lasso")

    def test_edits_and_stale_replay_fail_closed(self):
        with opened(self.root) as db:
            result = Search(db, SCOPE).rank("Lasso")
            path = self.vault / "comparison.md"
            path.write_text(path.read_text().replace("6.1", "6.0"))
            fake = Recorder()
            with self.assertRaisesRegex(ValueError, "Stale"):
                route(db, self.root, SCOPE, "replay", result=result, provider=fake)
            self.assertEqual(sync(db, self.root)["reindexed"], 1)
            self.assertEqual(sync(db, self.root)["reindexed"], 0)
            self.assertEqual(decisions.history(db, BIKE)["status"], "needs_review")
            with self.assertRaisesRegex(ValueError, "Stale"):
                route(db, self.root, SCOPE, "replay", result=result, provider=fake)
            self.assertFalse(fake.calls)

    def test_atomic_import_and_schema_guard(self):
        with opened(self.root) as db:
            before = snapshot(db, SCOPE)
            path = self.vault / "rain.md"
            path.write_text(path.read_text().replace("24 rainy", "25 rainy"))
            db.execute(
                "CREATE TRIGGER stop BEFORE INSERT ON notes BEGIN SELECT RAISE(ABORT,'interrupt'); END"
            )
            with self.assertRaises(sqlite3.IntegrityError):
                sync(db, self.root)
            self.assertEqual(snapshot(db, SCOPE), before)
            db.execute("UPDATE workspace_meta SET version=500")
        with self.assertRaisesRegex(ValueError, "schema"), opened(self.root):
            pass

    def test_graph_alias_and_boundaries(self):
        notes, _ = read_vault(self.vault)
        self.assertEqual(len(notes), 300)
        records = {r.note.id: r.note for r in notes}
        for n in records.values():
            for key in n.links:
                self.assertIn(n.id, records[key].links)
        path = self.vault / "rain.md"
        path.write_text(path.read_text() + "\n[[Surface glare research|a label]]")
        with opened(self.root) as db:
            sync(db, self.root)
            both = Scope((BIKE, "Vision lab"))
            self.assertIn(
                "v01-research", next(n for n in snapshot(db, both)[0] if n.id == "rain").links
            )
            self.assertNotIn(
                "v01-research", next(n for n in snapshot(db, SCOPE)[0] if n.id == "rain").links
            )

    def test_reject_redirected_sources_and_ambiguous_names(self):
        path = self.vault / "rain.md"
        path.write_text(
            path.read_text().replace("alias: Rain changes the ranking", "alias: weather")
        )
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            read_vault(self.vault)
        path.rename(path.with_suffix(".bak"))
        path.symlink_to(self.vault / "dry.md")
        with self.assertRaisesRegex(ValueError, "redirected"):
            read_vault(self.vault)

    def test_compare_then_narrow_including_provider_context(self):
        one = Scope(("Vision lab",))
        both = Scope(("Queue pilot", "Vision lab"))
        query = "threshold review budget"
        with opened(self.root) as db:
            single = Search(db, one).rank(query)
            dual = Search(db, both).rank(query, compare=True)
            self.assertEqual({s["project"] for s in dual["sources"]}, set(both.projects))
            self.assertEqual(single, Search(db, one).rank(query))
            fake = Recorder()
            with self.assertRaises(ValueError):
                route(db, self.root, one, "brief", result=dual, provider=fake)
            self.assertFalse(fake.calls)
            route(db, self.root, one, "brief", result=single, provider=fake)
            self.assertNotIn("Queue pilot", str(fake.calls))
            self.assertNotIn("links", str(fake.calls))
            with self.assertRaises(ValueError):
                one.writer("Queue pilot")
            with self.assertRaises(ValueError):
                Scope(("Vision lab", "unknown"))

    def test_routing_failure_and_cancellation(self):
        with opened(self.root) as db:
            fake = Recorder(fail=True)
            result = Search(db, SCOPE).rank("forecast")

            def brief(**kw):
                return route(db, self.root, SCOPE, "brief", provider=fake, result=result, **kw)[
                    "status"
                ]

            self.assertEqual(brief(cancel=True), "canceled")
            self.assertFalse(fake.calls)
            self.assertEqual(brief(), "local_fallback")
            with self.assertRaises(ConnectionError):
                brief(mode="simulated")
            self.conflict(db)
            result = Search(db, SCOPE).rank("forecast")
            self.assertEqual(brief(), "review_required")
            self.assertEqual(len(fake.calls), 2)

    def test_prerequisites_block_and_recover(self):
        with opened(self.root) as db:

            def task(key):
                return next(t for t in tasks.schedule(db, BIKE) if t["id"] == key)

            for dep in ("deploy", "v02-task"):
                with self.assertRaises(ValueError):
                    tasks.depend(db, "b01-task", dep)
            pending = self.conflict(db)
            self.assertEqual(set(task("deploy")["blockers"]), {"b01-task", "conflict"})
            ready = task("b01-task")
            self.assertNotEqual(ready["deadline"], ready["target"])
            tasks.complete(db, BIKE, "b01-task", ready["revision"])
            with self.assertRaises(ValueError):
                tasks.complete(db, BIKE, "b01-task", ready["revision"])
            self.assertEqual(task("deploy")["status"], "blocked")
            self.choose(db, pending)
            self.assertEqual(task("deploy")["status"], "ready")
            self.assertTrue(task("deploy")["slot"].endswith("10:00:00"))

    def test_only_selected_passages_enter_encoder_and_weak_matches_abstain(self):
        class FakeEncoder:
            def prepare(self, db, passages):
                self.ids = {k[0] for k in passages}
                # Even a high-scoring foreign key must not activate weak matches.
                return lambda q: {
                    ("comparison", 0): 0.31 if q == "weak" else 0.89,
                    ("v01-daily", 0): 0.99,
                }

        with opened(self.root) as db:
            fake = FakeEncoder()
            index = Search(db, SCOPE, fake)
            self.assertEqual(
                fake.ids,
                {r[0] for r in db.execute("SELECT id FROM notes WHERE project=?", (BIKE,))},
            )
            self.assertEqual(index.rank("weak", "semantic")["status"], "no_match")
            for method in ("hybrid", "semantic"):
                self.assertEqual(
                    [s["id"] for s in index.rank("strong", method)["sources"]], ["comparison"]
                )
                with self.assertRaisesRegex(ValueError, "local model"):
                    Search(db, SCOPE).rank("strong", method)

    def test_unicode_offsets_and_no_partial_evidence(self):
        path = self.vault / "b01-research.md"
        prefix, related = path.read_text().split("## Related")
        path.write_text(
            prefix
            + ("Résumé of a rainy day. " * 60)
            + "\n## Follow-up\nOnly testword matches.\n## Related"
            + related
        )
        with opened(self.root) as db:
            sync(db, self.root)
            index = Search(db, SCOPE)
            source = index.rank("testword")["sources"][0]
            self.assertGreater(source["start"], 0)
            note = index.notes[source["id"]]
            self.assertEqual(note.text[source["start"] : source["end"]], source["text"])
            self.assertTrue(
                all(
                    len((index.notes[k].title + "\n" + v).encode()) <= 254
                    for (k, _), v in index.passages.items()
                )
            )
            self.assertEqual(index.rank("testword", max_bytes=3)["status"], "budget_too_small")
            self.assertFalse(index.rank("testword", max_bytes=3)["sources"])

    def test_duplicate_event_and_dismissal_do_not_change_review(self):
        with opened(self.root) as db:
            state = self.conflict(db)
            with self.assertRaisesRegex(ValueError, "reason"), transaction(db):
                decisions.resolve(db, BIKE, state["conflict"], "comparison", state["revision"], " ")
            with self.assertRaises(sqlite3.IntegrityError), transaction(db):
                event = state["events"][0].copy()
                event.pop("seq")
                decisions.record(db, BIKE, state["topic"], event.pop("action"), event)
            self.assertEqual(state, decisions.history(db, BIKE))
            self.assertEqual(len(state["evidence"]), 2)
            with transaction(db):
                choice = decisions.resolve(
                    db,
                    BIKE,
                    state["conflict"],
                    "b01-decision",
                    state["revision"],
                    "Trial the dispatch rule",
                )
            self.assertEqual(choice["current"], "Forecast switch")
            path = self.vault / "b01-decision.md"
            path.write_text(path.read_text().replace("pilot", "field"))
            sync(db, self.root)
            self.assertIsNone(decisions.history(db, BIKE)["current"])

    def test_no_implicit_signoff_or_forged_citation(self):
        with opened(self.root) as db:
            fake = Recorder()
            result = Search(db, SCOPE).rank("second pilot sign-off", limit=1)
            self.assertEqual(result["sources"][0]["id"], "b01-decision")
            self.assertEqual(
                route(db, self.root, SCOPE, "brief", result=result, provider=fake)["status"],
                "no_match",
            )
            result = Search(db, SCOPE).rank("Lasso")
            result["sources"][0]["text"] += " invented detail"
            with self.assertRaisesRegex(ValueError, "Invalid citation"):
                route(db, self.root, SCOPE, "brief", result=result, provider=fake)
            self.assertFalse(fake.calls)

    def test_unknown_files_ignored_and_traversal_rejected(self):
        (self.vault / "unexpected.md").write_text("This is outside the manifest.")
        with opened(self.root) as db:
            self.assertEqual(sync(db, self.root)["reindexed"], 0)
        path = self.vault / "rain.md"
        before = path.read_text()
        for link in ("[[../unexpected]]", "![[rain]]", "<iframe src='example'></iframe>"):
            path.write_text(before + link)
            with self.assertRaises(ValueError):
                read_vault(self.vault)
        with self.assertRaises(FileExistsError):
            create(self.root)

    def test_comparison_gaps_and_benchmark_scope_guard(self):
        from evaluation.workspace import grade

        with opened(self.root) as db:
            scope = Scope((BIKE, "Queue pilot"))
            result = Search(db, scope).rank("Lasso", compare=True)
            self.assertEqual(result["status"], "incomplete_comparison")
            self.assertEqual(result["missing_projects"], ["Queue pilot"])
            with self.assertRaisesRegex(ValueError, "outside scope"):
                grade(
                    dict(expected=[], projects=["Queue pilot"]),
                    result,
                    dict(db.execute("SELECT id,project FROM notes")),
                )
