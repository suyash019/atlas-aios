"""Public interface tests. No network, external workspace or weights required."""

import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from atlas_core import ollama, worker
from atlas_core.scope import Scope
from atlas_core.store import opened, snapshot
from atlas_core.workspace import execute, parser
from evaluation.workspace import run

BIKE = "Bike demand"
VISION = "Vision lab"
QUERY = "How many bikes did the west rack report?"
SOURCE = dict(project=BIKE, id="b09-daily", text="The west rack reported nine bikes.")
TERMS = (
    "--reason",
    "Reviewers cannot absorb more checks.",
    "--would-change",
    "Review capacity has been measured.",
    "--on",
    "2025-04-21",
    "--look-again",
)
CLAIM = dict(source=SOURCE["id"], quote=SOURCE["text"], answer="9 bikes")


class Operations(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "example"
        self.parser = parser()
        self.call("init")

    def call(self, op, *args):
        return execute(self.parser.parse_args([op, str(self.root), *args]))

    def state(self, p, topic):
        return self.call("history", "--project", p, "--topic", topic)["decisions"][0]

    def submit(self, project, topic, action, key, value, *options, revision=None):
        expected = revision or self.state(project, topic)["write_revision"]
        return self.call(
            "decide",
            "--project",
            project,
            "--write-project",
            project,
            "--topic",
            topic,
            "--source",
            key,
            "--choice",
            value,
            "--expect-revision",
            expected,
            "--action",
            action,
            *options,
        )

    def test_scoped_custom_decisions_and_corrections(self):
        for p, key in [
            (BIKE, "b07-decision"),
            (VISION, "v02-decision"),
            ("Signal desk", "s04-decision"),
            ("Queue pilot", "q06-decision"),
        ]:
            proposed = self.submit(p, "rollout", "propose", key, "Defer")
            self.assertIsNone(proposed["current"])
            corrected = self.submit(
                p,
                "rollout",
                "correct",
                key,
                "Review",
                "--replaces",
                str(proposed["events"][0]["seq"]),
            )
            self.assertIsNone(corrected["current"])
            approved = self.submit(p, "rollout", "approve", key, "Review")
            self.assertEqual(approved["current"], "Review")
            self.assertEqual(approved["events"][1]["replaces"], proposed["events"][0]["seq"])
        with self.assertRaisesRegex(ValueError, "write project"):
            self.submit(BIKE, "rollout", "approve", "v01-daily", "Defer")
        with self.assertRaisesRegex(ValueError, "existing event"):
            self.submit(BIKE, "different", "correct", "b01-task", "Defer", "--replaces", "1")

    def test_disagreeing_approvals_and_audit(self):
        self.submit(VISION, "exposure", "approve", "v02-decision", "Fixed")
        same = self.submit(VISION, "exposure", "approve", "v02-experiment", "Fixed")
        self.assertEqual(same["status"], "confirmed")
        state = self.submit(VISION, "exposure", "approve", "v02-daily", "Adaptive")
        self.assertEqual(state["status"], "conflict")
        self.assertEqual(self.call("worker")["queue"][0]["status"], "conflict")
        with patch.object(ollama, "generate") as model:
            self.assertEqual(
                self.call("brief", "--project", VISION, "exposure", "--provider", "ollama")[
                    "status"
                ],
                "review_required",
            )
            model.assert_not_called()
        args = (
            "--project",
            VISION,
            "--write-project",
            VISION,
            "--topic",
            "exposure",
            "--winner",
            "v02-decision",
            "--reason",
            "Use validation settings",
            "--expect-revision",
            state["revision"],
            "--conflict",
            state["conflict"],
        )
        self.assertEqual(self.call("resolve", *args)["current"], "Fixed")
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.call("resolve", *args)
        self.call("sync", "--rebuild")
        self.assertEqual(self.state(VISION, "exposure")["current"], "Fixed")
        self.assertFalse(self.call("worker")["queue"])

    def test_no_stale_approval(self):
        version = self.state(VISION, "exposure")["write_revision"]
        self.edit("v02-decision")
        report = self.call("worker")
        self.assertEqual(report["queue"][0]["action"], "propose")
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.submit(VISION, "exposure", "approve", "v02-decision", "Adaptive", revision=version)
        self.assertEqual(self.state(VISION, "exposure")["events"], [])

    def due(self, day, *projects):
        scope = [arg for p in projects or (VISION,) for arg in ("--project", p)]
        return self.call("due", "--on", day, *scope)["due"]

    def keep(self, project, topic, day, later, revision=None):
        return self.call(
            "keep",
            "--project",
            project,
            "--write-project",
            project,
            "--topic",
            topic,
            "--on",
            day,
            "--look-again",
            later,
            "--expect-revision",
            revision or self.state(project, topic)["write_revision"],
        )

    def resolve(self, project, topic, winner):
        state = self.state(project, topic)
        return self.call(
            "resolve",
            "--project",
            project,
            "--write-project",
            project,
            "--topic",
            topic,
            "--winner",
            winner,
            "--reason",
            "Checked both notes",
            "--expect-revision",
            state["revision"],
            "--conflict",
            state["conflict"],
        )

    def test_due_on_its_date_and_inside_the_selected_scope(self):
        state = self.submit(
            VISION, "threshold", "approve", "v05-decision", "Hold", *TERMS, "2025-06-02"
        )
        self.assertEqual(self.due("2025-06-01"), [])
        expected = dict(
            project=VISION,
            topic="threshold",
            because="date_arrived",
            current="Hold",
            sources=["v05-decision"],
            reason="Reviewers cannot absorb more checks.",
            would_change="Review capacity has been measured.",
            day="2025-04-21",
            look_again="2025-06-02",
            write_revision=state["write_revision"],
        )
        for day in ("2025-06-02", "2026-01-01"):
            self.assertEqual(self.due(day), [expected])
            self.assertEqual(self.due(day, BIKE, VISION), [expected])
            self.assertEqual(self.due(day, BIKE, "Queue pilot", "Signal desk"), [])
        # Listing a decision leaves it exactly as it was.
        self.assertEqual(self.state(VISION, "threshold"), state)

    def test_due_names_each_cause_and_puts_withheld_decisions_first(self):
        for topic, key, later in (
            ("a-recent", "v01-decision", "2025-06-02"),
            ("b-overdue", "v02-decision", "2025-05-01"),
            ("c-edited", "v03-decision", "2026-01-01"),
            ("d-disputed", "v04-decision", "2026-01-01"),
            ("e-removed", "v05-decision", "2026-01-01"),
        ):
            self.submit(VISION, topic, "approve", key, "Hold", *TERMS, later)
        self.submit(VISION, "d-disputed", "approve", "v04-daily", "Release")
        self.edit("v03-decision")
        (self.root / "vault" / "v05-decision.md").unlink()
        with self.assertRaisesRegex(ValueError, "Run sync"):
            self.due("2025-06-02")
        self.call("sync")
        found = self.due("2025-06-02", BIKE, VISION)
        self.assertEqual(
            [(d["topic"], d["because"]) for d in found],
            [
                ("e-removed", "missing_source"),
                ("d-disputed", "conflict"),
                ("c-edited", "evidence_changed"),
                ("b-overdue", "date_arrived"),
                ("a-recent", "date_arrived"),
            ],
        )
        self.assertEqual([d["current"] for d in found], [None] * 3 + ["Hold"] * 2)
        # "Still true" cannot stand in for a review.
        for topic in ("c-edited", "d-disputed", "e-removed"):
            before = self.state(VISION, topic)
            with self.assertRaisesRegex(ValueError, "Only a confirmed"):
                self.keep(VISION, topic, "2025-06-02", "2025-09-01")
            self.assertEqual(self.state(VISION, topic), before)

    def test_new_rival_after_a_review_is_a_conflict_not_an_edit(self):
        self.submit(VISION, "exposure", "approve", "v02-decision", "Fixed")
        self.submit(VISION, "exposure", "approve", "v02-daily", "Adaptive", *TERMS, "2025-05-01")
        self.resolve(VISION, "exposure", "v02-decision")
        # The losing choice had a date. It no longer applies.
        self.assertEqual(self.due("2026-01-01"), [])
        state = self.submit(VISION, "exposure", "approve", "v02-experiment", "Manual")
        self.assertEqual(state["status"], "needs_review")
        self.assertEqual(self.due("2025-04-21")[0]["because"], "conflict")
        self.resolve(VISION, "exposure", "v02-decision")
        self.edit("v02-decision")
        self.call("sync")
        self.assertEqual(self.due("2025-04-21")[0]["because"], "evidence_changed")

    def test_keep_moves_the_date_without_rewriting_history(self):
        first = self.submit(
            VISION, "threshold", "approve", "v05-decision", "Hold", *TERMS, "2025-06-02"
        )
        seen = first["write_revision"]
        kept = self.keep(VISION, "threshold", "2025-06-02", "2025-09-01", seen)
        for key in ("events", "status", "current", "source", "revision"):
            self.assertEqual(kept[key], first[key])
        self.assertEqual(kept["kept"][0]["look_again"], "2025-09-01")
        self.assertEqual(self.due("2025-08-31"), [])
        self.assertEqual(self.due("2025-09-01")[0]["would_change"], TERMS[3])
        # Neither a second answer nor an approval may use the earlier revision.
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.keep(VISION, "threshold", "2025-06-02", "2025-12-01", seen)
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.submit(VISION, "threshold", "approve", "v05-daily", "Release", revision=seen)
        with self.assertRaisesRegex(ValueError, "last confirmed"):
            self.keep(VISION, "threshold", "2025-06-01", "2025-12-01")
        # Bring the date forward, then return to one used before.
        self.keep(VISION, "threshold", "2025-06-02", "2025-07-01")
        self.assertEqual(self.due("2025-07-01")[0]["look_again"], "2025-07-01")
        self.keep(VISION, "threshold", "2025-06-02", "2025-09-01")
        self.assertEqual(self.due("2025-08-31"), [])
        self.assertEqual(len(self.state(VISION, "threshold")["kept"]), 3)

    def test_keep_leaves_finished_tasks_and_the_scripted_timeline_alone(self):
        def task(key):
            return next(t for t in self.call("tasks", "--project", BIKE)["tasks"] if t["id"] == key)

        scope = ("--project", BIKE, "--write-project", BIKE)
        for key in ("b01-task", "deploy"):
            self.call(
                "complete", *scope, "--task", key, "--expect-revision", task(key)["revision"]
            )
        # This approval was recorded without any of the optional fields.
        state = self.state(BIKE, "pilot-model")
        self.assertEqual(
            set(state["events"][0]),
            {"seq", "action", "source", "source_revision", "generation", "choice"},
        )
        self.assertEqual(self.due("2099-01-01", BIKE), [])
        self.keep(BIKE, "pilot-model", "2025-04-21", "2025-06-02")
        self.assertEqual(self.due("2025-06-02", BIKE)[0]["current"], "Lasso")
        self.assertEqual(task("deploy")["status"], "complete")
        self.call("advance", *scope)
        self.assertEqual(self.call("advance", *scope)["status"], "conflict")

    def test_a_proposal_date_never_counts_as_approval(self):
        state = self.submit(
            VISION, "threshold", "propose", "v05-decision", "Hold", *TERMS, "2025-05-01"
        )
        self.assertEqual(state["events"][0]["look_again"], "2025-05-01")
        self.assertEqual(self.due("2025-06-02"), [])
        with self.assertRaisesRegex(ValueError, "Only a confirmed"):
            self.keep(VISION, "threshold", "2025-05-01", "2025-06-02")
        self.submit(VISION, "threshold", "approve", "v05-decision", "Hold", *TERMS, "2025-06-02")
        self.submit(VISION, "threshold", "propose", "v05-daily", "Hold", *TERMS, "2099-01-01")
        self.assertEqual(self.due("2025-06-02")[0]["look_again"], "2025-06-02")

    def test_a_later_approval_moves_the_date_forward_or_clears_it(self):
        def approve(key, *options):
            return self.submit(VISION, "threshold", "approve", key, "Hold", *options)

        approve("v05-decision", *TERMS, "2025-06-02")
        self.keep(VISION, "threshold", "2025-06-02", "2025-09-01")
        # Approved again before the date: the date still stands.
        approve("v05-daily", "--on", "2025-08-01")
        self.assertEqual(self.due("2025-09-01")[0]["look_again"], "2025-09-01")
        self.assertEqual(self.due("2025-09-01")[0]["day"], "2025-08-01")
        # Approved again after it: the old date has been answered.
        approve("v05-experiment", "--on", "2025-10-01")
        self.assertEqual(self.due("2026-01-01"), [])
        before = self.state(VISION, "threshold")
        with self.assertRaisesRegex(ValueError, "last confirmed"):
            approve("v05-research", "--on", "2025-07-01", "--look-again", "2025-07-02")
        self.assertEqual(self.state(VISION, "threshold"), before)

    def test_an_earlier_day_recorded_during_a_conflict_does_not_undo_a_later_one(self):
        self.submit(VISION, "exposure", "approve", "v02-decision", "Fixed", *TERMS, "2025-06-02")
        self.keep(VISION, "exposure", "2025-06-02", "2025-09-01")
        self.submit(VISION, "exposure", "approve", "v02-daily", "Adaptive")
        self.submit(
            VISION,
            "exposure",
            "approve",
            "v02-experiment",
            "Fixed",
            "--on",
            "2025-05-01",
            "--look-again",
            "2025-05-02",
        )
        self.resolve(VISION, "exposure", "v02-decision")
        self.assertEqual(self.due("2025-08-31"), [])
        self.assertEqual(self.due("2025-09-01")[0]["day"], "2025-06-02")

    def test_an_error_in_another_project_does_not_quote_its_note(self):
        paths = [self.root / "vault" / f"b0{n}-daily.md" for n in (1, 2)]
        originals = [p.read_text("utf-8") for p in paths]
        for field, message in (("alias", "Ambiguous alias"), ("date", "Invalid date")):
            for path, text in zip(paths, originals):
                path.write_text(re.sub(rf"(?m)^{field}: .*$", f"{field}: SECRET", text))
            with self.subTest(field), self.assertRaisesRegex(ValueError, message) as caught:
                self.due("2025-06-02")
            self.assertNotIn("SECRET", str(caught.exception))

    def test_bad_dates_and_text_are_refused_before_anything_is_recorded(self):
        def approve(*options):
            return self.submit(VISION, "threshold", "approve", "v05-decision", "Hold", *options)

        for bad in ("2025-02-30", "20250602", "2025-6-2", "soon", "", "2025-04-21", "2025-04-20"):
            with self.subTest(date=bad), self.assertRaisesRegex(ValueError, "YYYY-MM-DD|later day"):
                approve(*TERMS, bad)
        for options in (
            ("--look-again", "2025-06-02"),
            ("--on", "2025-04-31"),
            ("--reason", " "),
            ("--would-change", "x" * 301),
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                approve(*options)
        self.assertEqual(self.state(VISION, "threshold")["events"], [])
        approve(*TERMS, "2025-06-02")
        for later in ("2025-06-02", "2025-06-31"):
            with self.assertRaises(ValueError):
                self.keep(VISION, "threshold", "2025-06-02", later)
        self.assertEqual(self.state(VISION, "threshold")["kept"], [])
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.due("today")

    def edit(self, key):
        path = self.root / "vault" / (key + ".md")
        path.write_text(
            path.read_text().replace("## Related", "A fresh observation.\n\n## Related")
        )

    def test_worker_crash_rolls_back_index_then_recovers(self):
        class Interrupted:
            def prepare(self, db, passages):
                raise KeyboardInterrupt()

        scope = Scope((VISION,))
        self.edit("v02-daily")
        with opened(self.root) as db:
            before = snapshot(db, scope)
            with self.assertRaises(KeyboardInterrupt):
                worker.tick(db, self.root, Interrupted())
            self.assertEqual(before, snapshot(db, scope))
        run = self.call("worker")
        self.assertEqual(run["report"]["reindexed"], 1)
        self.assertEqual(run["report"]["recovered"], 1)
        self.assertEqual(self.call("worker")["report"]["reindexed"], 0)
        self.assertEqual(
            [r["status"] for r in self.call("runs")["runs"]],
            ["complete", "complete", "interrupted"],
        )

    def test_worker_retains_history_without_logging_raw_content(self):
        self.submit(VISION, "exposure", "approve", "v02-decision", "Fixed")
        self.edit("v02-decision")
        items = self.call("worker")["queue"]
        self.assertEqual(items[0]["status"], "needs_review")
        path = self.root / "vault" / "v02-decision.md"
        path.write_text("invalid fictional note")
        with self.assertRaises(ValueError):
            self.call("worker")
        run = self.call("runs")["runs"][0]
        self.assertEqual(run["status"], "failed")
        self.assertEqual(run["report"], {"error": "ValueError"})

    def test_no_model_or_unrelated_decision_on_unsupported_request(self):
        with patch.object(ollama, "generate") as model:
            for question in (
                "What did the west rack repair cost?",
                "How much did the west rack controller cost?",
            ):
                result = self.call("brief", "--project", BIKE, question, "--provider", "ollama")
                self.assertEqual(result["status"], "insufficient_evidence")
            self.call("brief", "--project", BIKE, QUERY, "--provider", "ollama", "--cancel")
            model.assert_not_called()
        context = self.call("brief", "--project", BIKE, QUERY, "--provider", "simulated")[
            "received"
        ]
        self.assertFalse(context["decisions"])
        self.assertEqual([r["id"] for r in context["sources"]], ["b09-daily"])

    def test_measurement_and_follow_up_are_both_retained(self):
        result = self.call(
            "search",
            "--project",
            VISION,
            "How far did the lamp move and how do we measure changes in the highlight?",
        )
        self.assertTrue({"v01-daily", "v01-experiment"} <= {r["id"] for r in result["sources"]})

    def test_new_positive_and_negative_pairs(self):
        with opened(self.root) as db:
            scores = run(db, "pairs", guarded=True)["metrics"]["bm25"]
        self.assertEqual(scores["recall"], 1)
        self.assertEqual(scores["empty"], 8)

    def test_same_question_can_be_answered_after_evidence_arrives(self):
        path = self.root / "vault" / "b09-daily.md"
        path.write_text(
            path.read_text().replace("## Related", "The west rack repair cost $80.\n\n## Related")
        )
        self.call("worker")
        result = self.call("search", "--project", BIKE, "What did the west rack repair cost?")
        self.assertIn("$80", result["sources"][0]["text"])

    def test_generation_failure_and_stale_results(self):
        args = ("--project", BIKE, QUERY, "--llm", "sample:small")
        with patch.object(ollama, "generate", side_effect=ollama.ProviderError()):
            with self.assertRaises(ollama.ProviderError):
                self.call("brief", *args, "--provider", "ollama")
            self.assertEqual(
                self.call("brief", *args, "--provider", "auto")["status"], "local_fallback"
            )

        def concurrent(*args, **kwargs):
            self.edit("b09-daily")
            self.call("worker")
            return dict(status="generated", claims=[])

        with patch.object(ollama, "generate", side_effect=concurrent):
            with self.assertRaisesRegex(ValueError, "Stale"):
                self.call("brief", *args, "--provider", "ollama")


class Generation(unittest.TestCase):
    def generate(self, pieces, **kwargs):
        with patch.object(ollama, "stream", return_value=(s for s in pieces)):
            return ollama.generate(QUERY, {"sources": [SOURCE]}, **kwargs)

    def test_only_verified_claims_stream(self):
        emitted = []
        result = self.generate(list(json.dumps([CLAIM])), emit=emitted.append)
        self.assertEqual(result["claims"], emitted)
        self.assertEqual(emitted[0]["project"], BIKE)
        self.assertEqual(self.generate(["[]"])["status"], "insufficient_evidence")
        for bad in (
            dict(CLAIM, source="v02-daily"),
            dict(CLAIM, quote="This was never said."),
            dict(CLAIM, answer="Twenty bikes"),
            dict(CLAIM, answer="12 bikes"),
        ):
            with self.assertRaises(ollama.ProviderError):
                self.generate([json.dumps([bad])], emit=emitted.append)
        self.assertEqual(len(emitted), 1)
        for malformed in ("{}", "[", "invalid"):
            with self.assertRaises(ollama.ProviderError):
                self.generate([malformed])

    def test_cancel_during_stream(self):
        events = []
        with self.assertRaises(ollama.Canceled):
            self.generate(
                [json.dumps([CLAIM, CLAIM])], emit=events.append, canceled=lambda: bool(events)
            )
        self.assertEqual(len(events), 1)

    def test_response_must_finish_and_model_must_be_local(self):
        class Response(io.BytesIO):
            status = 200

        tags = Response(
            json.dumps(
                {"models": [{"name": ollama.DEFAULT_MODEL, "details": {"format": "gguf"}}]}
            ).encode()
        )
        with patch("http.client.HTTPConnection") as factory:
            factory.return_value.getresponse.side_effect = [
                tags,
                Response(b'{"response":"[]","done":false}\n'),
            ]
            with self.assertRaisesRegex(ollama.ProviderError, "Incomplete"):
                ollama.generate(QUERY, {"sources": [SOURCE]})
            factory.assert_called_once_with("127.0.0.1", 11434, timeout=60)
            factory.return_value.close.assert_called_once()
            for model in ("example:cloud", "https://example.invalid", "example"):
                with self.assertRaises(ollama.ProviderError):
                    ollama.generate(QUERY, {"sources": [SOURCE]}, model)
            self.assertEqual(factory.call_count, 1)
