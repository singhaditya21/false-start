"""Synthetic public issue scenarios for a fully offline demo."""


def public_issue(**changes):
    issue = dict(
        state="open",
        title="Remember page size when returning to the list",
        labels=[{"name": "bounty"}, {"name": "$250"}],
        assignees=[],
        author_association="MEMBER",
    )
    issue.update(changes)
    return issue


def api(issue, events=None, visibility="public"):
    def get(path):
        if "/issues/" not in path:
            return {"visibility": visibility}
        if "/timeline?" in path:
            return events or []
        return issue

    return get


def demo():
    yield "sample/directory#44", api(
        public_issue(),
        [
            {
                "event": "commented",
                "id": 101,
                "author_association": "NONE",
                "body": "Progress update: my draft is under review.",
            },
            {
                "event": "cross-referenced",
                "source": {
                    "issue": {
                        "number": 55,
                        "state": "open",
                        "pull_request": {"url": "fixture"},
                        "html_url": "https://github.com/sample/directory/pull/55",
                    }
                },
            },
        ],
    )
    yield "sample/directory#47", api(
        public_issue(
            title="Export the filtered result to CSV",
            assignees=[{"login": "sample-author"}],
        )
    )
    yield "sample/directory#53", api(
        public_issue(title="Fix the empty-state keyboard focus order")
    )
