#!/usr/bin/env python3
"""Wikimedia Commons helper for Klassik Hitster (standard library only, Python >= 3.9).

  python3 tools/commons.py search "<query>" [--limit 30]   audio files matching a search
  python3 tools/commons.py info "<File name.ext>" ...      details + the URLs the game uses
  python3 tools/commons.py cat "<Category name>"            audio files in a category

All API requests from all processes on this machine are spaced >= API_SPACING (6.5) seconds
apart (flock on tools/.commons_api.lock), with backoff on 429/5xx/maxlag/"search busy".
Importable: search(), info(), category(), urls(), throttle(), penalize().
"""
import argparse, fcntl, hashlib, html, json, os, re, sys, time
import urllib.error, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UPLOAD = "https://upload.wikimedia.org/wikipedia/commons/"
UA = os.environ.get("KH_UA", "klassik-quiz-audio-check/1.0 (hobby project; python-urllib)")
# NOTE: without contact info (e-mail or URL) in the User-Agent, Wikimedia treats us as "unidentified":
# 10 API requests per minute per IP (https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits).
HERE = os.path.dirname(os.path.abspath(__file__))
API_LOCK = os.path.join(HERE, ".commons_api.lock")
API_SPACING = float(os.environ.get("KH_API_SPACING", "6.5"))  # s between API requests, machine-wide (10/min limit)
MAX_TRIES = 7
RETRY_CODES = {"maxlag", "ratelimited", "cirrussearch-too-busy-error", "readonly",
               "internal_api_error_DBQueryError", "internal_api_error_DBQueryTimeoutError"}


# ---------------------------------------------------------------- throttle (cross-process)
def _locked(path, fn):
    with open(path, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.seek(0)
            try:
                t = float(f.read().strip() or 0)
            except ValueError:
                t = 0.0
            new = fn(t)
            f.seek(0); f.truncate(); f.write("%.3f" % new); f.flush()
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def throttle(path=API_LOCK, spacing=API_SPACING):
    """Block until this process may send the next request. The file holds the earliest
    time the next request may start; the lock is held while sleeping so callers queue."""
    def fn(t):
        now = time.time()
        if t > now:
            time.sleep(t - now)
        return time.time() + spacing
    _locked(path, fn)


def penalize(seconds, path=API_LOCK):
    """Push the machine-wide 'next allowed' time out (after a 429 / maxlag)."""
    _locked(path, lambda t: max(t, time.time() + seconds))


# ---------------------------------------------------------------- URLs (same as pieces._p)
def _p(fn):
    # copied verbatim from pieces.py so the URLs match the game exactly
    n = fn.replace(' ', '_'); h = hashlib.md5(n.encode()).hexdigest()
    return h[0] + '/' + h[:2] + '/' + urllib.parse.quote(n, safe="-._~!*'()")


def norm_name(name):
    """'File:Foo bar.ogg' / 'Foo_bar.ogg' / URL-quoted -> 'Foo bar.ogg'."""
    name = urllib.parse.unquote(name.strip())
    if name[:5].lower() == "file:":
        name = name[5:]
    name = name.replace("_", " ")
    return name[:1].upper() + name[1:]


def urls(name):
    """The URLs the game would try, in order (see build_site.py)."""
    p = _p(norm_name(name))
    base = p.split("/")[-1]
    if p.lower().endswith(".mp3"):
        return [UPLOAD + p]
    return [UPLOAD + "transcoded/" + p + "/" + base + ".mp3", UPLOAD + p]


# ---------------------------------------------------------------- API
def api(params):
    params = dict(params, action="query", format="json", formatversion="2", maxlag="5")
    q = urllib.parse.urlencode(params)
    get = len(q) < 6000          # GET (cacheable) unless the title list is too long
    delay = 10.0
    for attempt in range(MAX_TRIES):
        throttle()
        req = urllib.request.Request(API + "?" + q if get else API, data=None if get else q.encode(),
                                     headers={"User-Agent": UA})
        err = None
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode())
            code = (d.get("error") or {}).get("code")
            if code is None:
                return d
            if code not in RETRY_CODES:
                raise RuntimeError("API error %s: %s" % (code, d["error"].get("info")))
            err = code
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            err = "HTTP %d" % e.code
            ra = e.headers.get("Retry-After")
            if ra and ra.isdigit():
                delay = max(delay, float(ra) + 1)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = repr(e)
        sys.stderr.write("[commons] %s, retry in %.0fs\n" % (err, delay))
        penalize(delay)
        delay = min(delay * 2, 300)
    raise RuntimeError("API: giving up after %d tries" % MAX_TRIES)


def query_all(params):
    """Run a query, following 'continue', merging pages by title. Returns (pages, extra)."""
    pages, order, extra = {}, [], {}
    params = dict(params)
    while True:
        d = api(params)
        q = d.get("query", {})
        for k, v in q.items():
            if k != "pages":
                extra.setdefault(k, v if not isinstance(v, list) else [])
                if isinstance(v, list):
                    extra[k].extend(v)
        for p in q.get("pages", []):
            t = p["title"]
            if t not in pages:
                pages[t] = p; order.append(t)
            else:
                for k, v in p.items():
                    if isinstance(v, list) and isinstance(pages[t].get(k), list):
                        pages[t][k].extend(v)
                    else:
                        pages[t].setdefault(k, v)
        if "continue" not in d:
            break
        params.update(d["continue"])
    return [pages[t] for t in order], extra


VIPROP = "size|mime|mediatype|metadata|extmetadata|derivatives"


def _find(obj, keys):
    """Search the nested name/value metadata for the first key in keys."""
    if isinstance(obj, dict):
        if obj.get("name") in keys and not isinstance(obj.get("value"), list):
            return obj.get("value")
        for v in obj.values():
            r = _find(v, keys)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find(v, keys)
            if r is not None:
                return r
    return None


def _strip(s, n=None):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s if n is None or len(s) <= n else s[:n - 1] + "…"


def _summ(page):
    """Flatten an API page into a dict."""
    name = page["title"][5:] if page["title"].startswith("File:") else page["title"]
    r = {"name": name, "exists": not page.get("missing", False) and "videoinfo" in page}
    if not r["exists"]:
        return r
    vi = page["videoinfo"][0]
    em = vi.get("extmetadata") or {}
    ev = lambda k: (em.get(k) or {}).get("value", "")
    meta = vi.get("metadata")
    mp3 = [d for d in vi.get("derivatives") or [] if d.get("transcodekey") == "mp3"]
    r.update({
        "duration": vi.get("duration"),
        "size": vi.get("size"),
        "mime": vi.get("mime"),
        "mediatype": vi.get("mediatype"),
        "channels": _find(meta, ("channels", "audio_channels")),
        "sample_rate": _find(meta, ("sample_rate", "audio_sample_rate")),
        "license": _strip(ev("LicenseShortName")),
        "artist": _strip(ev("Artist"), 200),
        "credit": _strip(ev("Credit"), 200),
        "date": _strip(ev("DateTimeOriginal"), 60),
        "description": _strip(ev("ImageDescription"), 300),
        "categories": [c["title"][9:] for c in page.get("categories", [])],
        "mp3_transcode_listed": bool(mp3),
        "mp3_kbps": round(mp3[0]["bandwidth"] / 1000) if mp3 and mp3[0].get("bandwidth") else None,
        "page": "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(name.replace(" ", "_")),
    })
    u = urls(name)
    r["game_urls"] = u
    return r


def info(names):
    """Details for a list of file names (50 per request)."""
    names = [norm_name(n) for n in names]
    out = {}
    for i in range(0, len(names), 50):
        chunk = names[i:i + 50]
        pages, _ = query_all({"titles": "|".join("File:" + n for n in chunk), "prop": "videoinfo|categories",
                              "viprop": VIPROP, "clshow": "!hidden", "cllimit": "max",
                              "viextmetadatafilter": "LicenseShortName|Artist|Credit|DateTimeOriginal|ImageDescription"})
        for p in pages:
            s = _summ(p); out[s["name"]] = s
    return [out.get(n, {"name": n, "exists": False}) for n in names]


def search(query, limit=30):
    q = query if "filetype:" in query else query + " filetype:audio"
    res = []
    params = {"generator": "search", "gsrsearch": q, "gsrnamespace": "6", "gsrlimit": str(min(limit, 50)),
              "prop": "videoinfo", "viprop": VIPROP, "viextmetadatafilter": "LicenseShortName|Artist"}
    while len(res) < limit:
        d = api(params)
        pages = sorted(d.get("query", {}).get("pages", []), key=lambda p: p.get("index", 0))
        res.extend(_summ(p) for p in pages)
        c = d.get("continue")
        if not c or "gsroffset" not in c:
            break
        params.update(c)
    return res[:limit]


def category(cat):
    cat = cat if cat.lower().startswith("category:") else "Category:" + cat
    pages, _ = query_all({"generator": "categorymembers", "gcmtitle": cat, "gcmtype": "file", "gcmlimit": "50",
                          "prop": "videoinfo", "viprop": VIPROP, "viextmetadatafilter": "LicenseShortName|Artist"})
    res = [_summ(p) for p in pages]
    return [r for r in res if r.get("mediatype") == "AUDIO" or (r.get("mime") or "").startswith("audio")
            or (r.get("mime") == "application/ogg" and r.get("duration"))]


# ---------------------------------------------------------------- CLI
def _line(r):
    if not r.get("exists"):
        return "%s\tMISSING" % r["name"]
    dur = "%.0fs" % r["duration"] if r.get("duration") else "?s"
    sz = "%.1fMB" % (r["size"] / 1e6) if r.get("size") else "?"
    ch = "%sch" % r["channels"] if r.get("channels") else "?ch"
    sr = "%gk" % (r["sample_rate"] / 1000) if r.get("sample_rate") else ""
    return "\t".join([r["name"], dur, sz, r.get("mime") or "?", ch + (" " + sr if sr else ""),
                      r.get("license") or "", (r.get("artist") or "")[:60]])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("--limit", type=int, default=30)
    s.add_argument("--json", action="store_true")
    i = sub.add_parser("info"); i.add_argument("names", nargs="+"); i.add_argument("--json", action="store_true")
    c = sub.add_parser("cat"); c.add_argument("category"); c.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "search":
        res = search(a.query, a.limit)
    elif a.cmd == "cat":
        res = category(a.category)
    else:
        res = info(a.names)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1)); return
    if a.cmd in ("search", "cat"):
        print("# %d hits  (name, duration, size, mime, channels/rate, license, artist)" % len(res))
        for r in res:
            print(_line(r))
        return
    for r in res:
        print("== " + r["name"])
        if not r["exists"]:
            print("  exists: NO"); continue
        print("  exists: yes   duration: %s s   mime: %s   size: %.1f MB   channels: %s   rate: %s" % (
            round(r["duration"] or 0, 1), r["mime"], (r["size"] or 0) / 1e6, r["channels"], r["sample_rate"]))
        print("  license: %s" % r["license"])
        print("  artist: %s" % r["artist"])
        if r["credit"]: print("  credit: %s" % r["credit"])
        if r["date"]: print("  date: %s" % r["date"])
        print("  description: %s" % r["description"])
        print("  categories: %s" % " | ".join(r["categories"]))
        print("  page: %s" % r["page"])
        mp3 = r["name"].lower().endswith(".mp3")
        if mp3:
            print("  url (original, game uses only this): %s" % r["game_urls"][0])
        else:
            print("  url mp3 transcode: %s   (listed by API: %s, %s kbps)" % (
                r["game_urls"][0], "yes" if r["mp3_transcode_listed"] else "NO", r["mp3_kbps"]))
            print("  url original:      %s" % r["game_urls"][1])


if __name__ == "__main__":
    main()
