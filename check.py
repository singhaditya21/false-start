"""Read-only GitHub issue triage using a Fly.io Sprites 2 connector."""
import argparse
import os
import tempfile
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from showcase import render, DEMO

SLUG = re.compile(
    r"([a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99})#([1-9][0-9]*)"
)
TEAM = {"MEMBER", "OWNER", "COLLABORATOR"}


def github_cli(path):
    """Use the user's own GitHub CLI only when explicitly selected."""
    try:
        body = subprocess.check_output(
            ["gh", "api", "--hostname", "github.com", "--method", "GET", path],
            timeout=18,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.SubprocessError as exc:
        raise OSError("GitHub CLI unavailable") from exc
    return json.loads(body)


def connector():
    raw = subprocess.check_output(
        ["sprite-env", "connectors", "find", "github-public"], timeout=8
    )
    reply = json.loads(raw)
    if reply.get("match") != "connected":
        raise ValueError("GitHub connector unavailable or ambiguous")
    # Discovery also matches similar names and the generic GitHub OAuth provider.
    entry = reply["connector"]
    gateway = entry.get("gateway_base_url", "").rstrip("/")
    if (
        entry.get("display_name") != "github-public"
        or entry.get("provider") != "custom_api"
        or entry.get("base_api_url", "").rstrip("/") != "https://api.github.com"
        or not re.fullmatch(r"http://sprite[.]internal/v1/gateway/custom_api/[A-Za-z0-9_-]+", gateway)
    ):
        raise ValueError("Expected the public GitHub API connector on this Sprite")
    return gateway


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(base):
    opener = urllib.request.build_opener(NoRedirect)

    def get(path):
        req = urllib.request.Request(
            base + path, headers={"Accept": "application/vnd.github+json"}
        )
        with opener.open(req, timeout=12) as page:
            return json.load(page)

    return get


def inspect(slug, get):
    match = SLUG.fullmatch(slug)
    if not match:
        raise ValueError("Use owner/repository#123")
    repo, number = match.groups()
    if get("/repos/" + repo).get("visibility") != "public":
        raise ValueError("Only public repositories are supported")
    path = f"/repos/{repo}/issues/{number}"
    issue = get(path)
    if "pull_request" in issue:
        raise ValueError("Expected an issue, received a pull request")
    url = f"https://github.com/{repo}/issues/{number}"
    findings = []

    def note(level, text, link=url):
        findings.append((level, text, link))

    if issue["state"] != "open":
        note(2, "This issue is closed.")
    if issue.get("locked"):
        note(2, "Discussion is locked.")
    app_review = repo.lower() == "expensify/app" and any(
        label["name"].lower() == "help wanted" for label in issue["labels"]
    )
    if app_review:
        note(
            1,
            "Expensify can assign reviewers before hiring. Check for a selected proposal and compare existing solutions.",
        )
    elif issue["assignees"]:
        note(
            2,
            "Assigned to "
            + ", ".join("@" + a["login"] for a in issue["assignees"])
            + ".",
        )
    labels = [label["name"] for label in issue["labels"]]
    if any(
        re.search(r"\b(unfunded|suspended|paused|claimed|reserved)\b", s, re.I)
        for s in labels
    ):
        note(2, "A label indicates a reservation or funding restriction.")
    elif not any(re.search(r"bounty|\$\d", name, re.I) for name in labels):
        note(
            1,
            "No bounty label. A dollar amount in a title could be a contributor request.",
        )
    else:
        note(0, "Bounty label present. Confirm the rate and payout terms separately.")
    if issue["author_association"] not in TEAM:
        note(1, "The author is outside the project team. Verify sponsor approval.")
    events = []
    try:
        for page in range(1, 4):
            batch = get(f"{path}/timeline?per_page=100&page={page}")
            events.extend(batch)
            if len(batch) < 100:
                break
        else:
            note(
                1, "Timeline capped at 300 events. Check the latest activity manually."
            )
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        if isinstance(err, urllib.error.HTTPError):
            err.close()
        note(
            1,
            "Could not read the complete timeline. Check for competition before starting.",
        )
    proposals = 0
    seen = set()
    for e in reversed(events):
        if e.get("event") == "cross-referenced":
            related = (e.get("source") or {}).get("issue") or {}
            link = related.get("html_url", "")
            if (
                related.get("state") != "open"
                or not related.get("pull_request")
                or link in seen
            ):
                continue
            if not re.fullmatch(
                r"https://github\.com/" + re.escape(repo) + r"/pull/\d+", link, re.I
            ):
                note(
                    1,
                    "An open PR outside this repository references the issue. Check the timeline.",
                )
                continue
            seen.add(link)
            note(
                1,
                "Open PR #"
                + str(related["number"])
                + " references this issue. Check for overlap.",
                link,
            )
        if e.get("event") == "commented" and isinstance(e.get("id"), int):
            body = " ".join((e.get("body") or "").split())
            if app_review and re.search(r"(?:^| )#{1,3}\s*proposal\b", body, re.I):
                proposals += 1
            if e.get("author_association") in TEAM and re.search(
                r"\b(hold|pause|assigned|eligib\w*|spam|approval|before|closed)\b",
                body,
                re.I,
            ):
                note(
                    1,
                    "Maintainer guidance · " + body[:180],
                    url + "#issuecomment-" + str(e["id"]),
                )
            elif re.search(
                r"\b(extension|claiming|my progress|progress update|started work)\b",
                body,
                re.I,
            ):
                note(
                    1,
                    "A contributor reports activity. Confirm who holds the slot.",
                    url + "#issuecomment-" + str(e["id"]),
                )
    if proposals:
        note(
            1,
            f"Found {proposals} proposal headings in the checked events, including possible updates. Read them before proposing.",
        )
    severity = max(item[0] for item in findings)
    return dict(
        slug=slug,
        title=issue["title"],
        url=url,
        labels=labels,
        findings=sorted(findings, key=lambda x: -x[0]),
        severity=severity,
    )


def publish(target, contents):
    # A failed scan or interrupted write must not replace a complete previous brief.
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=target.parent, delete=False
    ) as f:
        try:
            f.write(contents)
            f.close()
            os.replace(f.name, target)
        finally:
            Path(f.name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("issue", nargs="*")
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--demo", action="store_true", help="Use built-in synthetic examples offline."
    )
    source.add_argument(
        "--gh", action="store_true", help="Use a local GitHub CLI instead of a Sprite."
    )
    parser.add_argument("--out", type=Path, default=Path("brief.html"))
    args = parser.parse_args()
    if args.demo:
        if args.issue:
            parser.error("Demo runs on fixtures only.")
        from fixtures import demo

        rows = [inspect(slug, fixture) for slug, fixture in demo()]
        mode = DEMO
    else:
        if not args.issue:
            parser.error("Give an issue or --demo")
        get = github_cli if args.gh else fetch(connector())
        rows = [inspect(slug, get) for slug in args.issue]
        mode = "GITHUB CLI · PUBLIC DATA" if args.gh else "SPRITES · GITHUB"
    publish(args.out, render(rows, mode))
    for row in rows:
        print(row["slug"], ["Read terms", "Verify first", "Hold"][row["severity"]])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as err:
        sys.exit(
            "No new brief generated. Check the issue, connector and access settings ("
            + type(err).__name__
            + ")."
        )
