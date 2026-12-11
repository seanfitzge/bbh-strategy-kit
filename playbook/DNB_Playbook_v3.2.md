# DNB Draft 1 Playbook

**Version 3.2** · December 7, 2026 · Claude Code edition

Prepared by the analyst, Strategic Planning Group, Investor Services.

v3.2 is the production version. It keeps every v2.3 rule (v2.3 stays frozen as the version behind the reported test results), adds the fixes held back during testing, and moves the rules a fixed script can apply out of the agents' instructions and into `tools/dnb.py`. v3.1 adds reviewer feedback: five more firms on the BBH Competitors list, and fund accounting and transfer agency under Asset Servicing. v3.2 adds the analyst's Dec. 7 decisions: SS&C isn't a competitor, "Paid Post" items are skipped, and house style writes JP Morgan and Rmb 36 billion. Claude Code has no instruction-length limit, so the rules no longer have to fit in 8,000 characters.

## How the pieces fit

| Step | Who | What | Part |
|---|---|---|---|
| 1 | Run B agent (`dnb-markets`) | Copies the bullet 4 figures and bullet 5 events from Trading Economics | B |
| 2 | Run A agent (`dnb-headlines`) | Lists every item on the four issue pages and records each decision | A |
| 3 | `tools/dnb.py build` | Writes titles, order, layout and bullets 4–5 by fixed rules, and runs every check | C |
| 4 | Verifier (`dnb-verifier`) | Re-reads the sources with fresh eyes and lists fixes and flags | C5 |
| 5 | `tools/dnb.py apply-fixes`, then build again | Applies the verifier's fixes; two rounds at most | C5 |
| 6 | Analyst | Reviews on the review page and pastes the clean Draft 1 into Outlook | D |

`/dnb` runs steps 1–5 in order. Draft 1 is the email the team sends senior leadership for review each weekday: five bullets (the team writes 1–3; Run B prepares 4–5) and the industry headlines in ten subsections. Senior management adds stories from other sources after Draft 1; those aren't this playbook's job.

---

## Part A · Headlines (Run A)

### A1. Hard rules
1. Use only the edition date's issue of the four sources, through the analyst's signed-in Chrome. No web search, and never email or any personal account.
2. Collect nothing until the issue page shows the edition date. Today's edition: if the page shows another date, stop; the issue isn't out yet. Past edition: use the site's Select Issue menu and record that issue's own link.
3. Copy every title and link from the issue page exactly as shown. You don't need to open the articles. Never type, guess, shorten or edit a link.
4. If you can't sign in or open an issue page, stop and say so. Never ask for or use a password typed in chat, and never fill a gap with your own words.
5. Account for every item on each issue page: it is either drafted or left out with a reason code.
6. When in doubt, draft it. Every capture miss in testing was a story the agent saw and then wrongly left out.

### A2. Sources

| Source order | Source | Issue page |
|---|---|---|
| 1 | Ignites | https://www.ignites.com/issue/ |
| 2 | Ignites Europe | https://www.igniteseurope.com/issue/ |
| 3 | Ignites Asia | https://www.ignitesasia.com/issue |
| 4 | FundFire | https://www.fundfire.com/issue |

- Collect only items in the issue itself. Ignore the Latest, Most read and Trending panels, navigation, ads and footers.
- FT.com items listed on an issue page count like any other story (analyst, Dec. 1). Record them under the issue page's publication.
- Skip items labeled Partner Content, Paid Post, From FundFire Alts, The Exchange or In Case You Missed It, in any capitalization. Never skip a video.

### A3. Deciding each item, in this order
1. Skip label → `skip_label`, reason `SKIP: <label>`.
2. Repeat (A5) → `duplicate`, reason `DUP: same company and event as <id>`.
3. Leave out (A4) → `leave_out`, reason `LO1` to `LO8` plus a few words.
4. Country scope (A7) → `out_of_scope`, reason `OS: <market>`.
5. Not news, such as polls, notices and event listings → `not_news`, reason `NN: <what>`.
6. Everything else → `draft`, with its subsection, title, scope and market.

Region decides order, never inclusion. Leave nothing out for any other reason.

### A4. Leave out
Only these. Each one's code goes in the reason.

| Code | Leave out | Not a leave-out (from the sent DNBs) |
|---|---|---|
| LO1 | Exchange trading hours and market operations | |
| LO2 | Pure private equity deals and sports investments | |
| LO3 | Election and political-outlook stories | An economic or industry outlook |
| LO4 | Stories only about wealth management or private banking | An asset manager's products or distribution, including through wealth channels: Wellington's alts distribution with Vanguard and Blackstone ran (Nov. 19); AllianceBernstein's active ETFs, HSBC's fund review and Apollo/Victory were wrongly dropped (Nov. 17) |
| LO5 | A firm's perks, clubs or offerings for its own clients | A firm's policy positions or wish lists, such as Vanguard's Secure 3.0 wish list (Nov. 17) |
| LO6 | A single hedge fund's strategy or performance | |
| LO7 | Shareholder votes at a single company | |
| LO8 | Tax stories (strategies, products and policy), judged by the headline | A new tax rule's cost to asset managers or servicers (the custody-fee story ran under Regulatory, Nov. 30); a headline that doesn't mention tax (Boutique, Nov. 12) |

Not leave-outs either: hires and personnel moves (the Janus Henderson alts hire, Nov. 18), lawsuits, and opinion or commentary (placed like news).

### A5. Repeats
- The same company and event is one story, even under different headlines. Keep the first copy in source order (Ignites, Ignites Europe, Ignites Asia, FundFire) and mark the others `duplicate`, with `duplicate_of` set to the kept copy's id. One sighting to watch: on Nov. 16 the sent DNB used the Ignites Asia copy's headline for the outage story.
- Repeats of a past DNB: the agent can't see the sent DNBs, so it never removes a story for this. The script flags possible repeats against the sent DNBs saved as `runs/<date>/sent.txt`; the reviewer decides.

### A6. Subsections and tie-breaks
Use exactly these ten headings, in this order, and no others.

| Subsection | What goes here |
|---|---|
| Asset Management | Asset managers' business: launches, products, flows, deals; outages and cyberattacks hitting asset managers (TB7) |
| BBH Competitors | Only Northern Trust, SGSS, State Street, BNY, BNP Paribas, HSBC, JP Morgan, US Bank, Citi and CACEIS: their asset servicing news, deals and mandates. SS&C is not a competitor: its news goes to Asset Servicing (decided Dec. 7) |
| Asset Servicing | Custody, fund administration, fund accounting, transfer agency, market infrastructure; digital asset custody |
| Asset Owners | Pension funds, sovereign wealth funds, endowments, foundations |
| Banking | Banks and the banking industry |
| Insurance | Insurers and insurance investing |
| Technology | Technology and AI in financial services, including AI adoption at asset managers (TB8) |
| Digital Assets | Tokenization, crypto, stablecoins, DLT |
| Macroeconomics/Markets | The economy, markets and central banks; never single-firm news |
| Regulatory | Rules, guidance and enforcement from regulators; new laws |

Tie-breaks. Record the number in `tie_break` when one decides the placement.
- **TB1** Regulators' rules, guidance and enforcement, their officials' public comments, and new laws or tax regimes go to Regulatory, even when the story is about cost to firms or digital assets. A regulator's market-structure change counts (Hong Kong's T+1 move ran under Regulatory, Nov. 16), and so does legislation ("House tees up CITs in 403(b)s one more time"). A government minister isn't a regulator (the Singapore minister's AI comments, Nov. 18).
- **TB2** A regulator's approval of a deal stays with the deal's subsection.
- **TB3** Crypto, tokenization and DLT go to Digital Assets, even for one firm, including pilots and tokenized fund launches (WisdomTree's tokenized funds in Singapore, Nov. 19). Digital asset custody counts as custody.
- **TB4** A competitor's technology news goes to Technology.
- **TB5** A pilot by several firms goes to its topic, even when a competitor takes part.
- **TB6** A competitor's deal or mandate goes to BBH Competitors, even when the headline doesn't name the business (State Street and Emirates NBD, Nov. 18). Fund news from its asset management arm, such as an ETF fee cut, goes to Asset Management. For the listed banks with other large businesses (HSBC, JP Morgan, US Bank, Citi and BNP Paribas), only news about their custody, securities services or fund services goes to BBH Competitors; their other banking news goes to Banking, and their asset management arms' news to Asset Management. The sent DNBs fit this: "Fireside Friday: JP Morgan discusses asset servicing in Australia" ran under BBH Competitors (Nov. 13), and "JP Morgan: Don't expect a dual-shares boom yet" under Asset Management (Nov. 6).
- **TB7** Outages and cyberattacks hitting asset managers go to Asset Management (the Mirae breaches, Nov. 12; the Microsoft outage, Nov. 16).
- **TB8** AI adoption, use and guardrails at asset managers go to Technology (the AI-adoption ranking, Nov. 19; "Firms embrace AI, but back offices remain manual: Report", Nov. 20; "Consultants press managers to outline AI guardrails on DDQs", Nov. 13).

No rule yet: AI warnings from regulators, standard setters and trade bodies have run both ways (the FSB's and a Luxembourg trade body's under Regulatory, Nov. 19; Singapore MAS's under Technology, Nov. 20). Place them by TB1 and add the flag "AI warning: placement varies".

### A7. Country scope
Country scope covers stories about one country or one organization, judged by the headline's subject. A story about asset managers in general is General and in scope, even when it names a firm or country outside these lists ("Asset managers 'prime targets' for hackers after Mirae breaches").
- **Asia:** country and organization stories, regulators included, count only for Japan, China, Singapore, Hong Kong and Asia/APAC overall. Out: Korea, Taiwan, India, Australia, Indonesia, Thailand, Malaysia, the Philippines, Vietnam, and the Middle East, such as the UAE.
- **Europe/UK:** a story about one company, fund or regulator counts from any European country (BaFin, a Swedish pension platform, Vanguard in Spain, Ninety One, Copenhagen Infrastructure). Stories about a country itself count only for the UK, Ireland, Luxembourg and Europe overall.
- **US/Canada:** everything is in scope.
- **LATAM:** country stories count only for Chile, Mexico, Peru and Colombia, and only on their pensions.
- An organization story from an in-scope market stays in scope when a partner is elsewhere (Paragon and its Thai partner, Nov. 12).
- A competitor's deal counts wherever it happens (State Street and Emirates NBD ran under BBH Competitors, Nov. 18).

### A8. Title rules
1. Start from the publication's headline and change only what these rules require. Never add or drop a word, hyphen, colon or other punctuation: "consequences', says" stays as published (Nov. 20). Never spell out a numeral: "2 mutual funds" stays.
2. Sentence case: lowercase every letter except proper nouns (Broadcom, CalPERS), acronyms (ELTIF, ETF, SMA, PE, UCITS) and the first word. Capitalize the first word after a colon or semicolon (": Reports"). Write regulators' and products' acronyms in capitals even when the publication doesn't (ESMA, not Esma; FINRA, not Finra). Don't capitalize a common word ("megatrade").
3. No periods in abbreviations or initials: US, UK, 8am, JP Morgan (not J.P. Morgan).
4. American spelling, inside quotes too: capitalize, defenses, center, tokenized, prioritize, luster.
5. Write out amounts: "US$5B" → "$5 billion", "€160mn" → "€160 million", "£5mn" → "£5 million", "Rmb15tn" → "Rmb 15 trillion", "US$130 billion" → "$130 billion". A currency written as letters takes a space (Rmb 36 billion, CHF 2 billion); a symbol doesn't ($5 billion, €160 million).
6. Start opinion pieces with "Opinion: " and videos with "Video: ". Keep a colon tag the publication uses, such as ": Survey" or ": Reports". Add " (Report)" when the link goes to a report.
7. Don't add or clarify names. The team once wrote "Deutsche AM" for "Deutsche" (Nov. 13); that's the reviewer's call.

The agent decides rule 2. The script applies rules 3 to 6, enforces rule 1 (if the agent changed anything else, the script puts back the publication's wording and says so), and flags a headline that looks like Title Case.

### A9. Order
The script sorts. The agent gives two judgments for each drafted item:
- **scope:** `industry` (asset management or a category as a whole), `region` (a region's markets as a whole), `country` (one country's market or policy), or `organization` (one company, fund, regulator or authority).
- **market:** the market the story is about, not where the firm is based: Global, Asia, Europe/UK, US/Canada or LATAM. "BlackRock plans UK pension 'superfund' launch" and "Franklin Templeton launches ETF duo for German retirement product" are Europe/UK (the Dec. 3 run keyed both US). A single-firm story is never General (on Nov. 30, Guggenheim, Roundhill, PGIM and Boston Common were keyed General). When the headline names no market, use the publication's home market: Ignites and FundFire US/Canada, Ignites Europe Europe/UK, Ignites Asia Asia (set in v3.0, where no rule was given).

The script turns these into the order key, group.region.type:
- Group: 1 General, 2 Regional, 3 Opinion, 4 Video.
- Region, east to west: 1 Global, 2 Asia, 3 Europe/UK, 4 US/Canada, 5 LATAM; 0 for General, and for industry-wide opinion and video.
- Type: 1 regional macro, 2 country, 3 one organization; 0 for General, Opinion and Video.

Each subsection runs in key order. Within a key, country stories run east to west (US states A–Z); everything else runs A–Z by title, with $ and numbers first. Examples: 1.0.0 General; 2.2.3 Asia organization; 4.4.0 US/Canada video. The Nov. 19 sent DNB follows this order: the two China stories A–Z, then Europe, then US in Asset Management, and the FSB before Luxembourg in Regulatory.

### A10. What Run A writes: run_a.json
One object with `sources` (the four issue pages, in source order) and `items` (every issue-page item, in page order). The full example is in `.claude/agents/dnb-headlines.md`; `python3 tools/dnb.py validate --part a` checks the file.

| Field | Values |
|---|---|
| id | IG-01, IE-01, IA-01, FF-01 … (source prefix and page position) |
| status | draft · skip_label · duplicate · leave_out · out_of_scope · not_news |
| reason | Required unless drafted: SKIP:, DUP:, LO1–LO8, OS:, NN: |
| kind | news · opinion · video |
| subsection | One of the ten headings, exactly (drafted items) |
| tie_break | TB1–TB8, or empty |
| scope, market | As in A9 (drafted items) |
| country, us_state | For country-scope stories |
| title | The publication's headline with only the rule changes (A8) |
| is_report | true when the link goes to a report |
| flags | Anything headline-only or uncertain, for the reviewer |

---

## Part B · Bullets 4–5 (Run B)

### B1. Hard rules
1. Use only the six Trading Economics pages in B2, opened directly in the signed-in Chrome. Never search.
2. Copy every sentence, figure, time and link exactly. The agent never rounds, converts or writes the bullet; the script does.
3. If a figure or event can't be found or checked, mark it unavailable and say why in `gaps`. Bullet 4 shows `<>` in its place.
4. Note the ET time each page was read. Run at the team's usual time (7:30–8:00 am ET), so the figures match what the analyst would see.
5. Past editions: bullet 4 can't be backtested, because the pages show today's prices, so `/dnb` skips Run B for a past date.

### B2. Pages

| Item | Page |
|---|---|
| US stock futures | https://tradingeconomics.com/united-states/stock-market |
| Treasury yields | https://tradingeconomics.com/united-states/government-bond-yield |
| Dollar index | https://tradingeconomics.com/united-states/currency |
| Crude oil | https://tradingeconomics.com/commodity/crude-oil |
| Gold | https://tradingeconomics.com/commodity/gold |
| US calendar | https://tradingeconomics.com/united-states/calendar |

### B3. What to copy for bullet 4
- Each page's **Stats sentence**: the one-line statistics sentence, such as "…fell to 7315 points on December 3, 2026, losing 1.16% from the previous session." Use it rather than the live quote at the top of the page, which can be newer (on Dec. 3, three pages' live quotes differed from their Stats sentences).
- From the Stats sentence: the change, signed (negative for a fall), and the level, as shown. For yields the change is in percentage points (pp).
- Crude oil only: the first sentence of Trading Economics' summary paragraph, and the words that follow the price figure in it, word for word (", retreating after a two-session rally…" or " as prices are pressured by…"). No other instrument carries a clause.
- No Stats sentence on a page, even in its Stats tab or the page's full text: copy the price line at the top of the page instead, word for word, marked `"source": "live quote"`. The script writes the bullet from it and the review page flags it, because the live quote can differ from the 8:00 am figure (Dec. 7 preflight).

### B4. How the script writes bullet 4
From the Nov. 18 figures, the script writes the Nov. 18 sent DNB's bullet 4 word for word:

"US stock futures (update) gained 0.21% on Wednesday and Treasury yields (update) held steady at 5.12%. The dollar index (update) rose 0.3% to $103.79. Crude oil (update) fell 0.98% to $85.14 a barrel as prices are pressured by the recovery in Middle Eastern supply. Gold (update) dropped 1.95% to $3,773.11 an ounce."

- The instruments run in this order: US stock futures, Treasury yields, the dollar index, crude oil, gold. Each "(update)" links to that instrument's page.
- Direction words: up = gained, rose, increased, climbed, jumped; down = fell, dropped, dipped, decreased, declined. The script uses each word once per bullet, in that order. A move of 0.01 or less is "held steady".
- The edition's weekday follows the futures move ("on Wednesday").
- Yields give the move in basis points (0.02 pp is two basis points; one to nine in words, 10 or more in figures), then the level. One basis point or less reads "held steady at" the level.
- Levels are rounded to two decimals. Units: yields in %, the dollar index "$…" (house style, as in the Nov. 18 sent DNB's "$103.79"), crude "$… a barrel", gold "$… an ounce".

### B5. Bullet 5
- US calendar only, and only events dated the edition date. Check the time zone the calendar shows; convert to ET only if it isn't ET, and say so.
- Topic list. Write each name exactly as shown. "(update)" links to the page given, or, where none is given, to the event's link in the calendar.

| Topic (in topic-list order) | Link |
|---|---|
| US 3-month bill auction | from the calendar |
| 6-month bill auction | from the calendar |
| ISM services PMI | https://tradingeconomics.com/united-states/non-manufacturing-pmi |
| EIA crude oil stocks change | https://tradingeconomics.com/united-states/crude-oil-stocks-change |
| EIA crude oil imports change | https://tradingeconomics.com/united-states/crude-oil-imports |
| ADP employment change | from the calendar |
| API crude oil stock change | https://tradingeconomics.com/united-states/api-crude-oil-stock-change |
| Initial jobless claims | https://tradingeconomics.com/united-states/jobless-claims |
| ISM manufacturing PMI | https://tradingeconomics.com/united-states/business-confidence |
| JOLTS job openings | from the calendar |
| Personal income | from the calendar |
| Personal spending | from the calendar |

- The script writes one sentence per release time, in time order. Events at the same time share one sentence, joined by "and", in topic-list order. Releases at 8:30 am ET or earlier take "data released at"; later ones take "data will be released at". Times read like "8:15 am ET".
- It reproduces the past patterns exactly, for example "US 3-month bill auction (update) and 6-month bill auction (update) data will be released at 11:30 am ET." and "Initial jobless claims (update) data released at 8:30 am ET. ISM services PMI (update) data will be released at 10:00 am ET."
- No topic-list event on the edition date: "There are no major US economic news releases today."
- The calendar can't be read: bullet 5 is `<>`, and the review page says so.
- Reviewer's call: if bullets 1–3 cover a release's figures, such as ADP's, drop it from bullet 5.

### B6. What Run B writes: run_b.json
The full example is in `.claude/agents/dnb-markets.md`; `python3 tools/dnb.py validate --part b` checks the file.

---

## Part C · What the script and the verifier do

### C1. Layout
The script writes Draft 1 exactly as follows, with one linked title per line and no publication names or dates:

```
Hi there,

Working draft below!

[Weekday, Month D, YYYY]   (right-aligned)
Five things you need to know today
• <>
• <>
• <>
• [bullet 4]
• [bullet 5]

Industry-related headlines
Unable to access an article? Please email research-team@example.com for a copy.

Asset Management
[Title, linked]
BBH Competitors
<>
(the other eight headings, in guide order, with <> under any that's empty)
```

### C2. Fixed rules the script applies
- Titles: rules A8.3 to A8.6, and the A8.1 guard.
- Order: the key and the sort (A9), including the home-market default.
- Bullets 4–5: wording, rounding, basis points, tense and grouping (B4, B5).

### C3. Checks
Every check has a level: **BLOCKER** (nothing can run: a wrong issue date, a site not signed in), **FIX** (must be fixed before sending), **AUTO** (the script fixed it and says what it changed), **FLAG** (the reviewer should look) or **INFO**.
- Completeness: the items listed per source equal the items on the page, and positions run 1 to n.
- Sources: links on the four sites or FT.com only; the skip labels applied, and only those five; videos never skipped.
- Repeats: the same link twice; near-identical titles; the first copy kept in source order; possible repeats of a saved sent DNB.
- Exclusions: a leave-out code whose signs don't appear in the headline (LO4 with no sign of wealth management, for example), and an out-of-scope call on a headline that names an in-scope market. These target the failure behind every capture miss in testing.
- Placement nudges from the sent DNBs: tax in a kept headline (LO8); a market outside the country scope; a competitor outside BBH Competitors, Technology or Asset Management; a listed bank's custody or fund services news outside BBH Competitors; custody, fund administration, fund accounting or transfer agency outside Asset Servicing; crypto or tokenization outside Digital Assets; AI at asset managers in Asset Management; an outage outside Asset Management; a regulator outside Regulatory; single-firm news in Macroeconomics/Markets; AI warnings.
- Titles: changes beyond the rules (put back), numerals spelled out, likely Title Case, and British spellings the script left alone because they may be part of a name.
- Bullets 4–5: each change and level appears in its copied Stats sentence; the sign matches the sentence; the crude clause is word for word from the summary; the pages are the B2 pages; every event is on the topic list and dated the edition date.

### C4. Outputs, in runs/YYYY-MM-DD/

| File | Use |
|---|---|
| REVIEW_YYYY-MM-DD.html | The reviewer's one screen: counts, every FIX and FLAG next to its story, bullets 4–5 beside their source sentences, the left-out list |
| DNB_Draft1_YYYY-MM-DD.html | The clean Draft 1: open, select all, copy, paste into Outlook (links survive) |
| DNB_Draft1_YYYY-MM-DD.md | The same draft in Markdown |
| run_notes_YYYY-MM-DD.md | Run notes in the four v2.3 parts (version, times and issue pages; source log in draft order; left out with reasons and counts per source; gaps), plus the script's and the verifier's changes |
| checks_YYYY-MM-DD.json, run_summary.json | Machine-readable checks and timings |

### C5. The verifier
A separate agent, with no memory of the draft, re-reads the sources and writes `verification.json`:
- **Fixes**, applied by `tools/dnb.py apply-fixes`: an issue item missing from run_a.json; an item that isn't on the page; a title, link or label that doesn't match the page; an exclusion the playbook doesn't support; a clear tie-break, scope or market error; a bullet 4 figure that doesn't match its own Stats sentence; a missing or wrong calendar event. Its own count of items per source replaces the agent's.
- **Flags**: judgment calls, shown on the review page.
- **Blockers**: a wrong issue date or a failed sign-in.
- Full mode opens every drafted link; quick mode, for the demo, opens five.

After fixes, the verifier rechecks only the changed items. Two rounds at most; anything left goes to the reviewer.

---

## Part D · Review
Work from the review page with `Reviewer_Checklist_v3.2.md`, timing each part (reordering, links, titles, bullets 4–5, other) for the Test Log. After the DNB goes out, save its text as `runs/YYYY-MM-DD/sent.txt` and run `/dnb-score`.

---

## Part E · Maintenance

### E1. Changing a rule
1. Evidence first: a rule changes on the analyst's direct ruling, or after two sightings in sent DNBs. One sighting is logged as "watch".
2. Log every fix in the Test Log's Fix Log: date, item, what was wrong, the fix, whether it recurs, and the proposed change.
3. Change the playbook, bump the version (3.1, 3.2 …) and add rows to E3 and E4. Keep the old file.
4. If a fixed rule changes, change `tools/dnb.py`, add a case to `tools/selftest.py`, and run the self-test until it passes.
5. During a pilot, log the date of any change: results before and after it come from different versions.

### E2. Measuring
- Live runs: score each against the sent DNB with `/dnb-score`, and record the review minutes by part.
- Backtests: `/dnb YYYY-MM-DD` in a fresh session; the headlines agent opens that issue through Select Issue. Bullet 4 can't be backtested.
- Report results by version: v2.3 (the test results), v3.0 (the Dec. 7 runs) and v3.2 (from Dec. 8).

### E3. Rule sources

| Rules | Source |
|---|---|
| Ten subsections and their order; five bullets; Draft 1 layout; the four sources | The analyst; an actual DNB, the Oct. 5 working-draft template and the Nov. 18 DNB (v1.0) |
| BBH Competitors list | The analyst: Northern Trust, SGSS, State Street, BNY, BNPP. Reviewer feedback (applied Dec. 7, v3.1): HSBC, JP Morgan, US Bank, Citi, CACEIS |
| SS&C to Asset Servicing; Paid Post skipped; JP Morgan and Rmb 36 house style | The analyst, Dec. 7 (v3.2), from the Dec. 2, Nov. 6 and Dec. 7 scoring |
| Asset Servicing covers fund accounting and transfer agency | Reviewer feedback (applied Dec. 7, v3.1) |
| TB6: only the listed banks' asset servicing news goes to BBH Competitors | Follows the BBH Competitors definition, with the Nov. 6 and Nov. 13 sent DNBs as examples (v3.1); to confirm with the reviewer |
| Title and order rules, Opinion and Video prefixes, country scope, repeat screening | The analyst's answers and the team's DNB Helpful Tips (v1.1) |
| Leave out list | The analyst's review of the Nov. 30 agent run (v1.x) |
| FT.com items count; tax stories left out (LO8), with the new-rule-cost exception | The analyst, Dec. 1 (v2.3) |
| First copy of a repeat kept; tokenization pilots to Digital Assets; JOLTS, personal income and personal spending on the topic list; bullet 5 `<>` when the calendar can't be read | v2.3, from the v2.2 runs and the Nov. 25 and Dec. 1 sent DNBs |
| TB7 outages and cyberattacks; TB8 AI adoption; American spelling inside quotes; the publication's punctuation kept; regulator acronyms in capitals | The held-out round and live runs, Nov. 12–20; held during testing, applied in v3.0 |
| Leave-out clarifications (wealth distribution, wish lists, hires); scope clarifications (European companies, China and Asia/APAC, partners elsewhere, competitor deals); a minister isn't a regulator | Wrongful exclusions and placements logged Nov. 12–20 (v3.0) |
| Market is the story's market; single-firm stories are never General; the home-market default | The Nov. 30 and Dec. 3 order errors; the default set in v3.0 |
| Stats sentence, crude clause, direction words, basis points, "held steady", "$" on the dollar index | The Nov. 12, 18 and 30 sent DNBs and the Run B tests, Nov. 30–Dec. 3 |
| Bullet 5 topic list, patterns, tense and the no-release sentence | The analyst's past bullet 5 examples (Nov. 30) and the Dec. 1 sent DNB |
| Ordering, layout and checks by a fixed script; an independent verifier | Test finding: order failed in every agent run despite explicit rules (v3.0) |

### E4. Version history

| Version | Date | Change |
|---|---|---|
| 3.2 | Dec. 7, 2026 | Analyst decisions from the Dec. 7 scoring: SS&C isn't a competitor (Asset Servicing); "Paid Post" joins the skip labels; house style drops periods from initials (JP Morgan) and spaces a currency written as letters (Rmb 36 billion). |
| 3.1 | Dec. 7, 2026 | Reviewer feedback: BBH Competitors adds HSBC, JP Morgan, US Bank, Citi and CACEIS; Asset Servicing adds fund accounting and transfer agency; TB6 spells out that only the listed banks' asset servicing news goes to BBH Competitors. SS&C stays off the list (the team ran it under Asset Servicing on Nov. 6 and BBH Competitors on Dec. 2). The Dec. 7 results come from v3.0, before this change. |
| 3.0, rev. 1 | Dec. 7, 2026 | Live-quote fallback for bullet 4 when a page shows no Stats sentence (Dec. 7 preflight); works with any tool that drives the analyst's Chrome, not only Claude in Chrome. |
| 3.0, rev. 2 | Dec. 7, 2026 | Bullet 4 check accepts a flat move (0.01 or less) when the Stats sentence says "held steady", "steady", "unchanged" or "flat" with no number for the change (Dec. 7 yields). Kit docs: start from the Claude desktop app's Code tab, since Terminal `claude` has no Chrome tool while the extension is off. |
| 3.0 | Dec. 4, 2026 | Claude Code edition. Fixed rules (titles, order, layout, bullets 4–5) moved to tools/dnb.py; order key built from scope and market; verifier and fix loop added; held-back fixes applied (TB7, TB8, spelling inside quotes, punctuation, acronyms); leave-out and scope clarifications; home-market default; repeat check against saved sent DNBs. |
| 2.3 (frozen) | Dec. 1, 2026 | FT.com items count; tax stories left out, with the new-rule-cost exception; first copy of a repeat kept; tokenization pilots to Digital Assets; Run B leaves bullet 5 `<>` when it can't read the calendar; JOLTS, personal income and personal spending added. Basis of the reported test results. |
| 2.0–2.2 | Nov. 30, 2026 | Every news story placed; nothing collected until the page shows the edition date; cyber risk to Asset Management; out-of-scope Asian markets named; backtest protocol. |
| 1.0–1.9 | Nov. 30, 2026 | First drafts and fixes from the first agent runs; fixed Trading Economics pages; bullet 5 topic list. |
