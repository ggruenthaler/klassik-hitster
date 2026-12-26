#!/usr/bin/env python3
"""Measure the sound of Commons recordings: Python port of site/check.html (+ extra bands, verdict).

  .venv/bin/python tools/measure.py "<File name.ext>" ...           candidate files (as on Commons)
  .venv/bin/python tools/measure.py --url <direct url> ...           any direct audio URL
  .venv/bin/python tools/measure.py --cards 1-120 [--out x.csv]      live cards (start = card's SKIP)
  options: --start SEC (default 0; for --cards default = SKIP of the card)  --dur SEC (default 40)
           --json   --out FILE   --bytes N (fixed range when start=0; default = just enough for the window)

Decodes with macOS afconvert (44.1 kHz 16-bit WAV), analyses with numpy.
Downloads from upload.wikimedia.org are spaced >= 0.5 s machine-wide (flock), with backoff on 429/5xx.
Needs numpy -> run with the project venv (.venv/bin/python).
"""
import argparse, csv, io, json, math, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import commons  # noqa: E402

# ---------------------------------------------------------------- verdict thresholds (tune here)
MONO_CORR_MIN = 0.995      # StereoKorr >= this            -> MONO
PHASE_CORR_MAX = -0.2      # StereoKorr <  this            -> PHASE
DUMPF_ROLLOFF_HZ = 5500    # Hoehen99.9_Hz < this          -> DUMPF
DUMPF_HI_DB = -62          # or Anteil8-16k_dB < this      -> DUMPF
CLIP_PER_10K = 5           # Clip_pro10k > this            -> CLIP
LEISE_DB = -38             # Pegel_dB < this               -> LEISE

# ---------------------------------------------------------------- download settings
UPLOAD_LOCK = os.path.join(HERE, ".upload.lock")
UPLOAD_SPACING = float(os.environ.get("KH_UPLOAD_SPACING", "10"))  # s between downloads, machine-wide (0.5 s -> 429 + 600 s block after ~57)
DL_TRIES = 6               # attempts per URL (429 waits honour Retry-After, capped below)
RETRY_AFTER_MAX = 900
CAP = 60_000_000           # never download more than this
MP3_MAX_BPS = 320_000 / 8  # bytes/s upper bound for MP3 transcodes
TMP_BASE = os.environ.get("KH_AUDIO_TMP", "/private/tmp/claude-502/s/323147901966/scratchpad/audio")
SR = 44100

COLS = ["Nr", "Stueck", "Name", "HTTP", "Quelle", "Gesamt_s", "Fenster_s", "Sek", "StilleAnfang_s", "Pegel_dB",
        "Spitze_dB", "Dynamik_dB", "Hoehen99.9_Hz", "Anteil8-16k_dB", "Anteil4-8k_dB", "Anteil<200Hz_dB",
        "Brumm_dB", "Clip_pro10k", "StereoKorr", "Kanaele", "Urteil", "Fehler", "URL"]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- analysis (same as check.html)
def dB(x):
    return 10 * math.log10(x + 1e-12)


def jsround(x):
    return int(math.floor(x + 0.5))


def analyse(L, R, sr=SR):
    """L, R: float arrays in [-1,1] of the analysed window. Same definitions as analyse() in check.html."""
    n = len(L)
    m = (L + R) / 2
    a = np.maximum(np.abs(L), np.abs(R))
    peak = float(a.max()) if n else 0.0
    clip = int((a >= 0.985).sum())
    sLR, sLL, sRR = float(np.dot(L, R)), float(np.dot(L, L)), float(np.dot(R, R))
    W = round(sr * 0.05)
    nw = n // W
    ms = (m[:nw * W].reshape(nw, W) ** 2).sum(axis=1) / W
    rms = 10 * np.log10(ms + 1e-12)
    so = np.sort(rms)
    pc = lambda p: float(so[min(len(so) - 1, int(math.floor(len(so) * p)))])
    loud = pc(0.9)
    below = rms < loud - 35
    lead = int(np.argmin(below)) if not below.all() else len(rms)
    N = 4096
    win = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(N) / N)
    starts = list(range(0, n - N + 1, 2 * N))
    bins = np.zeros(N // 2)
    if starts:
        fr = np.stack([m[i:i + N] * win for i in starts])
        bins = (np.abs(np.fft.rfft(fr, axis=1)[:, :N // 2]) ** 2).sum(axis=0)
    tot = float(bins[1:].sum())
    cum = np.cumsum(bins[1:])
    k = int(np.argmax(cum >= tot * 0.999)) + 1 if tot > 0 else 0
    roll = k * sr / N

    def band(lo, hi, kmin=0):
        a0 = max(kmin, jsround(lo * N / sr)); b0 = min(N // 2, jsround(hi * N / sr))
        return float(bins[a0:b0].sum()) if b0 > a0 else 0.0
    rel = lambda e: dB(e / tot) if tot > 0 else -120.0
    return {
        "Sek": n / sr, "StilleAnfang_s": lead * 0.05, "Pegel_dB": loud, "Spitze_dB": 20 * math.log10(peak + 1e-9),
        "Dynamik_dB": loud - pc(0.05), "Hoehen99.9_Hz": roll, "Anteil8-16k_dB": rel(band(8000, 16000)),
        "Anteil4-8k_dB": rel(band(4000, 8000)), "Anteil<200Hz_dB": rel(band(0, 200, kmin=1)),
        "Brumm_dB": rel(band(40, 70)), "Clip_pro10k": clip / n * 1e4 if n else 0.0,
        "StereoKorr": sLR / math.sqrt(sLL * sRR + 1e-12),
    }


def verdict(r):
    f = []
    if r["StereoKorr"] >= MONO_CORR_MIN: f.append("MONO")
    if r["StereoKorr"] < PHASE_CORR_MAX: f.append("PHASE")
    if r["Hoehen99.9_Hz"] < DUMPF_ROLLOFF_HZ or r["Anteil8-16k_dB"] < DUMPF_HI_DB: f.append("DUMPF")
    if r["Clip_pro10k"] > CLIP_PER_10K: f.append("CLIP")
    if r["Pegel_dB"] < LEISE_DB: f.append("LEISE")
    return "+".join(f) or "ok"


# ---------------------------------------------------------------- download + decode
def _headers(path):
    h = {}
    try:
        for line in open(path, encoding="latin-1"):
            if ":" in line:
                k, v = line.split(":", 1); h[k.strip().lower()] = v.strip()
    except OSError:
        pass
    return h


def fetch(url, dest, nbytes):
    """curl url (bytes 0..nbytes-1) -> dest. Returns (http_code, bytes_received, total_size_or_None).
    On 429 the server's Retry-After (often 600 s) is applied machine-wide via the lock file, so all
    parallel measure.py processes pause together instead of hammering the CDN."""
    delay = 5.0
    code = got = 0
    for attempt in range(DL_TRIES):
        commons.throttle(UPLOAD_LOCK, UPLOAD_SPACING)
        hdr = dest + ".hdr"
        cmd = ["curl", "-sS", "-L", "--max-time", "300", "-A", commons.UA, "-o", dest, "-D", hdr,
               "-r", "0-%d" % (nbytes - 1), "-w", "%{http_code} %{size_download}", url]
        p = subprocess.run(cmd, capture_output=True, text=True)
        parts = (p.stdout or "").split()
        code = int(parts[0]) if parts and parts[0].isdigit() else 0
        got = int(float(parts[1])) if len(parts) > 1 and parts[1].replace(".", "").isdigit() else 0
        h = _headers(hdr)
        if code == 429 or code >= 500 or code == 0:
            ra = h.get("retry-after", "")
            wait = min(float(ra), RETRY_AFTER_MAX) if ra.isdigit() else delay
            log("  [download] HTTP %s %s, everyone waits %.0fs (try %d/%d)"
                % (code, p.stderr.strip()[:80], wait, attempt + 1, DL_TRIES))
            commons.penalize(wait, UPLOAD_LOCK)
            delay = min(delay * 2, 300)
            continue
        log("  [download] HTTP %s, %.2f MB, CDN budget %s/%s (reset %ss), cache %s" % (
            code, got / 1e6, h.get("x-ratelimit-remaining", "?"), h.get("x-ratelimit-limit", "?").split(",")[0],
            h.get("x-ratelimit-reset", "?"), h.get("x-cache-status", "?")))
        # be gentle when the CDN says the budget is nearly used up
        try:
            lim = float(h.get("x-ratelimit-limit", "0").split(",")[0]); rem = float(h.get("x-ratelimit-remaining", "0"))
            if lim and rem < lim * 0.1:
                commons.penalize(float(h.get("x-ratelimit-reset", "10")), UPLOAD_LOCK)
        except ValueError:
            pass
        total = None
        mm = re.search(r"/(\d+)", h.get("content-range", ""))
        if mm: total = int(mm.group(1))
        elif code == 200: total = got
        return code, got, total
    return code, got, None


def decode(src, wav):
    p = subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@%d" % SR, src, wav], capture_output=True, text=True)
    if p.returncode != 0 or not os.path.exists(wav) or os.path.getsize(wav) < 100:
        return None
    with wave.open(wav, "rb") as w:
        ch, nf = w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(nf), dtype="<i2").astype(np.float64) / 32768.0
    x = x.reshape(-1, ch)
    return x, ch


def afinfo_dur(path):
    p = subprocess.run(["afinfo", path], capture_output=True, text=True)
    mm = re.search(r"estimated duration:\s*([\d.]+)", p.stdout)
    return float(mm.group(1)) if mm else None


def measure_one(urls, start, dur, nbytes, meta=None):
    """Try the URLs in order (like the game). Returns a result dict."""
    meta = meta or {}
    res = {"HTTP": "", "Quelle": "", "Fehler": "", "Gesamt_s": meta.get("duration"), "URL": ""}
    os.makedirs(TMP_BASE, exist_ok=True)
    tmp = tempfile.mkdtemp(dir=TMP_BASE)
    try:
        for i, u in enumerate(urls):
            is_tc = "/transcoded/" in u
            ext = os.path.splitext(urllib.parse.urlparse(u).path)[1] or ".bin"
            src, wav = os.path.join(tmp, "in" + ext), os.path.join(tmp, "out.wav")
            need_s = start + dur + 8
            if u.lower().endswith(".mp3"):
                # enough for the window at 320 kbps plus room for ID3 tags/cover art
                want = int(need_s * MP3_MAX_BPS) + 300_000
            elif meta.get("size") and meta.get("duration"):
                want = int(need_s * meta["size"] / meta["duration"] * 1.15) + 300_000
            else:
                want = CAP
            if nbytes:
                want = max(want, nbytes) if start > 0 else nbytes
            want = min(want, CAP)
            code, got, total = fetch(u, src, want)
            res["HTTP"] = str(code); res["URL"] = u
            if code not in (200, 206) or got == 0:
                res["Fehler"] = "HTTP %s" % code
                continue
            partial = total is not None and got < total
            dec = decode(src, wav)
            while (dec is None or dec[0].shape[0] < (start + dur) * SR - SR // 2) and partial and want < CAP:
                want = min(CAP, want * 3)
                log("  [measure] need more of the file, downloading %.1f MB" % (want / 1e6))
                code, got, total = fetch(u, src, want); res["HTTP"] = str(code)
                partial = total is not None and got < total
                dec = decode(src, wav)
            if dec is None:
                res["Fehler"] = "afconvert konnte %s nicht dekodieren" % ext
                continue
            x, ch = dec
            if not res["Gesamt_s"]:
                res["Gesamt_s"] = afinfo_dur(src) if not partial else (afinfo_dur(src) if u.lower().endswith(".mp3") else None)
            a0, a1 = int(round(start * SR)), int(round((start + dur) * SR))
            seg = x[a0:a1]
            if seg.shape[0] < SR:
                res["Fehler"] = "Fenster leer (Datei %.1f s)" % (x.shape[0] / SR)
                continue
            if seg.shape[0] < (a1 - a0) - SR // 2:
                res["Fehler"] = "nur %.1f s im Fenster" % (seg.shape[0] / SR)
            L = seg[:, 0]; R = seg[:, 1] if ch > 1 else L
            res.update(analyse(L, R))
            res["Kanaele"] = ch
            res["Quelle"] = "transcode" if is_tc else "original"
            res["Urteil"] = verdict(res)
            return res
        res["Urteil"] = "FEHLER"
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- inputs
def read_skip():
    t = open(os.path.join(ROOT, "site", "template2.html"), encoding="utf-8").read()
    mm = re.search(r"SKIP=\{([^}]*)\}", t)
    out = {}
    if mm:
        for kv in mm.group(1).split(","):
            if ":" in kv:
                k, v = kv.split(":"); out[int(k)] = float(v)
    return out


def card_items(spec):
    sys.path.insert(0, ROOT)
    cwd = os.getcwd(); os.chdir(ROOT)
    try:
        from pieces import PIECES
    finally:
        os.chdir(cwd)
    B = "https://upload.wikimedia.org/wikipedia/commons/"
    nums = set()
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-"); nums.update(range(int(a), int(b) + 1))
        else:
            nums.add(int(part))
    items = []
    for n in sorted(nums):
        t = PIECES[n - 1]; p = t[5]; name = p.split("/", 2)[2]
        u = [B + p] if p.lower().endswith(".mp3") else [B + "transcoded/" + p + "/" + name + ".mp3", B + p]
        items.append({"Nr": n, "Stueck": "%s – %s %s" % (t[0], t[1], t[2]),
                      "Name": urllib.parse.unquote(name).replace("_", " "), "urls": u})
    return items


def name_from_url(u):
    path = urllib.parse.urlparse(u).path
    segs = path.split("/")
    if "transcoded" in segs and len(segs) >= 2:
        return commons.norm_name(segs[-2])
    return commons.norm_name(segs[-1])


def fmt(v, d):
    return "" if v is None or v == "" else ("%.*f" % (d, v) if isinstance(v, (float, int)) else v)


DIGITS = {"Gesamt_s": 0, "Sek": 1, "StilleAnfang_s": 1, "Pegel_dB": 1, "Spitze_dB": 1, "Dynamik_dB": 1,
          "Hoehen99.9_Hz": 0, "Anteil8-16k_dB": 1, "Anteil4-8k_dB": 1, "Anteil<200Hz_dB": 1, "Brumm_dB": 1,
          "Clip_pro10k": 2, "StereoKorr": 3}


def main(argv=None):
    global TMP_BASE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="Commons file names")
    ap.add_argument("--url", action="append", default=[])
    ap.add_argument("--cards", help="e.g. 1-120 or 8,16,21")
    ap.add_argument("--start", type=float, default=None)
    ap.add_argument("--dur", type=float, default=40.0)
    ap.add_argument("--bytes", type=int, default=0,
                    help="fixed range size when start=0 (check.html uses 3500000); default: just enough for the window")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--tmp", help="temp base dir (default %s)" % TMP_BASE)
    a = ap.parse_args(argv)
    if a.tmp: TMP_BASE = a.tmp
    items = []
    if a.cards:
        skip = read_skip()
        for it in card_items(a.cards):
            it["start"] = a.start if a.start is not None else skip.get(it["Nr"], 0.0)
            items.append(it)
    for n in a.names:
        nm = commons.norm_name(n)
        items.append({"Name": nm, "urls": commons.urls(nm), "start": a.start or 0.0})
    for u in a.url:
        items.append({"Name": name_from_url(u), "urls": [u], "start": a.start or 0.0})
    if not items:
        ap.error("nothing to measure")
    # durations/sizes from Commons in batches of 50 (cheap: 1 API request per 50 files)
    meta = {}
    try:
        for r in commons.info([it["Name"] for it in items]):
            if r.get("exists"): meta[r["name"]] = r
    except Exception as e:
        log("  [measure] Commons info failed (%s); durations from afinfo" % e)
    out = open(a.out, "w", newline="", encoding="utf-8") if a.out else sys.stdout
    w = None
    if not a.json:  # CSV rows are written (and flushed) as they come, so an aborted run keeps its rows
        w = csv.writer(out, lineterminator="\n"); w.writerow(COLS); out.flush()
    rows = []
    for i, it in enumerate(items, 1):
        log("[%d/%d] %s%s (start %.1f s)" % (i, len(items), ("Karte %d: " % it["Nr"]) if "Nr" in it else "",
                                            it["Name"], it["start"]))
        r = measure_one(it["urls"], it["start"], a.dur, a.bytes, meta.get(it["Name"]))
        r.update({k: it.get(k, "") for k in ("Nr", "Stueck", "Name")})
        r["Fenster_s"] = "%g-%g" % (it["start"], it["start"] + a.dur)
        rows.append(r)
        log("   -> %s  %s" % (r.get("Urteil"), r.get("Fehler") or ""))
        if w:
            w.writerow([fmt(r.get(c), DIGITS[c]) if c in DIGITS else r.get(c, "") for c in COLS]); out.flush()
    if a.json:
        json.dump([{c: r.get(c) for c in COLS} for r in rows], out, ensure_ascii=False, indent=1); out.write("\n")
    if a.out: out.close(); log("written " + a.out)

if __name__ == "__main__":
    main()
