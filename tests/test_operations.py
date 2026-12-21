"""Public interface tests. No network, external workspace or weights required."""

import io
import json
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
