"""Offline checks for the demo and the reusable report renderer."""
from html.parser import HTMLParser
import unittest

from check import inspect
from fixtures import api, demo, public_issue
from showcase import DEMO, render


class Markup(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.tags = []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def select(self, name):
        return [attrs for tag, attrs in self.tags if tag == name]


class ShowcaseTests(unittest.TestCase):
    def test_demo_is_local_and_matches_all_three_results(self):
        rows = [inspect(slug, get) for slug, get in demo()]
        page = render(rows, DEMO)
        parsed = Markup(page)
        self.assertEqual([row["severity"] for row in rows], [1, 2, 0])
        for i, row in enumerate(rows):
            self.assertIn(row["title"], page)
            self.assertIn(f"#r{i}:checked ~ .panels #detail{i}", page)
            for _, message, _ in row["findings"]:
                self.assertIn(message, page)
        self.assertFalse(parsed.select("script"))
        self.assertFalse(
            any("src" in attrs or "href" in attrs for _, attrs in parsed.tags)
        )
        self.assertNotIn("https://github.com/sample", page)
        self.assertIn("Synthetic issues", page)

    def test_controls_have_labels_and_unique_destinations(self):
        page = Markup(render([inspect(slug, get) for slug, get in demo()], DEMO))
        controls = page.select("input")
        self.assertEqual(len(controls), 3)
        self.assertEqual(sum("checked" in c for c in controls), 1)
        self.assertEqual(
            [c["id"] for c in controls],
            [label["for"] for label in page.select("label")],
        )
        self.assertEqual(
            [c["aria-controls"] for c in controls],
            [p["id"] for p in page.select("article")],
        )
        ids = [a["id"] for _, a in page.tags if "id" in a]
        self.assertEqual(len(ids), len(set(ids)))

    def test_real_report_escapes_input_and_links_only_to_matching_evidence(self):
        row = inspect(
            "example/board#4",
            api(public_issue(title='<img src="bad">', labels=[{"name": "</style>"}])),
        )
        row["findings"].append((1, "<script>bad()", "javascript:alert(1)"))
        row["findings"].append((1, "other", "https://github.com/other/repo/pull/22"))
        page = render([row], "PUBLIC DATA")
        parsed = Markup(page)
        self.assertFalse(parsed.select("script") or parsed.select("img"))
        self.assertEqual({a["href"] for a in parsed.select("a")}, {row["url"]})
        self.assertNotIn("javascript:", page)
        self.assertNotIn("$250", page)
        self.assertIn("UTC", page)


if __name__ == "__main__":
    unittest.main()
