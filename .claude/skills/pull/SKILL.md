---
name: pull
description: Run a topic article pull - search, open and quote articles within a time frame through the signed-in Chrome, then build, check, verify and fix it. Use when the user types /pull or asks for an article pull.
argument-hint: "[topic; start YYYY-MM-DD; end YYYY-MM-DD; search terms]"
---

# /pull: an article pull, start to finish

Arguments: `$ARGUMENTS`

1. Get the request: the topic, the start and end dates (both included), the search terms (company names, products, people, alternate spellings), and any source rules or scope notes. Take what the arguments give and ask once for anything missing. Make a short slug, lowercase with hyphens, such as `nuveen-schroders-nov`.
2. Run `python3 tools/pull.py init --slug <slug> --topic "<topic>" --start <start> --end <end> --terms "<term 1>; <term 2>"`, adding `--sources "<rules>"` and `--scope "<notes>"` if given.
3. Check that this session has a tool that drives the user's own Chrome by listing its tabs. If there's none, tell the user to start Claude Code with a Chrome tool, and stop.
4. Use the **pull-researcher** subagent, in the foreground, and wait for its report. Its task:
   > Pull folder: runs/pulls/<slug>. Read playbook/Article_Pull_Playbook_v2.0.md Part A and runs/pulls/<slug>/pull_meta.json, then follow your instructions. Write runs/pulls/<slug>/pull.json, run `python3 tools/pull.py validate --slug <slug>` until it prints OK, and report.
   - `SIGN_IN_NEEDED` or `CAPTCHA`: ask the user to deal with it in Chrome, then run the subagent again.
5. Run `python3 tools/pull.py build --slug <slug>`.
6. Use the **pull-verifier** subagent, in the foreground, and wait. Its task:
   > Pull folder: runs/pulls/<slug>. Write runs/pulls/<slug>/pull_verification.json. Read playbook/Article_Pull_Playbook_v2.0.md, then follow your instructions.
7. If it lists fixes: run `python3 tools/pull.py apply-fixes --slug <slug>`, then build again. One round only.
8. Run `open runs/pulls/<slug>/REVIEW_pull_<slug>.html`, then reply: the entries (newest first, with source and date), left out by reason, the couldn't-open list (for the analyst to check by hand), open checks, and the run time. No commentary on the articles themselves.
