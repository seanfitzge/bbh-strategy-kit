---
name: dnb-score
description: Score a DNB run against the DNB that was sent, and produce the Test Log row (Run A Tests, columns A-P) plus the misses for the Fix Log. Use when the user types /dnb-score or asks to score or log a run.
argument-hint: "[YYYY-MM-DD] [review minutes]"
---

# /dnb-score

Arguments: `$ARGUMENTS` (an edition date and the review minutes, both optional).

1. Edition date: from the arguments, or today.
2. The sent DNB must be saved as `runs/<date>/sent.txt`: its text from "Industry-related headlines" to the last headline (the five bullets can be included). If the file isn't there, ask the user to paste the sent DNB into the chat, then write their text to that file exactly, without changing a character.
3. Review minutes: from the arguments, or ask once. If the user has them by part (reordering, links, titles, bullets 4–5, other), note them; use the total in the command.
4. Run `python3 tools/dnb.py score --date <date> --review-minutes <total>` (leave out `--review-minutes` if the user has none).
5. Reply with:
   - Capture, placement, precision and formatting, each with its counts.
   - Every MISSED and MOVED line, each with the playbook rule it points to, or "no rule yet". These are Fix Log candidates.
   - The Test Log row, columns A to P, ready to paste into Playbook_Test_Log_v1.0.xlsx (Run A Tests).
   - The review minutes by part, if given.
   - A reminder that bullet 4 figures match the sent DNB only if Run B read the pages at about the time the analyst did.
6. Then run `python3 tools/dnb.py results` and show its table: the pooled results across every scored run so far, with each run's playbook version.
