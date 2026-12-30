import tempfile
import unittest
from pathlib import Path

from check import inspect
from fixtures import api, public_issue
from watch import observe


class WatchTests(unittest.TestCase):
    def test_changes_and_repeat_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            slug = "sample/test#1"
            scan = lambda issue: observe([slug, slug], api(issue), root, "LOCAL")
            self.assertEqual(scan(public_issue()), [slug + "  New → Read terms"])
            self.assertEqual(scan(public_issue()), [])
            changed = scan(public_issue(assignees=[{"login": "other"}]))
            self.assertIn("Read terms → Hold", changed[0])
            self.assertIn("Evidence changed", (root / "brief.html").read_text())
            self.assertIn(
                "Hold → Hold", scan(public_issue(assignees=[{"login": "third"}]))[0]
            )

    def test_failed_second_read_keeps_previous_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = "sample/test#1"
            observe([a], api(public_issue()), root, "LOCAL")
            before = {f: f.read_bytes() for f in root.iterdir()}
            with self.assertRaises(ValueError):
                observe([a, "bad"], api(public_issue(locked=True)), root, "LOCAL")
            self.assertEqual(before, {f: f.read_bytes() for f in root.iterdir()})

    def test_reviewer_assignment_does_not_disqualify_expensify(self):
        issue = public_issue(
            assignees=[{"login": "example"}], labels=[{"name": "Help Wanted"}]
        )
        row = inspect(
            "Expensify/App#24",
            api(issue, [{"event": "commented", "id": 1, "body": "## Proposal\nHello"}]),
        )
        self.assertEqual(row["severity"], 1)
        self.assertTrue(any("1 proposal" in m for _, m, _ in row["findings"]))
        self.assertEqual(inspect("another/repo#24", api(issue))["severity"], 2)

    def test_partial_page_preserves_known_findings(self):
        def get(path):
            if path.endswith("page=2"):
                raise TimeoutError()
            if "/timeline?" in path:
                return [{"event": "commented", "id": 12, "body": "Claiming"}] + [
                    {}
                ] * 99
            return api(public_issue())(path)

        row = inspect("sample/test#1", get)
        self.assertTrue(any("reports activity" in m for _, m, _ in row["findings"]))
        self.assertTrue(any("complete timeline" in m for _, m, _ in row["findings"]))


if __name__ == "__main__":
    unittest.main()
