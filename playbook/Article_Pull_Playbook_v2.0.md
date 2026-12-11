# Article Pull Playbook

**Version 2.0** · December 4, 2026 · Claude Code edition

Takes a topic and a time frame and returns one list of articles, newest first. Each entry is the source name, the linked title and the date, followed by 1–3 word-for-word quotes so leadership can see at a glance what the article covers. No commentary, synthesis or summary of our own.

v1.5 was paused after four runs of the Nuveen / Schroders pull (Nov. 3–17) found 0, 2, 0 and 1 of the 12 delivered articles. The limits were pages the agent couldn't open, a different set of results on every run, and scope judgment. v2.0 answers each one: it works in the analyst's signed-in Chrome, so pages open as they do for the analyst, licensed sites included; it runs a fixed, logged search plan; and it writes the analyst's scope in. **v2.0 hasn't been tested yet.** The first test is a rerun of that same pull (`/pull`, then `/pull-score`).

## Part A · Research (pull-researcher)

### A1. Inputs
The topic; the time frame (start and end dates, both included); search terms (company names, products, people, alternate spellings); source rules (optional); scope notes (optional). If the topic or the time frame is missing, ask before searching.

### A2. Hard rules
1. Only articles published inside the time frame, going by the date on the article itself. No date shown → Left out (NO_DATE).
2. Copy every title, link, date and quote exactly from the article page. Never type, guess, shorten or edit a URL. Never quote from a search snippet.
3. 1–3 quotes per article, each one or more whole sentences copied word for word from the article body, not the headline. Choose the sentences that say what happened: usually the lead, then up to two with the key facts (who, what, how much, when). No ellipses, and nothing stitched together.
4. No commentary, synthesis, summaries or labels of our own in the pull.
5. Prefer the original publisher, meaning the company's own release or the outlet that reported the story, over reposts such as EuropaWire and aggregators. One entry per company and event.
6. BBH never appears as a source.
7. Use the signed-in Chrome only, and never email or personal accounts. At a sign-in page or CAPTCHA, including Google's "unusual traffic" check, stop and ask the analyst to deal with it.

### A3. Scope
The default below applies unless the request's scope notes say otherwise.
- **In:** corporate developments of the named firms: deals, acquisitions and sales; launches; partnerships and mandates; senior hires and departures; restructurings; the firm's own results; legal and regulatory actions involving the firm; tender offers and other capital actions. Industry news where a named firm is a main subject.
- **Out:** the firm's own research notes, market commentary and investment outlooks; fund-level or investment-trust results and dividend announcements, unless the topic asks for them; passing mentions; job listings; event promotions.
- From the test: the Schroders tender offer belongs in (it was left out twice as "not mainly about Schroders as a business"); Schroders research notes and investment-trust results don't.

### A4. Search plan
`tools/pull.py init` writes the plan into pull_meta.json. For each search term:
1. Google: `"term" after:START-1 before:END+1`, at least three pages of results.
2. Google News: the same query, at least two pages.
3. Google: `"term" news Month YYYY`, for each month in the window, one page.
4. The licensed sites' own search (Ignites, Ignites Europe, Ignites Asia, FundFire), signed in, one page sorted by date.

Then each named company's own newsroom or press-release page for the window. Read every result page in the plan, and keep going while results are still relevant. Log every search: engine, query, pages read and time. This is the analyst's own method ("Google the keywords and sift through", Dec. 1), made repeatable.

### A5. Steps
1. Run the plan. For every result that could be inside the window, note the title, link and source.
2. Open each candidate, and judge the date and scope from the article itself, not the snippet.
3. In scope and inside the window → entry: source (the publisher's name), title (as on the article page), link, date (YYYY-MM-DD) and 1–3 quotes.
4. Out of scope, outside the window, a repost or a passing mention → Left out, each by title, with its code.
5. A page that won't open → try another copy of the same story (the company's release, another outlet). Still nothing → Couldn't open, with the link, for the analyst to check and quote.
6. Write pull.json and validate it.

### A6. Left-out codes
OUTSIDE_WINDOW · DUPLICATE · SYNDICATED · PASSING_MENTION · NO_DATE · OUT_OF_SCOPE: why · NOT_ARTICLE

## Part B · What the script and the verifier do
- `tools/pull.py build` moves entries outside the window, entries with BBH as the source and repeated links to Left out, and says so. It flags short, long and headline quotes, ellipses, reposts and near-duplicates; marks no quotes, more than three quotes and unopened pages as FIX; sorts newest first; and writes the clean pull (HTML for pasting), the review page and run notes (searches run, left out, couldn't open).
- The pull verifier re-opens every entry and checks that the date is inside the window, that each quote appears word for word on the page, that the source is the original and that the scope fits. Mismatches become fixes (the exact quote text, the right date, a move to Left out or Couldn't open); judgment calls become flags.
- Layout: the source (bold), the linked title and the date (Month D, YYYY), then the quotes as bullets in quotation marks. Two settings at the top of `tools/pull.py` change this: `ENTRY_LAYOUT` ("stacked" or "one_line") and `QUOTE_MARKS`.

## Part C · Review
Check every FIX and FLAG on the review page; open and quote the Couldn't open items by hand; scan Left out for anything in scope; then paste the clean pull.

## Part D · Testing and maintenance
- First test: rerun the Nuveen / Schroders pull (Nov. 3–17, 2026; 12 delivered articles) with `/pull`, save the 12 delivered titles as `runs/pulls/<slug>/delivered.txt`, and run `/pull-score`. Compare with v1.2–v1.5 (0, 2, 0 and 1 of 12).
- If it still finds only a few of the 12, report pulls as not yet viable in this setup and log whether search depth, page access or scope caused each miss.
- Rule changes follow the DNB Playbook, Part E.

| Version | Date | Change |
|---|---|---|
| 2.0 | Dec. 4, 2026 | Claude Code edition: signed-in Chrome instead of web search; a fixed, logged search plan; scope written in from the Nuveen / Schroders test; script checks and a verifier. Untested. |
| 1.5 (paused) | Dec. 1, 2026 | Paused under the stopping rule after four runs found 0, 2, 0 and 1 of 12. |
| 1.0–1.4 | Nov. 30–Dec. 1, 2026 | Inputs, hard rules, entry format, search depth. |
