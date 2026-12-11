#!/usr/bin/env python3
"""
pull.py - fixed-rule build, check and scoring tool for article pulls (Article Pull Playbook v2.0).

Python 3.8+ standard library only. Run it from the kit folder:
    python3 tools/pull.py <command> [options]

Commands
  init --slug S --topic T --start YYYY-MM-DD --end YYYY-MM-DD [--terms "a; b"] [--sources TEXT] [--scope TEXT]
        Make runs/pulls/<slug>/, record the request, and print the search plan.
  validate --slug S
        Schema check of pull.json (the researcher runs it before returning).
  build --slug S
        Check every entry, drop what a fixed rule rules out, sort newest first, and write the pull
        (.md and .html), the review page and run notes.
  apply-fixes --slug S [--file pull_verification.json]
        Apply the verifier's fixes (exact quotes, dates, links) to pull.json.
  score --slug S --delivered FILE
        Compare with a delivered pull (one title or link per line); print Pull Tests values.

Nothing here sends anything, opens a browser page, or adds commentary to a pull.
"""

import argparse
import csv
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dnb as core  # noqa: E402  (shared helpers)

PLAYBOOK_VERSION = "2.0"
ROOT = core.ROOT

# Layout settings. Change these two lines if the team's pull format differs.
ENTRY_LAYOUT = "stacked"   # "stacked": source / linked title / date on three lines; "one_line": Source - Title - Date
QUOTE_MARKS = True         # wrap each quote bullet in curly double quotes

LEFT_OUT_CODES = ("OUTSIDE_WINDOW", "DUPLICATE", "SYNDICATED", "PASSING_MENTION", "NO_DATE", "OUT_OF_SCOPE", "NOT_ARTICLE")
BBH = re.compile(r"\b(BBH|Brown Brothers Harriman)\b", re.I)
REPOSTERS = re.compile(r"(europawire|einpresswire|marketscreener|finanznachrichten|investing\.com|yahoo\.com|msn\.com|"
                       r"benzinga|tipranks|zawya|newswire\.ca|morningstar\.[a-z.]+/news)", re.I)
WIRES = re.compile(r"(prnewswire|businesswire|globenewswire|accesswire|newsfile)", re.I)
LICENSED = ("ignites.com", "igniteseurope.com", "ignitesasia.com", "fundfire.com")


def pull_dir(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", slug or ""):
        sys.exit("slug must be lowercase letters, digits and hyphens, e.g. nuveen-schroders-nov")
    return core.RUNS / "pulls" / slug


def parse_iso(s):
    try:
        return dt.date.fromisoformat(str(s))
    except Exception:
        return None


def long_date(d):
    return "%s %d, %d" % (core.MONTHS[d.month - 1], d.day, d.year)


# ----------------------------------------------------------------------------
# init: request and search plan
# ----------------------------------------------------------------------------
def search_plan(terms, start, end):
    after, before = start - dt.timedelta(days=1), end + dt.timedelta(days=1)
    months, d = [], start
    while d <= end:
        if (d.year, d.month) not in months:
            months.append((d.year, d.month))
        d += dt.timedelta(days=1)
    plan = []
    for t in terms:
        q = '"%s"' % t
        plan.append({"engine": "google", "query": "%s after:%s before:%s" % (q, after, before), "min_result_pages": 3})
        plan.append({"engine": "google-news", "query": "%s after:%s before:%s" % (q, after, before), "min_result_pages": 2})
        for (y, m) in months:
            plan.append({"engine": "google", "query": "%s news %s %d" % (q, core.MONTHS[m - 1], y), "min_result_pages": 1})
        for site in LICENSED:
            plan.append({"engine": "site-search", "site": site, "query": t, "min_result_pages": 1})
    plan.append({"engine": "newsroom", "query": "Each named company's own newsroom or press-release page, for the window", "min_result_pages": 1})
    return plan


def cmd_init(a):
    pd = pull_dir(a.slug)
    start, end = parse_iso(a.start), parse_iso(a.end)
    if not start or not end or end < start:
        sys.exit("--start and --end must be YYYY-MM-DD, with start on or before end")
    pd.mkdir(parents=True, exist_ok=True)
    existing = [p for p in pd.iterdir() if p.is_file() and p.name != "delivered.txt"]
    if existing:
        sup = pd / ("_superseded_%s" % core.now_et().strftime("%H%M%S"))
        sup.mkdir()
        for p in existing:
            shutil.move(str(p), str(sup / p.name))
        print("Moved %d earlier file(s) to %s (the researcher must not read them)." % (len(existing), core.rel(sup)))
    terms = [t.strip() for t in (a.terms or a.topic).split(";") if t.strip()]
    meta = {"slug": a.slug, "topic": a.topic, "start": start.isoformat(), "end": end.isoformat(), "search_terms": terms,
            "source_rules": a.sources or "", "scope_notes": a.scope or "", "playbook_version": PLAYBOOK_VERSION,
            "started_et": core.now_et().strftime("%Y-%m-%d %H:%M"), "search_plan": search_plan(terms, start, end)}
    core.save_json(pd / "pull_meta.json", meta)
    print("PULL_DIR=%s" % core.rel(pd))
    print("TOPIC=%s" % a.topic)
    print("WINDOW=%s to %s (both included)" % (long_date(start), long_date(end)))
    print("TERMS=%s" % "; ".join(terms))
    print("SEARCH_PLAN (%d searches; also saved in pull_meta.json):" % len(meta["search_plan"]))
    for s in meta["search_plan"]:
        print("  [%s%s] %s  (read at least %d page(s) of results)" % (s["engine"], (":" + s["site"]) if s.get("site") else "", s["query"], s["min_result_pages"]))


# ----------------------------------------------------------------------------
# validate
# ----------------------------------------------------------------------------
def validate(p):
    errs, warns = [], []
    if not isinstance(p, dict):
        return ["pull.json is not a JSON object"], warns
    for f in ("topic", "start", "end"):
        if not p.get(f):
            errs.append("%s missing" % f)
    if not parse_iso(p.get("start")) or not parse_iso(p.get("end")):
        errs.append("start and end must be YYYY-MM-DD")
    ents = p.get("entries")
    if not isinstance(ents, list):
        errs.append("entries must be a list (it may be empty only if nothing was found)")
        ents = []
    ids = set()
    for i, e in enumerate(ents):
        where = "entry %d (%s)" % (i + 1, e.get("id") if isinstance(e, dict) else "?")
        if not isinstance(e, dict):
            errs.append(where + ": not an object")
            continue
        if not e.get("id") or e.get("id") in ids:
            errs.append(where + ": id missing or repeated")
        ids.add(e.get("id"))
        for f in ("source", "title"):
            if not core.ws(e.get(f)):
                errs.append(where + ": %s is empty" % f)
        if not re.match(r"^https?://", e.get("url") or ""):
            errs.append(where + ": url must be the full article link")
        if not parse_iso(e.get("date")):
            errs.append(where + ": date must be the article's own date as YYYY-MM-DD")
        q = e.get("quotes")
        if not isinstance(q, list) or not all(isinstance(x, str) for x in q):
            errs.append(where + ": quotes must be a list of strings copied word for word")
    for i, x in enumerate(p.get("left_out") or []):
        if not str(x.get("reason", "")).startswith(LEFT_OUT_CODES):
            errs.append("left_out %d: reason must start with one of %s" % (i + 1, ", ".join(LEFT_OUT_CODES)))
    if not p.get("queries"):
        warns.append("queries is empty: log every search you ran (engine, query, pages read)")
    return errs, warns


# ----------------------------------------------------------------------------
# build
# ----------------------------------------------------------------------------
def build(slug):
    pd = pull_dir(slug)
    pp = pd / "pull.json"
    if not pp.exists():
        sys.exit("Missing %s - run the research step first." % pp)
    p = core.load_json(pp)
    meta = core.load_json(pd / "pull_meta.json") if (pd / "pull_meta.json").exists() else {}
    checks = core.Checks()
    errs, warns = validate(p)
    for e in errs:
        checks.add("FIX", "SCHEMA", e)
    for w in warns:
        checks.add("FLAG", "SCHEMA", w)
    start, end = parse_iso(p.get("start")), parse_iso(p.get("end"))
    kept, dropped, seen_url = [], [], {}
    for e in [x for x in p.get("entries") or [] if isinstance(x, dict)]:
        eid, d = e.get("id"), parse_iso(e.get("date"))
        url, src = e.get("url") or "", e.get("source") or ""
        if d and start and end and not (start <= d <= end):
            dropped.append(dict(e, reason="OUTSIDE_WINDOW (moved by the script: dated %s)" % d.isoformat()))
            checks.add("AUTO", "OUTSIDE_WINDOW", "Dated %s, outside %s to %s: moved to Left out." % (d, start, end), eid)
            continue
        if BBH.search(src) or "bbh.com" in core.host_of(url):
            dropped.append(dict(e, reason="OUT_OF_SCOPE: BBH is never a source (moved by the script)"))
            checks.add("AUTO", "BBH_SOURCE", "BBH must never appear as a source: moved to Left out.", eid)
            continue
        nu = core.norm_url(url)
        if nu in seen_url:
            dropped.append(dict(e, reason="DUPLICATE of %s (same link; moved by the script)" % seen_url[nu]))
            checks.add("AUTO", "DUP_LINK", "Same link as %s: moved to Left out." % seen_url[nu], eid)
            continue
        seen_url[nu] = eid
        q = [core.ws(x) for x in (e.get("quotes") or []) if core.ws(x)]
        if not q:
            checks.add("FIX", "NO_QUOTES", "No quotes: each article needs 1-3 quotes copied word for word.", eid)
        if len(q) > 3:
            checks.add("FIX", "TOO_MANY_QUOTES", "%d quotes: use 1-3." % len(q), eid)
        for x in q:
            if len(x) < 25:
                checks.add("FLAG", "SHORT_QUOTE", "Very short quote (%r): leadership should see what the article is about." % x, eid)
            if len(x) > 500:
                checks.add("FLAG", "LONG_QUOTE", "Quote over 500 characters: choose a tighter sentence.", eid)
            if "..." in x or "\u2026" in x:
                checks.add("FLAG", "ELLIPSIS", "Quote contains an ellipsis: quotes must be continuous text from the article.", eid)
            if core.similarity(x, e.get("title", "")) >= 0.9:
                checks.add("FLAG", "QUOTE_IS_TITLE", "Quote repeats the headline: quote the article body.", eid)
        if REPOSTERS.search(url) or REPOSTERS.search(src):
            checks.add("FLAG", "SYNDICATED", "Looks like a repost (%s): use the original publisher's copy if one exists." % (core.host_of(url) or src), eid)
        elif WIRES.search(url):
            checks.add("INFO", "WIRE", "Wire release: the company's own newsroom copy is preferred if it exists.", eid)
        if e.get("opened") is False:
            checks.add("FIX", "NOT_OPENED", "Not opened: an entry needs its page read; move it to Couldn't open.", eid)
        if e.get("publisher") == "syndicated":
            checks.add("FLAG", "SYNDICATED", "Marked syndicated: find the original.", eid)
        e["_quotes"] = q[:3] if len(q) <= 3 else q
        kept.append(e)
    for i, x in enumerate(kept):
        for y in kept[i + 1:]:
            if core.similarity(x.get("title", ""), y.get("title", "")) >= 0.9:
                checks.add("FLAG", "NEAR_DUP", "Very similar to %s: the same company and event is one entry." % x.get("id"), y.get("id"))
    for x in p.get("left_out") or []:
        d = parse_iso(x.get("date"))
        if str(x.get("reason", "")).startswith("OUTSIDE_WINDOW") and d and start and end and start <= d <= end:
            checks.add("FLAG", "WINDOW_CHECK", "Left out as outside the window but dated %s, inside it: \"%s\"" % (d, x.get("title")))
    if not kept:
        checks.add("FIX", "EMPTY", "No entries.")
    kept.sort(key=lambda e: (-(parse_iso(e.get("date")) or dt.date.min).toordinal(), (e.get("source") or "").casefold(), (e.get("title") or "").casefold()))
    outs = render(slug, pd, p, meta, kept, dropped, checks)
    summary = {"slug": slug, "playbook_version": PLAYBOOK_VERSION, "built_at_et": core.now_et().strftime("%Y-%m-%d %H:%M"),
               "entries": len(kept), "left_out": len(p.get("left_out") or []) + len(dropped),
               "couldnt_open": len(p.get("couldnt_open") or []), "queries": len(p.get("queries") or []),
               "quotes": sum(len(e["_quotes"]) for e in kept),
               "checks": {lvl: checks.count(lvl) for lvl in core.Checks.ORDER}, "outputs": [core.rel(o) for o in outs]}
    core.save_json(pd / "pull_checks.json", {"summary": summary, "checks": checks.sorted()})
    return summary, checks


def _q(x):
    return ("\u201c%s\u201d" % x) if QUOTE_MARKS else x


def render(slug, pd, p, meta, kept, dropped, checks):
    md, hh = [], []
    P = lambda inner: '<p style="margin:0;">%s</p>' % inner  # noqa: E731
    for e in kept:
        d = parse_iso(e.get("date"))
        ds = long_date(d) if d else e.get("date", "")
        if ENTRY_LAYOUT == "one_line":
            md.append("%s - [%s](%s) - %s  " % (e["source"], e["title"], e["url"], ds))
            hh.append(P("<b>%s</b> &ndash; <a href=\"%s\">%s</a> &ndash; %s" % (core.esc(e["source"]), core.esc(e["url"]), core.esc(e["title"]), core.esc(ds))))
        else:
            md += ["**%s**  " % e["source"], "[%s](%s)  " % (e["title"], e["url"]), ds]
            hh += [P("<b>%s</b>" % core.esc(e["source"])), P('<a href="%s">%s</a>' % (core.esc(e["url"]), core.esc(e["title"]))), P(core.esc(ds))]
        md += ["- " + _q(x) for x in e["_quotes"]]
        hh.append('<ul style="margin-top:0;margin-bottom:0;">' + "".join('<li style="margin:0;">%s</li>' % core.esc(_q(x)) for x in e["_quotes"]) + "</ul>")
        md.append("")
        hh.append(P("&nbsp;"))
    p_md = pd / ("Pull_%s.md" % slug)
    p_md.write_text("\n".join(md).rstrip() + "\n", encoding="utf-8")
    p_html = pd / ("Pull_%s.html" % slug)
    p_html.write_text('<!doctype html>\n<html><head><meta charset="utf-8"><title>Article pull - %s</title></head>\n'
                      '<body style="font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#000;max-width:820px;margin:24px auto;padding:0 16px;">\n%s\n</body></html>\n'
                      % (core.esc(p.get("topic", slug)), "\n".join(hh)), encoding="utf-8")
    # Run notes
    n = ["# Pull run notes: for the reviewer (not part of the pull)", "",
         "- Article Pull Playbook v%s. Topic: %s. Window: %s to %s." % (PLAYBOOK_VERSION, p.get("topic"), p.get("start"), p.get("end")),
         "- Started %s ET; built %s ET." % (meta.get("started_et", "?"), core.now_et().strftime("%Y-%m-%d %H:%M")),
         "- Entries: %d. Left out: %d. Couldn't open: %d. Searches logged: %d." % (len(kept), len(p.get("left_out") or []) + len(dropped), len(p.get("couldnt_open") or []), len(p.get("queries") or [])),
         "", "## Searches run", "", "| Engine | Query | Result pages read | Read (ET) |", "|---|---|---|---|"]
    for q in p.get("queries") or []:
        n.append("| %s | %s | %s | %s |" % (q.get("engine", ""), str(q.get("query", "")).replace("|", "\\|"), q.get("pages_read", ""), q.get("read_at_et", "")))
    n += ["", "## Left out", "", "| Title | Source | Date | Reason |", "|---|---|---|---|"]
    for x in list(p.get("left_out") or []) + dropped:
        n.append("| %s | %s | %s | %s |" % (str(x.get("title", "")).replace("|", "\\|"), x.get("source", ""), x.get("date", ""), str(x.get("reason", "")).replace("|", "\\|")))
    n += ["", "## Couldn't open: check and quote by hand", ""]
    n += ["- %s (%s) %s - %s" % (x.get("title", ""), x.get("source", ""), x.get("url", ""), x.get("why", "")) for x in p.get("couldnt_open") or []] or ["- None."]
    n += ["", "## Gaps"] + (["- " + g for g in p.get("gaps") or []] or ["- None."])
    n += ["", "## Checks"] + ["- %s %s %s" % (c["level"], ("[%s]" % c["id"]) if c["id"] else "", c["message"]) for c in checks.sorted()]
    p_notes = pd / ("pull_run_notes_%s.md" % slug)
    p_notes.write_text("\n".join(n) + "\n", encoding="utf-8")
    # Review page
    css = ("body{font-family:-apple-system,Segoe UI,Calibri,Arial,sans-serif;color:#1d232a;background:#f6f7f8;margin:0}"
           ".wrap{max-width:1000px;margin:0 auto;padding:24px}.card{background:#fff;border:1px solid #dfe3e6;border-radius:10px;padding:14px 18px;margin:10px 0}"
           ".b{display:inline-block;font-size:11px;border-radius:999px;padding:1px 8px;margin-right:4px;border:1px solid #ccd3d8;background:#f2f4f5}"
           ".FIX{background:#ffe9d6;border-color:#f0b27a}.FLAG{background:#fff6d6;border-color:#e8d37a}.AUTO{background:#e3f3ee;border-color:#9fd3c4}"
           "table{border-collapse:collapse;width:100%;font-size:13px}td,th{border-top:1px solid #e6e9ec;padding:6px 8px;text-align:left;vertical-align:top}"
           ".note{font-size:12.5px;color:#4a5560;margin:3px 0}a{color:#0b57d0}")
    r = ['<!doctype html><html><head><meta charset="utf-8"><title>Pull review - %s</title><style>%s</style></head><body><div class="wrap">' % (core.esc(slug), css),
         "<h1 style='font-size:22px;margin:0'>Article pull review</h1><p class='note'>%s &middot; %s to %s &middot; %d entries &middot; %d left out &middot; %d couldn't open</p>"
         % (core.esc(p.get("topic", "")), core.esc(p.get("start", "")), core.esc(p.get("end", "")), len(kept), len(p.get("left_out") or []) + len(dropped), len(p.get("couldnt_open") or [])),
         "<div class='card'>Open <a href='Pull_%s.html'>the clean pull</a>, press Cmd+A then Cmd+C, and paste it where the pull goes. Check every FIX and FLAG below first.</div>" % core.esc(slug)]
    r.append("<div class='card'>")
    for e in kept:
        r.append("<p style='margin:10px 0 0'><b>%s</b> &middot; <a href='%s'>%s</a> &middot; %s</p>" % (core.esc(e["source"]), core.esc(e["url"]), core.esc(e["title"]), core.esc(e.get("date", ""))))
        r.append("<ul>" + "".join("<li>%s</li>" % core.esc(_q(x)) for x in e["_quotes"]) + "</ul>")
        for c in checks.for_item(e.get("id")):
            r.append("<p class='note'><span class='b %s'>%s</span>%s</p>" % (c["level"], c["level"], core.esc(c["message"])))
    r.append("</div><h2 style='font-size:17px'>Left out</h2><div class='card'><table><tr><th>Title</th><th>Source</th><th>Date</th><th>Reason</th></tr>")
    for x in list(p.get("left_out") or []) + dropped:
        r.append("<tr><td><a href='%s'>%s</a></td><td>%s</td><td>%s</td><td>%s</td></tr>" % (core.esc(x.get("url", "")), core.esc(x.get("title", "")), core.esc(x.get("source", "")), core.esc(x.get("date", "")), core.esc(x.get("reason", ""))))
    r.append("</table></div><h2 style='font-size:17px'>Couldn't open: check and quote by hand</h2><div class='card'><ul>")
    r += ["<li><a href='%s'>%s</a> (%s): %s</li>" % (core.esc(x.get("url", "")), core.esc(x.get("title", "")), core.esc(x.get("source", "")), core.esc(x.get("why", ""))) for x in p.get("couldnt_open") or []] or ["<li>None.</li>"]
    r.append("</ul></div><h2 style='font-size:17px'>All checks</h2><div class='card'><table>")
    r += ["<tr><td><span class='b %s'>%s</span></td><td>%s</td><td>%s</td></tr>" % (c["level"], c["level"], core.esc(c["id"] or ""), core.esc(c["message"])) for c in checks.sorted()]
    r.append("</table></div></div></body></html>")
    p_rev = pd / ("REVIEW_pull_%s.html" % slug)
    p_rev.write_text("\n".join(r), encoding="utf-8")
    return [p_md, p_html, p_notes, p_rev]


# ----------------------------------------------------------------------------
# apply-fixes and score
# ----------------------------------------------------------------------------
SETTABLE = {"source", "title", "url", "date", "quotes", "publisher", "opened"}


def apply_fixes(slug, fname):
    pd = pull_dir(slug)
    v = core.load_json(pd / fname)
    p = core.load_json(pd / "pull.json")
    by_id = {e.get("id"): e for e in p.get("entries") or []}
    applied, refused = [], []
    for f in v.get("fixes") or []:
        try:
            act = f.get("action")
            if act == "set":
                if f.get("field") not in SETTABLE or f.get("id") not in by_id:
                    raise ValueError("field not settable or id unknown")
                by_id[f["id"]][f["field"]] = f.get("value")
            elif act == "move_to_left_out":
                e = by_id.pop(f["id"])
                p["entries"] = [x for x in p["entries"] if x.get("id") != f["id"]]
                p.setdefault("left_out", []).append({"title": e.get("title"), "url": e.get("url"), "source": e.get("source"),
                                                     "date": e.get("date"), "reason": f.get("reason") or "OUT_OF_SCOPE: verifier"})
            elif act == "move_to_couldnt_open":
                e = by_id.pop(f["id"])
                p["entries"] = [x for x in p["entries"] if x.get("id") != f["id"]]
                p.setdefault("couldnt_open", []).append({"title": e.get("title"), "url": e.get("url"), "source": e.get("source"), "why": f.get("evidence", "")})
            else:
                raise ValueError("unknown action")
            applied.append(f)
        except Exception as ex:
            refused.append({"fix": f, "why": str(ex)})
    core.save_json(pd / "pull.json", p)
    log = pd / "pull_fixes_applied.json"
    prev = core.load_json(log) if log.exists() else []
    prev.append({"at_et": core.now_et().strftime("%Y-%m-%d %H:%M"), "file": fname, "applied": applied, "refused": refused})
    core.save_json(log, prev)
    return applied, refused


def score(slug, delivered_path, tool="Claude Code + Chrome (kit v3.2)"):
    pd = pull_dir(slug)
    p = core.load_json(pd / "pull.json")
    lines = [core.ws(x) for x in Path(delivered_path).read_text(encoding="utf-8", errors="replace").splitlines()]
    lines = [re.sub(r"^[\u2022\-\*\u00b7]\s*", "", x) for x in lines if x]
    delivered = []
    for x in lines:
        m = re.search(r"https?://\S+", x)
        title = core.ws(re.sub(r"https?://\S+", "", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", x))).strip(" -|")
        delivered.append({"title": title, "url": m.group(0) if m else ""})
    pools = [("entries", p.get("entries") or []), ("left_out", p.get("left_out") or []), ("couldnt_open", p.get("couldnt_open") or [])]
    result = {"found": [], "seen_but_left_out": [], "seen_but_couldnt_open": [], "missed": []}
    used = set()
    for dlv in delivered:
        best = None
        for pool, items in pools:
            for k, it in enumerate(items):
                key = (pool, k)
                if key in used:
                    continue
                r = 1.0 if (dlv["url"] and core.norm_url(dlv["url"]) == core.norm_url(it.get("url"))) else core.similarity(dlv["title"], it.get("title", ""))
                if r >= 0.8 and (best is None or r > best[0]):
                    best = (r, pool, k, it)
        if best is None:
            result["missed"].append(dlv["title"] or dlv["url"])
            continue
        used.add((best[1], best[2]))
        tag = {"entries": "found", "left_out": "seen_but_left_out", "couldnt_open": "seen_but_couldnt_open"}[best[1]]
        result[tag].append("%s  <->  %s%s" % (dlv["title"] or dlv["url"], best[3].get("title"), (" [%s]" % best[3].get("reason")) if best[1] == "left_out" else ""))
    ents = p.get("entries") or []
    extras = [e.get("title") for k, e in enumerate(ents) if ("entries", k) not in used]
    start, end = parse_iso(p.get("start")), parse_iso(p.get("end"))
    outside = sum(1 for e in ents if parse_iso(e.get("date")) and start and end and not (start <= parse_iso(e.get("date")) <= end))
    dups = sum(1 for e in ents if e.get("publisher") == "syndicated" or REPOSTERS.search(e.get("url") or ""))
    row = {"Date": core.now_et().date().isoformat(), "Playbook version": PLAYBOOK_VERSION, "Tool": tool, "Topic": p.get("topic"),
           "Time frame": "%s to %s" % (p.get("start"), p.get("end")), "Articles in the delivered pull": len(delivered),
           "Of those, found by the draft": len(result["found"]), "Articles in the draft": len(ents), "Outside the time frame": outside,
           "Duplicates or syndicated copies": dups, "Quotes": sum(len(e.get("quotes") or []) for e in ents),
           "Notes": "Kit v3.2 browser pull. Seen but left out: %d; couldn't open: %d; extra entries not in the delivered pull: %d."
                    % (len(result["seen_but_left_out"]), len(result["seen_but_couldnt_open"]), len(extras))}
    result.update({"row": row, "extras": extras, "recall": (len(result["found"]) / len(delivered)) if delivered else None})
    core.save_json(pd / "pull_score.json", result)
    log = core.RUNS / "pull_test_rows.csv"
    new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)
    return result


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
def cmd_validate(a):
    pp = pull_dir(a.slug) / "pull.json"
    if not pp.exists():
        print("pull.json: not found")
        sys.exit(1)
    try:
        p = core.load_json(pp)
    except json.JSONDecodeError as e:
        print("pull.json: not valid JSON - line %d column %d: %s" % (e.lineno, e.colno, e.msg))
        sys.exit(1)
    errs, warns = validate(p)
    for w in warns:
        print("WARNING: " + w)
    if errs:
        print("pull.json: %d problem(s):" % len(errs))
        for i, e in enumerate(errs, 1):
            print("  %d. %s" % (i, e))
        sys.exit(1)
    print("pull.json: OK")


def cmd_build(a):
    s, checks = build(a.slug)
    print("BUILD pull %s (playbook v%s): %d entries, %d quotes, %d left out, %d couldn't open, %d searches logged"
          % (a.slug, PLAYBOOK_VERSION, s["entries"], s["quotes"], s["left_out"], s["couldnt_open"], s["queries"]))
    print("  Checks: " + ", ".join("%s %d" % kv for kv in s["checks"].items()))
    for c in checks.sorted():
        if c["level"] in ("FIX", "AUTO"):
            print("  %-5s %-5s %s" % (c["level"], c["id"] or "", c["message"]))
    for o in s["outputs"]:
        print("  " + o)


def cmd_apply(a):
    applied, refused = apply_fixes(a.slug, a.file)
    print("Applied %d fix(es); refused %d." % (len(applied), len(refused)))
    for r in refused:
        print("  refused: %s (%s)" % (json.dumps(r["fix"], ensure_ascii=False)[:200], r["why"]))


def cmd_score(a):
    r = score(a.slug, a.delivered, a.tool)
    row = r["row"]
    print("SCORE pull %s: found %d of %d delivered articles%s" % (a.slug, row["Of those, found by the draft"], row["Articles in the delivered pull"],
                                                                 "" if r["recall"] is None else " (%.0f%%)" % (100 * r["recall"])))
    for k in ("found", "seen_but_left_out", "seen_but_couldnt_open", "missed"):
        for x in r[k]:
            print("  %s: %s" % (k.upper(), x))
    print("  Pull Tests row appended to runs/pull_test_rows.csv:")
    for k, v in row.items():
        print("    %s: %s" % (k, v))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Article pull fixed-rule tool (Playbook v%s)" % PLAYBOOK_VERSION)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("init")
    for f in ("--slug", "--topic", "--start", "--end"):
        p.add_argument(f, required=True)
    p.add_argument("--terms"); p.add_argument("--sources"); p.add_argument("--scope"); p.set_defaults(fn=cmd_init)
    p = sp.add_parser("now"); p.set_defaults(fn=lambda a: core.cmd_now(a))
    p = sp.add_parser("validate"); p.add_argument("--slug", required=True); p.set_defaults(fn=cmd_validate)
    p = sp.add_parser("build"); p.add_argument("--slug", required=True); p.set_defaults(fn=cmd_build)
    p = sp.add_parser("apply-fixes"); p.add_argument("--slug", required=True); p.add_argument("--file", default="pull_verification.json"); p.set_defaults(fn=cmd_apply)
    p = sp.add_parser("score"); p.add_argument("--slug", required=True); p.add_argument("--delivered", required=True)
    p.add_argument("--tool", default="Claude Code + Chrome (kit v3.2)"); p.set_defaults(fn=cmd_score)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
