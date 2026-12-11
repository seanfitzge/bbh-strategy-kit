---
name: pull-score
description: Compare an article pull with the pull the analyst delivered, and produce the Pull Tests row for the Test Log. Use when the user types /pull-score or asks to score a pull.
argument-hint: "[slug]"
---

# /pull-score

Arguments: `$ARGUMENTS` (the pull's slug).

1. Slug: from the arguments. If none, list the folders in runs/pulls/ and ask which one.
2. The delivered pull must be saved as `runs/pulls/<slug>/delivered.txt`, one article per line (its title, or its title and link). If the file isn't there, ask the user to paste the delivered titles, then write them to that file exactly.
3. Run `python3 tools/pull.py score --slug <slug> --delivered runs/pulls/<slug>/delivered.txt`.
4. Reply with: found X of N; every MISSED, SEEN_BUT_LEFT_OUT (with the reason it was left out) and SEEN_BUT_COULDNT_OPEN line; the Pull Tests row, ready to paste into the Test Log; and for each miss, whether it points to search depth, page access or a scope rule.
