#!/usr/bin/env python3
"""
selftest.py - checks the kit's fixed-rule tools end to end on synthetic data.

Run it before first use, after any change to tools/ or playbook rules, and before the demo:
    python3 tools/selftest.py
It prints SELFTEST PASSED (exit 0) or lists every failed check (exit 1).
It works in a temporary folder and never touches runs/.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.version_info < (3, 8):
    print("SELFTEST FAILED: Python 3.8 or later is required (found %s)." % sys.version.split()[0])
    sys.exit(1)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIX = ROOT / "tests" / "fixtures"
TMP = Path(tempfile.mkdtemp(prefix="kit-selftest-"))
os.environ["KIT_RUNS_DIR"] = str(TMP / "runs")
sys.path.insert(0, str(HERE))
import dnb   # noqa: E402
import pull  # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))


def md_sections(md_text):
    secs, cur = {}, None
    for line in md_text.splitlines():
        s = line.rstrip()
        if s in dnb.SUBSECTIONS:
            cur = s
            secs[cur] = []
            continue
        if cur and s.startswith("["):
            title = s[1:s.index("](")].replace("\\]", "]")
            secs[cur].append(title)
        elif cur and s == "<>":
            secs[cur] = secs.get(cur, [])
    return secs


def fresh_edition(day="2026-12-03"):
    rd = dnb.RUNS / day
    if rd.exists():
        shutil.rmtree(rd)
    rd.mkdir(parents=True)
    shutil.copy(FIX / "run_a_sample.json", rd / "run_a.json")
    shutil.copy(FIX / "run_b_sample.json", rd / "run_b.json")
    return rd


D = dt.date(2026, 12, 3)

# ---------------------------------------------------------------- 1. Title rules
TITLE_CASES = [
    ("U.S. funds face $11B outflows", "news", False, "US funds face $11 billion outflows"),
    ("Asia-Pacific ETFs post 'strong rebound' with US$130 billion quarterly inflows", "news", False,
     "Asia-Pacific ETFs post 'strong rebound' with $130 billion quarterly inflows"),
    ("Firm to capitalise on €160mn deal", "news", False, "Firm to capitalize on €160 million deal"),
    ("Esma and Finra warn on liquidity", "news", False, "ESMA and FINRA warn on liquidity"),
    ("Cap Group's new ETF push", "video", False, "Video: Cap Group's new ETF push"),
    ("the firm says active ETFs will win", "opinion", False, "Opinion: The firm says active ETFs will win"),
    ("BlackRock plans UK pension 'superfund' launch: reports", "news", False, "BlackRock plans UK pension 'superfund' launch: Reports"),
    ("China's Rmb15tn wealth market opens to foreign managers", "news", False, "China's Rmb 15 trillion wealth market opens to foreign managers"),
    ("J.P. Morgan: Don\u2019t expect a dual-shares boom yet", "news", False, "JP Morgan: Don\u2019t expect a dual-shares boom yet"),
    ("China's first 18 active ETFs raise Rmb36bn", "news", False, "China's first 18 active ETFs raise Rmb 36 billion"),
    ("UK DB schemes £5mn buy-in at 8 a.m. deadline", "news", False, "UK DB schemes £5 million buy-in at 8am deadline"),
    ("Video: Video: double prefix", "video", False, "Video: Double prefix"),
    ("Fund flows survey", "news", True, "Fund flows survey (Report)"),
    ("Firms embrace AI, but back offices remain manual: report", "news", True, "Firms embrace AI, but back offices remain manual: Report"),
    ("iShares cuts fees on 3 funds", "news", False, "iShares cuts fees on 3 funds"),
    ("Agentic AI 'could have far-reaching consequences', says Singapore's MAS", "news", False,
     "Agentic AI 'could have far-reaching consequences', says Singapore's MAS"),
    ("Hong Kong centre aims to prioritise tokenised funds", "news", False, "Hong Kong center aims to prioritize tokenized funds"),
    ("Dubai International Financial Centre adds managers", "news", False, "Dubai International Financial Centre adds managers"),
]
check("v3.2: Paid Post is a skip label", "paid post" in dnb.SKIP_LABELS, dnb.SKIP_LABELS)
for raw, kind, rep, want in TITLE_CASES:
    got = dnb.mechanical_title(raw, kind, rep)
    check("title rule: %s" % raw[:50], got == want, "got %r want %r" % (got, want))
ch = dnb.Checks()
got = dnb.final_title({"id": "T1", "kind": "news", "raw_title": "$1.6 billion shop to hitch ETF shares onto 2 mutual funds",
                       "title": "$1.6 billion shop to hitch ETF shares onto two mutual funds"}, ch)
check("title guard: numeral spelled out is reverted", got == "$1.6 billion shop to hitch ETF shares onto 2 mutual funds", got)
check("title guard: reversion is reported", any(c["code"] == "TITLE_REVERTED" for c in ch.items))
ch = dnb.Checks()
got = dnb.final_title({"id": "T2", "kind": "news", "raw_title": "Asset Managers Are 'Prime Targets' For Hackers After Mirae Breaches",
                       "title": "Asset managers are 'prime targets' for hackers after Mirae breaches"}, ch)
check("title guard: sentence-case decision kept", got == "Asset managers are 'prime targets' for hackers after Mirae breaches", got)
ch = dnb.Checks()
got = dnb.final_title({"id": "T3", "kind": "news", "raw_title": "Agentic AI \u2018could have far-reaching consequences\u2019, says Singapore\u2019s MAS",
                       "title": "Agentic AI 'could have far-reaching consequences,' says Singapore's MAS"}, ch)
check("title guard: publication punctuation kept", got == "Agentic AI \u2018could have far-reaching consequences\u2019, says Singapore\u2019s MAS", got)

# ---------------------------------------------------------------- 2. Bullets 4 and 5
TE = dnb.TE_PAGES
nov18 = {"edition_date": "2026-11-18", "instruments": {
    "futures": {"url": TE["futures"], "read_at_et": "07:45", "stats_sentence": "US stock futures rose to 6850 points, gaining 0.21% from the previous session.", "change": "0.21"},
    "yields": {"url": TE["yields"], "read_at_et": "07:45", "stats_sentence": "The US 10-year yield held at 5.12%, unchanged at 0.00 pp.", "change_pp": "0.00", "level": "5.12"},
    "dollar": {"url": TE["dollar"], "read_at_et": "07:46", "stats_sentence": "The dollar index rose to 103.79, up 0.3% from the previous session.", "change": "0.3", "level": "103.79"},
    "crude": {"url": TE["crude"], "read_at_et": "07:46", "stats_sentence": "Crude oil fell to 85.14 USD/Bbl, down 0.98% from the previous day.", "change": "-0.98", "level": "85.14",
              "summary_sentence": "WTI crude futures fell toward $85.14 per barrel on Wednesday as prices are pressured by the recovery in Middle Eastern supply.",
              "clause": " as prices are pressured by the recovery in Middle Eastern supply."},
    "gold": {"url": TE["gold"], "read_at_et": "07:47", "stats_sentence": "Gold fell to 3773.11 USD/t.oz, down 1.95% from the previous day.", "change": "-1.95", "level": "3773.11"}},
    "calendar": {"status": "read", "events": [
        {"name": "EIA crude oil stocks change", "time_et": "10:30 am", "link": "https://tradingeconomics.com/united-states/crude-oil-stocks-change"},
        {"name": "EIA crude oil imports change", "time_et": "10:30 am", "link": "https://tradingeconomics.com/united-states/crude-oil-imports"}]}}
ch = dnb.Checks()
b4 = dnb.segs_text(dnb.compose_bullet4(nov18, dt.date(2026, 11, 18), ch))
check("bullet 4 reproduces the Nov. 18 sent DNB word for word",
      b4 == "US stock futures (update) gained 0.21% on Wednesday and Treasury yields (update) held steady at 5.12%. The dollar index (update) rose 0.3% to $103.79. "
            "Crude oil (update) fell 0.98% to $85.14 a barrel as prices are pressured by the recovery in Middle Eastern supply. Gold (update) dropped 1.95% to $3,773.11 an ounce.", b4)
check("bullet 4 has no check failures on clean input", not [c for c in ch.items if c["level"] in ("FIX", "BLOCKER")], ch.items)
B5 = [
    ([("EIA crude oil stocks change", "10:30 am"), ("EIA crude oil imports change", "10:30 am")],
     "EIA crude oil stocks change (update) and EIA crude oil imports change (update) data will be released at 10:30 am ET."),
    ([("US 3-month bill auction", "11:30 am"), ("6-month bill auction", "11:30 am")],
     "US 3-month bill auction (update) and 6-month bill auction (update) data will be released at 11:30 am ET."),
    ([("ISM services PMI", "10:00 am"), ("Initial jobless claims", "8:30 am")],
     "Initial jobless claims (update) data released at 8:30 am ET. ISM services PMI (update) data will be released at 10:00 am ET."),
    ([("Personal spending", "8:30 am"), ("Personal income", "8:30 am"), ("JOLTS job openings", "10:00 am"), ("ISM manufacturing PMI", "10:00 am")],
     "Personal income (update) and personal spending (update) data released at 8:30 am ET. ISM manufacturing PMI (update) and JOLTS job openings (update) data will be released at 10:00 am ET."),
    ([], "There are no major US economic news releases today."),
]
for evs, want in B5:
    b = {"calendar": {"status": "read", "events": [{"name": n, "time_et": t, "link": "https://tradingeconomics.com/x"} for n, t in evs]}}
    got = dnb.segs_text(dnb.compose_bullet5(b, D, dnb.Checks()))
    check("bullet 5: %s" % (want[:45]), got == want, "got %r" % got)
ch = dnb.Checks()
got = dnb.segs_text(dnb.compose_bullet5({"calendar": {"status": "unreadable"}}, D, ch))
check("bullet 5: unreadable calendar gives <> and a FIX", got == "<>" and any(c["code"] == "B5_UNREAD" for c in ch.items))
bad = json.loads(json.dumps(nov18))
bad["instruments"]["gold"]["change"] = "1.95"   # wrong sign
bad["instruments"]["dollar"]["level"] = "103.97"  # not in the sentence
ch = dnb.Checks()
dnb.compose_bullet4(bad, dt.date(2026, 11, 18), ch)
codes = {c["code"] for c in ch.items}
check("bullet 4 catches a wrong sign", "B4_SIGN" in codes, codes)
check("bullet 4 catches a level not in the Stats sentence", "B4_LEVEL" in codes, codes)

lq = json.loads(json.dumps(nov18))
lq["instruments"]["futures"].update(source="live quote", stats_sentence="US500 7245.05 -51.83 -0.71%", change="-0.71")
ch = dnb.Checks()
b4 = dnb.segs_text(dnb.compose_bullet4(lq, dt.date(2026, 12, 7), ch))
check("live-quote fallback: bullet written from the price line", b4.startswith("US stock futures (update) fell 0.71% on Monday"), b4)
check("live-quote fallback: flagged for the reviewer", any(c["code"] == "B4_LIVE" for c in ch.items) and not any(c["level"] == "FIX" for c in ch.items), ch.items)

hs = json.loads(json.dumps(nov18))
hs["instruments"]["yields"].update(stats_sentence="The yield on US 10 Year Note Bond Yield held steady at 5.02% on December 7, 2026.", change_pp="0.00", level="5.02")
ch = dnb.Checks()
b4 = dnb.segs_text(dnb.compose_bullet4(hs, dt.date(2026, 12, 7), ch))
check("held steady: a flat yield with no 0.00 in the sentence passes", "Treasury yields (update) held steady at 5.02%" in b4 and not any(c["code"] == "B4_NOT_IN_SENTENCE" for c in ch.items), (b4, ch.items))
hs["instruments"]["yields"].update(change_pp="0.05")
ch = dnb.Checks()
dnb.compose_bullet4(hs, dt.date(2026, 12, 7), ch)
check("held steady: a real move still has to appear in the sentence", any(c["code"] == "B4_NOT_IN_SENTENCE" for c in ch.items), ch.items)

# ---------------------------------------------------------------- 3. Validation catches broken agent files
a = json.loads((FIX / "run_a_sample.json").read_text(encoding="utf-8"))
a["sources"][0]["items_on_page"] = 9
a["items"][13]["reason"] = "LO9 not a real rule"
a["items"][0]["subsection"] = "Asset mgmt"
a["items"][19]["duplicate_of"] = "XX-99"
errs, _ = dnb.validate_run_a(a, D)
joined = " | ".join(errs)
check("validate: count mismatch", "items_on_page is 9" in joined, joined)
check("validate: unknown leave-out code", "LO1-LO8" in joined, joined)
check("validate: subsection not one of the ten", "ten headings" in joined, joined)
check("validate: duplicate_of must exist", "XX-99" in joined, joined)
errs, _ = dnb.validate_run_a(json.loads((FIX / "run_a_sample.json").read_text(encoding="utf-8")), D)
check("validate: clean fixture passes", not errs, errs)
errs, _ = dnb.validate_run_b(json.loads((FIX / "run_b_sample.json").read_text(encoding="utf-8")), D)
check("validate: clean Run B fixture passes", not errs, errs)

# ---------------------------------------------------------------- 4. Full build on the fixtures
rd = fresh_edition()
summary, checks = dnb.build(D)
md = (rd / "DNB_Draft1_2026-12-03.md").read_text(encoding="utf-8")
secs = md_sections(md)
check("build: ten headings, in order", list(secs.keys()) == dnb.SUBSECTIONS, list(secs.keys()))
check("build: Asset Management order follows the order rules", secs.get("Asset Management") == [
    "Consultants press managers to outline AI guardrails on DDQs",
    "China's Rmb 15 trillion wealth market opens wider to foreign managers",
    "BlackRock plans UK pension 'superfund' launch: Reports",
    "Franklin Templeton launches ETF duo for German retirement product",
    "$1.6 billion shop to hitch ETF shares onto 2 mutual funds",
    "Janus Henderson hires first alts specialist",
    "State Street launches tokenized money market fund share class",
    "The fall of Weil",
    "Opinion: Why fee wars are over",
    "Video: F/m's tax-deferral ETF pitch to advisors"], secs.get("Asset Management"))
check("build: country stories run east to west within a key", secs.get("Asset Owners") == [
    "Japan's GPIF reviews alternatives allocation",
    "Luxembourg pension funds raise private markets targets",
    "UK DB schemes to capitalize on £5 million buy-in window",
    "Plan sponsor can't shake suit over Fidelity recordkeeping deal"], secs.get("Asset Owners"))
check("build: empty subsections show <>", all(secs[s] == [] for s in ("BBH Competitors", "Asset Servicing", "Banking", "Insurance", "Digital Assets", "Macroeconomics/Markets")))
lines = md.splitlines()
check("layout: starts with 'Hi there,'", lines[0] == "Hi there,")
check("layout: date line with weekday", "Thursday, December 3, 2026" in lines)
check("layout: five bullets", sum(1 for x in lines if x.startswith("- ")) == 5)
i = lines.index("Industry-related headlines")
check("layout: access line right under 'Industry-related headlines'", lines[i + 1] == dnb.ACCESS_LINE)
got = {(c["id"], c["code"]) for c in checks.items}
for want in [("IG-01", "TITLE_REVERTED"), ("IG-02", "TB8"), ("IG-03", "TAX"), ("IG-08", "TB3"), ("FF-04", "EXCLUSION_CHECK"),
             ("IA-05", "EXCLUSION_CHECK"), ("FF-06", "TB7"), ("FF-01", "MARKET_DEFAULT"), ("IE-03", "TITLE_FIXED"), ("IG-04", "AGENT")]:
    check("check fires: %s %s" % want, want in got)
check("build: no blockers or open fixes on the clean fixture", summary["checks"]["BLOCKER"] == 0 and summary["checks"]["FIX"] == 0, summary["checks"])
html_clean = (rd / "DNB_Draft1_2026-12-03.html").read_text(encoding="utf-8")
check("clean HTML: every link present (16 headlines + 7 '(update)' links)", html_clean.count("<a href=") == 23, html_clean.count("<a href="))
check("clean HTML: date line right-aligned", 'text-align:right;">Thursday, December 3, 2026' in html_clean)
notes = (rd / "run_notes_2026-12-03.md").read_text(encoding="utf-8")
check("run notes: all four parts", all(h in notes for h in ("## 1.", "## 2.", "## 3.", "## 4.")))
check("review page written", (rd / "REVIEW_2026-12-03.html").stat().st_size > 5000)

# ---------------------------------------------------------------- 5. Scoring against a sent DNB
shutil.copy(FIX / "sent_sample.txt", rd / "sent.txt")
r = dnb.score(D, str(rd / "sent.txt"), 12)
row = r["row"]
check("score: F (sent four-source stories) = 9", row["F Items in approved DNB from the four sources"] == 9, row)
check("score: G (found) = 8", row["G Of those, found by the draft"] == 8, row)
check("score: H (drafted) = 16", row["H Items in the draft"] == 16, row)
check("score: J (moved) = 3", row["J Moved to another subsection"] == 3, row)
# v3.2 house style writes "Rmb 15 trillion"; this Nov. 18 sent DNB wrote "Rmb15 trillion", so it now counts as one style edit.
check("score: K (format or order edits) = 1 (Rmb spacing, v3.2)", row["K Needed a format or order edit"] == 1, row)
check("score: the wrongful exclusion shows as a miss", any("Wellington" in m for m in r["misses"]), r["misses"])
check("score: other-source story not scored", len(r["sent_from_other_sources"]) == 1, r["sent_from_other_sources"])

res = dnb.pooled_results()
check("results: pooled totals from the Test Log rows", res and res["totals"]["F"] == 9 and res["totals"]["G"] == 8 and res["totals"]["J"] == 3, res and res["totals"])
secs_v, _ = dnb.parse_sent("Industry-related headlines\nBBH COMPETITORS:\nState Street wins mandate\nMacroeconomics / Markets\nFed holds rates\nRegulatory\nSEC adopts rule\n")
check("sent DNB: headings match however they're spaced or capitalized",
      secs_v["BBH Competitors"] == ["State Street wins mandate"] and secs_v["Macroeconomics/Markets"] == ["Fed holds rates"] and secs_v["Regulatory"] == ["SEC adopts rule"], secs_v)

# ---------------------------------------------------------------- 6. Repeat check against an earlier sent DNB
prev = dnb.RUNS / "2026-12-02"
prev.mkdir(parents=True, exist_ok=True)
(prev / "sent.txt").write_text("Industry-related headlines\nAsset Owners\nJapan's GPIF reviews alternatives allocation\n", encoding="utf-8")
_, checks = dnb.build(D)
check("repeat check flags a story the Dec. 2 DNB ran", ("IA-04", "REPEAT") in {(c["id"], c["code"]) for c in checks.items})
shutil.rmtree(prev)

# ---------------------------------------------------------------- 7. Verifier fixes: apply, rebuild, merge flags
v = {"schema": "dnb-verification/3.0", "edition_date": "2026-12-03", "pass": 1, "mode": "full",
     "page_counts": {"Ignites": 8, "Ignites Europe": 5, "Ignites Asia": 5, "FundFire": 8},
     "fixes": [
         {"file": "run_a", "action": "add", "evidence": "on the FundFire issue page, missing from run_a.json",
          "item": {"id": "FF-08", "publication": "FundFire", "position": 8, "page_label": "", "raw_title": "Nuveen hires head of insurance solutions",
                   "url": "https://www.fundfire.com/c/TEST-0308", "kind": "news", "status": "draft", "subsection": "Asset Management",
                   "tie_break": "", "title": "Nuveen hires head of insurance solutions", "scope": "organization", "market": "US/Canada"}},
         {"file": "run_a", "action": "set", "id": "FF-04", "field": "status", "value": "draft", "evidence": "LO4 doesn't cover an asset manager's distribution"},
         {"file": "run_a", "action": "set", "id": "FF-04", "field": "subsection", "value": "Asset Management", "evidence": "guide"},
         {"file": "run_a", "action": "set", "id": "FF-04", "field": "scope", "value": "organization", "evidence": "one firm"},
         {"file": "run_a", "action": "set", "id": "FF-04", "field": "market", "value": "US/Canada", "evidence": "home market"},
         {"file": "run_a", "action": "set", "id": "FF-04", "field": "title", "value": "How Wellington coordinates with Vanguard, Blackstone on alts distribution", "evidence": "publication's wording"},
         {"file": "run_a", "action": "set", "id": "FF-04", "field": "bogus", "value": "x", "evidence": "must be refused"}],
     "flags": [{"id": "IG-05", "what": "A lawsuit, not a regulator: Asset Owners is right, but check", "rule": ""}],
     "blockers": [], "links_checked": 16, "links_wrong": 0, "links_wrong_after_fixes": 0, "items_not_in_issue": 0}
dnb.save_json(rd / "verification.json", v)
applied, refused = dnb.apply_fixes(D)
check("apply-fixes: six fixes plus the verifier page count applied, one refused", len(applied) == 7 and len(refused) == 1, (len(applied), len(refused)))
summary, checks = dnb.build(D)
secs = md_sections((rd / "DNB_Draft1_2026-12-03.md").read_text(encoding="utf-8"))
check("after fixes: missing story added", "Nuveen hires head of insurance solutions" in secs["Asset Management"])
check("after fixes: wrongful exclusion restored", "How Wellington coordinates with Vanguard, Blackstone on alts distribution" in secs["Asset Management"])
check("after fixes: counts agree with the verifier (no open fixes)", summary["checks"]["FIX"] == 0, [c for c in checks.items if c["level"] == "FIX"])
check("after fixes: verifier flag shown", ("IG-05", "VERIFIER") in {(c["id"], c["code"]) for c in checks.items})
check("run notes list the verifier's fixes", "## Verifier fixes applied" in (rd / "run_notes_2026-12-03.md").read_text(encoding="utf-8"))

# ---------------------------------------------------------------- 8. Article pull
pd = pull.pull_dir("test-pull")
pd.mkdir(parents=True, exist_ok=True)
shutil.copy(FIX / "pull_sample.json", pd / "pull.json")
s, pchecks = pull.build("test-pull")
pc = {(c["id"], c["code"], c["level"]) for c in pchecks.items}
check("pull: outside-window entry moved out", ("E4", "OUTSIDE_WINDOW", "AUTO") in pc, pc)
check("pull: BBH source moved out", ("E5", "BBH_SOURCE", "AUTO") in pc, pc)
check("pull: more than 3 quotes is a FIX", ("E6", "TOO_MANY_QUOTES", "FIX") in pc, pc)
check("pull: repost flagged", ("E3", "SYNDICATED", "FLAG") in pc, pc)
pmd = (pd / "Pull_test-pull.md").read_text(encoding="utf-8")
order = [l[1:l.index("](")] for l in pmd.splitlines() if l.startswith("[")]
check("pull: newest first", order == ["Schroders agrees sale of Benchmark Capital stake", "Schroders Wealth Management selects Backbase for client platform",
                                      "Schroders Capital closes infrastructure fund above target", "Nuveen Real Estate sells Lincolnwood senior living community"], order)
check("pull: entry layout (source, linked title, date, quote bullets)", "**Schroders**  \n[Schroders agrees sale of Benchmark Capital stake](https://www.schroders.com/en/media/TEST-0001)  \nNovember 12, 2026\n- \u201cSchroders has agreed" in pmd)
sc = pull.score("test-pull", str(FIX / "pull_delivered_sample.txt"))
check("pull score: 3 of 4 found", sc["row"]["Of those, found by the draft"] == 3 and sc["row"]["Articles in the delivered pull"] == 4, sc["row"])
check("pull score: tender offer seen but left out", len(sc["seen_but_left_out"]) == 1 and "tender" in sc["seen_but_left_out"][0].lower(), sc["seen_but_left_out"])

# ---------------------------------------------------------------- 8b. Past edition: no Run B is expected
rd = fresh_edition()
(rd / "run_b.json").unlink()
dnb.save_json(rd / "run_meta.json", {"edition_date": "2026-12-03", "past_edition": True, "started_et": "2026-12-04 10:00"})
summary, checks = dnb.build(D)
codes = {(c["level"], c["code"]) for c in checks.items}
check("past edition: missing bullets 4-5 is INFO, not a FIX", ("INFO", "B_PAST") in codes and ("FIX", "B_MISSING") not in codes, codes)

# ---------------------------------------------------------------- 8c. v3.1: reviewer's competitor list and Asset Servicing scope
rd = fresh_edition()
a = json.loads((rd / "run_a.json").read_text(encoding="utf-8"))
def ff(n, title, sub, tb=""):
    return {"id": "FF-%02d" % n, "publication": "FundFire", "position": n, "page_label": "", "raw_title": title,
            "url": "https://www.fundfire.com/c/TEST-03%02d" % n, "kind": "news", "status": "draft", "subsection": sub,
            "tie_break": tb, "title": title, "scope": "organization", "market": "US/Canada"}
a["items"] += [ff(8, "Citi wins custody mandate from Nordic pension", "Asset Servicing"),
               ff(9, "JPMorgan profit beats forecasts on trading boom", "Banking"),
               ff(10, "Manager moves transfer agency work to new provider", "Asset Management"),
               ff(11, "CACEIS completes acquisition of fund administrator", "BBH Competitors", "TB6")]
a["sources"][3]["items_on_page"] = 11
(rd / "run_a.json").write_text(json.dumps(a), encoding="utf-8")
summary, checks = dnb.build(D)
got = {(c["id"], c["code"]) for c in checks.items}
check("v3.1: a listed bank's custody news outside BBH Competitors is flagged", ("FF-08", "TB6") in got, got)
check("v3.1: a listed bank's other news isn't flagged", not [x for x in got if x[0] == "FF-09" and x[1] in ("TB6", "SERVICING")], [x for x in got if x[0] == "FF-09"])
check("v3.1: transfer agency outside Asset Servicing is flagged", ("FF-10", "SERVICING") in got, got)
check("v3.1: CACEIS counts as a competitor", not [x for x in got if x[0] == "FF-11" and x[1] == "TB6"], [x for x in got if x[0] == "FF-11"])

# ---------------------------------------------------------------- 9. Command line, as Claude Code runs it
env = dict(os.environ, KIT_RUNS_DIR=str(TMP / "cli"))
def run(*args):
    return subprocess.run([sys.executable] + list(args), cwd=str(ROOT), env=env, capture_output=True, text=True)
p = run("tools/dnb.py", "now")
check("cli: dnb.py now", p.returncode == 0 and "ET" in p.stdout, p.stdout + p.stderr)
p = run("tools/dnb.py", "init", "2026-12-05")
check("cli: refuses a Saturday edition", p.returncode != 0, p.stdout + p.stderr)
p = run("tools/dnb.py", "init", "2026-12-03")
check("cli: init", p.returncode == 0 and "EDITION_DATE=2026-12-03" in p.stdout, p.stdout + p.stderr)
cd = TMP / "cli" / "2026-12-03"
shutil.copy(FIX / "run_a_sample.json", cd / "run_a.json")
shutil.copy(FIX / "run_b_sample.json", cd / "run_b.json")
p = run("tools/dnb.py", "validate", "--date", "2026-12-03")
check("cli: validate", p.returncode == 0 and p.stdout.count(": OK") == 2, p.stdout + p.stderr)
p = run("tools/dnb.py", "build", "--date", "2026-12-03")
check("cli: build", p.returncode == 0 and "drafted: 16" in p.stdout, p.stdout + p.stderr)
p = run("tools/dnb.py", "finalize", "--date", "2026-12-03")
check("cli: finalize", p.returncode == 0 and (cd / "run_summary.json").exists() and (TMP / "cli" / "run_log.csv").exists(), p.stdout + p.stderr)
p = run("tools/dnb.py", "init", "2026-12-03")
check("cli: re-init moves earlier files aside", p.returncode == 0 and any(x.name.startswith("_superseded_") for x in cd.iterdir()), p.stdout)
p = run("tools/pull.py", "init", "--slug", "cli-pull", "--topic", "Nuveen / Schroders", "--start", "2026-11-03", "--end", "2026-11-17", "--terms", "Nuveen; Schroders")
meta = TMP / "cli" / "pulls" / "cli-pull" / "pull_meta.json"
check("cli: pull init writes a search plan", p.returncode == 0 and meta.exists() and len(json.loads(meta.read_text())["search_plan"]) == 15, p.stdout + p.stderr)
p = run("tools/pull.py", "validate", "--slug", "cli-pull")
check("cli: pull validate fails without pull.json", p.returncode != 0)

# ---------------------------------------------------------------- report
shutil.rmtree(TMP, ignore_errors=True)
failed = [r for r in RESULTS if not r[1]]
if failed:
    print("SELFTEST FAILED: %d of %d checks" % (len(failed), len(RESULTS)))
    for name, _, detail in failed:
        print("  FAIL  %s\n        %s" % (name, str(detail)[:400]))
    sys.exit(1)
print("SELFTEST PASSED: %d of %d checks (Python %s)" % (len(RESULTS), len(RESULTS), sys.version.split()[0]))
