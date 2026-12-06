"""Collect campaign-website text for each candidate-year.

Archived mode (any year): Wayback Machine captures from the 60 days before that year's general
election. Live mode (2026 only): the site as served before election day; on or after it, live mode
reads only the fetch cache (OFFLINE=1), whose live pages were all saved October 2-3, 2026.
Pages per site: the homepage and every page on the same site that it links to, skipping donation,
volunteer, contact, shop and event pages and single news, blog and press posts (SKIP). A site with no
saved homepage with links to follow (none saved, blocked, or built by script) has every saved page read
instead, skipping the same kinds.
After a run, guard() stops with an error if a candidate-year that had text in the previous file
(pages_<mode>.prev.jsonl) has none now.

Reads artifacts/data/sites_input.csv (year, cand_key, website). Appends one JSON line per page to
artifacts/data/pages_<mode>.jsonl; raw HTML stays in the fetch cache.
"""
import csv
import json
import random
import re
import sys
import threading
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import trafilatura

from common import DATA, GENERAL_DAY, OFFLINE, fetch

WINDOW_DAYS = 60
PREFER = re.compile(r"issue|priorit|platform|polic|position|plan|agenda|vision|values|stand|fight|believe|"
                    r"about|meet|bio|story|who-|why|record|accomplish|endorse", re.I)
# Whole path words only, so /preventing-gun-violence is not an event page and /restore-roe not a store.
SKIP = re.compile(r"(?<![a-z0-9])(?:(?:donat|contribut|volunteer|contact|shop|merch|subscri)[a-z]*|"
                  r"(?:give|store|event|calendar|privacy|terms|login|signup|sign-up|join|cart|checkout|feed)s?"
                  r"(?![a-z0-9])|wp-|tag/|category/|author/|page/\d|(?:news|press|blog|media)/.+|actblue|winred|"
                  r"anedot|facebook|twitter|instagram|youtube|mailto:|tel:)|\.pdf$|\.jpe?g$|\.png$", re.I)


NOT_CAMPAIGN_HOST = re.compile(r"(^|\.)(facebook|instagram|twitter|x|youtube|tiktok|linkedin|linktr|mewe|actblue|winred|"
                               r"anedot|ballotpedia)\.(com|ee|org)$|\.gov$", re.I)


def clean_site(site):
    """A campaign site address, or "" for a social, donation, reference or official-office host.

    Ballotpedia sometimes quotes a Wayback Machine copy; the original address is used instead.
    """
    site = re.sub(r"^(?:https?://)?web\.archive\.org/web/\d+(?:id_)?/", "", site.strip(), flags=re.I)
    if not site:
        return ""
    return "" if NOT_CAMPAIGN_HOST.search(norm_site(site)[0]) else site


def norm_site(site):
    site = site.strip()
    if not re.match(r"https?://", site, re.I):
        site = "http://" + site
    p = urllib.parse.urlsplit(site)
    host = p.netloc.lower()
    return re.sub(r"^www\d?\.", "", host), host


def same_site(url, domain):
    host = urllib.parse.urlsplit(url).netloc.lower().split(":")[0]
    if re.match(r"(store|shop|secure|donate|give|act|join|events?|merch)\.", host):
        return False
    return host == domain or host.endswith("." + domain)


def main_host(url, domain):
    """True for the site's own host (bare or www); other subdomains are separate services."""
    host = urllib.parse.urlsplit(url).netloc.lower().split(":")[0]
    return re.sub(r"^www\d?\.", "", host) == domain


def page_key(url):
    p = urllib.parse.urlsplit(url)
    path = re.sub(r"/+$", "", p.path) or "/"
    return path.lower()


def links(html, base, domain):
    out = []
    for href in re.findall(r'<a\b[^>]*href=["\']([^"\'#]+)', html, re.I):
        u = urllib.parse.urljoin(base, href.strip())
        u = re.sub(r"^https?://web\.archive\.org/web/\d+(?:id_)?/", "", u)
        if main_host(u, domain) and not SKIP.search(u) and page_key(u) != "/":
            out.append(u)
    return list(dict.fromkeys(out))


_extract_lock = threading.Lock()


def extract(html, url):
    """Main text of one page by trafilatura's default settings, without visitor comments.

    Cross-page deduplication stays off (the default): its cache spans every page in a run, so it
    would remove text shared between candidates in collection order (methods.md, audit fix 1).
    Extraction runs one page at a time: trafilatura parses every page with one shared lxml parser
    (utils.HTML_PARSER), and one page extracted differently in one of three threaded runs.
    """
    with _extract_lock:
        txt = trafilatura.extract(html, url=url, include_comments=False) or ""
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    return txt, (re.sub(r"\s+", " ", title.group(1)).strip() if title else "")


def captures(domain, start, end):
    q = urllib.parse.urlencode({"url": domain, "matchType": "domain", "from": start.strftime("%Y%m%d"),
                                "to": end.strftime("%Y%m%d"), "filter": ["statuscode:200", "mimetype:text/html"],
                                "fl": "timestamp,original", "output": "json", "limit": "20000"}, doseq=True)
    t = fetch("https://web.archive.org/cdx/search/cdx?" + q, "cdx", delay=6.0, timeout=180, backoff=600,
              valid=lambda x: not x.lstrip().startswith("<"))
    rows = json.loads(t) if t.strip() else []
    latest = {}
    for ts, orig in rows[1:]:
        if not main_host(orig, domain):
            continue
        k = page_key(orig)
        if k not in latest or ts > latest[k][0]:
            latest[k] = (ts, orig)
    return latest


def choose(cands, home_links):
    """Every saved page key the homepage links to, except skipped ones; preferred names first.

    There is no page limit, and a page the homepage does not link to is never read. home_links None
    means no homepage with links to follow was saved: then every saved page is read, except skipped ones.
    """
    linked = cands if home_links is None else dict.fromkeys(page_key(u) for u in home_links)
    keys = [k for k in linked if k in cands and k != "/" and not SKIP.search(k)]
    return sorted(keys, key=lambda k: (not PREFER.search(k), k.count("/"), len(k), k))


def archived(row):
    domain, _ = norm_site(row["website"])
    end = date.fromisoformat(GENERAL_DAY[int(row["year"])])
    caps = captures(domain, end - timedelta(days=WINDOW_DAYS), end)
    if not caps:
        return []
    out = []
    home = caps.get("/") or caps.get("/home") or caps.get("/index.html")
    home_links = None
    if home:
        html = fetch(f"https://web.archive.org/web/{home[0]}id_/{home[1]}", "wb", delay=6.0, backoff=600, tries=4)
        home_links = links(html, home[1], domain) or None  # none to follow: read every saved page
        out.append(("home", home, html))
    for k in choose(caps, home_links):
        ts, orig = caps[k]
        html = fetch(f"https://web.archive.org/web/{ts}id_/{orig}", "wb", delay=6.0, backoff=600, tries=4)
        out.append(("page", (ts, orig), html))
    return out


def live(row):
    domain, host = norm_site(row["website"])
    root = f"https://{host}/"
    try:
        html = fetch(root, "live", delay=1.0, tries=2, timeout=40, backoff=5)
    except Exception:
        root = f"http://{host}/"
        html = fetch(root, "live", delay=1.0, tries=2, timeout=40, backoff=5)
    out = [("home", ("live", root), html)]
    for u in sorted(links(html, root, domain), key=lambda u: (not PREFER.search(u), u.count("/"), len(u))):
        try:
            out.append(("page", ("live", u), fetch(u, "live", delay=1.0, tries=2, timeout=40, backoff=5)))
        except Exception:
            pass
    return out


def work(row, mode):
    """JSON lines for one candidate-year (its pages, then a status line), or [] to retry later."""
    try:
        pages = (live if mode == "live" else archived)(row)
    except Exception as e:
        pages, err = [], str(e)[:200]
    else:
        err = ""
    recs = []
    for kind, (ts, url), html in pages:
        if not html:
            continue
        txt, title = extract(html, url)
        recs.append(dict(year=row["year"], cand_key=row["cand_key"], mode=mode, kind=kind, url=url,
                         timestamp=ts, title=title, text=txt))
    if err:
        print("retry later:", row["year"], row["cand_key"], err[:120], flush=True)
        return []
    recs.append(dict(year=row["year"], cand_key=row["cand_key"], mode=mode, kind="status",
                     site=norm_site(row["website"])[0], pages=len(recs), error=err))
    return [json.dumps(r) + "\n" for r in recs]


def with_text(path):
    """(year, cand_key, site) of every candidate-year with any page text in a pages file.

    A candidate-year's page lines come just before its status line, which names the site.
    """
    out, texted = set(), set()
    for d in map(json.loads, open(path, encoding="utf-8")):
        key = (d["year"], d["cand_key"])
        if d["kind"] != "status":
            if d.get("text", "").strip():
                texted.add(key)
        elif key in texted:
            texted.discard(key)
            out.add(key + (d["site"],))
    return out


def lost_text(prev, new, rows):
    """Candidate-years in rows (same site) that had page text in prev and have none in new."""
    keep = {(r["year"], r["cand_key"], norm_site(r["website"])[0]) for r in rows}
    return sorted((with_text(prev) - with_text(new)) & keep)


def guard(out, rows):
    """Stop the run if any candidate-year lost all its text against pages_<mode>.prev.jsonl beside out."""
    prev = out.with_name(out.stem + ".prev.jsonl")
    if not prev.exists():
        print(f"guard: no {prev.name} to compare against", flush=True)
        return
    lost = lost_text(prev, out, rows)
    if lost:
        sys.exit(f"STOP: {len(lost)} candidate-years had text in {prev.name} and have none in {out.name}: "
                 + ", ".join(f"{y} {k}" for y, k, _ in lost[:20]) + (" ..." if len(lost) > 20 else ""))
    print(f"guard: no candidate-year lost its text against {prev.name}", flush=True)


def live_fetch_allowed(today, offline):
    """Live pages are fetched only before the 2026 election day; on or after it, only the cache is read."""
    return offline or today < date.fromisoformat(GENERAL_DAY[2026])


def main(mode, workers=None):
    workers = workers or (1 if mode == "archived" else 6)
    rows = [r for r in csv.DictReader(open(DATA / "sites_input.csv", encoding="utf-8")) if r["website"]]
    if mode == "live":
        rows = [r for r in rows if r["year"] == "2026"]
        if not live_fetch_allowed(date.today(), OFFLINE):
            sys.exit("live mode on or after election day reads only pages saved before it: run with OFFLINE=1")
    out = DATA / f"pages_{mode}.jsonl"
    done = set()
    if out.exists():
        for line in open(out, encoding="utf-8"):
            d = json.loads(line)
            if d["kind"] == "status":
                done.add((d["year"], d["cand_key"], d.get("site")))
    todo = [r for r in rows if (r["year"], r["cand_key"], norm_site(r["website"])[0]) not in done]
    random.Random(7).shuffle(todo)  # any prefix of the run is a random sample of candidate-years
    todo.sort(key=lambda r: r["party_group"] == "Third party")  # third parties last; stable sort keeps the shuffle
    print(f"{mode}: {len(todo)} of {len(rows)} candidate-years to do", flush=True)
    with open(out, "a", encoding="utf-8") as sink, ThreadPoolExecutor(workers) as ex:
        for i, lines in enumerate(ex.map(lambda r: work(r, mode), todo)):  # input order, so the file order is fixed
            sink.writelines(lines)
            sink.flush()
            if i % 50 == 0:
                print(i, flush=True)
    print("done")
    guard(out, rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "archived")
