"""An offline, single-file report. Place beside check.py and fixtures.py."""

import datetime as dt
import re
from html import escape as esc

ACTIONS = ("Read terms", "Verify first", "Hold")
STEPS = (
    "Read the sponsor’s terms. Confirm the rate, eligibility and assignment process before asking for a slot.",
    "Check the flagged activity and confirm availability with the project before starting.",
    "Wait for the issue status or assignment to change before starting work.",
)
DEMO = "SIMULATED · NO LIVE DATA"
CASES = ("sample/directory#44", "sample/directory#47", "sample/directory#53")
GUIDE = (
    (
        "Check for overlap.",
        "Compare PR #55 with the requested change. A contributor also reports progress. Check whether the work is already covered before writing code.",
    ),
    (
        "Someone has the slot.",
        "The issue is open, but a contributor is assigned. Wait for a reassignment or a clear invitation from the maintainer.",
    ),
    (
        "Start with the terms.",
        "This example has no assignee or reported activity. Check the sponsor’s rules, eligibility and payout terms before requesting a slot.",
    ),
)
MARKS = (
    '<path d="M5 4h10l4 4v12H5zM9 12h6M9 16h4M14 4v5h5"/>',
    '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
    '<circle cx="12" cy="12" r="9"/><path d="M9.6 8.6v6.8m4.8-6.8v6.8"/>',
)


def icon(level):
    return f'<svg aria-hidden="true" viewBox="0 0 24 24">{MARKS[level]}</svg>'


def evidence(row, demo):
    """Show source links for a real report and plain citations for fictional issues."""
    repo, num = row["slug"].rsplit("#", 1)
    issue = f"https://github.com/{repo}/issues/{num}"
    for level, text, url in row["findings"]:
        pr = re.fullmatch(
            re.escape(f"https://github.com/{repo}/pull/") + r"([0-9]+)", url, re.I
        )
        comment = re.fullmatch(re.escape(issue) + r"#issuecomment-([0-9]+)", url)
        if pr:
            source = "Pull request #" + pr[1]
        elif comment:
            source = "Comment #" + comment[1]
        else:
            source = "Issue #" + num
        source = esc(source)
        if (
            not demo
            and (pr or comment or url == issue)
            and re.fullmatch(r"[\w.-]+/[\w.-]+#[0-9]+", row["slug"])
        ):
            source = f'<a href="{esc(url)}" rel="noreferrer">{source} ↗</a>'
        yield f'<li class="s{level}"><span class="dot"></span><div><strong>{source}</strong><p>{esc(text)}</p></div></li>'


def render(rows, mode):
    """Return self-contained HTML from check.inspect() results, without reading files or credentials."""
    rows = list(rows)
    if not rows:
        raise ValueError("A report needs at least one issue")
    demo = mode == DEMO or mode.upper().startswith(("DEMO", "SIMULATED"))
    guided = (
        demo
        and tuple(r["slug"] for r in rows) == CASES
        and [r["severity"] for r in rows] == [1, 2, 0]
    )
    if not demo:
        rows.sort(key=lambda r: r["severity"])
    heading = (
        "Which <em>$250</em> issue would you start?"
        if guided
        else "Which issue deserves a closer look?"
    )
    description = (
        "Three open issues, each with the same bounty labels. Pick a card to see what changes the decision."
        if guided
        else "Select an issue to inspect the evidence. The strongest warning determines the recommendation."
    )
    badge = "Offline demo · Synthetic issues" if demo else esc(mode)
    stamp = (
        ""
        if demo
        else " · " + dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y · %H:%M UTC")
    )
    controls, choices, panels, selectors = [], [], [], []
    for i, row in enumerate(rows):
        level = row["severity"]
        action = ACTIONS[level]
        slug, title = esc(row["slug"]), esc(row["title"])
        tags = "".join(f"<span>{esc(label)}</span>" for label in row["labels"])
        explanation, step = GUIDE[i] if guided else (row["title"], STEPS[level])
        controls.append(
            f'<input class="pick" id="r{i}" type="radio" name="issue" aria-controls="detail{i}"'
            + (" checked" if not i else "")
            + ">"
        )
        choices.append(
            f"""<label id="c{i}" for="r{i}" class="s{level}">
            <span class="case"><span>{i+1:02d}</span> {slug}</span>
            <span class="title">{title}</span>
            <span class="verdict">{icon(level)}{action}</span><span class="select" aria-hidden="true"></span>
        </label>"""
        )
        panels.append(
            f"""<article id="detail{i}" class="s{level}" aria-label="{slug}">
          <section class="decision">
            <div class="eyebrow">{icon(level)}{action}</div>
            <h2>{esc(explanation)}</h2><p>{esc(step)}</p>
            <div class="tags"><strong>{slug}</strong>{tags}</div>
          </section>
          <section class="evidence"><strong class="print-title">{title}</strong><h3>Evidence for {slug.rsplit('/',1)[-1]}</h3>
            <ol>{''.join(evidence(row,demo))}</ol>
          </section>
        </article>"""
        )
        selectors.append(
            f"""
#r{i}:checked ~ .choices #c{i} {{border-color:var(--tone);box-shadow:0 0 0 1px var(--tone);background:var(--wash)}}
#r{i}:checked ~ .choices #c{i} .select {{background:var(--tone);border-color:var(--tone);box-shadow:inset 0 0 0 3px var(--wash)}}
#r{i}:focus-visible ~ .choices #c{i} {{outline:3px solid #245cf3;outline-offset:4px}}
#r{i}:checked ~ .panels #detail{i} {{display:grid}}"""
        )
    repeat = (
        """<details><summary>Run the demo yourself</summary>
        <p>With Python 3.10 or later, run this from the False Start repository. Open <code>demo.html</code> and compare the three decisions. The examples use local fixtures and need no GitHub login.</p>
        <pre><code>python3 check.py --demo --out demo.html</code></pre>
        <p>To try the connector on a Fly.io Sprite, set up the <code>github-public</code> Custom API connector as described in the README and substitute a public issue below. The command reads repository metadata, the issue and up to 300 timeline events.</p>
        <pre><code>python3 check.py OWNER/REPOSITORY#123 --out brief.html</code></pre>
        <p>Check the command succeeded before opening the file. An older report can remain after a failed run. Review any live results privately.</p>
        </details>"""
        if demo
        else ""
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>False Start · Bounty review{' demo' if demo else ''}</title>
<style>{CSS}{''.join(selectors)}</style></head>
<body><div class="wrap">
<header><div class="brand"><svg aria-hidden="true" viewBox="0 0 44 34">
<path d="M13 3h27l-4 9H9zm-5 12h19l-4 9H4zM3 27h10l-2 5H1z" fill="currentColor"/>
<path d="M23 3h8l-4 9h-8zM10 15h8l-4 9H6z" fill="#46ceac"/>
</svg>False Start</div><div class="badge">{badge}{stamp}</div></header>
<main><div class="intro"><div class="kicker">GitHub bounty review</div>
<h1>{heading}</h1><p>{description}</p></div>
<fieldset><legend class="sr">Choose an issue. Use arrow keys to switch cards.</legend>
{''.join(controls)}
<div class="choices">{''.join(choices)}</div>
<div class="panels" aria-live="polite" aria-atomic="true">{''.join(panels)}</div>
</fieldset>
<aside><strong>Before you commit time</strong> A label alone cannot confirm funding or eligibility. False Start only reads data. It never claims an issue or posts a comment.</aside>
{repeat}
</main>
<footer><span>False Start · Read-only</span><span>github.com/singhaditya21/false-start</span></footer>
</div></body></html>"""


CSS = """
*{box-sizing:border-box}
:root{--ink:#102c30;--line:#cbd5d1;--quiet:#455e61;--mono:ui-monospace,SFMono-Regular,Consolas,monospace}
body{margin:0;color:var(--ink);background:#f7f8f4;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
.wrap{max-width:1160px;margin:auto;padding:0 clamp(18px,4vw,54px)}
header,footer,.brand,.case,.verdict,.eyebrow,.tags{display:flex;align-items:center;gap:10px}
header,footer{justify-content:space-between;border-bottom:1px solid var(--line);padding:21px 0}
.brand{font-size:23px;font-weight:800;letter-spacing:-1.1px;white-space:nowrap}
.brand svg{width:36px;height:30px}
.badge,.kicker,.eyebrow,.case,.tags,footer{font:600 12px/1.5 var(--mono)}
.badge{color:#35595a;text-align:right}
.kicker,.eyebrow{text-transform:uppercase;letter-spacing:.13em}
.kicker{color:#28645e}
.intro{margin:clamp(25px,4vw,46px) 0 26px}
h1,h2,h3,p,ol{margin:0}
h1{font-size:clamp(36px,5.15vw,62px);font-weight:720;line-height:1.09;letter-spacing:-.053em;margin:8px 0 13px;text-wrap:balance}
em{font-family:Georgia,serif;font-weight:500;color:#006659}
.intro p{font-size:clamp(16px,1.65vw,19px);color:var(--quiet);max-width:74ch}
fieldset{border:0;padding:0;margin:0;min-width:0;position:relative}
.sr,.pick{position:absolute;clip-path:inset(50%);width:1px;height:1px;margin:0;overflow:hidden}
.s0{--tone:#006350;--wash:#e6f6ee;--glow:#83ecc1}
.s1{--tone:#88500b;--wash:#fff4db;--glow:#ffd38b}
.s2{--tone:#9a342b;--wash:#ffebe6;--glow:#ffac9e}
.choices{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:14px}
label{position:relative;background:#fff;border:1px solid var(--line);border-radius:14px;display:flex;flex-direction:column;align-items:start;gap:12px;padding:20px;cursor:pointer;min-width:0}
label:hover{border-color:var(--tone)}
.case{gap:9px;color:var(--quiet);padding-right:22px;overflow-wrap:anywhere}
.case>span{border-right:1px solid #acbcb8;padding-right:9px;color:var(--tone)}
.select{position:absolute;top:20px;right:18px;border:1.5px solid #879995;border-radius:50%;width:17px;height:17px}
.title{font-size:clamp(18px,1.85vw,22px);font-weight:660;line-height:1.25;letter-spacing:-.025em;overflow-wrap:anywhere;max-width:100%}
.verdict{color:var(--tone);font-weight:720;font-size:14px;margin-top:auto;gap:7px}
.verdict svg,.eyebrow svg{width:20px;height:20px;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round;fill:none;flex:none}
article{display:none;grid-template-columns:minmax(0,40%) minmax(0,60%);border-radius:17px;margin:20px 0 14px;overflow:hidden;background:#fff;border:1px solid var(--line);overflow-wrap:anywhere}
section{padding:clamp(23px,3.1vw,36px)}
.decision{display:flex;flex-direction:column;background:var(--ink);color:white}
.eyebrow{color:var(--glow)}
h2{font:500 clamp(32px,3.45vw,42px)/1.06 Georgia,serif;letter-spacing:-.035em;margin:17px 0 12px;text-wrap:balance}
.decision p{color:#e2edeb}
.tags{margin-top:auto;padding-top:28px;gap:7px;flex-wrap:wrap;font-weight:500}
.tags strong{color:#ecf6f4;margin-right:3px}
.tags span{color:#d8ece7;border:1px solid #627f7e;border-radius:5px;padding:2px 7px}
h3{font-weight:700;font-size:20px;letter-spacing:-.025em}
ol{list-style:none;padding:0}
li{padding:14px 0;display:flex;gap:13px}
li div{min-width:0}
li+li{border-top:1px solid #e2e8e5}
li:last-child{padding-bottom:0}
.dot{background:var(--tone);box-shadow:0 0 0 4px var(--wash);border-radius:50%;width:8px;height:8px;flex:none;margin:7px 3px 0}
li strong{font:650 13px/1.5 var(--mono);color:var(--tone)}
li p{font-size:15px;line-height:1.45;color:#314b4d;margin-top:4px}
a{color:inherit;text-underline-offset:3px}
aside{color:var(--quiet);font-size:14px;margin:19px 0 24px}
aside strong{color:var(--ink);margin-right:6px}
details{border:1px solid var(--line);background:#fff;border-radius:12px;padding:0 20px 0}
summary{font-weight:680;padding:16px 0;cursor:pointer}
summary::marker{color:#006350}
details p{color:var(--quiet);margin:0 0 17px;max-width:80ch}
pre{padding:15px;margin:0 0 17px;white-space:pre-wrap;overflow-wrap:anywhere;background:#eff5f0;border-radius:7px}
code{font:14px/1.55 var(--mono)}
footer{border-top:1px solid var(--line);border-bottom:0;margin-top:30px;flex-wrap:wrap;color:var(--quiet);font-weight:500;overflow-wrap:anywhere}
@media(max-width:830px){
.choices{grid-template-columns:1fr;gap:9px}
label{display:grid;align-items:center;grid-template-columns:minmax(0,1fr) auto;padding:13px 15px;gap:4px 10px}
.case{padding:0;font-size:11px}.select{top:13px;right:15px;width:15px;height:15px}
.title{font-size:17px;grid-column:1 / -1}.verdict{grid-column:2;grid-row:1;margin:0 23px 0 0;font-size:13px;gap:5px}
.verdict svg{width:16px;height:16px}
}
@media(max-width:640px){
header{padding:16px 0;gap:10px}.brand{font-size:19px;gap:5px}.brand svg{width:28px}.badge{font-size:11px;max-width:135px}
.intro{margin:24px 0 19px}h1{font-size:clamp(34px,9.8vw,45px)}article{grid-template-columns:100%;margin-top:14px}
.tags{padding-top:17px}h2{font-size:32px;margin-top:13px}
.case{display:block;max-width:100%}.case>span{display:none}.title{font-size:16px}
section{padding:22px}.decision p,li p{font-size:15px}.verdict{font-size:12px}
}
@media(max-width:365px){.case{font-size:10px}.verdict svg{display:none}label{padding:12px 10px;column-gap:6px}}
@media(forced-colors:active){.select{forced-color-adjust:none}}
.print-title{display:none}
@media print{.print-title{display:block}.choices,details,.pick{display:none}article{display:grid;break-inside:avoid}.decision{background:white;color:black}.decision p,.eyebrow,.tags span,.tags strong{color:black}section{padding:14px}}
"""


if __name__ == "__main__":
    from pathlib import Path

    from check import inspect
    from fixtures import demo

    Path("index.html").write_text(
        render([inspect(k, get) for k, get in demo()], DEMO), encoding="utf-8"
    )
