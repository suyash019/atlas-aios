"""Offline checks for attribution, local conflict boundaries and memory review."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from atlas_core import nli, ollama
from atlas_core.grounding import supported
from atlas_core.workspace import execute, parser
from evaluation.answers import CASES, grade

BIKE = "Bike demand"
QUESTION = "How many bikes were reported at the west rack?"
QUOTE = "The west rack reported nine bikes and no rentals until the lock controller restarted."


class ClaimTests(unittest.TestCase):
    def test_binding_quantities_to_subjects_and_units(self):
        self.assertTrue(supported(QUESTION, "9 bikes.", QUOTE))
        for answer in [
            "Nine docks.",
            "Nine hours ago.",
            "Nine.",
            "The west rack did not report nine bikes.",
        ]:
            self.assertFalse(supported(QUESTION, answer, QUOTE))
        source = "The east rack has nine bikes and the west rack has two bikes."
        self.assertFalse(supported(QUESTION, "Nine bikes.", source))
        self.assertTrue(supported(QUESTION, "Two bikes.", source))
        self.assertFalse(supported("How many docks were installed?", "Nine bikes.", QUOTE))
        distance = "The lamp moved ten centimeters in two seconds."
        self.assertFalse(supported("How far did the lamp move?", "Ten seconds.", distance))
        self.assertFalse(supported("How far did the lamp move?", "Two centimeters.", distance))
        self.assertTrue(supported("How far did the lamp move?", "10 centimeters.", distance))

    def test_unverified_claim_never_streams(self):
        payload = {"sources": [dict(id="note", project=BIKE, text=QUOTE)]}
        for answer, score in (("9 hours", 1.0), ("Nine bikes", 0.79), ("Nine bikes", 0.01)):
            verifier = Mock()
            verifier.score.return_value = score
            claim = dict(source="note", answer=answer, quote=QUOTE)
            emit = Mock()
            with patch.object(ollama, "stream", return_value=iter_pieces(claim)):
                with self.assertRaises(ollama.UnsupportedClaim):
                    ollama.generate(QUESTION, payload, emit=emit, verifier=verifier)
            emit.assert_not_called()
        self.assertFalse(supported("", "Nine bikes", "nine bikes", "We did not see nine bikes."))

    def test_explicit_verifier_requires_verified_files(self):
        with TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "pinned"):
                nli.Verifier(Path(d))

    def test_benchmark_counts_errors_separately_and_checks_units(self):
        case = json.loads(CASES.read_text())[0]
        self.assertEqual(grade(case, {"status": "error"}), "error")
        self.assertEqual(grade(case, {"status": "no_match"}), "miss")
        claim = dict(project=case["project"], source=case["source"], answer="Three bikes")
        self.assertEqual(grade(case, dict(status="generated", claims=[claim])), "wrong")


def iter_pieces(claim):
    yield from json.dumps([claim])


class AssistantTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "example"
        self.parser = parser()
        self.call("init")

    def call(self, op, *args):
        return execute(self.parser.parse_args([op, str(self.root), *args]))

    def meeting(self, key, lines, topic="Sensor check"):
        path = self.root / "vault" / (key + ".md")
        before, related = path.read_text().split("## Related")
        before = before.partition("## Meeting")[0]
        path.write_text(f"{before}## Meeting: {topic}\n{lines}\n\n## Related{related}")

    def candidates(self):
        return self.call("memory", "--project", BIKE)["candidates"]

    def review(self, revision, outcome="accepted", project=BIKE):
        return self.call(
            "review-memory",
            "--project",
            project,
            "--write-project",
            project,
            "--expect-revision",
            revision,
            "--outcome",
            outcome,
            "--reason",
            "Checked sources",
        )

    def test_dismissal_preserves_dispute_and_reopens_on_edit(self):
        self.meeting("b01-daily", "We observed the beacon count is six.")
        self.meeting("b02-daily", "We observed the beacon count is four.")
        self.call("worker")
        item = self.candidates()[0]
        self.assertEqual(item["status"], "conflict")
        self.review(item["revision"], "dismissed")
        self.assertEqual(self.call("worker")["queue"], [])
        self.assertEqual(self.candidates()[0]["conflicts"], ["beacon count"])
        self.meeting("b02-daily", "We observed the beacon count is five.")
        self.assertEqual(self.call("worker")["queue"][0]["status"], "conflict")

    def test_quoted_and_fenced_text_cannot_propose_actions(self):
        self.meeting(
            "b01-daily",
            "> We will order samples.\n~~~\nWe will cancel the pilot.\n~~~\nWe propose a longer trial.",
        )
        self.call("worker")
        self.assertEqual([x["kind"] for x in self.candidates()[0]["items"]], ["proposal"])

    def test_merge_and_correction_require_review(self):
        before = self.call("history", "--project", BIKE)
        self.meeting(
            "b01-daily", "We observed the beacon count is six.\nWe propose a longer trial."
        )
        self.meeting(
            "b02-daily", "- Observation: The beacon count is six.\nWe will check the antenna."
        )
        self.meeting("b03-daily", "We observed the beacon count is eight.")
        self.assertEqual(self.call("worker")["queue"][0]["status"], "conflict")
        group = self.candidates()[0]
        self.assertEqual(group["conflicts"], ["beacon count"])
        self.assertEqual(len(group["items"][0]["sources"]), 2)
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.review(group["revision"])
        self.meeting("b04-daily", "Correction: The beacon count is seven.")
        self.call("worker")
        current = self.candidates()[0]
        self.assertEqual(len(current["superseded"]), 2)
        self.assertEqual(
            {i["kind"] for i in current["items"]}, {"proposal", "commitment", "correction"}
        )
        self.assertEqual(current["status"], "pending")
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.review(group["revision"])
        self.review(current["revision"])
        self.call("sync", "--rebuild")
        self.assertEqual(self.candidates()[0]["status"], "accepted")
        self.assertEqual(
            self.call("history", "--project", BIKE)["decisions"][0]["events"],
            before["decisions"][0]["events"],
        )
        self.assertEqual(self.call("worker")["queue"], [])
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.review(current["revision"])
        self.meeting("b04-daily", "Correction: The beacon count is ten.")
        self.call("worker")
        self.assertEqual(self.candidates()[0]["status"], "pending")

    def test_no_candidate_or_pending_commitment_leaks_into_brief(self):
        self.meeting("b01-daily", "We observed the amber beacon is stable.\nWe will order a spare.")
        self.call("worker")
        args = ("--project", BIKE, "amber beacon", "--provider", "simulated")
        self.assertEqual(self.call("brief", *args)["status"], "insufficient_evidence")
        revision = self.candidates()[0]["revision"]
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.review(revision, project="Queue pilot")
        self.review(revision)
        reply = self.call("brief", *args)["received"]
        self.assertIn("amber beacon", str(reply))
        self.assertNotIn("spare", str(reply))
        self.assertEqual(self.call("memory", "--project", "Queue pilot")["candidates"], [])
        self.meeting("b01-daily", "We observed the amber beacon is broken.")
        self.call("worker")
        self.assertEqual(self.call("brief", *args)["status"], "insufficient_evidence")
        self.review(self.candidates()[0]["revision"], "dismissed")
        self.assertEqual(self.call("worker")["queue"], [])
        self.assertEqual(len(self.call("memory", "--project", BIKE)["reviews"]), 2)

    def test_unsupported_questions_stop_before_dispatch(self):
        with patch.object(ollama, "generate") as generate:
            for question in (
                "How many docks are installed at the west rack?",
                "When was the west rack last inspected?",
                "Who repaired the west rack?",
                "What was the temperature at the west rack?",
                "How many vans were parked at the west rack?",
                "How many bikes did the west rack report yesterday?",
            ):
                result = self.call("brief", "--project", BIKE, question, "--provider", "ollama")
                self.assertEqual(result["status"], "insufficient_evidence", question)
            generate.assert_not_called()

    def test_forecast_conflict_only_blocks_dependent_evidence(self):
        for _ in range(2):
            self.call("advance", "--project", BIKE, "--write-project", BIKE)
        for question in ("Which model is approved?", "forecast", "What is the dispatch policy?"):
            result = self.call("brief", "--project", BIKE, question, "--provider", "simulated")
            self.assertEqual(result["status"], "review_required")
            self.assertNotIn("received", result)
        payload = self.call("brief", "--project", BIKE, QUESTION, "--provider", "simulated")[
            "received"
        ]
        self.assertEqual([s["id"] for s in payload["sources"]], ["b09-daily"])
        self.assertFalse(payload["decisions"])
        self.assertNotIn("Lasso", str(payload))
        self.assertEqual(
            self.call("brief", "--project", "Vision lab", "camera exposure")["status"], "local"
        )
