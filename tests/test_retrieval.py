"""Checks that do not depend on the scripted answers or the benchmark labels."""

from dataclasses import replace
import json
import math
import subprocess
import sys
import unittest

from atlas_core.context import assemble
from atlas_core.corpus import Note, load_notes
from atlas_core.ranking import bm25
from atlas_core.retrieval import Index
from evaluation.evaluate import CURRENT, evaluate
from evaluation.metrics import Result, summarize


def note(key, text):
    return Note(key, "P", "Forecast", text, ())


class RankingTests(unittest.TestCase):
    def test_bm25_saturation_and_length(self):
        first = bm25(3, 1, 1, 10, 10)
        self.assertAlmostEqual(first, math.log(1 + 2.5 / 1.5))
        second = bm25(3, 1, 2, 10, 10)
        third = bm25(3, 1, 3, 10, 10)
        self.assertGreater(third, second)
        self.assertLess(third - second, second - first)
        self.assertLess(bm25(3, 1, 1, 20, 10), first)
        self.assertLess(bm25(3, 2, 1, 10, 10), first)

    def test_morning_caveat_survives_inflection(self):
        index = Index(load_notes(), "Bike demand")
        singular = assemble(index, "rainy morning")
        self.assertEqual(singular, assemble(index, "RAINY mornings?"))
        self.assertIn("sample", [c.match.note.id for c in singular])

    def test_variants_only_use_local_vocabulary(self):
        records = [note("a", "Loss policies and patches"), note("b", "SS and status")]
        index = Index(records, "P")
        self.assertEqual(index.search("policy patch"), index.search("policies patches"))
        self.assertEqual(index.search("ｌｏｓｓ"), index.search("loss"))
        self.assertEqual(index.search("los"), [])
        self.assertEqual(index.search("statu"), [])
        self.assertEqual(index.search("police"), [])

    def test_byte_limits_are_inclusive_and_keep_whole_passages(self):
        text = "wind −2 °C"
        size = len(text.encode("utf-8"))
        index = Index([note("a", text)], "P")
        self.assertFalse(assemble(index, "wind", max_bytes=size - 1))
        self.assertEqual(assemble(index, "wind", max_bytes=size)[0].match.note.text, text)
        for bad in ({"limit": 0}, {"max_bytes": -1}):
            with self.assertRaises(ValueError):
                assemble(index, "wind", **bad)

    def test_budget_counts_multiple_sources_and_keeps_distinct_values(self):
        notes = [note("a", "wind 8"), note("b", "WIND  8"), note("c", "wind 9")]
        index = Index(notes, "P")
        self.assertEqual(len(assemble(index, "wind", max_bytes=11)), 1)
        self.assertEqual(len(assemble(index, "wind", max_bytes=12)), 2)
        self.assertEqual(len(assemble(index, "wind", limit=1)), 1)

    def test_revision_includes_edits_and_links_only_in_scope(self):
        a, b = note("a", "First"), note("b", "Second")
        original = Index([a, b], "P").revision
        self.assertEqual(original, Index([b, a, replace(a, project="Q", id="x")], "P").revision)
        for changed in (replace(a, text="Edited"), replace(a, links=("b",))):
            self.assertNotEqual(original, Index([changed, b], "P").revision)


class CommandTests(unittest.TestCase):
    def command(self, *options):
        return subprocess.run([sys.executable, "-B", "-m", "atlas_core", "--json",
                               "--project", "Bike demand", "rain forecast at dispatch", *options],
                              text=True, capture_output=True, timeout=10)

    def test_revision_and_structured_explanations(self):
        data = json.loads(self.command().stdout)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["sources"][1]["linked_from"], data["sources"][0]["id"])
        self.assertIn("dispatch", data["sources"][0]["title_terms"])
        again = self.command("--expect-revision", data["revision"], "--limit", "1")
        self.assertEqual(json.loads(again.stdout)["sources"], data["sources"][:1])
        stale = self.command("--expect-revision", "obsolete")
        self.assertEqual(stale.returncode, 2)
        self.assertEqual(stale.stdout, "")
        self.assertIn("revision changed", stale.stderr)

    def test_small_budget_has_distinct_status(self):
        result = json.loads(self.command("--max-bytes", "1").stdout)
        self.assertEqual(result["status"], "budget_too_small")
        self.assertEqual(result["sources"], [])


class EvaluationTests(unittest.TestCase):
    def test_partial_recall_rank_scope_and_abstention(self):
        rows = [
            Result("P", "multi", "one", ("a", "b"), ("x", "a", "c", "b")),
            Result("P", "exact", "two", ("a",), ()),
            Result("P", "missing", "three", (), ()),
        ]
        scores = summarize(rows, {"a": "P", "b": "P", "c": "P", "x": "Q"})
        self.assertEqual(scores, dict(recall=0.25, mrr=0.25, abstained=1, outside=1))

    def test_default_policy_and_benchmark_agree(self):
        rows, scores = evaluate()
        self.assertEqual(len(rows[CURRENT]), 48)
        self.assertEqual(scores[CURRENT]["outside"], 0)
        notes = load_notes()
        for r in rows[CURRENT]:
            actual = assemble(Index(notes, r.project), r.query)
            self.assertEqual(tuple(c.match.note.id for c in actual), r.retrieved)
