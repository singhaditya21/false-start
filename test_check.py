import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import check
from fixtures import api, demo, public_issue


class CheckTests(unittest.TestCase):
    slug = "sample/directory#44"

    def test_open_label_is_not_award(self):
        a = check.inspect(self.slug, api(public_issue()))
        self.assertEqual(a["severity"], 0)
        self.assertIn("Confirm", a["findings"][0][1])

    def test_dollar_amount_in_title_is_not_evidence(self):
        issue = public_issue(
            title="Please pay $300?", labels=[], author_association="NONE"
        )
        a = check.inspect(self.slug, api(issue))
        self.assertEqual(a["severity"], 1)
        self.assertEqual(len(a["findings"]), 2)

    def test_blockers(self):
        for changes in (
            {"assignees": [{"login": "author"}]},
            {"state": "closed"},
            {"locked": True},
            {"labels": [{"name": "bounty: claimed"}]},
        ):
            with self.subTest(changes=changes):
                a = check.inspect(self.slug, api(public_issue(**changes)))
                self.assertEqual(a["severity"], 2)

    def test_private_repository_never_requested_beyond_metadata(self):
        calls = []

        def get(path):
            calls.append(path)
            return {"visibility": "private"}

        with self.assertRaises(ValueError):
            check.inspect(self.slug, get)
        self.assertEqual(calls, ["/repos/sample/directory"])

    def test_invalid_routes_rejected(self):
        for value in (
            "a/b#0",
            "a/..#2",
            "x/b#3?redirect=1",
            "x/b/c#1",
            "https://example.org",
        ):
            with self.assertRaises(ValueError):
                check.inspect(value, lambda path: self.fail("Unexpected request"))

    def test_pr_input_rejected(self):
        with self.assertRaises(ValueError):
            check.inspect(self.slug, api(public_issue(pull_request={})))

    def test_partial_timeline_cannot_pass(self):
        def denied(path):
            if "/timeline?" in path:
                raise HTTPError(path, 403, "denied", {}, None)
            return api(public_issue())(path)

        self.assertEqual(check.inspect(self.slug, denied)["severity"], 1)

    def test_pagination_and_no_duplicate_link(self):
        def get(path):
            if path.endswith("page=1"):
                return [{"event": "subscribed"}] * 100
            if path.endswith("page=2"):
                pr = {
                    "number": 12,
                    "state": "open",
                    "pull_request": {"url": "x"},
                    "html_url": "https://github.com/sample/directory/pull/12",
                }
                return [{"event": "cross-referenced", "source": {"issue": pr}}] * 2
            return api(public_issue())(path)

        result = check.inspect(self.slug, get)
        self.assertEqual(result["severity"], 1)
        self.assertEqual(len([a for a in result["findings"] if "#12" in a[1]]), 1)

    def test_markup_and_untrusted_urls(self):
        events = [
            {
                "event": "commented",
                "author_association": "MEMBER",
                "body": "Hold <script>alert(1)</script>",
                "id": 10,
            },
            {
                "event": "cross-referenced",
                "source": {
                    "issue": {
                        "state": "open",
                        "pull_request": {"url": "x"},
                        "html_url": "javascript:alert(1)",
                    }
                },
            },
        ]
        brief = check.render(
            [check.inspect(self.slug, api(public_issue(title="<img>"), events))], "TEST"
        )
        self.assertIn("&lt;script&gt;", brief)
        self.assertNotIn("javascript:", brief)
        self.assertNotIn("<img>", brief)
        self.assertIn("issuecomment-10", brief)

    @patch("check.subprocess.check_output")
    def test_connector_rejects_ambiguous_match(self, call):
        call.return_value = b'{"match":"ambiguous"}'
        with self.assertRaises(ValueError):
            check.connector()

    @patch("check.subprocess.check_output")
    def test_rejects_wrong_host_provider_or_fuzzy_name(self, call):
        valid = dict(
            provider="custom_api",
            display_name="github-public",
            base_api_url="https://api.github.com",
            gateway_base_url="http://sprite.internal/v1/gateway/custom_api/test",
        )
        for key, value in (
            ("base_api_url", "https://api.github.com.example.org"),
            ("gateway_base_url", "https://example.org"),
            ("display_name", "github-public-backup"),
            ("provider", "github"),
        ):
            call.return_value = json.dumps(
                dict(match="connected", connector={**valid, key: value})
            )
            with self.subTest(field=key), self.assertRaises(ValueError):
                check.connector()

    @patch("check.urllib.request.build_opener")
    @patch("check.subprocess.check_output")
    def test_no_authorization_or_writes(self, call, opener):
        call.return_value = json.dumps(
            dict(
                match="connected",
                connector={
                    "display_name": "github-public",
                    "provider": "custom_api",
                    "base_api_url": "https://api.github.com",
                    "gateway_base_url": "http://sprite.internal/v1/gateway/custom_api/test/",
                },
            )
        )
        opener.return_value.open.return_value.__enter__.return_value.read.return_value = (
            b"{}"
        )
        check.fetch(check.connector())("/repos/sample/directory")
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(
            request.full_url, "http://sprite.internal/v1/gateway/custom_api/test/repos/sample/directory"
        )
        self.assertEqual(call.call_args.args[0], ["sprite-env", "connectors", "find", "github-public"])
        self.assertEqual(request.get_method(), "GET")
        self.assertFalse(request.has_header("Authorization"))

    @patch("check.subprocess.check_output")
    def test_explicit_local_adapter(self, call):
        call.return_value = b'{"visibility":"public"}'
        response = check.github_cli("/repos/sample/directory")
        self.assertEqual(response["visibility"], "public")
        self.assertEqual(
            call.call_args.args[0],
            [
                "gh",
                "api",
                "--hostname",
                "github.com",
                "--method",
                "GET",
                "/repos/sample/directory",
            ],
        )

    def test_unfunded_without_bounty_label(self):
        result = check.inspect(
            self.slug, api(public_issue(labels=[{"name": "unfunded"}]))
        )
        self.assertEqual(result["severity"], 2)

    def test_unclaimed_is_not_a_reservation(self):
        result = check.inspect(
            self.slug, api(public_issue(labels=[{"name": "bounty: unclaimed"}]))
        )
        self.assertEqual(result["severity"], 0)

    def test_demo(self):
        rows = [check.inspect(slug, fixture) for slug, fixture in demo()]
        self.assertEqual([r["severity"] for r in rows], [1, 2, 0])


if __name__ == "__main__":
    unittest.main()
