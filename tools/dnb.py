#!/usr/bin/env python3
"""
dnb.py - fixed-rule build, check and scoring tool for DNB Draft 1 (DNB Playbook v3.0).

Python 3.8+ standard library only. Run it from the kit folder:
    python3 tools/dnb.py <command> [options]

Commands
  init [YYYY-MM-DD|today] [--quick] [--force]
        Start a run: edition date (US Eastern), runs/<date>/ folder, start time,
        and the issue pages to open.
  now   Print the current US Eastern time (agents use it for read times).
  validate --date D [--part a|b]
        Schema check of run_a.json / run_b.json. Agents run it before they return.
  build --date D
        Apply the fixed rules (title mechanics, order keys, sorting, layout,
        bullets 4-5 wording), run every check, and write Draft 1 (.md, .html),
        the review page, run notes and checks.
  apply-fixes --date D
        Apply the verifier's mechanical fixes (verification.json) to the run files.
  finalize --date D
        Stamp the end time, write run_summary.json, append runs/run_log.csv.
  score --date D [--sent FILE] [--review-minutes N] [--tool TEXT]
        Compare the run with the DNB that was sent; print Test Log values.

Nothing here sends email, opens a browser page, or reads anything outside runs/.
"""

import argparse
import csv
import datetime as dt
import difflib
import html
import json
import os
import re
import shutil
import sys
import unicodedata
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from pathlib import Path

PLAYBOOK_VERSION = "3.2"
ROOT = Path(__file__).resolve().parent.parent
RUNS = Path(os.environ.get("KIT_RUNS_DIR") or (ROOT / "runs"))

# ----------------------------------------------------------------------------
# Fixed reference data (DNB Playbook v3.0, Parts A-C)
# ----------------------------------------------------------------------------
SOURCES = [
    ("Ignites", "https://www.ignites.com/issue/"),
    ("Ignites Europe", "https://www.igniteseurope.com/issue/"),
    ("Ignites Asia", "https://www.ignitesasia.com/issue"),
    ("FundFire", "https://www.fundfire.com/issue"),
]
SOURCE_NAMES = [s[0] for s in SOURCES]
SOURCE_ORDER = {name: i for i, name in enumerate(SOURCE_NAMES)}
HOME_MARKET = {"Ignites": "US/Canada", "Ignites Europe": "Europe/UK",
               "Ignites Asia": "Asia", "FundFire": "US/Canada"}
ALLOWED_DOMAINS = ("ignites.com", "igniteseurope.com", "ignitesasia.com", "fundfire.com", "ft.com")

SUBSECTIONS = ["Asset Management", "BBH Competitors", "Asset Servicing", "Asset Owners", "Banking",
               "Insurance", "Technology", "Digital Assets", "Macroeconomics/Markets", "Regulatory"]
REGION_CODE = {"Global": 1, "Asia": 2, "Europe/UK": 3, "US/Canada": 4, "LATAM": 5}
SCOPES = ["industry", "region", "country", "organization"]
KINDS = ["news", "opinion", "video"]
STATUSES = ["draft", "skip_label", "duplicate", "leave_out", "out_of_scope", "not_news"]
SKIP_LABELS = ["partner content", "paid post", "from fundfire alts", "the exchange", "in case you missed it"]  # paid post: v3.2
LEAVE_OUT = {
    "LO1": "Exchange trading hours and market operations",
    "LO2": "Pure private equity deals and sports investments",
    "LO3": "Election and political-outlook stories",
    "LO4": "Stories only about wealth management or private banking",
    "LO5": "A firm's perks, clubs, or offerings for its own clients",
    "LO6": "A single hedge fund's strategy or performance",
    "LO7": "Shareholder votes at a single company",
    "LO8": "Tax stories, judged by the headline (except a new tax rule's cost to asset managers or servicers)",
}
TIE_BREAKS = ["TB1", "TB2", "TB3", "TB4", "TB5", "TB6", "TB7", "TB8"]

ACCESS_LINE = "Unable to access an article? Please email research-team@example.com for a copy."

TE_PAGES = {
    "futures": "https://tradingeconomics.com/united-states/stock-market",
    "yields": "https://tradingeconomics.com/united-states/government-bond-yield",
    "dollar": "https://tradingeconomics.com/united-states/currency",
    "crude": "https://tradingeconomics.com/commodity/crude-oil",
    "gold": "https://tradingeconomics.com/commodity/gold",
}
TE_CALENDAR = "https://tradingeconomics.com/united-states/calendar"

# Bullet 5 topic list, in topic-list order: (name exactly as written in the DNB, fixed link or None)
TOPICS = [
    ("US 3-month bill auction", None),
    ("6-month bill auction", None),
    ("ISM services PMI", "https://tradingeconomics.com/united-states/non-manufacturing-pmi"),
    ("EIA crude oil stocks change", "https://tradingeconomics.com/united-states/crude-oil-stocks-change"),
    ("EIA crude oil imports change", "https://tradingeconomics.com/united-states/crude-oil-imports"),
    ("ADP employment change", None),
    ("API crude oil stock change", "https://tradingeconomics.com/united-states/api-crude-oil-stock-change"),
    ("Initial jobless claims", "https://tradingeconomics.com/united-states/jobless-claims"),
    ("ISM manufacturing PMI", "https://tradingeconomics.com/united-states/business-confidence"),
    ("JOLTS job openings", None),
    ("Personal income", None),
    ("Personal spending", None),
]
TOPIC_INDEX = {name.casefold(): i for i, (name, _) in enumerate(TOPICS)}
NO_RELEASES = "There are no major US economic news releases today."

UP_WORDS = ["gained", "rose", "increased", "climbed", "jumped"]
DOWN_WORDS = ["fell", "dropped", "dipped", "decreased", "declined"]
NUM_WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

# Capital longitude, used only to run country stories east to west within one order key.
COUNTRY_LON = {
    "new zealand": 174.78, "japan": 139.69, "south korea": 126.98, "korea": 126.98, "taiwan": 121.56,
    "philippines": 120.98, "china": 116.40, "hong kong": 114.17, "macau": 113.54, "indonesia": 106.85,
    "vietnam": 105.83, "singapore": 103.82, "malaysia": 101.69, "thailand": 100.50, "india": 77.21,
    "australia": 149.13, "uae": 54.37, "qatar": 51.53, "saudi arabia": 46.68, "israel": 35.21,
    "russia": 37.62, "turkey": 32.85, "finland": 24.94, "greece": 23.73, "poland": 21.01,
    "sweden": 18.07, "austria": 16.37, "germany": 13.40, "denmark": 12.57, "italy": 12.50,
    "norway": 10.75, "switzerland": 7.45, "luxembourg": 6.13, "netherlands": 4.90, "belgium": 4.35,
    "france": 2.35, "uk": -0.13, "united kingdom": -0.13, "spain": -3.70, "ireland": -6.26,
    "portugal": -9.14, "iceland": -21.94, "brazil": -47.88, "argentina": -58.38, "chile": -70.67,
    "colombia": -74.07, "canada": -75.70, "us": -77.04, "united states": -77.04, "peru": -77.05,
    "mexico": -99.13,
}

BRIT_TO_US = {
    "capitalise": "capitalize", "capitalised": "capitalized", "capitalises": "capitalizes",
    "capitalising": "capitalizing", "capitalisation": "capitalization",
    "defence": "defense", "defences": "defenses", "offence": "offense", "offences": "offenses",
    "centre": "center", "centres": "centers",
    "organisation": "organization", "organisations": "organizations", "organise": "organize",
    "organised": "organized", "organises": "organizes", "organising": "organizing",
    "prioritise": "prioritize", "prioritises": "prioritizes", "prioritised": "prioritized",
    "prioritising": "prioritizing", "prioritisation": "prioritization",
    "tokenise": "tokenize", "tokenised": "tokenized", "tokenises": "tokenizes", "tokenising": "tokenizing",
    "tokenisation": "tokenization",
    "digitise": "digitize", "digitised": "digitized", "digitising": "digitizing", "digitisation": "digitization",
    "optimise": "optimize", "optimised": "optimized", "optimising": "optimizing", "optimisation": "optimization",
    "realise": "realize", "realised": "realized", "realises": "realizes", "realising": "realizing",
    "recognise": "recognize", "recognised": "recognized", "recognises": "recognizes", "recognising": "recognizing",
    "authorise": "authorize", "authorised": "authorized", "authorises": "authorizes", "authorising": "authorizing",
    "authorisation": "authorization", "authorisations": "authorizations",
    "harmonise": "harmonize", "harmonised": "harmonized", "harmonisation": "harmonization",
    "standardise": "standardize", "standardised": "standardized", "standardisation": "standardization",
    "modernise": "modernize", "modernised": "modernized", "modernising": "modernizing", "modernisation": "modernization",
    "utilise": "utilize", "utilised": "utilized", "utilisation": "utilization",
    "mobilise": "mobilize", "mobilised": "mobilized", "mobilising": "mobilizing",
    "minimise": "minimize", "minimised": "minimized", "maximise": "maximize", "maximised": "maximized",
    "emphasise": "emphasize", "emphasised": "emphasized", "emphasises": "emphasizes",
    "summarise": "summarize", "summarised": "summarized",
    "stabilise": "stabilize", "stabilised": "stabilized", "stabilises": "stabilizes",
    "centralise": "centralize", "centralised": "centralized", "decentralise": "decentralize",
    "decentralised": "decentralized",
    "finalise": "finalize", "finalised": "finalized", "finalises": "finalizes", "finalising": "finalizing",
    "specialise": "specialize", "specialised": "specialized", "specialises": "specializes",
    "customise": "customize", "customised": "customized", "customisation": "customization",
    "monetise": "monetize", "monetised": "monetized", "monetisation": "monetization",
    "incentivise": "incentivize", "incentivised": "incentivized",
    "scrutinise": "scrutinize", "scrutinised": "scrutinized",
    "criticise": "criticize", "criticised": "criticized", "criticises": "criticizes",
    "privatise": "privatize", "privatised": "privatized", "privatisation": "privatization",
    "normalise": "normalize", "normalised": "normalized", "normalisation": "normalization",
    "securitise": "securitize", "securitised": "securitized", "securitisation": "securitization",
    "localise": "localize", "localised": "localized", "globalisation": "globalization",
    "democratise": "democratize", "democratised": "democratized", "democratisation": "democratization",
    "rationalise": "rationalize", "rationalised": "rationalized", "rationalisation": "rationalization",
    "behaviour": "behavior", "behaviours": "behaviors", "behavioural": "behavioral",
    "favour": "favor", "favours": "favors", "favoured": "favored", "favourable": "favorable",
    "favourite": "favorite", "colour": "color", "colours": "colors", "honour": "honor", "honours": "honors",
    "lustre": "luster", "licence": "license", "licences": "licenses", "catalogue": "catalog",
    "grey": "gray", "manoeuvre": "maneuver", "fulfil": "fulfill", "enrolment": "enrollment",
    "instalment": "installment", "modelling": "modeling", "modelled": "modeled", "labelled": "labeled",
    "labelling": "labeling", "fuelled": "fueled", "fuelling": "fueling", "signalled": "signaled",
    "signalling": "signaling", "totalled": "totaled", "travelling": "traveling", "travelled": "traveled",
    "sceptic": "skeptic", "sceptical": "skeptical", "scepticism": "skepticism", "ageing": "aging",
    "judgement": "judgment",
}
BRIT_FLAG_ONLY = {"programme", "programmes", "labour", "cheque", "cheques"}

ACRONYM_FIX = {
    "Esma": "ESMA", "Finra": "FINRA", "Iosco": "IOSCO", "Ucits": "UCITS", "Eltif": "ELTIF", "Eltifs": "ELTIFs",
    "Ltaf": "LTAF", "Ltafs": "LTAFs", "Mifid": "MiFID", "Sfdr": "SFDR", "Esg": "ESG", "Etf": "ETF",
    "Etfs": "ETFs", "Cftc": "CFTC", "Fasb": "FASB", "Dtcc": "DTCC", "Isda": "ISDA", "Ofac": "OFAC",
    "Cssf": "CSSF", "Bafin": "BaFin", "Hkma": "HKMA", "Csrc": "CSRC", "Opec": "OPEC", "Fca": "FCA",
    "Fsb": "FSB", "Pboc": "PBoC",
}
ACRONYMS_OK = set(ACRONYM_FIX.values()) | {"US", "UK", "EU", "ETF", "ETFs", "SMA", "SMAs", "PE", "AI", "CIT",
                                           "CITs", "SEC", "MAS", "SFC", "OCIO", "RIA", "LP", "LPs", "GP", "GPs"}

CURRENCY = r"(?:US\$|HK\$|S\$|A\$|C\$|NZ\$|R\$|\$|€|£|¥|Rmb|RMB|CHF|SEK|NOK|DKK)"
AMOUNT_RE = re.compile(r"(?<![\w$€£¥])(?P<cur>" + CURRENCY + r")?(?P<num>\d[\d,]*(?:\.\d+)?)\s?"
                       r"(?P<suf>mn|bn|tn|trn|m|b|t|M|B|T)(?!\w)")

# Keyword checks (each one only raises a FLAG for the reviewer; none moves a story).
RX = lambda p, flags=re.I: re.compile(p, flags)  # noqa: E731
# BBH Competitors (Playbook A6, v3.1). Asset servicing specialists, then banks whose other businesses go elsewhere.
KW_COMPETITOR = RX(r"\b(Northern Trust|SGSS|Soci[eé]t[eé] G[eé]n[eé]rale Securities Services|State Street|BNY(?: Mellon)?|CACEIS)\b")
KW_BANK_COMPETITOR = re.compile(r"\b(BNP Paribas|BNPP|HSBC|J\.\s?P\.\s?Morgan|JP Morgan|JPMorgan(?: Chase)?|JPM|U\.S\. Bank|US Bank|U\.S\. Bancorp|US Bancorp|Citi|Citigroup|Citibank)\b")
KW_SERVICING = re.compile(r"(?i:\b(custod\w*|securities services|investor services|fund services|asset servicing|fund administrat\w*|fund admin|fund accounting|transfer agen\w*|depositar\w*))|\bTA\b")
KW_DIGITAL = RX(r"\b(crypto\w*|bitcoin|ether(?:eum)?|stablecoin\w*|tokeni[sz]\w*|blockchain|DLT|digital[- ]assets?|on-chain|web3)\b")
KW_AI = re.compile(r"\b(AI|GenAI|LLMs?|ChatGPT|[Aa]gentic|[Aa]rtificial intelligence|[Mm]achine learning|[Gg]enerative)\b")
KW_OUTAGE = RX(r"\b(outages?|hack\w*|cyber\w*|breach\w*|ransomware|phishing)\b")
KW_REGULATOR = re.compile(r"\b(SEC|FCA|ESMA|FINRA|CFTC|CSSF|MAS|SFC|CSRC|HKMA|BaFin|AMF|Consob|FSA|FSB|IOSCO|PRA|DOL|[Rr]egulators?|[Ww]atchdogs?|[Ee]nforcement|[Ff]ined|[Ff]ines|[Pp]enalt\w*)\b")
KW_TAX = RX(r"\btax\w*")
KW_OUT_MARKET = re.compile(r"\b(Korea|Korean|Taiwan|Taiwanese|India|Indian|Australia|Australian|Indonesia|Indonesian|"
                           r"Thailand|Thai|Malaysia|Malaysian|Philippines|Philippine|Vietnam|Vietnamese|UAE|Emirati|Dubai|"
                           r"Abu Dhabi|Saudi|Qatar|Qatari|Brazil|Brazilian|Argentina|New Zealand)\b")
KW_LATAM = re.compile(r"\b(Chile|Chilean|Mexico|Mexican|Peru|Peruvian|Colombia|Colombian)\b")
KW_IN_MARKET = re.compile(r"\b(China|Chinese|Japan|Japanese|Singapore|Singaporean|Hong Kong|APAC|Asia|Asian|UK|British|"
                          r"Britain|Ireland|Irish|Luxembourg|Europe|European|US|American|Canada|Canadian)\b")
LO_EVIDENCE = {
    "LO1": RX(r"trading hours|lunch break|market hours|trading day|opening hours|closing auction|trading session|exchange (?:hours|operations)"),
    "LO2": RX(r"private equity|\bPE\b|buyout|\bLBO\b|sports?|team|league|stadium|\bNFL\b|\bNBA\b|\bMLB\b|\bNHL\b|soccer|football|Formula 1|\bF1\b"),
    "LO3": RX(r"election|elect\w*|ballot|politic\w*|Trump|Harris|Biden|Congress|Senate|campaign|midterm"),
    "LO4": RX(r"wealth|private bank\w*|adviser|advisor|\bRIA\b|broker-dealer|family office|\bHNW\b|high-net-worth|financial planner"),
    "LO5": RX(r"club|perk|concierge|loyalty|gala|tickets?|members?\b"),
    "LO6": RX(r"hedge fund"),
    "LO7": RX(r"shareholder|\bvotes?\b|no-confidence|proxy|\bAGM\b|annual meeting|activist"),
    "LO8": RX(r"\btax\w*"),
}


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def now_et():
    try:
        from zoneinfo import ZoneInfo  # Python 3.9+
        return dt.datetime.now(ZoneInfo("America/New_York"))
    except Exception:
        return dt.datetime.now()


def fmt_clock(t):
    return t.strftime("%H:%M")


def date_line(d):
    return "%s, %s %d, %d" % (WEEKDAYS[d.weekday()], MONTHS[d.month - 1], d.day, d.year)


def parse_date(s):
    if s in (None, "", "today"):
        return now_et().date()
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        sys.exit("Date must be YYYY-MM-DD or 'today' (got %r)" % s)


def run_dir(d):
    return RUNS / d.isoformat()


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def esc(s):
    return html.escape(str(s), quote=True)


def rel(p):
    try:
        return str(Path(p).resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def host_of(url):
    m = re.match(r"^https?://([^/:?#]+)", url or "", re.I)
    return m.group(1).lower() if m else ""


def domain_ok(url):
    h = host_of(url)
    return any(h == d or h.endswith("." + d) for d in ALLOWED_DOMAINS)


def norm_url(u):
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    return u.rstrip("/")


def norm_quotes(s):
    return (s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
             .replace("\u2013", "-").replace("\u2014", "-"))


def ws(s):
    return re.sub(r"\s+", " ", s or "").strip()


def norm_title(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = norm_quotes(s)
    s = re.sub(r"^(opinion|video)\s*:\s*", "", s, flags=re.I)
    s = re.sub(r"\s*\(report\)\s*$", "", s, flags=re.I)
    s = s.casefold()
    s = re.sub(r"[^\w\s$€£%]", " ", s)
    return ws(s)


def similarity(a, b):
    a, b = norm_title(a), norm_title(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    r = difflib.SequenceMatcher(None, a, b).ratio()
    if len(a) >= 25 and len(b) >= 25 and (a in b or b in a):
        r = max(r, 0.9)
    return r


class Checks:
    """Collects check results. Levels: BLOCKER, FIX, AUTO, FLAG, INFO."""
    ORDER = ["BLOCKER", "FIX", "AUTO", "FLAG", "INFO"]

    def __init__(self):
        self.items = []

    def add(self, level, code, message, item_id=None):
        self.items.append({"level": level, "code": code, "id": item_id, "message": message})

    def count(self, level):
        return sum(1 for c in self.items if c["level"] == level)

    def for_item(self, item_id, levels=("BLOCKER", "FIX", "AUTO", "FLAG")):
        return [c for c in self.items if c["id"] == item_id and c["level"] in levels]

    def sorted(self):
        return sorted(self.items, key=lambda c: (self.ORDER.index(c["level"]), c["id"] or "", c["code"]))


# ----------------------------------------------------------------------------
# Title mechanics (Part A8 / C2): only changes the rules require
# ----------------------------------------------------------------------------
def _amount(m):
    cur, num, suf = m.group("cur") or "", m.group("num"), m.group("suf")
    s = suf.lower()
    if not cur and s not in ("mn", "bn", "tn", "trn"):
        return m.group(0)
    word = {"mn": "million", "m": "million", "bn": "billion", "b": "billion",
            "tn": "trillion", "trn": "trillion", "t": "trillion"}[s]
    if cur == "US$":
        cur = "$"
    if cur[:1].isalpha():  # a currency written as letters takes a space: Rmb 36 billion (v3.2)
        cur += " "
    return "%s%s %s" % (cur, num, word)


def _is_sentence_start(text, start):
    before = text[:start].rstrip()
    if not before:
        return True
    if before.endswith(":") or before.endswith(";"):
        return True
    return bool(re.fullmatch(r"(?:Opinion|Video):", before))


def mechanical_title(title, kind="news", is_report=False, notes=None):
    """Apply the title rules a fixed script can apply without judgment. `notes` collects what changed."""
    if notes is None:
        notes = []
    t = ws(unicodedata.normalize("NFC", title or ""))
    orig = t
    # Prefixes: Opinion / Video (rule A8.6). Normalize an existing prefix first.
    while True:  # normalize an existing prefix, and collapse a repeated one
        t2 = re.sub(r"^(opinion)\s*:\s*(?:opinion\s*:\s*)*", "Opinion: ", t, flags=re.I)
        t2 = re.sub(r"^(video)\s*:\s*(?:video\s*:\s*)*", "Video: ", t2, flags=re.I)
        if t2 == t:
            break
        t = t2
    if kind == "opinion" and not t.startswith("Opinion: "):
        t = "Opinion: " + t
    if kind == "video" and not t.startswith("Video: "):
        t = "Video: " + t
    # No periods in abbreviations (A8.3)
    t = re.sub(r"\bU\.S\.", "US", t)
    t = re.sub(r"\bU\.K\.", "UK", t)
    t = re.sub(r"\bE\.U\.", "EU", t)
    t = re.sub(r"\bU\.N\.", "UN", t)
    t = re.sub(r"\b(?:[A-Z]\.){2,}(?=\s)", lambda m: m.group(0).replace(".", ""), t)  # initials: J.P. Morgan -> JP Morgan (v3.2)
    t = re.sub(r"(\d)\s?a\.m\.", r"\1am", t)
    t = re.sub(r"(\d)\s?p\.m\.", r"\1pm", t)
    # Amounts written out (A8.5)
    t = re.sub(r"US\$(?=\d)", "$", t)
    t = AMOUNT_RE.sub(_amount, t)
    # Regulator and product acronyms in capitals (A8.2)
    for wrong, right in ACRONYM_FIX.items():
        t = re.sub(r"\b%s\b" % re.escape(wrong), right, t)

    # American spelling, inside quotes too (A8.4)
    def brit(m):
        w = m.group(0)
        low = w.lower()
        if low in BRIT_TO_US:
            rep = BRIT_TO_US[low]
            if w == low:
                return rep
            if w[0].isupper() and w[1:] == low[1:] and _is_sentence_start(t, m.start()):
                return rep[0].upper() + rep[1:]
            notes.append("FLAG:British spelling '%s' left as is (capitalized mid-title, may be a name)" % w)
            return w
        if low in BRIT_FLAG_ONLY:
            notes.append("FLAG:'%s' may need American spelling (left as is: often part of a name)" % w)
        return w
    t = re.sub(r"[A-Za-z]+", brit, t)

    # Capitalize the first word, and the first word after a colon or semicolon (A8.2)
    def cap_after(m):
        word = m.group(2)
        if re.match(r"^[a-z]+[A-Z]", word):  # iShares, eToro: leave
            return m.group(0)
        return m.group(1) + word[0].upper() + word[1:]
    t = re.sub(r"([:;]\s+['\"\u2018\u201c]?)([a-z][\w'\u2019-]*)", cap_after, t)
    first = re.match(r"^(['\"\u2018\u201c]?)([a-z][\w'\u2019-]*)", t)
    if first and not re.match(r"^[a-z]+[A-Z]", first.group(2)):
        t = first.group(1) + first.group(2)[0].upper() + first.group(2)[1:] + t[first.end():]
    # Report suffix (A8.6)
    if is_report and not re.search(r"(\(Report\)|:\s*Report)\s*$", t):
        t = t + " (Report)"
    if t != orig:
        notes.append("AUTO:title mechanics: '%s' -> '%s'" % (orig, t))
    return t


def skeleton(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = norm_quotes(s)
    return ws(s).casefold()


def merge_case(pub, agent):
    """Publication's characters and punctuation, agent's letter case (sentence-case decisions)."""
    a, b = ws(pub), ws(agent)
    if len(a) != len(b):
        return b
    out = []
    for ca, cb in zip(a, b):
        out.append(cb if (ca.isalpha() and ca.casefold() == cb.casefold()) else ca)
    return "".join(out)


def looks_title_case(t):
    body = re.sub(r"^(Opinion|Video):\s*", "", t)
    parts = re.split(r"[:;]\s+", body)
    words = []
    for p in parts:
        ws_ = re.findall(r"[A-Za-z][A-Za-z'\u2019-]*", p)
        words.extend(ws_[1:])
    words = [w for w in words if len(w) >= 4 and w not in ACRONYMS_OK and not w.isupper()]
    if len(words) < 4:
        return False
    caps = sum(1 for w in words if w[0].isupper())
    return caps / len(words) >= 0.75


def final_title(item, checks):
    """Decide the title that runs, enforcing 'change only what the rules require'."""
    notes_raw, notes_agent = [], []
    kind = item.get("kind", "news")
    is_report = bool(item.get("is_report"))
    raw_m = mechanical_title(item.get("raw_title", ""), kind, is_report, notes_raw)
    agent = item.get("title") or item.get("raw_title", "")
    agent_m = mechanical_title(agent, kind, is_report, notes_agent)
    reverted = False
    if skeleton(agent_m) == skeleton(raw_m):
        t = merge_case(raw_m, agent_m)
        t = mechanical_title(t, kind, is_report, [])  # re-apply capitalization after merge (idempotent)
    else:
        t = raw_m
        reverted = True
        checks.add("AUTO", "TITLE_REVERTED",
                   "Agent title changed words or punctuation beyond the title rules; used the publication's wording "
                   "with the rules applied. Agent had: '%s'. Check letter case." % agent, item["id"])
    for n in notes_raw:
        level, msg = n.split(":", 1)
        if level == "FLAG":
            checks.add("FLAG", "SPELLING", msg, item["id"])
    if not reverted and ws(t) != ws(item.get("title") or ""):
        checks.add("AUTO", "TITLE_FIXED", "Title set to '%s' (agent had '%s')." % (t, item.get("title")), item["id"])
    if looks_title_case(t):
        checks.add("FLAG", "TITLE_CASE", "Title looks like Title Case; the DNB uses sentence case (proper nouns and acronyms keep capitals).", item["id"])
    raw_digits = re.findall(r"\d", item.get("raw_title", ""))
    out_digits = re.findall(r"\d", t)
    if len(out_digits) < len(raw_digits):
        checks.add("FIX", "NUMERAL", "A numeral from the publication's headline is missing; numerals are never spelled out.", item["id"])
    return t


# ----------------------------------------------------------------------------
# Order keys and sorting (Part A9 / C3)
# ----------------------------------------------------------------------------
def order_key(item):
    kind, scope = item.get("kind", "news"), item.get("scope", "industry")
    region = 0 if scope == "industry" else REGION_CODE.get(item.get("market", ""), 0)
    if kind == "opinion":
        return (3, region, 0)
    if kind == "video":
        return (4, region, 0)
    if scope == "industry":
        return (1, 0, 0)
    return (2, region, {"region": 1, "country": 2, "organization": 3}.get(scope, 3))


def key_str(k):
    return "%d.%d.%d" % k


def title_sort_key(title):
    s = re.sub(r"^(Opinion|Video):\s*", "", title)
    s = s.lstrip("'\"\u2018\u2019\u201c\u201d([ ")
    first = s[:1]
    return (0 if (first in "$€£¥" or first.isdigit()) else 1, s.casefold())


def within_key_sort(item):
    k = item["_key"]
    if k[2] == 2:
        country = (item.get("country") or "").strip().casefold()
        lon = COUNTRY_LON.get(country)
        state = (item.get("us_state") or "").strip()
        return (0 if lon is not None else 1, -(lon if lon is not None else 0), 1 if state else 0,
                state.casefold(), title_sort_key(item["_title"]))
    return (0, 0, 0, "", title_sort_key(item["_title"]))


# ----------------------------------------------------------------------------
# Validation of agent files
# ----------------------------------------------------------------------------
def validate_run_a(a, edition):
    errs, warns = [], []
    if not isinstance(a, dict):
        return ["run_a.json is not a JSON object"], warns
    if a.get("edition_date") != edition.isoformat():
        errs.append("edition_date is %r; expected %r" % (a.get("edition_date"), edition.isoformat()))
    srcs = a.get("sources")
    if not isinstance(srcs, list) or [s.get("publication") for s in srcs if isinstance(s, dict)] != SOURCE_NAMES:
        errs.append("sources must list exactly, in order: %s" % ", ".join(SOURCE_NAMES))
        srcs = [s for s in (srcs or []) if isinstance(s, dict)]
    for s in srcs:
        for f in ("issue_url", "issue_date_shown", "issue_date", "items_on_page"):
            if f not in s:
                errs.append("source %s: missing %s" % (s.get("publication"), f))
        if s.get("issue_date") and s.get("issue_date") != edition.isoformat():
            errs.append("source %s: issue_date %s is not the edition date %s" % (s.get("publication"), s.get("issue_date"), edition.isoformat()))
        if "items_on_page" in s and not isinstance(s.get("items_on_page"), int):
            errs.append("source %s: items_on_page must be a whole number" % s.get("publication"))
    items = a.get("items")
    if not isinstance(items, list) or not items:
        errs.append("items must be a non-empty list")
        return errs, warns
    ids = set()
    for i, it in enumerate(items):
        where = "item %d (%s)" % (i + 1, it.get("id") if isinstance(it, dict) else "?")
        if not isinstance(it, dict):
            errs.append(where + ": not an object")
            continue
        iid = it.get("id")
        if not iid or iid in ids:
            errs.append(where + ": id missing or repeated")
        ids.add(iid)
        if it.get("publication") not in SOURCE_NAMES:
            errs.append(where + ": publication must be one of " + ", ".join(SOURCE_NAMES))
        if not isinstance(it.get("position"), int):
            errs.append(where + ": position must be a whole number (order on the issue page)")
        if not ws(it.get("raw_title")):
            errs.append(where + ": raw_title is empty")
        if not re.match(r"^https?://", it.get("url") or ""):
            errs.append(where + ": url must be the full link copied from the issue page")
        if it.get("kind") not in KINDS:
            errs.append(where + ": kind must be one of " + ", ".join(KINDS))
        st = it.get("status")
        if st not in STATUSES:
            errs.append(where + ": status must be one of " + ", ".join(STATUSES))
            continue
        if st == "draft":
            if it.get("subsection") not in SUBSECTIONS:
                errs.append(where + ": subsection must be one of the ten headings, exactly")
            if it.get("scope") not in SCOPES:
                errs.append(where + ": scope must be one of " + ", ".join(SCOPES))
            if it.get("scope") != "industry" and it.get("market") not in REGION_CODE:
                warns.append(where + ": market missing or invalid; the build will use the publication's home market")
            if it.get("scope") == "country" and not ws(it.get("country")):
                errs.append(where + ": country is required when scope is country")
            tb = it.get("tie_break") or ""
            if tb and tb not in TIE_BREAKS:
                errs.append(where + ": tie_break must be empty or one of " + ", ".join(TIE_BREAKS))
        else:
            reason = ws(it.get("reason"))
            need = {"skip_label": "SKIP", "duplicate": "DUP", "out_of_scope": "OS", "not_news": "NN"}.get(st)
            if st == "leave_out":
                if not re.match(r"^LO[1-8]\b", reason):
                    errs.append(where + ": leave_out reason must start with LO1-LO8")
            elif not reason.startswith(need or ""):
                errs.append(where + ": %s reason must start with %s" % (st, need))
            if st == "duplicate" and not it.get("duplicate_of"):
                errs.append(where + ": duplicate_of must name the id of the copy that was kept")
    for it in items:
        if isinstance(it, dict) and it.get("status") == "duplicate" and it.get("duplicate_of") not in ids:
            errs.append("item %s: duplicate_of %r is not an item id" % (it.get("id"), it.get("duplicate_of")))
    by_pub = {}
    for it in items:
        if isinstance(it, dict):
            by_pub.setdefault(it.get("publication"), []).append(it)
    for s in srcs:
        n = len(by_pub.get(s.get("publication"), []))
        if isinstance(s.get("items_on_page"), int) and n != s["items_on_page"]:
            errs.append("source %s: items_on_page is %d but %d items are listed; every issue-page item must be listed once"
                        % (s.get("publication"), s["items_on_page"], n))
    return errs, warns


def validate_run_b(b, edition):
    errs, warns = [], []
    if not isinstance(b, dict):
        return ["run_b.json is not a JSON object"], warns
    if b.get("edition_date") != edition.isoformat():
        errs.append("edition_date is %r; expected %r" % (b.get("edition_date"), edition.isoformat()))
    ins = b.get("instruments")
    if not isinstance(ins, dict):
        errs.append("instruments must be an object with futures, yields, dollar, crude, gold")
        ins = {}
    for k in TE_PAGES:
        x = ins.get(k)
        if not isinstance(x, dict):
            errs.append("instruments.%s missing" % k)
            continue
        if x.get("status") == "unavailable":
            continue
        for f in ("url", "read_at_et", "stats_sentence"):
            if not ws(x.get(f)):
                errs.append("instruments.%s.%s missing (or set status to 'unavailable' and explain in gaps)" % (k, f))
        need = ["change_pp", "level"] if k == "yields" else (["change"] if k == "futures" else ["change", "level"])
        for f in need:
            if _dec(x.get(f)) is None:
                errs.append("instruments.%s.%s must be a number copied from the Stats sentence" % (k, f))
    cal = b.get("calendar")
    if not isinstance(cal, dict) or cal.get("status") not in ("read", "unreadable"):
        errs.append("calendar.status must be 'read' or 'unreadable'")
    elif cal.get("status") == "read":
        for i, e in enumerate(cal.get("events") or []):
            if (e.get("name") or "").casefold() not in TOPIC_INDEX:
                errs.append("calendar event %d: name %r is not on the topic list (use the exact topic-list name)" % (i + 1, e.get("name")))
            if _minutes(e.get("time_et")) is None:
                errs.append("calendar event %d: time_et %r not understood (use e.g. '8:30 am')" % (i + 1, e.get("time_et")))
    return errs, warns


def _dec(v):
    if v is None:
        return None
    s = str(v).strip().replace("\u2212", "-").replace(",", "").replace("%", "").replace("+", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def _minutes(t):
    if not t:
        return None
    s = str(t).strip().lower().replace(".", "")
    m = re.match(r"^(\d{1,2}):(\d{2})\s*(am|pm)?(?:\s*et)?$", s)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2)), m.group(3)
    if ap == "pm" and h != 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    if h > 23 or mi > 59:
        return None
    return h * 60 + mi


def _clock_text(minutes):
    h, m = divmod(minutes, 60)
    ap = "am" if h < 12 else "pm"
    h12 = h % 12 or 12
    return "%d:%02d %s ET" % (h12, m, ap)


# ----------------------------------------------------------------------------
# Bullets 4 and 5 (Part B4-B5 / C4): composed from copied figures
# ----------------------------------------------------------------------------
NEG_WORDS = RX(r"\b(fell|falls?|falling|lost|losing|loses|down|declin\w*|decreas\w*|drop\w*|dipped|dips?|eased?|easing|lower|retreat\w*|slid|slipp\w*|shed)\b")
POS_WORDS = RX(r"\b(rose|rises?|rising|gain\w*|up|increas\w*|climb\w*|jump\w*|advanc\w*|higher|rall\w*|added|adds?)\b")


def _numbers_in(text):
    out = []
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", text or ""):
        d = _dec(m.group(0))
        if d is not None:
            out.append(d)
    return out


def _check_instrument(key, x, checks):
    cid = "B4-" + key
    if not isinstance(x, dict) or x.get("status") == "unavailable":
        checks.add("FIX", "B4_MISSING", "%s: no figure (agent marked it unavailable); bullet 4 shows <> there." % key, cid)
        return False
    ok = True
    if norm_url(x.get("url")) != norm_url(TE_PAGES[key]):
        checks.add("FLAG", "B4_URL", "%s: page read was %s, not the playbook page %s." % (key, x.get("url"), TE_PAGES[key]), cid)
    sent = x.get("stats_sentence") or ""
    nums = _numbers_in(sent)
    chg = _dec(x.get("change_pp") if key == "yields" else x.get("change"))
    if chg is None:
        checks.add("FIX", "B4_CHANGE", "%s: change missing or not a number." % key, cid)
        return False
    candidates = [abs(n) for n in nums]
    if key == "yields":
        candidates += [abs(n) / 100 for n in nums]
    # A flat move: Trading Economics can write "held steady at 5.02%" with no 0.00 in the sentence (Dec. 7).
    if abs(chg) <= Decimal("0.01") and RX(r"\b(held steady|steady|unchanged|flat)\b").search(sent):
        candidates.append(abs(chg))
    if abs(chg) not in candidates:
        checks.add("FIX", "B4_NOT_IN_SENTENCE", "%s: change %s does not appear in the copied Stats sentence: \"%s\"." % (key, x.get("change_pp") if key == "yields" else x.get("change"), sent), cid)
        ok = False
    if key != "futures":
        lvl = _dec(x.get("level"))
        if lvl is None or not any(abs(n - lvl) <= Decimal("0.006") for n in nums):
            checks.add("FIX", "B4_LEVEL", "%s: level %s does not appear in the copied Stats sentence." % (key, x.get("level")), cid)
            ok = False
    neg, pos = bool(NEG_WORDS.search(sent)), bool(POS_WORDS.search(sent))
    if chg > 0 and neg and not pos:
        checks.add("FIX", "B4_SIGN", "%s: change is positive but the Stats sentence describes a fall." % key, cid)
        ok = False
    if chg < 0 and pos and not neg:
        checks.add("FIX", "B4_SIGN", "%s: change is negative but the Stats sentence describes a rise." % key, cid)
        ok = False
    if not re.match(r"^\d{1,2}:\d{2}", str(x.get("read_at_et") or "")):
        checks.add("FLAG", "B4_TIME", "%s: read time (ET) missing." % key, cid)
    if x.get("source") == "live quote":
        checks.add("FLAG", "B4_LIVE", "%s: the page showed no Stats sentence, so this figure comes from the price line at the top of the page (read %s ET). Check it before sending." % (key, x.get("read_at_et", "?")), cid)
    return ok


def _chg_text(v):
    s = str(v).strip().replace("\u2212", "-").replace("%", "").replace("+", "").replace(" ", "")
    return s.lstrip("-")


def _level_text(v):
    d = _dec(v).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return "{:,.2f}".format(d)


def compose_bullet4(b, edition, checks):
    """Return a list of segments for bullet 4, or None if Run B is missing."""
    if not b:
        return None
    ins = b.get("instruments") or {}
    counters = {"up": 0, "down": 0}

    def verb(direction):
        if direction > 0:
            w = UP_WORDS[counters["up"] % len(UP_WORDS)]
            counters["up"] += 1
        else:
            w = DOWN_WORDS[counters["down"] % len(DOWN_WORDS)]
            counters["down"] += 1
        return w

    weekday = WEEKDAYS[edition.weekday()]
    good = {k: _check_instrument(k, ins.get(k), checks) for k in TE_PAGES}
    segs = []

    def link(key):
        x = ins.get(key) or {}
        return ("a", "update", x.get("url") or TE_PAGES[key])

    # Sentence 1: futures and yields
    segs += [("t", "US stock futures ("), link("futures"), ("t", ") ")]
    if good["futures"]:
        c = _dec(ins["futures"]["change"])
        if abs(c) <= Decimal("0.01"):
            segs.append(("t", "held steady on %s" % weekday))
        else:
            segs.append(("t", "%s %s%% on %s" % (verb(1 if c > 0 else -1), _chg_text(ins["futures"]["change"]), weekday)))
    else:
        segs.append(("t", "<>"))
    segs += [("t", " and Treasury yields ("), link("yields"), ("t", ") ")]
    if good["yields"]:
        y = ins["yields"]
        pp = _dec(y["change_pp"])
        bp = int((abs(pp) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        lvl = _level_text(y["level"])
        if bp <= 1:
            segs.append(("t", "held steady at %s%%." % lvl))
        else:
            n = NUM_WORDS.get(bp, str(bp))
            segs.append(("t", "%s %s basis points to %s%%." % (verb(1 if pp > 0 else -1), n, lvl)))
    else:
        segs.append(("t", "<>."))
    # Sentence 2: dollar index
    segs += [("t", " The dollar index ("), link("dollar"), ("t", ") ")]
    if good["dollar"]:
        c = _dec(ins["dollar"]["change"])
        lvl = _level_text(ins["dollar"]["level"])
        segs.append(("t", ("held steady at $%s." % lvl) if abs(c) <= Decimal("0.01")
                     else "%s %s%% to $%s." % (verb(1 if c > 0 else -1), _chg_text(ins["dollar"]["change"]), lvl)))
    else:
        segs.append(("t", "<>."))
    # Sentence 3: crude oil, with Trading Economics' own clause (crude only)
    segs += [("t", " Crude oil ("), link("crude"), ("t", ") ")]
    if good["crude"]:
        cr = ins["crude"]
        c = _dec(cr["change"])
        lvl = _level_text(cr["level"])
        clause = (cr.get("clause") or "").rstrip()
        clause_ok = True
        if clause:
            src = ws(norm_quotes(cr.get("summary_sentence") or ""))
            if ws(norm_quotes(clause)).strip(" ,.") not in src:
                checks.add("FIX", "B4_CLAUSE", "Crude clause is not word for word from the copied Trading Economics summary sentence; left out.", "B4-crude")
                clause_ok = False
            clause = clause.rstrip(".")
            if clause and not clause.startswith(","):
                clause = " " + clause.lstrip()
        else:
            checks.add("FLAG", "B4_NO_CLAUSE", "No crude clause copied; sent DNBs usually carry Trading Economics' clause.", "B4-crude")
        tail = clause if (clause and clause_ok) else ""
        if abs(c) <= Decimal("0.01"):
            segs.append(("t", "held steady at $%s a barrel%s." % (lvl, tail)))
        else:
            segs.append(("t", "%s %s%% to $%s a barrel%s." % (verb(1 if c > 0 else -1), _chg_text(cr["change"]), lvl, tail)))
    else:
        segs.append(("t", "<>."))
    # Sentence 4: gold
    segs += [("t", " Gold ("), link("gold"), ("t", ") ")]
    if good["gold"]:
        c = _dec(ins["gold"]["change"])
        lvl = _level_text(ins["gold"]["level"])
        segs.append(("t", ("held steady at $%s an ounce." % lvl) if abs(c) <= Decimal("0.01")
                     else "%s %s%% to $%s an ounce." % (verb(1 if c > 0 else -1), _chg_text(ins["gold"]["change"]), lvl)))
    else:
        segs.append(("t", "<>."))
    return segs


def _name_in_sentence(name, first):
    if first:
        return name[0].upper() + name[1:]
    w = name.split()[0]
    if w.isupper() or w[0].isdigit():
        return name
    return name[0].lower() + name[1:]


def compose_bullet5(b, edition, checks):
    if not b:
        return None
    cal = b.get("calendar") or {}
    if cal.get("status") != "read":
        checks.add("FIX", "B5_UNREAD", "Run B could not read the Trading Economics calendar; bullet 5 is <> - fill it from the calendar.", "B5")
        return [("t", "<>")]
    events, seen = [], set()
    for e in cal.get("events") or []:
        key = (e.get("name") or "").casefold()
        if key not in TOPIC_INDEX:
            checks.add("FIX", "B5_TOPIC", "Calendar event %r is not on the topic list; left out." % e.get("name"), "B5")
            continue
        if e.get("date") and e.get("date") != edition.isoformat():
            checks.add("FIX", "B5_DATE", "Calendar event %r is dated %s, not the edition date; left out." % (e.get("name"), e.get("date")), "B5")
            continue
        mins = _minutes(e.get("time_et"))
        if mins is None:
            checks.add("FIX", "B5_TIME", "Calendar event %r has no readable time; left out." % e.get("name"), "B5")
            continue
        if key in seen:
            continue
        seen.add(key)
        idx = TOPIC_INDEX[key]
        name, fixed = TOPICS[idx]
        link = fixed or e.get("link")
        if fixed and e.get("link") and norm_url(e.get("link")) != norm_url(fixed):
            checks.add("INFO", "B5_LINK", "%s: linked to the topic-list page %s (calendar link was %s)." % (name, fixed, e.get("link")), "B5")
        if not link:
            checks.add("FIX", "B5_LINK", "%s: no event link copied; '(update)' left unlinked." % name, "B5")
        events.append((mins, idx, name, link))
    if not events:
        return [("t", NO_RELEASES)]
    events.sort()
    segs, groups = [], {}
    for mins, idx, name, link in events:
        groups.setdefault(mins, []).append((idx, name, link))
    first_sentence = True
    for mins in sorted(groups):
        grp = sorted(groups[mins])
        if not first_sentence:
            segs.append(("t", " "))
        for j, (idx, name, link) in enumerate(grp):
            if j > 0:
                segs.append(("t", " and " if j == len(grp) - 1 else ", "))
            segs.append(("t", _name_in_sentence(name, j == 0) + " ("))
            segs.append(("a", "update", link) if link else ("t", "update"))
            segs.append(("t", ")"))
        tense = "data released at" if mins <= 8 * 60 + 30 else "data will be released at"
        segs.append(("t", " %s %s." % (tense, _clock_text(mins))))
        first_sentence = False
    return segs


def segs_md(segs):
    out = []
    for s in segs:
        out.append(s[1] if s[0] == "t" else "[%s](%s)" % (s[1], s[2]))
    return "".join(out)


def segs_html(segs):
    out = []
    for s in segs:
        out.append(esc(s[1]) if s[0] == "t" else '<a href="%s">%s</a>' % (esc(s[2]), esc(s[1])))
    return "".join(out)


def segs_text(segs):
    return "".join(s[1] for s in segs)


# ----------------------------------------------------------------------------
# Sent-DNB parsing (repeat check and scoring)
# ----------------------------------------------------------------------------
FOOTER = RX(r"^(?:brown brothers harriman|this (?:message|e-?mail)|disclaimer|unsubscribe|regards|best,|best regards|thanks|thank you|sent from)")


def _hkey(s):
    return re.sub(r"[^a-z]", "", (s or "").casefold())


def parse_sent(text):
    """Return ({subsection: [titles in order]}, [bullet lines]). Headings match however they're spaced or punctuated."""
    heading = {_hkey(s): s for s in SUBSECTIONS}
    sections = {s: [] for s in SUBSECTIONS}
    bullets, cur, in_bullets = [], None, False
    for raw in (text or "").splitlines():
        line = ws(html.unescape(raw))
        if not line:
            continue
        low = _hkey(line) if len(line) <= 60 else ""
        if low == "fivethingsyouneedtoknowtoday":
            in_bullets = True
            continue
        if low == "industryrelatedheadlines":
            in_bullets = False
            continue
        if low in heading:
            cur, in_bullets = heading[low], False
            continue
        if in_bullets:
            bullets.append(re.sub(r"^[\u2022\-\*\u00b7]\s*", "", line))
            continue
        if cur is None:
            continue
        if FOOTER.search(line) or "@bbh.com" in line.lower():
            if cur:
                break
            continue
        line = re.sub(r"^[\u2022\-\*\u00b7]\s*", "", line)
        line = re.sub(r"\[([^\]]+)\]\((?:[^)]+)\)", r"\1", line)
        if line in ("<>", "&lt;&gt;"):
            continue
        sections[cur].append(line)
    return sections, bullets


def load_recent_sent(edition, days=10):
    out = []
    for back in range(1, days + 1):
        d = edition - dt.timedelta(days=back)
        p = run_dir(d) / "sent.txt"
        if p.exists():
            secs, _ = parse_sent(p.read_text(encoding="utf-8", errors="replace"))
            for sec, titles in secs.items():
                for t in titles:
                    out.append((d, sec, t))
    return out


# ----------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------
def verification_files(rd):
    """verification.json is pass 1; verification_2.json, verification_3.json are rechecks."""
    def n(p):
        m = re.match(r"verification(?:_(\d+))?\.json$", p.name)
        return int(m.group(1) or 1) if m else 0
    return sorted([p for p in rd.glob("verification*.json") if n(p)], key=n)


def build(edition):
    rd = run_dir(edition)
    checks = Checks()
    pa, pb = rd / "run_a.json", rd / "run_b.json"
    if not pa.exists():
        sys.exit("Missing %s - run the headlines step first." % pa)
    a = load_json(pa)
    errs, warns = validate_run_a(a, edition)
    for e in errs:
        if "is not the edition date" in e:
            continue  # reported once below as ISSUE_DATE
        checks.add("BLOCKER" if "edition_date" in e else "FIX", "SCHEMA_A", e)
    for w in warns:
        checks.add("INFO", "SCHEMA_A", w)
    b = None
    if pb.exists():
        b = load_json(pb)
        berrs, bwarns = validate_run_b(b, edition)
        for e in berrs:
            checks.add("FIX", "SCHEMA_B", e)
        for w in bwarns:
            checks.add("INFO", "SCHEMA_B", w)
    meta = load_json(rd / "run_meta.json") if (rd / "run_meta.json").exists() else {}
    if b is None:
        if meta.get("past_edition"):
            checks.add("INFO", "B_PAST", "Past edition: bullets 4 and 5 aren't backtested (Trading Economics shows today's prices).")
        else:
            checks.add("FIX", "B_MISSING", "run_b.json missing: bullets 4 and 5 are <>.")

    items = [it for it in a.get("items", []) if isinstance(it, dict)]
    by_id = {it.get("id"): it for it in items}
    for s in a.get("sources", []):
        if isinstance(s, dict) and s.get("issue_date") and s.get("issue_date") != edition.isoformat():
            checks.add("BLOCKER", "ISSUE_DATE", "%s issue page shows %s, not the edition date. Nothing from it can run." % (s.get("publication"), s.get("issue_date_shown") or s.get("issue_date")))
        if isinstance(s, dict) and s.get("signed_in") is False:
            checks.add("BLOCKER", "SIGN_IN", "%s was not signed in." % s.get("publication"))

    # Positions per source
    for pub in SOURCE_NAMES:
        pos = sorted(it.get("position") for it in items if it.get("publication") == pub and isinstance(it.get("position"), int))
        if pos and pos != list(range(1, len(pos) + 1)):
            checks.add("FIX", "POSITIONS", "%s positions are not 1..%d in page order: %s" % (pub, len(pos), pos))

    # Per-item rule checks
    for it in items:
        iid, st, label = it.get("id"), it.get("status"), ws(it.get("page_label")).casefold()
        raw = it.get("raw_title", "")
        is_skip_label = any(label == s or label.startswith(s) for s in SKIP_LABELS) if label else False
        if is_skip_label and st != "skip_label" and it.get("kind") != "video":
            checks.add("FIX", "SKIP_LABEL", "Labeled '%s' on the issue page: skip it (status skip_label)." % it.get("page_label"), iid)
        if st == "skip_label" and not is_skip_label:
            checks.add("FIX", "SKIP_WRONG", "Skipped, but its label '%s' is not one of the four skip labels." % it.get("page_label"), iid)
        if st == "skip_label" and it.get("kind") == "video":
            checks.add("FIX", "VIDEO_SKIPPED", "Videos are never skipped.", iid)
        if st == "draft" and not domain_ok(it.get("url", "")):
            checks.add("FIX", "DOMAIN", "Link goes to %s, outside the four sites and FT.com." % host_of(it.get("url", "")), iid)
        if st == "duplicate":
            kept = by_id.get(it.get("duplicate_of"))
            if kept is None or kept.get("status") != "draft":
                checks.add("FIX", "DUP_TARGET", "duplicate_of must point to the copy kept in the draft.", iid)
            elif (SOURCE_ORDER.get(kept.get("publication"), 9), kept.get("position", 0)) > (SOURCE_ORDER.get(it.get("publication"), 9), it.get("position", 0)):
                checks.add("FIX", "DUP_FIRST_COPY", "Keep the first copy in source order (Ignites, Ignites Europe, Ignites Asia, FundFire): this copy comes before %s." % kept.get("id"), iid)
        if st == "leave_out":
            code = (it.get("reason") or "")[:3]
            ev = LO_EVIDENCE.get(code)
            if ev and not ev.search(raw):
                checks.add("FLAG", "EXCLUSION_CHECK", "Left out under %s (%s) but the headline shows no sign of it. Wrongful exclusions caused every capture miss in testing: check it." % (code, LEAVE_OUT.get(code, "")), iid)
        if st == "out_of_scope" and KW_IN_MARKET.search(raw):
            checks.add("FLAG", "EXCLUSION_CHECK", "Left out as out of scope, but the headline names an in-scope market. Company and regulator stories count from any European country; China, Japan, Singapore, Hong Kong and Asia/APAC are in scope.", iid)
        if st == "not_news":
            checks.add("FLAG", "NOT_NEWS", "Listed as not news (%s): only polls, notices and similar items qualify." % (it.get("reason") or ""), iid)
        if st != "draft":
            continue
        sub = it.get("subsection")
        if KW_TAX.search(raw):
            checks.add("FLAG", "TAX", "Headline mentions tax: tax stories are left out (LO8) unless it is a new tax rule's cost to asset managers or servicers.", iid)
        if KW_OUT_MARKET.search(raw) and sub != "BBH Competitors":
            checks.add("FLAG", "SCOPE", "Headline names a market outside the country scope (%s): keep only if it is industry-wide or a competitor's deal." % KW_OUT_MARKET.search(raw).group(0), iid)
        if KW_LATAM.search(raw) and not re.search(r"pension", raw, re.I):
            checks.add("FLAG", "SCOPE", "LATAM stories count only for Chile, Mexico, Peru and Colombia pensions.", iid)
        comp = KW_COMPETITOR.search(raw)
        bank = KW_BANK_COMPETITOR.search(raw)
        servicing = KW_SERVICING.search(raw)
        has_tb = bool(it.get("tie_break"))
        if comp and sub not in ("BBH Competitors", "Technology", "Asset Management") and not has_tb:
            checks.add("FLAG", "TB6", "Names %s: its deals and mandates go to BBH Competitors (TB6), its technology news to Technology (TB4), its asset management arm's fund news to Asset Management." % comp.group(0), iid)
        if bank and servicing and sub != "BBH Competitors" and not has_tb:
            checks.add("FLAG", "TB6", "Names %s and its servicing business (%s): a listed competitor's asset servicing news goes to BBH Competitors (TB6)." % (bank.group(0), servicing.group(0)), iid)
        if sub == "BBH Competitors" and not comp and not bank:
            checks.add("FLAG", "TB6", "In BBH Competitors but no firm on the competitor list is named in the headline: check.", iid)
        if sub == "BBH Competitors" and bank and not comp and not servicing:
            checks.add("FLAG", "TB6", "%s is on the competitor list for its asset servicing business only, and this headline doesn't name that business: check Banking or Asset Management." % bank.group(0), iid)
        if servicing and not comp and not bank and sub not in ("Asset Servicing", "Regulatory") and not has_tb:
            checks.add("FLAG", "SERVICING", "Custody, fund administration, fund accounting and transfer agency go to Asset Servicing (A6).", iid)
        if KW_DIGITAL.search(raw) and sub not in ("Digital Assets", "Asset Servicing", "Regulatory") and not has_tb:
            checks.add("FLAG", "TB3", "Crypto, tokenization and DLT go to Digital Assets, even for one firm (TB3); digital asset custody goes to Asset Servicing.", iid)
        if KW_AI.search(raw) and sub == "Asset Management":
            checks.add("FLAG", "TB8", "AI adoption, use and guardrails at asset managers go to Technology (TB8).", iid)
        if KW_AI.search(raw) and KW_REGULATOR.search(raw):
            checks.add("FLAG", "AI_WARNING", "A regulator's or standard setter's AI warning: the team has filed these both ways (FSB under Regulatory, Nov. 19; MAS under Technology, Nov. 20). Check.", iid)
        if KW_OUTAGE.search(raw) and sub != "Asset Management" and not has_tb:
            checks.add("FLAG", "TB7", "Outages and cyberattacks hitting asset managers go to Asset Management (TB7).", iid)
        if KW_REGULATOR.search(raw) and sub not in ("Regulatory", "BBH Competitors") and not KW_AI.search(raw) and not has_tb:
            checks.add("FLAG", "TB1", "Names a regulator or enforcement: rules, guidance, enforcement and regulators' officials' comments go to Regulatory (TB1); a regulator's approval of a deal stays with the deal (TB2).", iid)
        if sub == "Macroeconomics/Markets" and it.get("scope") == "organization":
            checks.add("FLAG", "MACRO_FIRM", "Macroeconomics/Markets never takes single-firm news.", iid)
        for flag in it.get("flags") or []:
            checks.add("FLAG", "AGENT", str(flag), iid)

    # Verifier results: flags from every pass, blockers from the latest pass only
    vfiles = verification_files(rd)
    seen_flags = set()
    for k, vp in enumerate(vfiles):
        try:
            vv = load_json(vp)
        except Exception:
            checks.add("FIX", "VERIFIER_FILE", "%s is not valid JSON." % vp.name)
            continue
        if k == len(vfiles) - 1:
            for bl in vv.get("blockers") or []:
                checks.add("BLOCKER", "VERIFIER", "%s (%s)" % (bl.get("what", ""), bl.get("evidence", "")))
        for fl in vv.get("flags") or []:
            msg = fl.get("what", "") + ((" [%s]" % fl["rule"]) if fl.get("rule") else "")
            if (fl.get("id"), msg) in seen_flags:
                continue
            seen_flags.add((fl.get("id"), msg))
            checks.add("FLAG", "VERIFIER", msg, fl.get("id"))

    # Titles, keys
    draft = [it for it in items if it.get("status") == "draft"]
    for it in draft:
        if it.get("scope") != "industry" and it.get("market") not in REGION_CODE:
            it["market"] = HOME_MARKET.get(it.get("publication"), "US/Canada")
            checks.add("AUTO", "MARKET_DEFAULT", "No market given; used the publication's home market (%s)." % it["market"], it.get("id"))
        if it.get("scope") not in SCOPES:
            it["scope"] = "organization"
        if it.get("subsection") not in SUBSECTIONS:
            continue
        it["_title"] = final_title(it, checks)
        it["_key"] = order_key(it)
        if it.get("scope") == "country" and (it.get("country") or "").casefold() not in COUNTRY_LON:
            checks.add("FLAG", "COUNTRY_SORT", "Country %r not in the east-to-west table; sorted last within its key." % it.get("country"), it.get("id"))

    # Duplicate links / near-duplicate titles among drafted items
    seen_url = {}
    for it in draft:
        u = norm_url(it.get("url"))
        if u in seen_url:
            checks.add("FIX", "DUP_LINK", "Same link as %s: the same story appears twice." % seen_url[u], it.get("id"))
        seen_url.setdefault(u, it.get("id"))
    for i, x in enumerate(draft):
        for y in draft[i + 1:]:
            if "_title" in x and "_title" in y and similarity(x["_title"], y["_title"]) >= 0.9:
                checks.add("FLAG", "NEAR_DUP", "Very similar to %s: same company and event is one story." % x.get("id"), y.get("id"))

    # Repeat check against saved sent DNBs (flag only; never removes)
    recent = load_recent_sent(edition)
    for it in draft:
        for d, sec, t in recent:
            if "_title" in it and similarity(it["_title"], t) >= 0.9:
                checks.add("FLAG", "REPEAT", "Possible repeat: the %s DNB ran \"%s\"." % (d.isoformat(), t), it.get("id"))
                break
    if not recent:
        checks.add("INFO", "REPEAT", "No saved sent DNBs from the last 10 days in runs/: repeat check not run (save each sent DNB as runs/<date>/sent.txt).")

    # Sort
    sections = {s: [] for s in SUBSECTIONS}
    for it in draft:
        if it.get("subsection") in sections and "_key" in it:
            sections[it["subsection"]].append(it)
    for s in SUBSECTIONS:
        sections[s].sort(key=lambda it: (it["_key"], within_key_sort(it)))

    # Bullets 4-5
    b4 = compose_bullet4(b, edition, checks) if b else None
    b5 = compose_bullet5(b, edition, checks) if b else None

    outputs = render_all(edition, a, b, meta, items, sections, b4, b5, checks)
    summary = {
        "edition_date": edition.isoformat(), "playbook_version": PLAYBOOK_VERSION,
        "built_at_et": now_et().strftime("%Y-%m-%d %H:%M"),
        "counts": {
            "issue_page_items": len(items), "drafted": len(draft),
            "left_out": len(items) - len(draft),
            "by_subsection": {s: len(sections[s]) for s in SUBSECTIONS},
            "by_status": {st: sum(1 for it in items if it.get("status") == st) for st in STATUSES},
        },
        "checks": {lvl: checks.count(lvl) for lvl in Checks.ORDER},
        "outputs": [rel(p) for p in outputs],
    }
    save_json(rd / ("checks_%s.json" % edition.isoformat()), {"summary": summary, "checks": checks.sorted()})
    return summary, checks


def render_all(edition, a, b, meta, items, sections, b4, b5, checks):
    rd = run_dir(edition)
    d = edition.isoformat()
    dl = date_line(edition)
    bullets = [[("t", "<>")], [("t", "<>")], [("t", "<>")], b4 or [("t", "<>")], b5 or [("t", "<>")]]

    # ---- Markdown Draft 1
    md = ["Hi there,", "", "Working draft below!", "", dl, "Five things you need to know today", ""]
    md += ["- " + segs_md(x) for x in bullets]
    md += ["", "Industry-related headlines", ACCESS_LINE, ""]
    for s in SUBSECTIONS:
        md.append(s + "  ")
        if sections[s]:
            for it in sections[s]:
                md.append("[%s](%s)  " % (it["_title"].replace("]", "\\]"), it["url"]))
        else:
            md.append("<>")
        md.append("")
    p_md = rd / ("DNB_Draft1_%s.md" % d)
    p_md.write_text("\n".join(md).rstrip() + "\n", encoding="utf-8")

    # ---- Clean HTML Draft 1 (select all, copy, paste into Outlook)
    P = lambda inner, style="": '<p style="margin:0;%s">%s</p>' % (style, inner)  # noqa: E731
    blank = P("&nbsp;")
    h = []
    h.append(P("Hi there,")); h.append(blank)
    h.append(P("Working draft below!")); h.append(blank)
    h.append(P(esc(dl), "text-align:right;"))
    h.append(P("<b>Five things you need to know today</b>"))
    h.append('<ul style="margin-top:0;margin-bottom:0;">' + "".join('<li style="margin:0;">%s</li>' % segs_html(x) for x in bullets) + "</ul>")
    h.append(blank)
    h.append(P("<b>Industry-related headlines</b>"))
    h.append(P(esc(ACCESS_LINE)))
    h.append(blank)
    for s in SUBSECTIONS:
        h.append(P("<b>%s</b>" % esc(s)))
        if sections[s]:
            for it in sections[s]:
                h.append(P('<a href="%s">%s</a>' % (esc(it["url"]), esc(it["_title"]))))
        else:
            h.append(P("&lt;&gt;"))
        h.append(blank)
    clean = ('<!doctype html>\n<html><head><meta charset="utf-8"><title>DNB Draft 1 - %s</title></head>\n'
             '<body style="font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#000;max-width:820px;margin:24px auto;padding:0 16px;">\n%s\n</body></html>\n'
             % (esc(dl), "\n".join(h)))
    p_html = rd / ("DNB_Draft1_%s.html" % d)
    p_html.write_text(clean, encoding="utf-8")

    # ---- Run notes (Part A10: four parts)
    notes = ["# Run notes: for the reviewer, delete before sending", ""]
    notes.append("## 1. Playbook version, run time, issue pages")
    notes.append("- DNB Playbook v%s (Claude Code kit). Edition: %s." % (PLAYBOOK_VERSION, dl))
    notes.append("- Run started %s ET%s; built %s ET." % (meta.get("started_et", "?"), " (quick mode)" if meta.get("quick") else "", now_et().strftime("%Y-%m-%d %H:%M")))
    for s in a.get("sources", []):
        if isinstance(s, dict):
            notes.append("- %s: %s - issue date shown: %s - read %s ET - items on page: %s" % (
                s.get("publication"), s.get("issue_url"), s.get("issue_date_shown"), s.get("read_at_et", "?"), s.get("items_on_page")))
    if b:
        for k in TE_PAGES:
            x = (b.get("instruments") or {}).get(k) or {}
            notes.append("- Trading Economics %s: read %s ET - %s: \"%s\"" % (k, x.get("read_at_et", "?"), "Live quote" if x.get("source") == "live quote" else "Stats", x.get("stats_sentence", "")))
        cal = b.get("calendar") or {}
        notes.append("- Trading Economics calendar: %s, time zone shown %s, read %s ET." % (cal.get("status"), cal.get("timezone_shown", "?"), cal.get("read_at_et", "?")))
    notes += ["", "## 2. Source log, in draft order", "", "| Title | Publication | Subsection | Tie-break | Order key |", "|---|---|---|---|---|"]
    for s in SUBSECTIONS:
        for it in sections[s]:
            notes.append("| %s | %s | %s | %s | %s |" % (it["_title"].replace("|", "\\|"), it["publication"], s, it.get("tie_break") or "", key_str(it["_key"])))
    notes += ["", "## 3. Left out or not placed", "", "| Title | Publication | Reason |", "|---|---|---|"]
    for it in sorted([x for x in items if x.get("status") != "draft"], key=lambda x: (SOURCE_ORDER.get(x.get("publication"), 9), x.get("position", 0))):
        notes.append("| %s | %s | %s |" % (ws(it.get("raw_title")).replace("|", "\\|"), it.get("publication"), ws(it.get("reason")).replace("|", "\\|")))
    notes += ["", "Counts per source:", "", "| Source | On issue page | In draft | Left out |", "|---|---|---|---|"]
    for pub in SOURCE_NAMES:
        on = [x for x in items if x.get("publication") == pub]
        dr = [x for x in on if x.get("status") == "draft"]
        notes.append("| %s | %d | %d | %d |" % (pub, len(on), len(dr), len(on) - len(dr)))
    notes += ["", "## 4. Gaps"]
    gaps = list(a.get("gaps") or []) + (list(b.get("gaps") or []) if b else [])
    gaps += ["%s: %s" % (c["level"], c["message"]) for c in checks.items if c["level"] in ("BLOCKER", "FIX")]
    notes += ["- " + g for g in gaps] if gaps else ["- None."]
    fx = rd / "fixes_applied.json"
    notes += ["", "## Verifier fixes applied"]
    if fx.exists():
        rounds = load_json(fx)
        listed = 0
        for rnd in rounds:
            for f in rnd.get("applied", []):
                what = f.get("field") or f.get("path") or (f.get("item") or {}).get("id") or f.get("name") or ""
                notes.append("- %s %s %s: %s" % (rnd.get("at_et", ""), f.get("action"), f.get("id") or f.get("publication") or what, f.get("evidence", "")))
                listed += 1
            for r in rnd.get("refused", []):
                notes.append("- REFUSED %s (%s)" % (json.dumps(r.get("fix"), ensure_ascii=False)[:160], r.get("why")))
                listed += 1
        if not listed:
            notes.append("- None.")
    else:
        notes.append("- None (no verification run, or no fixes).")
    autos = [c for c in checks.items if c["level"] == "AUTO"]
    notes += ["", "## Fixed-rule changes made by tools/dnb.py"]
    notes += ["- %s %s" % (("[%s]" % c["id"]) if c["id"] else "", c["message"]) for c in autos] or ["- None."]
    p_notes = rd / ("run_notes_%s.md" % d)
    p_notes.write_text("\n".join(notes) + "\n", encoding="utf-8")

    # ---- Review page
    p_review = rd / ("REVIEW_%s.html" % d)
    p_review.write_text(render_review(edition, a, b, meta, items, sections, bullets, checks), encoding="utf-8")
    return [p_md, p_html, p_notes, p_review]


def _badge(text, cls):
    return '<span class="b %s">%s</span>' % (cls, esc(text))


def render_review(edition, a, b, meta, items, sections, bullets, checks):
    d = edition.isoformat()
    dl = date_line(edition)
    nb, nf, na, nfl = checks.count("BLOCKER"), checks.count("FIX"), checks.count("AUTO"), checks.count("FLAG")
    drafted = sum(len(v) for v in sections.values())
    css = """
    body{font-family:-apple-system,Segoe UI,Calibri,Arial,sans-serif;color:#1d232a;margin:0;background:#f6f7f8}
    .wrap{max-width:1100px;margin:0 auto;padding:24px}
    h1{font-size:22px;margin:0 0 4px} h2{font-size:17px;margin:28px 0 8px} .sub{color:#5b6670;margin:0 0 16px}
    .card{background:#fff;border:1px solid #dfe3e6;border-radius:10px;padding:14px 18px;margin:10px 0}
    .stats{display:flex;gap:10px;flex-wrap:wrap} .stat{background:#fff;border:1px solid #dfe3e6;border-radius:10px;padding:10px 14px;min-width:120px}
    .stat .n{font-size:24px;font-weight:700} .stat .l{font-size:12px;color:#5b6670}
    .blocker .n{color:#b3261e} .fix .n{color:#b25e00} .flag .n{color:#8a6d00} .auto .n{color:#1b6b5a}
    .b{display:inline-block;font-size:11px;border-radius:999px;padding:1px 8px;margin:0 4px 0 0;border:1px solid #ccd3d8;color:#3c4650;background:#f2f4f5}
    .b.k{font-family:Menlo,Consolas,monospace} .b.FLAG{background:#fff6d6;border-color:#e8d37a;color:#5c4a00}
    .b.FIX{background:#ffe9d6;border-color:#f0b27a;color:#6b3600} .b.BLOCKER{background:#fde2e0;border-color:#efa29c;color:#7a1610}
    .b.AUTO{background:#e3f3ee;border-color:#9fd3c4;color:#0f4a3d}
    .item{padding:6px 0;border-top:1px solid #eef1f3} .item:first-child{border-top:0}
    .note{font-size:12.5px;color:#4a5560;margin:3px 0 0 0} table{border-collapse:collapse;width:100%;font-size:13px}
    th,td{border-top:1px solid #e6e9ec;padding:6px 8px;text-align:left;vertical-align:top} th{color:#5b6670;font-weight:600}
    a{color:#0b57d0} .sec{font-weight:700;margin-top:10px} .muted{color:#77828c}
    ol li{margin:4px 0} .bul li{margin:6px 0}
    """
    out = ['<!doctype html><html><head><meta charset="utf-8"><title>DNB review - %s</title><style>%s</style></head><body><div class="wrap">' % (esc(d), css)]
    out.append("<h1>DNB Draft 1 review</h1><p class='sub'>%s &middot; Playbook v%s &middot; run started %s ET%s</p>" % (
        esc(dl), PLAYBOOK_VERSION, esc(meta.get("started_et", "?")), " &middot; quick mode" if meta.get("quick") else ""))
    out.append('<div class="stats">')
    for n, label, cls in ((len(items), "issue-page items read", ""), (drafted, "stories in Draft 1", ""), (len(items) - drafted, "left out, each with a reason", ""),
                          (nb, "blockers", "blocker"), (nf, "fixes still needed", "fix"), (na, "fixed by the rules script", "auto"), (nfl, "flags to look at", "flag")):
        out.append('<div class="stat %s"><div class="n">%d</div><div class="l">%s</div></div>' % (cls, n, esc(label)))
    out.append("</div>")
    out.append('<div class="card"><b>Reviewer steps</b><ol>'
               '<li>Blockers first (none should remain). Then each <span class="b FIX">FIX</span> and <span class="b FLAG">FLAG</span> below.</li>'
               '<li>Check bullets 4&ndash;5 against the Trading Economics sentences shown with them.</li>'
               '<li>Scan the left-out list for anything that should run (wrongful exclusions caused every capture miss in testing).</li>'
               '<li>Open <a href="DNB_Draft1_%s.html">the clean Draft 1</a>, press Cmd+A then Cmd+C, and paste it into the Outlook draft.</li>'
               '<li>Time each part (reordering, links, titles, bullets 4&ndash;5, other) for the Test Log.</li></ol></div>' % esc(d))
    blockers = [c for c in checks.sorted() if c["level"] in ("BLOCKER", "FIX") and not c["id"]]
    if blockers:
        out.append("<h2>Run-level issues</h2><div class='card'>")
        for c in blockers:
            out.append("<div class='item'>%s %s</div>" % (_badge(c["level"], c["level"]), esc(c["message"])))
        out.append("</div>")
    out.append("<h2>Five things you need to know today</h2><div class='card'><ul class='bul'>")
    for i, x in enumerate(bullets, 1):
        out.append("<li>%s</li>" % segs_html(x))
    out.append("</ul>")
    if b:
        out.append("<p class='note'><b>Trading Economics sentences behind bullet 4</b></p><table><tr><th>Instrument</th><th>Read (ET)</th><th>Stats sentence copied</th></tr>")
        for k in TE_PAGES:
            x = (b.get("instruments") or {}).get(k) or {}
            out.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (esc(k), esc(x.get("read_at_et", "")), esc(("[live quote] " if x.get("source") == "live quote" else "") + x.get("stats_sentence", ""))))
        cr = (b.get("instruments") or {}).get("crude") or {}
        if cr.get("summary_sentence"):
            out.append("<tr><td>crude summary</td><td></td><td>%s</td></tr>" % esc(cr.get("summary_sentence")))
        out.append("</table>")
        cal = b.get("calendar") or {}
        evs = ", ".join("%s %s" % (e.get("name"), e.get("time_et")) for e in (cal.get("events") or []))
        out.append("<p class='note'>Calendar (%s, time zone shown: %s): %s</p>" % (esc(cal.get("status")), esc(cal.get("timezone_shown", "?")), esc(evs or "no topic-list events")))
    for c in checks.sorted():
        if c["id"] and c["id"].startswith(("B4-", "B5")) and c["level"] in ("BLOCKER", "FIX", "FLAG"):
            out.append("<p class='note'>%s %s</p>" % (_badge(c["level"], c["level"]), esc(c["message"])))
    out.append("</div>")
    out.append("<h2>Industry-related headlines</h2><div class='card'>")
    for s in SUBSECTIONS:
        out.append("<div class='sec'>%s <span class='muted'>(%d)</span></div>" % (esc(s), len(sections[s])))
        if not sections[s]:
            out.append("<div class='item muted'>&lt;&gt;</div>")
        for it in sections[s]:
            badges = _badge(key_str(it["_key"]), "k") + _badge(it["publication"], "") + (_badge(it["tie_break"], "") if it.get("tie_break") else "")
            line = "<div class='item'><a href='%s'>%s</a><div class='note'>%s</div>" % (esc(it["url"]), esc(it["_title"]), badges)
            for c in checks.for_item(it.get("id")):
                line += "<p class='note'>%s %s</p>" % (_badge(c["level"], c["level"]), esc(c["message"]))
            out.append(line + "</div>")
    out.append("</div>")
    out.append("<h2>Left out (check these)</h2><div class='card'><table><tr><th>Title</th><th>Publication</th><th>Reason</th><th>Checks</th></tr>")
    for it in sorted([x for x in items if x.get("status") != "draft"], key=lambda x: (SOURCE_ORDER.get(x.get("publication"), 9), x.get("position", 0))):
        cs = "".join("%s %s<br>" % (_badge(c["level"], c["level"]), esc(c["message"])) for c in checks.for_item(it.get("id")))
        out.append("<tr><td><a href='%s'>%s</a></td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            esc(it.get("url", "")), esc(it.get("raw_title", "")), esc(it.get("publication", "")), esc(it.get("reason", "")), cs))
    out.append("</table></div>")
    out.append("<h2>All checks</h2><div class='card'><table><tr><th>Level</th><th>Item</th><th>Check</th></tr>")
    for c in checks.sorted():
        out.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (_badge(c["level"], c["level"]), esc(c["id"] or ""), esc(c["message"])))
    out.append("</table></div>")
    out.append("<p class='muted'>Files: DNB_Draft1_%s.html (clean, for Outlook) &middot; DNB_Draft1_%s.md &middot; run_notes_%s.md &middot; checks_%s.json</p>" % (d, d, d, d))
    out.append("</div></body></html>")
    return "\n".join(out)


# ----------------------------------------------------------------------------
# Verifier fixes
# ----------------------------------------------------------------------------
SETTABLE_A = {"raw_title", "url", "page_label", "kind", "status", "reason", "duplicate_of", "subsection", "tie_break",
              "title", "is_report", "scope", "market", "country", "us_state", "position"}


def apply_fixes(edition, fname="verification.json"):
    rd = run_dir(edition)
    pv = rd / fname
    if not pv.exists():
        sys.exit("No verification.json in %s" % rd)
    v = load_json(pv)
    a = load_json(rd / "run_a.json")
    b = load_json(rd / "run_b.json") if (rd / "run_b.json").exists() else None
    applied, rejected = [], []
    by_id = {it.get("id"): it for it in a.get("items", [])}
    for f in v.get("fixes") or []:
        try:
            if f.get("file") == "run_a":
                act = f.get("action")
                if act == "set":
                    if f.get("field") not in SETTABLE_A or f.get("id") not in by_id:
                        raise ValueError("field not settable or id unknown")
                    by_id[f["id"]][f["field"]] = f.get("value")
                elif act == "add":
                    item = f.get("item") or {}
                    if not item.get("id") or item["id"] in by_id:
                        raise ValueError("new item needs a new id")
                    a["items"].append(item)
                    by_id[item["id"]] = item
                elif act == "remove":
                    if f.get("id") not in by_id:
                        raise ValueError("id unknown")
                    by_id.pop(f["id"])
                    a["items"] = [x for x in a["items"] if x.get("id") != f["id"]]
                elif act == "set_source":
                    for s in a.get("sources", []):
                        if s.get("publication") == f.get("publication"):
                            s[f["field"]] = f.get("value")
                else:
                    raise ValueError("unknown action")
            elif f.get("file") == "run_b" and b is not None:
                act = f.get("action")
                if act == "set":
                    node = b
                    parts = (f.get("path") or "").split(".")
                    for p in parts[:-1]:
                        node = node.setdefault(p, {})
                    node[parts[-1]] = f.get("value")
                elif act == "add_event":
                    b.setdefault("calendar", {}).setdefault("events", []).append(f.get("event") or {})
                elif act == "remove_event":
                    evs = b.get("calendar", {}).get("events", [])
                    b["calendar"]["events"] = [e for e in evs if (e.get("name") or "").casefold() != (f.get("name") or "").casefold()]
                else:
                    raise ValueError("unknown action")
            else:
                raise ValueError("unknown file")
            applied.append(f)
        except Exception as e:  # keep going; report what was refused
            rejected.append({"fix": f, "why": str(e)})
    for pub, n in (v.get("page_counts") or {}).items():
        for s in a.get("sources", []):
            if s.get("publication") == pub and isinstance(n, int) and s.get("items_on_page") != n:
                applied.append({"file": "run_a", "action": "set_source", "publication": pub, "field": "items_on_page",
                                "value": n, "evidence": "verifier's own count (was %s)" % s.get("items_on_page")})
                s["items_on_page"] = n
    save_json(rd / "run_a.json", a)
    if b is not None:
        save_json(rd / "run_b.json", b)
    log = rd / "fixes_applied.json"
    prev = load_json(log) if log.exists() else []
    prev.append({"at_et": now_et().strftime("%Y-%m-%d %H:%M"), "file": fname, "applied": applied, "refused": rejected})
    save_json(log, prev)
    return applied, rejected


# ----------------------------------------------------------------------------
# Scoring against the sent DNB (Test Log values)
# ----------------------------------------------------------------------------
def lis_length(seq):
    import bisect
    tails = []
    for x in seq:
        i = bisect.bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)


def score(edition, sent_path, review_minutes=None, tool="Claude Code + Chrome (kit v3.2)"):
    rd = run_dir(edition)
    a = load_json(rd / "run_a.json")
    text = Path(sent_path).read_text(encoding="utf-8", errors="replace")
    sent, sent_bullets = parse_sent(text)
    checks = Checks()
    items = [it for it in a.get("items", []) if isinstance(it, dict)]
    for it in items:
        if it.get("status") == "draft":
            it["_title"] = final_title(it, Checks()) if it.get("subsection") in SUBSECTIONS else it.get("raw_title", "")
    # Build draft order as the build would
    sections = {s: [] for s in SUBSECTIONS}
    for it in items:
        if it.get("status") == "draft" and it.get("subsection") in sections:
            if it.get("scope") != "industry" and it.get("market") not in REGION_CODE:
                it["market"] = HOME_MARKET.get(it.get("publication"), "US/Canada")
            it["_key"] = order_key(it)
            sections[it["subsection"]].append(it)
    for s in SUBSECTIONS:
        sections[s].sort(key=lambda it: (it["_key"], within_key_sort(it)))
    sent_list = [(s, i, t) for s in SUBSECTIONS for i, t in enumerate(sent[s])]
    pairs = []
    for si, (s, i, t) in enumerate(sent_list):
        for it in items:
            r = similarity(t, it.get("_title") or it.get("raw_title", ""))
            r = max(r, similarity(t, it.get("raw_title", "")))
            if r >= 0.82:
                pairs.append((r, si, it.get("id")))
    pairs.sort(reverse=True)
    match, used = {}, set()
    for r, si, iid in pairs:
        if si in match or iid in used:
            continue
        match[si] = iid
        used.add(iid)
    by_id = {it.get("id"): it for it in items}
    F = len(match)
    found = {si: iid for si, iid in match.items() if by_id[iid].get("status") == "draft"}
    G = len(found)
    drafted = [it for it in items if it.get("status") == "draft"]
    H = len(drafted)
    I = G
    J = sum(1 for si, iid in found.items() if by_id[iid].get("subsection") != sent_list[si][0])
    fmt_bad = set()
    for si, iid in found.items():
        if ws(norm_quotes(by_id[iid].get("_title", ""))) != ws(norm_quotes(sent_list[si][2])):
            fmt_bad.add(iid)
    for s in SUBSECTIONS:
        draft_ids = [it.get("id") for it in sections[s]]
        sent_idx = [si for si in sorted(found) if sent_list[si][0] == s and found[si] in draft_ids]
        seq = [draft_ids.index(found[si]) for si in sent_idx]
        keep = lis_length(seq)
        if keep < len(seq):
            # mark the ones outside one longest increasing subsequence
            import bisect
            tails, tails_idx, prev = [], [], [-1] * len(seq)
            for k, x in enumerate(seq):
                j = bisect.bisect_left(tails, x)
                if j == len(tails):
                    tails.append(x); tails_idx.append(k)
                else:
                    tails[j] = x; tails_idx[j] = k
                prev[k] = tails_idx[j - 1] if j > 0 else -1
            lis, k = set(), tails_idx[-1] if tails_idx else -1
            while k != -1:
                lis.add(k); k = prev[k]
            for k, si in enumerate(sent_idx):
                if k not in lis:
                    fmt_bad.add(found[si])
    K = len(fmt_bad)
    M = sum(1 for it in drafted if not domain_ok(it.get("url", "")))
    vf = verification_files(rd)
    v = load_json(vf[-1]) if vf else {}
    L = int(v.get("links_wrong_after_fixes", 0) or 0)
    N = int(v.get("items_not_in_issue", 0) or 0)
    seen, O = set(), 0
    for it in drafted:
        u = norm_url(it.get("url"))
        O += 1 if u in seen else 0
        seen.add(u)
    misses = []
    for si, iid in match.items():
        it = by_id[iid]
        if it.get("status") != "draft":
            misses.append("MISSED (%s: %s): \"%s\"" % (it.get("status"), it.get("reason"), sent_list[si][2]))
    other_sources = [sent_list[si][2] for si in range(len(sent_list)) if si not in match]
    moved = ["MOVED: \"%s\" drafted in %s; sent in %s" % (sent_list[si][2], by_id[iid].get("subsection"), sent_list[si][0])
             for si, iid in found.items() if by_id[iid].get("subsection") != sent_list[si][0]]
    summ = load_json(rd / "run_summary.json") if (rd / "run_summary.json").exists() else {}
    D = summ.get("minutes_to_draft")
    meta = load_json(rd / "run_meta.json") if (rd / "run_meta.json").exists() else {}
    kind = "backtest" if meta.get("past_edition") else "live run"
    notes = "Kit v%s %s. Capture %d of %d; placement %d of %d; formatting/order edits %d. %s" % (
        PLAYBOOK_VERSION, kind, G, F, G - J, G, K, "; ".join(misses + moved)[:900])
    row = {"A Date": edition.isoformat(), "B Playbook version": PLAYBOOK_VERSION, "C Tool": tool,
           "D Minutes to draft": D, "E Review minutes": review_minutes,
           "F Items in approved DNB from the four sources": F, "G Of those, found by the draft": G,
           "H Items in the draft": H, "I Kept by reviewer (drafted items that ran)": I,
           "J Moved to another subsection": J, "K Needed a format or order edit": K, "L Wrong links": L,
           "M Outside the four sources or skipped label": M, "N Not in today's issue": N,
           "O Duplicates or past-DNB repeats": O, "P Notes": notes}
    result = {"row": row, "capture": (G / F) if F else None, "placement": ((G - J) / G) if G else None,
              "precision": (I / H) if H else None, "formatting": ((G - K) / G) if G else None,
              "misses": misses, "moved": moved, "sent_from_other_sources": other_sources,
              "format_or_order_edits": sorted(fmt_bad), "sent_bullets": sent_bullets}
    save_json(rd / ("score_%s.json" % edition.isoformat()), result)
    log = RUNS / "test_log_rows.csv"
    new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)
    return result


RESULT_COLS = {"F": "F Items in approved DNB from the four sources", "G": "G Of those, found by the draft",
               "H": "H Items in the draft", "I": "I Kept by reviewer (drafted items that ran)",
               "J": "J Moved to another subsection", "K": "K Needed a format or order edit"}


def pooled_results():
    """Pool every scored run in runs/test_log_rows.csv. A re-score of the same edition replaces the earlier row."""
    log = RUNS / "test_log_rows.csv"
    if not log.exists():
        return None
    with open(log, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    latest = {}
    for r in rows:
        latest[r.get("A Date")] = r
    per, tot, review, draft_min = [], {k: 0.0 for k in RESULT_COLS}, [], []
    for d in sorted(latest):
        r = latest[d]
        v = {}
        for k, col in RESULT_COLS.items():
            try:
                v[k] = float(r.get(col) or 0)
            except ValueError:
                v[k] = 0.0
            tot[k] += v[k]
        rm, dm = r.get("E Review minutes") or "", r.get("D Minutes to draft") or ""
        if rm:
            review.append(float(rm))
        if dm:
            draft_min.append(float(dm))
        kind = "backtest" if "backtest" in (r.get("P Notes") or "") else "live"
        per.append(dict(v, date=d, kind=kind, review_minutes=rm, minutes_to_draft=dm, version=r.get("B Playbook version") or ""))
    return {"runs": per, "totals": tot, "review_minutes": review, "minutes_to_draft": draft_min}


def _ratio(a, b):
    return "%d of %d (%.0f%%)" % (a, b, 100.0 * a / b) if b else "n/a"


def cmd_results(_args):
    r = pooled_results()
    if not r:
        sys.exit("No scored runs yet: score a run with /dnb-score first.")
    runs = r["runs"]
    print("KIT RESULTS: %d scored run(s), %d backtest(s), %d live" % (
        len(runs), sum(1 for x in runs if x["kind"] == "backtest"), sum(1 for x in runs if x["kind"] == "live")))
    print("  %-11s %-5s %-9s %-16s %-16s %-16s %s" % ("Edition", "Ver", "Kind", "Found", "Right subsection", "No format edit", "Review min"))
    for x in runs:
        print("  %-11s %-5s %-9s %-16s %-16s %-16s %s" % (x["date"], x["version"], x["kind"], _ratio(x["G"], x["F"]), _ratio(x["G"] - x["J"], x["G"]),
                                                  _ratio(x["G"] - x["K"], x["G"]), x["review_minutes"] or "-"))
    t = r["totals"]
    print("POOLED")
    print("  Sent stories found (capture):   " + _ratio(t["G"], t["F"]))
    print("  Right subsection (placement):   " + _ratio(t["G"] - t["J"], t["G"]))
    print("  No format or order edit:        " + _ratio(t["G"] - t["K"], t["G"]))
    print("  Drafted items that ran:         " + _ratio(t["I"], t["H"]))
    if r["review_minutes"]:
        print("  Average review time:            %.1f min over %d run(s)" % (sum(r["review_minutes"]) / len(r["review_minutes"]), len(r["review_minutes"])))
    if r["minutes_to_draft"]:
        print("  Average time to a review-ready draft: %.1f min" % (sum(r["minutes_to_draft"]) / len(r["minutes_to_draft"])))


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
def cmd_init(args):
    d = parse_date(args.date)
    today = now_et().date()
    if d.weekday() >= 5 and not args.force:
        sys.exit("%s is a %s. The DNB runs on weekdays; pass --force to run anyway." % (d.isoformat(), WEEKDAYS[d.weekday()]))
    rd = run_dir(d)
    rd.mkdir(parents=True, exist_ok=True)
    existing = [p for p in rd.iterdir() if p.is_file() and p.name not in ("sent.txt",)]
    if existing:
        sup = rd / ("_superseded_%s" % now_et().strftime("%H%M%S"))
        sup.mkdir()
        for p in existing:
            shutil.move(str(p), str(sup / p.name))
        print("Moved %d earlier file(s) for this edition to %s (agents must not read them)." % (len(existing), rel(sup)))
    t = now_et()
    meta = {"edition_date": d.isoformat(), "date_line": date_line(d), "started_et": t.strftime("%Y-%m-%d %H:%M"),
            "quick": bool(args.quick), "past_edition": d < today, "playbook_version": PLAYBOOK_VERSION}
    save_json(rd / "run_meta.json", meta)
    print("EDITION_DATE=%s" % d.isoformat())
    print("DATE_LINE=%s" % date_line(d))
    print("RUN_DIR=%s" % rel(rd))
    print("STARTED_ET=%s" % meta["started_et"])
    print("MODE=%s" % ("quick" if args.quick else "full"))
    print("PAST_EDITION=%s" % ("yes" if meta["past_edition"] else "no"))
    print("ISSUE_PAGES:")
    for name, url in SOURCES:
        print("  %s: %s" % (name, url))
    if meta["past_edition"]:
        print("NOTE: past edition - open each site's Select Issue menu and choose %s; record that issue's own link." % date_line(d))
    print("TRADING_ECONOMICS:")
    for k, u in TE_PAGES.items():
        print("  %s: %s" % (k, u))
    print("  calendar: %s" % TE_CALENDAR)


def cmd_now(_args):
    t = now_et()
    print("%s ET (%s)" % (fmt_clock(t), t.strftime("%Y-%m-%d")))


def cmd_validate(args):
    d = parse_date(args.date)
    rd = run_dir(d)
    parts = [args.part] if args.part else ["a", "b"]
    bad = 0
    for p in parts:
        path = rd / ("run_%s.json" % p)
        if not path.exists():
            print("run_%s.json: not found" % p)
            bad += 1
            continue
        try:
            obj = load_json(path)
        except json.JSONDecodeError as e:
            print("run_%s.json: not valid JSON - line %d column %d: %s" % (p, e.lineno, e.colno, e.msg))
            bad += 1
            continue
        errs, warns = (validate_run_a if p == "a" else validate_run_b)(obj, d)
        for w in warns:
            print("run_%s.json WARNING: %s" % (p, w))
        if errs:
            bad += 1
            print("run_%s.json: %d problem(s):" % (p, len(errs)))
            for i, e in enumerate(errs, 1):
                print("  %d. %s" % (i, e))
        else:
            print("run_%s.json: OK" % p)
    sys.exit(1 if bad else 0)


def cmd_build(args):
    d = parse_date(args.date)
    summary, checks = build(d)
    c = summary["counts"]
    print("BUILD %s  (playbook v%s)" % (d.isoformat(), PLAYBOOK_VERSION))
    print("  Issue-page items: %d | drafted: %d | left out: %d" % (c["issue_page_items"], c["drafted"], c["left_out"]))
    print("  By subsection: " + ", ".join("%s %d" % (k, v) for k, v in c["by_subsection"].items()))
    print("  Left out by status: " + ", ".join("%s %d" % (k, v) for k, v in c["by_status"].items() if k != "draft"))
    print("  Checks: " + ", ".join("%s %d" % (k, v) for k, v in summary["checks"].items()))
    for ch in checks.sorted():
        if ch["level"] in ("BLOCKER", "FIX"):
            print("  %-7s %-8s %s" % (ch["level"], ch["id"] or "", ch["message"]))
    print("  Outputs:")
    for o in summary["outputs"]:
        print("    " + o)
    sys.exit(2 if summary["checks"]["BLOCKER"] else 0)


def cmd_apply(args):
    d = parse_date(args.date)
    applied, rejected = apply_fixes(d, args.file)
    print("Applied %d fix(es); refused %d." % (len(applied), len(rejected)))
    for r in rejected:
        print("  refused: %s (%s)" % (json.dumps(r["fix"], ensure_ascii=False)[:200], r["why"]))


def cmd_finalize(args):
    d = parse_date(args.date)
    rd = run_dir(d)
    meta = load_json(rd / "run_meta.json") if (rd / "run_meta.json").exists() else {}
    chk = load_json(rd / ("checks_%s.json" % d.isoformat())) if (rd / ("checks_%s.json" % d.isoformat())).exists() else {}
    end = now_et()
    minutes = None
    try:
        start = dt.datetime.strptime(meta.get("started_et", ""), "%Y-%m-%d %H:%M")
        minutes = round((end.replace(tzinfo=None) - start).total_seconds() / 60.0, 1)
    except Exception:
        pass
    summ = {"edition_date": d.isoformat(), "started_et": meta.get("started_et"), "finished_et": end.strftime("%Y-%m-%d %H:%M"),
            "minutes_to_draft": minutes, "quick": meta.get("quick"), "summary": chk.get("summary")}
    save_json(rd / "run_summary.json", summ)
    log = RUNS / "run_log.csv"
    new = not log.exists()
    counts = (chk.get("summary") or {}).get("counts") or {}
    chks = (chk.get("summary") or {}).get("checks") or {}
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["edition_date", "started_et", "finished_et", "minutes", "mode", "issue_page_items", "drafted", "left_out", "blockers", "fixes_open", "auto_fixes", "flags"])
        w.writerow([d.isoformat(), meta.get("started_et"), summ["finished_et"], minutes, "quick" if meta.get("quick") else "full",
                    counts.get("issue_page_items"), counts.get("drafted"), counts.get("left_out"), chks.get("BLOCKER"), chks.get("FIX"), chks.get("AUTO"), chks.get("FLAG")])
    print("FINISHED_ET=%s  MINUTES=%s" % (summ["finished_et"], minutes))
    print("Review page: %s" % rel(rd / ("REVIEW_%s.html" % d.isoformat())))
    print("Clean Draft 1: %s" % rel(rd / ("DNB_Draft1_%s.html" % d.isoformat())))


def cmd_score(args):
    d = parse_date(args.date)
    sent = args.sent or str(run_dir(d) / "sent.txt")
    if not Path(sent).exists():
        sys.exit("Paste the sent DNB (from 'Industry-related headlines' to the last headline) into %s first." % sent)
    r = score(d, sent, args.review_minutes, args.tool)
    row = r["row"]
    pct = lambda x: "n/a" if x is None else "%.0f%%" % (100 * x)  # noqa: E731
    print("SCORE %s vs the sent DNB" % d.isoformat())
    print("  Capture %s (%s of %s sent four-source stories) | placement %s | precision %s | formatting %s" % (
        pct(r["capture"]), row["G Of those, found by the draft"], row["F Items in approved DNB from the four sources"],
        pct(r["placement"]), pct(r["precision"]), pct(r["formatting"])))
    for m in r["misses"] + r["moved"]:
        print("  " + m)
    if r["sent_from_other_sources"]:
        print("  Sent from other sources (not scored): %d" % len(r["sent_from_other_sources"]))
    print("  Test Log row (Run A Tests, columns A-P) appended to runs/test_log_rows.csv:")
    for k, v in row.items():
        print("    %s: %s" % (k, v))


def main(argv=None):
    ap = argparse.ArgumentParser(description="DNB Draft 1 fixed-rule tool (Playbook v%s)" % PLAYBOOK_VERSION)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("init"); p.add_argument("date", nargs="?", default="today"); p.add_argument("--quick", action="store_true"); p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_init)
    p = sp.add_parser("now"); p.set_defaults(fn=cmd_now)
    p = sp.add_parser("validate"); p.add_argument("--date", default="today"); p.add_argument("--part", choices=["a", "b"]); p.set_defaults(fn=cmd_validate)
    p = sp.add_parser("build"); p.add_argument("--date", default="today"); p.set_defaults(fn=cmd_build)
    p = sp.add_parser("apply-fixes"); p.add_argument("--date", default="today"); p.add_argument("--file", default="verification.json"); p.set_defaults(fn=cmd_apply)
    p = sp.add_parser("finalize"); p.add_argument("--date", default="today"); p.set_defaults(fn=cmd_finalize)
    p = sp.add_parser("results"); p.set_defaults(fn=cmd_results)
    p = sp.add_parser("score"); p.add_argument("--date", default="today"); p.add_argument("--sent"); p.add_argument("--review-minutes", type=float); p.add_argument("--tool", default="Claude Code + Chrome (kit v3.2)"); p.set_defaults(fn=cmd_score)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
