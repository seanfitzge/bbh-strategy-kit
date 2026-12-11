# Start here · BBH Strategy research automation kit v3.2

This kit runs the DNB Draft 1 and article pulls in Claude Code on your Mac, using your own Chrome, where you're signed in to Ignites, Ignites Europe, Ignites Asia and FundFire. It is the production version of the project: the v2.3 rules plus the fixes held back during testing and reviewer feedback and the Dec. 7 decisions (v3.2). A fixed script now does the ordering, formatting and checks, and a second agent re-reads the sources before you review.

## What's in the folder

| Path | What it is |
|---|---|
| `CLAUDE.md` | The project rules Claude Code loads every session (hard rules, commands) |
| `.claude/settings.json` | Pre-approved commands; web search off; Claude waits for each agent |
| `.claude/agents/` | dnb-markets (Run B), dnb-headlines (Run A), dnb-verifier, pull-researcher, pull-verifier |
| `.claude/skills/` | `/dnb`, `/dnb-preflight`, `/dnb-score`, `/pull`, `/pull-score` |
| `playbook/` | DNB Playbook v3.2, Article Pull Playbook v2.0, Reviewer Checklist v3.2 |
| `tools/` | `dnb.py` and `pull.py` (fixed rules, checks, scoring) and `selftest.py` |
| `runs/` | Every run's files, one folder per edition |
| `DEMO_RUNBOOK.md` | The live demo, step by step |

## One-time setup (about 20 minutes)
1. **Python.** In Terminal, run `python3 --version`. You need 3.8 or later. If macOS offers to install the Command Line Tools, accept, wait for it to finish, then check again.
2. **Claude and Chrome:**
   - The Claude desktop app, signed in, with its Code tab. It brings the Chrome-control tool the kit used on Dec. 7. Claude Code started with `claude` in Terminal doesn't have that tool, so it can't reach Chrome.
   - Only if your organization allows the Claude in Chrome extension: you can instead use `claude --chrome` in Terminal, with the extension signed in to the same claude.ai organization.
   - In your everyday Chrome profile, sign in to Ignites, Ignites Europe, Ignites Asia and FundFire, and to Trading Economics if BBH has an account.
3. **Unzip the kit** in Downloads, so it sits at `~/Downloads/bbh-strategy-automation`. Finder hides the `.claude` folder inside it; that's normal.
4. **Self-test.** Run `cd ~/Downloads/bbh-strategy-automation && python3 tools/selftest.py`. It should print `SELFTEST PASSED: 104 of 104 checks`.
5. **First launch.** With Chrome open, open the Claude desktop app, go to the Code tab and start a new session with `~/Downloads/bbh-strategy-automation` as its folder. The commands `/dnb`, `/dnb-preflight` and the rest load only in a session started in that folder.
   - If asked, trust the folder. It pre-approves the kit's commands: the two tools, the self-test, and opening files in `runs/`.
   - If asked to approve the Chrome tool, approve it for this project.
6. **Preflight.** Type `/dnb-preflight`. Each time Claude Code asks to use a site, choose the option that allows all actions on that site for this session. It ends with a Ready table.

## Every weekday
1. **7:30 am:** in the Claude desktop app, start a Code session in `~/Downloads/bbh-strategy-automation` (or reuse yesterday's), then run `/dnb-preflight`, then `/dnb`. Leave Chrome alone while it runs; Claude works in its own tabs.
2. **Review:** when the run finishes, the review page opens. Work down it with the Reviewer Checklist and time each part.
3. **Paste:** open the clean Draft 1 (linked at the top of the review page), press Cmd+A, then Cmd+C, and paste it into the Outlook draft. Bullets 1–3 are still written as usual.
4. **After the send:** save the sent DNB's text, from "Industry-related headlines" to the last headline, as `runs/<date>/sent.txt`, or paste it when `/dnb-score` asks. Run `/dnb-score` with your review minutes and copy the row it prints into Playbook_Test_Log_v1.0.xlsx (Run A Tests).

For a past edition (a backtest), run `/dnb 2026-12-03`. For the demo, run `/dnb quick`.

## Article pulls
`/pull` asks for the topic, the time frame and the search terms. To test it against a pull you already delivered, put the delivered titles, one per line, in `runs/pulls/<slug>/delivered.txt` and run `/pull-score <slug>`.

The first test, worth doing before Dec. 11, is a rerun of the Nuveen / Schroders pull: Nov. 3–17, 2026, with the search terms Nuveen; TIAA; Nuveen Real Estate; Schroders; Schroders Capital; Schroders Wealth Management; Cazenove Capital. Score it against your 12 delivered articles. The four web-search runs found 0, 2, 0 and 1.

## Plan to Dec. 11

| Day | Do | For the paper |
|---|---|---|
| Fri Dec. 4 | Setup, self-test, preflight. Run `/dnb` for today (the issue pages still show the Dec. 4 issue) and score it against today's sent DNB. | First v3.0 run. Bullet 4 won't match, since it's read after the send. |
| Mon Dec. 7 | Second draft to the reviewer. `/dnb` at 7:30 am; time the review by part; score after the send. | v3.0 live run 1 |
| Tue Dec. 8 | The same, plus the Nuveen / Schroders pull rerun, scored with `/pull-score`. | Live run 2; pull test |
| Wed Dec. 9 | The same. Last day for any rule change, and log it if you make one. | Live run 3 |
| Thu Dec. 10 | The same. Rehearse the demo twice (DEMO_RUNBOOK.md) and update the slide's numbers if the pilot changed them. | Live run 4 |
| Fri Dec. 11 | `/dnb` at 7:30 am, which is also the demo's fallback. Final paper, presentation and live demo. | Live run 5 |

Report results by version: v2.3 (the test results), v3.0 (the Dec. 7 runs) and v3.2 (from Dec. 8, with reviewer feedback and the Dec. 7 decisions).

## If something goes wrong

| Symptom | Fix |
|---|---|
| No browser tools, or Chrome not connected | You're probably in Terminal `claude`. Start the session from the Claude desktop app's Code tab in the kit folder instead. If it's already there, quit and reopen Chrome, then say "continue" |
| Commands like `/dnb` don't appear | The session wasn't started in `~/Downloads/bbh-strategy-automation`. Start a new one there |
| `SIGN_IN_NEEDED` | Sign in to that site in the same Chrome window, then tell Claude to continue |
| `ISSUE_NOT_PUBLISHED` | Today's issue isn't up yet; wait, or run a past edition |
| Permission prompts for every command | Start the session in `~/Downloads/bbh-strategy-automation`, and trust the folder |
| The self-test fails | Don't run the DNB; send me the output |
| The run stops partway | Type "continue". The files so far are in `runs/<date>/`; running `/dnb` again starts clean and moves the earlier files into a `_superseded_` folder |

## What full production still needs from IT
- Claude Code and Claude in Chrome approved on a BBH machine, or BBH's own agent platform with a signed-in browser.
- Stored sign-ins for the four sites and Trading Economics, so a run doesn't depend on one person's browser.
- A scheduled 7:30 am run.
- A yes from IT that driving Chrome with a Chrome-control tool is fine while the Claude in Chrome extension is turned off for the organization.
