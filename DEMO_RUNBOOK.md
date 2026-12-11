# Live demo runbook · Friday, Dec. 11, 2026

The goal: while you present the one slide, Claude Code makes today's DNB Draft 1 live, and you show the finished review page and the clean draft.

All timings here are estimates. Time both rehearsals on Dec. 10 and adjust.

## The day before (Dec. 10)
1. Rehearse twice, end to end, with the setup you'll have in the room (projector or screen share). Time `/dnb quick` from Enter until the review page opens.
2. Choose the mode: `/dnb quick` (the verifier opens 5 links) unless rehearsal shows the full run fits your slot.
3. Practise the talk track below until you can give it without notes.

## The morning (Dec. 11)
- At 7:30 am, run `/dnb` as usual. It's the real Draft 1 and also the demo's fallback.
- Straight after it finishes, copy it somewhere the demo run can't touch, since starting a new run for the same date moves the earlier files aside:
  `cp -R ~/Downloads/bbh-strategy-automation/runs/2026-12-11 ~/Desktop/DNB-morning-2026-12-11`

## 30 minutes before
1. Screen: close every Chrome tab except one blank tab; quit Mail, Outlook, Teams and Messages; turn on Do Not Disturb.
2. Claude desktop app: zoom in (Cmd and +) until the session text reads from the back of the room, on the left half of the screen, with Chrome on the right half.
3. In the Claude desktop app's Code tab, start a new session with `~/Downloads/bbh-strategy-automation` as its folder. (Terminal `claude` can't reach Chrome while the Claude in Chrome extension is turned off.)
4. Run `/dnb-preflight` and wait for "Ready for /dnb: YES". Approve the Chrome tool for this project if asked. Keep this session open.
5. Open the slide in PowerPoint (Presenter View), and open `~/Desktop/DNB-morning-2026-12-11/REVIEW_2026-12-11.html` in a Chrome tab behind the blank one.
6. Type `/dnb quick` into Claude Code, but don't press Enter yet.

## On stage (about 10 minutes; fit it to your slot)

| Time | You do | You say, in brief |
|---|---|---|
| 0:00 | Slide up | "My project asked whether AI agents, following a written playbook, could prepare the first draft of the DNB from our licensed sources. I'll start one now, live." |
| 0:30 | Switch to Claude and press Enter | "It starts with Trading Economics for bullets 4 and 5, then reads today's Ignites, Ignites Europe, Ignites Asia and FundFire issues through my signed-in browser." |
| 1:00 | Back to the slide while it runs | Walk the slide: what we built, what testing shows, what it will do, next steps. About 4 minutes. |
| 5:00 | Glance at Claude | "A fixed script is now sorting and formatting the draft. Then a second agent re-reads every source to check the first one's work." |
| 6:00 | If it's done, the review page has opened on its own. If not, switch to the morning run's review page | "This is what I review. Every story on the four issue pages is either in the draft or on the left-out list with its reason, and the flags point me to the calls that need judgment." |
| 7:30 | Open the clean Draft 1, press Cmd+A and Cmd+C, and paste into a new Outlook message. Don't send it | "It's ready to paste into the email, with the links intact. Bullets 1–3 are still ours." |
| 8:30 | Back to the slide's next steps | "To run every morning without me, it needs IT sign-off for the Chrome tool and stored sign-ins, a scheduled run, and a two-week pilot to measure the review time." |
| 9:00 | Questions | If the live run finishes during questions, open its review page: "And here's the one we just started." |

## If something goes wrong

| Problem | Do this |
|---|---|
| A site asks you to sign in | Sign in in that Chrome window and tell Claude "continue". Meanwhile, show the morning run. |
| An "allow this site" prompt appears | Allow it for the session and carry on. |
| Chrome disconnects | Quit and reopen Chrome, then type "continue". If it hasn't recovered in 30 seconds, show the morning run. |
| The run is slow | Keep presenting, show the morning run, and open the live one at the end. |
| Anything else | "Here's this morning's run, made the same way at 7:30" (the Desktop copy). |

## Likely questions, with honest answers
- **Does it save time?** "Early signs say yes, but it isn't proven. On Dec. 1 my review took about 20 minutes, the same as drafting by hand. On Dec. 7, with the final version, it took 15, so about 5 minutes a day, or roughly 20 hours a year. That's one timed review; the pilot measures it properly." Update this with the Dec. 8–10 numbers.
- **How accurate is it?** "The final version found all 15 stories leadership ran from these sources, across Dec. 7 live and three past editions, and put 13 of the 15 in the right subsection. Earlier versions, on editions they had never seen, found 92% and placed 67%. It drafts far more than runs (15 of 118 items ran), so my review is mostly cutting, which is why the flags and my review stay."
- **Is it allowed to read the licensed sites?** "It reads them through my own signed-in access: the same pages I read."
- **Could it send something by mistake?** "No. It's set up never to send or open email and never to type a password, and everything comes to me first."
- **What if a site changes its layout?** "The agent reads the page the way a person does, and the verifier counts every item on the page independently, so a missed story shows up as a count mismatch."
- **What would production need?** "IT approval for the tool on a BBH machine, including the Chrome-control tool while the Claude in Chrome extension is off, stored sign-ins and a scheduled 7:30 run."
- **And article pulls?** "The browser fixes what stopped the earlier version: pages it couldn't open." Add the result of the Dec. 8 rerun.
