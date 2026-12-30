# False Start

A personal agent that checks whether an open GitHub bounty is worth starting. It follows a shortlist, flags evidence of competing work, and reports changes since its last run. To try three fictional $250 issues, download [index.html](https://github.com/singhaditya21/false-start/raw/refs/heads/main/index.html) and open it in a browser. The file works offline.

I built this for Fly.io Hack-mas after seeing how often a promising issue still says “open” after someone has taken the work. Some projects even assign a reviewer before hiring a contributor. The agent makes each recommendation traceable to the public source and leaves the decision with the contributor.

## Try it offline

Python 3.10 or newer is enough. No dependencies, token or sign-in required.

```sh
python3 -m unittest -q
python3 check.py --demo --out demo.html
```

Open `demo.html`. Pick an issue with your mouse or switch cards with the arrow keys. The first issue has a competing PR and a progress report. The second already has an assignee. The third is a reason to read the terms, not a guarantee of payment.

## Run a private check on a Fly.io Sprite

Use Sprites 2 and connect GitHub in the Fly dashboard. Grant only the intended Sprite read access to public repository metadata, issues and timelines. Keep credentials in the connector. No model key or GitHub token goes in this project. From a shell on that Sprite, run the following.

```sh
git clone https://github.com/singhaditya21/false-start.git
cd false-start
sprite-env connectors find github | jq -r .match
python3 watch.py HHS/simpler-grants-gov#8011 HHS/simpler-grants-gov#6832
```

The lookup must return `connected`. The agent calls the connector gateway for GitHub GET requests. It never silently substitutes another credential. Replace the sample IDs with public issues of your choice. Run the command again to see changes. For periodic updates you can use the same command as a private Sprite automation.

- The first run prints one line for each new issue. Subsequent runs print changed evidence, even if the recommendation stays the same. An unchanged list is silent. Check the exit status for failures.
- Open `.false-start/brief.html` privately to read the report. The comparison baseline lives in `.false-start/seen.json`. Each run replaces the full watchlist. Use a separate `--dir` for each list.
- Use `python3 check.py OWNER/REPO#123` for a one-off report, or pass `--gh` explicitly to either program to run locally with your own authenticated GitHub CLI.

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
