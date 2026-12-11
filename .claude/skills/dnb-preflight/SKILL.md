---
name: dnb-preflight
description: Check everything a DNB run needs - Python, the kit self-test, the Chrome connection, sign-ins and today's issue dates on Ignites, Ignites Europe, Ignites Asia and FundFire, and Trading Economics - and approve each site for this session. Use when the user types /dnb-preflight or asks to check the setup before a run or the demo.
---

# /dnb-preflight

Do these in order, change no files, and finish with one table.

1. Run `python3 --version`. It must be 3.8 or later.
2. Run `python3 tools/selftest.py`. It must print SELFTEST PASSED.
3. List Chrome's tabs with the tool this session has that drives the user's own Chrome (Claude in Chrome, or another Chrome-control tool), and say which tool it is. If there's none, tell the user to start Claude Code with a Chrome tool (`claude --chrome` if the extension is allowed), then stop.
4. Open each page below in a new tab, one at a time. When Claude Code asks permission for a site or a browser tool, ask the user to approve it for this session or this project.
   - Ignites: https://www.ignites.com/issue/
   - Ignites Europe: https://www.igniteseurope.com/issue/
   - Ignites Asia: https://www.ignitesasia.com/issue
   - FundFire: https://www.fundfire.com/issue
   - Trading Economics: https://tradingeconomics.com/united-states/stock-market
   - Trading Economics calendar: https://tradingeconomics.com/united-states/calendar
   For each, note: signed in (no login wall or paywall); the issue date shown (issue pages); and the first headline to show the page reads. On the Trading Economics page, look for the Stats sentence the way step 2 of `.claude/agents/dnb-markets.md` describes, and report "Stats sentence found" or "live quote only".
5. Reply with this table and one line after it:

| Check | Result |
|---|---|
| Python | version |
| Self-test | PASSED, or FAILED with the count |
| Chrome connection | OK, or not connected |
| Ignites | signed in · issue date · first headline |
| Ignites Europe | … |
| Ignites Asia | … |
| FundFire | … |
| Trading Economics | page reads · Stats sentence found, or live quote only |
| Calendar | page reads · time zone shown |
| Ready for /dnb | YES, or NO with what to fix |

The line after it: "Keep this Claude Code session open for /dnb, so the site approvals carry over."

Never open email or any personal account, and never type a password.
