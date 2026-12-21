"""Exercise real retrieval separately from the guided conversation."""

from dataclasses import replace
from http.client import HTTPConnection
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from atlas_core.context import assemble
from atlas_core.corpus import Note, load_notes, parse_notes
from atlas_core.retrieval import Index
import demo


ROOT = Path(__file__).resolve().parents[1]
DISPATCH = "rain forecast at dispatch"


def ids(citations):
    return [c.match.note.id for c in citations]


class TestCorpus(unittest.TestCase):
    def test_invalid_records(self):
        row = dict(id="a", title="A", project="P", text="Example", links=[])
        for rows in ([], [row, row], [{}], [dict(row, text="  ")],
                     [dict(row, links="a")], [dict(row, links=["gone"])],
                     [dict(row, answer="scripted")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                parse_notes(rows)

    def test_project_and_query_validation(self):
        notes = load_notes()
        with self.assertRaisesRegex(ValueError, "Unknown project"):
            Index(notes, "unknown")
        index = Index(notes, " bike DEMAND ")
        with self.assertRaisesRegex(ValueError, "nonempty"):
            index.search("  ")
        for query in ("the and it", "submarine", "???"):
            self.assertEqual(assemble(index, query), [])


class TestRanking(unittest.TestCase):
    def test_distinct_terms_rarity_title_boost_and_ties(self):
        notes = [
            Note("b", "P", "Shared", "ordinary", ()),
            Note("a", "P", "Shared", "another", ()),
            Note("c", "P", "Other", "shared", ()),
            Note("d", "P", "Other", "scarce", ()),
        ]
        hits = Index(notes, "P").search("shared scarce")
        self.assertEqual([h.note.id for h in hits], ["d", "a", "b", "c"])
        self.assertEqual(hits[1].title_words, ("shared",))
        self.assertGreater(hits[1].score, hits[3].score)
        self.assertEqual(hits, Index(reversed(notes), "P").search("SCARCE, shared shared!"))
        other = Note("z", "Elsewhere", "Scarce", "scarce", ())
        self.assertEqual(hits, Index(notes + [other], "P").search("shared scarce"))

    def test_link_promotes_only_matching_neighbors_once(self):
        notes = [
            Note("a", "P", "Wind", "wind report", ("c", "e")),
            Note("b", "P", "Details", "wind speed", ()),
            Note("c", "P", "Details", "wind direction", ("a", "d")),
            Note("d", "P", "Details", "wind gust", ("c",)),
            Note("e", "P", "Details", "sunshine", ("a",)),
        ]
        # The other wind matches tie. Only c is one hop from the anchor.
        results = assemble(Index(notes, "P"), "wind")
        self.assertEqual(ids(results), ["a", "c", "b"])
        self.assertEqual(results[1].linked_from, "a")
        self.assertIsNone(results[2].linked_from)

    def test_weak_matches_and_duplicate_passages_are_omitted(self):
        notes = [
            Note("a", "P", "Storm wind", "storm wind rain", ("c",)),
            Note("b", "P", "Forecast", "storm wind rain", ()),
            Note("c", "P", "Other", "wind", ("a",)),
        ]
        self.assertEqual(ids(assemble(Index(notes, "P"), "wind rain storm")), ["a"])


class TestEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notes = load_notes()
        cls.by_id = {n.id: n for n in cls.notes}

    def test_queries_outside_the_script(self):
        cases = [
            ("Bike demand", DISPATCH, "weather"),
            ("Vision lab", "defect threshold review budget", "threshold"),
            ("Queue pilot", "bike model on paper", "friction"),
            ("Signal desk", "missing hour zero coverage", "missing"),
        ]
        for project, query, expected in cases:
            with self.subTest(project=project):
                results = assemble(Index(self.notes, project), query)
                self.assertEqual(ids(results)[0], expected)
                for citation in results:
                    note = citation.match.note
                    self.assertEqual(note, self.by_id[note.id])
                    self.assertEqual(note.project, project)
                    self.assertTrue(citation.match.words)

    def test_scope_applies_to_graph_and_text(self):
        self.assertIn("cost", self.by_id["threshold"].links)
        vision = Index(self.notes, "Vision lab")
        self.assertNotIn("cost", ids(assemble(vision, "threshold review budget")))
        bikes = Index(self.notes, "Bike demand")
        self.assertNotIn("friction", ids(assemble(bikes, "bike model on paper")))

    def test_evidence_tracks_source_edits_and_removal(self):
        original = assemble(Index(self.notes, "Bike demand"), DISPATCH)
        self.assertEqual(ids(original)[:2], ["weather", "switchtest"])
        self.assertIn("linked from weather", original[1].reason)

        revised = "Rain forecast at dispatch — collect new observations."
        edited = [replace(n, text=revised) if n.id == "weather" else n for n in self.notes]
        self.assertEqual(assemble(Index(edited, "Bike demand"), DISPATCH)[0].match.note.text,
                         revised)
        removed = [replace(n, links=tuple(k for k in n.links if k != "weather"))
                   for n in self.notes if n.id != "weather"]
        updated = assemble(Index(removed, "Bike demand"), DISPATCH)
        self.assertNotIn("weather", ids(updated))
        self.assertTrue(all(c.linked_from != "weather" for c in updated))

    def test_missing_measurement_retains_caveat(self):
        results = assemble(Index(self.notes, "Bike demand"), "morning error rate")
        self.assertEqual(ids(results)[0], "sample")
        self.assertIn("Morning errors have not been scored separately.", results[0].match.note.text)


class TestBoundaries(unittest.TestCase):
    def test_redirected_snapshot_is_rejected_before_reading(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "data"
            data.mkdir()
            decoy = root / "outside.json"
            decoy.write_text("[]", encoding="utf-8")
            (data / "notes.json").symlink_to(decoy)
            with patch("atlas_core.corpus.__file__", str(root / "corpus.py")), \
                    patch.object(Path, "read_text") as read:
                with self.assertRaisesRegex(ValueError, "redirected"):
                    load_notes()
                read.assert_not_called()

    def test_command_in_empty_home_without_site_packages(self):
        with tempfile.TemporaryDirectory() as home:
            def run(query):
                return subprocess.run(
                    [sys.executable, "-B", "-S", "-m", "atlas_core",
                     "--project", "Bike demand", query],
                    env={"HOME": home, "PATH": os.defpath, "PYTHONUTF8": "1"},
                    cwd=ROOT, text=True, capture_output=True, timeout=10,
                )

            result = run(DISPATCH)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("[weather]", result.stdout)
            self.assertIn("linked from weather", result.stdout)
            self.assertIn("No matching evidence", run("submarine").stdout)
            self.assertIn("Unmatched query words", run("morning error rate").stdout)
            self.assertEqual(run("  ").returncode, 2)
            self.assertEqual(list(Path(home).iterdir()), [])

    def test_launcher_does_not_expose_engine(self):
        with demo.server() as http:
            thread = threading.Thread(target=http.serve_forever, daemon=True)
            thread.start()
            try:
                for path in ("/atlas_core/data/notes.json", "/atlas_core/retrieval.py"):
                    client = HTTPConnection(http.host, timeout=3)
                    try:
                        client.request("GET", path)
                        self.assertEqual(client.getresponse().status, 404)
                    finally:
                        client.close()
            finally:
                http.shutdown()
                thread.join(timeout=5)
