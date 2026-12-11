# Reviewer Checklist

**Version 3.2** · December 7, 2026 · for DNB Draft 1 and article pulls made with the Claude Code kit

Work from the review page (`runs/YYYY-MM-DD/REVIEW_YYYY-MM-DD.html`), which puts every check next to the story it concerns. Time each part for the Test Log; the five parts match the split used since Dec. 1.

## DNB Draft 1

### First (stop if any fails)
- [ ] No BLOCKER on the review page: every issue date is the edition date, and all four sources were signed in.
- [ ] "Issue-page items read" equals stories drafted plus items left out.

### Bullets 4–5 · time it as "Bullets 4–5"
- [ ] Each bullet 4 figure matches the Trading Economics sentence shown with it, and the read time is close to the send time.
- [ ] Bullet 5 lists every topic-list release on today's US calendar, at the right ET time, and nothing from another day.
- [ ] If bullets 1–3 cover a release's figures, drop that release from bullet 5.

### Placement and the left-out list · time it as "Other"
- [ ] Every EXCLUSION_CHECK flag: should this story run? Wrongful exclusions caused every capture miss in testing.
- [ ] Scan the rest of the left-out list once.
- [ ] Every FLAG next to a story: TB1 regulators, TB3 digital assets, TB6 competitors, TB7 outages, TB8 AI, LO8 tax, country scope, AI warnings, REPEAT, SERVICING.
- [ ] Competitors (v3.2): Northern Trust, SGSS, State Street, BNY, BNP Paribas, HSBC, JP Morgan, US Bank, Citi and CACEIS. Only the banks' asset servicing news goes to BBH Competitors. Fund accounting and transfer agency go to Asset Servicing. SS&C isn't a competitor: Asset Servicing.

### Titles · time it as "Titles"
- [ ] The AUTO notes (the script's title changes) look right.
- [ ] TITLE_CASE flags: sentence case, with proper nouns and acronyms in capitals.

### Order · time it as "Reordering"
- [ ] The script sorted each subsection. Check only that single-firm stories aren't General and that each story's market is the story's market, since the sort follows both.

### Links · time it as "Links"
- [ ] Full runs: the verifier opened every link, so open only the ones it flagged. Quick runs: click each title.

### Paste
- [ ] Open the clean Draft 1, select all, copy and paste into the Outlook draft. Check the date line, the headings and that the links open.
- [ ] Nothing else goes in the email: the run notes and the review page stay out.

### After the DNB goes out
- [ ] Save the sent DNB as `runs/YYYY-MM-DD/sent.txt` (from "Industry-related headlines" to the last headline). It also feeds tomorrow's repeat check.
- [ ] Run `/dnb-score` with your total review minutes. Paste the row into the Test Log (Run A Tests) and log each miss or move in the Fix Log.

## Article pulls
- [ ] Every entry is inside the time frame and in scope.
- [ ] Every quote is the article's own words (the verifier checked them on the page), 1–3 per entry.
- [ ] Sources are the original publishers, and BBH never appears.
- [ ] Couldn't open items: open, check and quote them by hand, or leave them out.
- [ ] Left out: anything in scope that should be in?
- [ ] Newest first; source, linked title, date, then quotes.

## Timing sheet

| Date | Reordering | Links | Titles | Bullets 4–5 | Other | Total |
|---|---|---|---|---|---|---|
| | | | | | | |
