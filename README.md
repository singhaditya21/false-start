# False Start

A personal agent that checks whether an open GitHub bounty is worth starting. It follows a shortlist, flags evidence of competing work, and reports changes since its last run. Try the [live Sprite demo](https://false-start-hackmas-cauub.sprites.app/) with three fictional $250 issues, or download [index.html](https://github.com/singhaditya21/false-start/raw/refs/heads/main/index.html) and open it in a browser. The file works offline.

I built this for Fly.io Hack-mas after seeing how often a promising issue still says “open” after someone has taken the work. Some projects even assign a reviewer before hiring a contributor. The agent makes each recommendation traceable to the public source and leaves the decision with the contributor.

## Try it offline

Python 3.10 or newer is enough. No dependencies, token or sign-in required.

```sh
python3 -m unittest -q
python3 check.py --demo --out demo.html
```

Open `demo.html`. Pick an issue with your mouse or switch cards with the arrow keys. The first issue has a competing PR and a progress report. The second already has an assignee. The third is a reason to read the terms, not a guarantee of payment.

## Run a private check on a Fly.io Sprite

Use Sprites 2. In the Fly dashboard choose **Connectors → Add connector → Connect another API**. Create a Custom API connector for GitHub's [public REST API](https://docs.github.com/en/rest/about-the-rest-api/api-versions). No GitHub sign-in or private repository permission is needed.

| Field | Value |
| --- | --- |
| Base API URL | `https://api.github.com` |
| Connection name | `github-public` |
| Authentication method | Custom header |
| Custom header name | `X-GitHub-Api-Version` |
| Access token field | `2026-03-10` (the public version string) |
| Test URL | `https://api.github.com/repos/singhaditya21/false-start` |
| Name prefix | Your Sprite name |

Test and save. The gateway adds the version header to every request. The value is public and gives no account access. Do not enter a GitHub credential. GitHub's anonymous rate limits apply to the gateway. If a request is limited, wait for the quota to reset before checking again.

From a shell on that Sprite, run the following.

```sh
git clone https://github.com/singhaditya21/false-start.git
cd false-start
sprite-env connectors find github-public | jq -r .match
python3 watch.py HHS/simpler-grants-gov#8011 HHS/simpler-grants-gov#6832
```

The lookup must return `connected`. The agent calls the connector gateway for GitHub GET requests. It never silently substitutes another credential. Replace the sample IDs with public issues of your choice. Run the command again to see changes. For periodic updates you can use the same command as a private Sprite automation.

- The first run prints one line for each new issue. Subsequent runs print changed evidence, even if the recommendation stays the same. An unchanged list is silent. Check the exit status for failures.
- Open `.false-start/brief.html` privately to read the report. The comparison baseline lives in `.false-start/seen.json`. Each run replaces the full watchlist. Use a separate `--dir` for each list.
- Use `python3 check.py OWNER/REPO#123` for a one-off report, or pass `--gh` explicitly to either program to run locally with your own authenticated GitHub CLI.

## What happened on the Sprite

On December 31, 2026, all 26 tests passed on the deployed Sprite. A run through the Custom API connector on the two public examples above returned these decisions.

```text
HHS/simpler-grants-gov#8011  New → Hold
HHS/simpler-grants-gov#6832  New → Verify first
```

A second run exited successfully with zero bytes of output. Decisions can change as the issues evolve. The [public demo](https://false-start-hackmas-cauub.sprites.app/) uses only the synthetic examples, so visitors can explore the same three decisions without reading anyone’s watchlist or consuming GitHub quota.

## How the decision works

| Result | Evidence to review |
| --- | --- |
| Hold | Closed or locked issue, reserved label, or ordinary assignment |
| Verify first | Existing PR, progress report, sponsor guidance, unclear funding, unavailable timeline or incomplete history |
| Read terms | No stronger warning detected. Check eligibility, amount, payment route and AI rules before requesting a slot. |

An Expensify Help Wanted issue can already have a reviewer assigned. False Start flags it for proposal review and counts proposal headings in the inspected events. That count can include updates and bots.

The rules are deterministic. The agent reads up to 300 timeline events per issue. A mention can be unrelated, English phrases can miss a claim, and a sponsor can make a decision elsewhere. It never comments, applies, claims a reward, sends a message or handles a payout.

## Public demo boundaries

`python3 showcase.py` builds `index.html` from synthetic fixtures. `python3 serve.py` serves the same synthetic page on port 8080 for a Sprite HTTP service. It accepts no issue selection from visitors. All card changes happen locally in CSS. The public server cannot serve reports, source files or the watchlist. Live checks run separately under the owner's control.

Built with OpenAI Codex assistance. The examples are fictional. The GitHub and Fly.io names refer to the services the project uses.
