---
name: dnb
description: Make DNB Draft 1 (headlines plus bullets 4-5) for today's edition or a past one, through the signed-in Chrome browser, then build, check, verify and fix it. Use when the user types /dnb or asks to run, make or draft the DNB.
argument-hint: "[YYYY-MM-DD] [quick]"
---

# /dnb: DNB Draft 1, start to finish

Arguments: `$ARGUMENTS`
- nothing → today's edition
- a date such as 2026-12-03 → that past edition (a backtest)
- the word `quick` → demo mode: the verifier opens 5 links instead of every link

Do the steps in order. Never send anything. Until the final summary, tell the user one short line per step.

## Step 0 · Start
1. Run `python3 tools/dnb.py init <date or today>`, adding `--quick` if the arguments include `quick`. Use the date from the arguments if there is one.
   - If it refuses a weekend date, stop and tell the user.
   - Keep EDITION_DATE, DATE_LINE, RUN_DIR and PAST_EDITION from its output.
2. Check that this session has a tool that drives the user's own signed-in Chrome (Claude in Chrome, or another Chrome-control tool) by listing Chrome's tabs or opening a new tab. If there's none, stop and tell the user: "No Chrome tool in this session. Start Claude Code from this folder the way the preflight ran (with `claude --chrome` if the Claude in Chrome extension is allowed)."

## Step 1 · Bullets 4–5 (Run B)
Skip this step for a past edition: Trading Economics shows today's prices, so bullets 4–5 stay `<>`. Tell the user so.

Otherwise use the **dnb-markets** subagent, in the foreground, and wait for its report. Its task, with the values filled in:

> Edition date: EDITION_DATE (DATE_LINE). Run folder: RUN_DIR.
> Read playbook/DNB_Playbook_v3.2.md Part B, then follow your instructions. Write RUN_DIR/run_b.json, run `python3 tools/dnb.py validate --date EDITION_DATE --part b` until it prints OK, and report.

- `SIGN_IN_NEEDED`: ask the user to sign in in Chrome, then run the subagent again.
- It fails twice, or says it has no browser tools: do Run B yourself in this conversation, by reading `.claude/agents/dnb-markets.md` and following it exactly.

## Step 2 · Headlines (Run A)
Use the **dnb-headlines** subagent, in the foreground, and wait for its report. Its task:

> Edition date: EDITION_DATE (DATE_LINE). Run folder: RUN_DIR. Past edition: PAST_EDITION.
> Issue pages, in this order: Ignites https://www.ignites.com/issue/ · Ignites Europe https://www.igniteseurope.com/issue/ · Ignites Asia https://www.ignitesasia.com/issue · FundFire https://www.fundfire.com/issue
> (Past edition only: open the DATE_LINE issue on each site through its Select Issue menu, and record that issue's own link.)
> Read playbook/DNB_Playbook_v3.2.md Part A, then follow your instructions. Write RUN_DIR/run_a.json, run `python3 tools/dnb.py validate --date EDITION_DATE --part a` until it prints OK, and report.

- `ISSUE_NOT_PUBLISHED`: stop and tell the user today's issue isn't up yet.
- `SIGN_IN_NEEDED`: ask the user to sign in in Chrome, then run the subagent again.
- It fails twice, or says it has no browser tools: do Run A yourself in this conversation, by reading `.claude/agents/dnb-headlines.md` and following it exactly.

## Step 3 · Build
Run `python3 tools/dnb.py build --date EDITION_DATE`. If it reports a BLOCKER, stop and report it. FIX items are normal at this point; steps 4 and 5 deal with them.

## Step 4 · Verify
Use the **dnb-verifier** subagent, in the foreground, and wait for its report. Its task:

> Edition date: EDITION_DATE. Run folder: RUN_DIR. Mode: full (or quick if this run is quick). Pass: 1. Past edition: PAST_EDITION (if yes, skip check G). Write RUN_DIR/verification.json.
> Read playbook/DNB_Playbook_v3.2.md (Parts A, B and C), then follow your instructions.

## Step 5 · Fix loop (two rounds at most)
1. If verification.json lists fixes: run `python3 tools/dnb.py apply-fixes --date EDITION_DATE`, then `python3 tools/dnb.py build --date EDITION_DATE`.
2. Then use **dnb-verifier** again in recheck mode, for only the item ids the fixes changed: Pass 2, writing RUN_DIR/verification_2.json.
3. If verification_2.json lists fixes: run `python3 tools/dnb.py apply-fixes --date EDITION_DATE --file verification_2.json`, then build again. Stop there: no third round.

Don't edit run_a.json or run_b.json by hand. A fix that apply-fixes refuses stays on the review page for the analyst.

## Step 6 · Finish
1. Run `python3 tools/dnb.py finalize --date EDITION_DATE`.
2. Run `open RUN_DIR/REVIEW_EDITION_DATE.html`.
3. Reply with this summary and nothing else:
   - Draft 1 for DATE_LINE: stories drafted, by subsection; items left out, by reason; every issue-page item accounted for (yes or no).
   - Bullets 4–5: the read time, and the calendar events (or why they're `<>`).
   - Checks: blockers, fixes still open, flags for the reviewer.
   - Run time, start to finish.
   - The review page and the clean Draft 1 file.
   - Any rule change you'd suggest, with its evidence (don't make it).
