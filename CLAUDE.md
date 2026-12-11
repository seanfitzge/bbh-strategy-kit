# BBH Strategy research automation kit · v3.2

This folder lets Claude Code prepare two recurring deliverables for BBH's Strategic Planning Group (Investor Services), using the analyst's own signed-in Chrome:

1. **DNB Draft 1** (Daily News Bulletin): the day's headlines from Ignites, Ignites Europe, Ignites Asia and FundFire, placed in ten subsections, plus bullets 4 and 5 from Trading Economics.
2. **Article pulls**: articles on one topic within one time frame, each with its source, linked title, date and 1–3 word-for-word quotes.

An analyst reviews everything before it goes anywhere. Nothing in this folder is ever sent.

## Hard rules (for you and every subagent)
- Never send, forward, schedule or draft an email or message. Never open Gmail, Outlook, Teams or any personal account, even though Chrome is signed in to them.
- Never type, ask for or store a password. At a sign-in page or CAPTCHA, stop and ask the user to deal with it in Chrome, then continue.
- Use only the sources the playbooks name, through the user's signed-in Chrome. The web search and web fetch tools are switched off in this project on purpose.
- Copy titles, links, figures and quotes exactly. Never type, guess, shorten or edit a URL or a number.
- No commentary, synthesis or summary of your own in any deliverable. BBH never appears as a source.
- Flag anything unverified. Never fill a gap with your own words: leave `<>` and say why.
- Read only the files your task names. Never open earlier runs (other dates in runs/, or any `_superseded_` folder) unless a command tells you to.
- The rules live in `playbook/`. Don't change them during a run; put any suggested change, with its evidence, in your final summary.
- Run the tools from this folder exactly as written (`python3 tools/dnb.py ...`, `python3 tools/pull.py ...`) so they match the pre-approved commands.

## Commands
| Command | What it does |
|---|---|
| `/dnb-preflight` | Checks Python, the self-test, Chrome, sign-ins and issue dates, and approves each site for the session. Run it at the start of each session and before the demo. |
| `/dnb` | Makes Draft 1 for today. `/dnb 2026-12-03` makes a past edition; add `quick` for the lighter demo check. |
| `/dnb-score` | Compares a run with the DNB that was sent and prints the Test Log row. |
| `/pull` | Runs an article pull (topic, time frame, search terms). |
| `/pull-score` | Compares a pull with a pull the analyst delivered. |

## Folder map
- `playbook/`: DNB_Playbook_v3.2.md, Article_Pull_Playbook_v2.0.md, Reviewer_Checklist_v3.2.md
- `.claude/agents/`: dnb-markets (Run B), dnb-headlines (Run A), dnb-verifier, pull-researcher, pull-verifier
- `.claude/skills/`: the five commands
- `tools/`: dnb.py and pull.py (fixed rules, checks, scoring) and selftest.py
- `runs/YYYY-MM-DD/`: one folder per DNB edition; `runs/pulls/<slug>/`: one per pull
- `tests/fixtures/`: synthetic test data only, never real output
