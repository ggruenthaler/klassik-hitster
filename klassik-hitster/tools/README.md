# tools/ – finding and measuring Commons recordings

Run everything from `klassik-hitster/` (the sources folder). `commons.py` is standard library only
(system `python3` 3.9 works); `measure.py` needs numpy, so use the venv: `.venv/bin/python`.

The venv was made with a local, standalone `uv` (in `.venv-tools/`, Python 3.12 managed by uv in
`.venv-tools/python/`). Both folders are git-ignored. To rebuild it:

```bash
T=$PWD/.venv-tools; export UV_PYTHON_INSTALL_DIR=$T/python UV_CACHE_DIR=$T/cache
$T/uv venv --python 3.12 --managed-python .venv
$T/uv pip install --python .venv/bin/python numpy reportlab pillow playwright
.venv/bin/python -m playwright install chromium
```

Pipeline in the venv: `.venv/bin/python build_site.py`, `.venv/bin/python deck3.py`, `.venv/bin/python tests/fit_test.py`.

## Rate limits (read this before running things in parallel)

Both tools throttle **machine-wide** through lock files in this folder, so any number of agents can run
them at the same time:

- `tools/.commons_api.lock` – Commons API, >= 6.5 s between requests (env `KH_API_SPACING`).
- `tools/.upload.lock` – downloads from upload.wikimedia.org, >= 10 s between requests (env `KH_UPLOAD_SPACING`).

So the whole machine gets ~9 API calls and ~6 downloads per minute, shared by all agents. Plan for it:
filter candidates with `commons.py search/cat/info` first (one API call covers up to 50 files and shows
channels, sample rate, length) and measure only the promising ones. A 120-card run takes ~25 minutes.

Why these numbers (observed 26 Dec 2026): the User-Agent is generic
(`klassik-quiz-audio-check/1.0 (hobby project; python-urllib)`, no contact info), which Wikimedia counts
as "unidentified": **10 API requests per minute**
(https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits); POST requests hit that within 8 requests
at 1/s, so the tool uses GET. upload.wikimedia.org answered **429 with `Retry-After: 600`** after ~57
downloads at 0.5 s spacing (twice, reproducibly); at 10 s spacing 70+ downloads ran without a 429.
A User-Agent with contact info (env `KH_UA`) would raise the API limit to 200/min, but none is set.

The lock file holds the earliest time the next request may start. On HTTP 429 / 5xx / `maxlag` /
"search too busy" the tool writes the server's `Retry-After` into the file, so *every* process pauses,
then retries. A measure.py that seems to hang for up to 10 minutes is waiting out such a block (stderr
says `everyone waits 600s`). Do not delete the lock files to "speed up".

## commons.py

```bash
python3 tools/commons.py search "Chopin nocturne" --limit 30   # adds filetype:audio
python3 tools/commons.py info "Ride of the Valkyries.ogg" "Other file.flac"
python3 tools/commons.py cat "Set Chopin Free"                 # "Category:" prefix optional
```

Add `--json` to any of them for machine-readable output. `search` / `cat` print one tab-separated line
per file: name, duration, size, mime, channels + sample rate, license, artist. `info` prints existence,
duration, mime, size, channels, license, artist, credit, date, description (HTML stripped, 300 chars),
non-hidden categories, the file page, and the URLs the game uses:
MP3 transcode `…/commons/transcoded/H/HH/NAME/NAME.mp3` (plus whether the API lists that transcode
and its bitrate) and the original `…/commons/H/HH/NAME`. For `.mp3` originals the game uses only the
original URL. `H/HH` and the quoting are exactly `_p()` from `pieces.py`.

Importable: `commons.search(q, limit)`, `commons.info([names])`, `commons.category(name)`,
`commons.urls(name)`, `commons.throttle()`, `commons.penalize(seconds)`.

## measure.py

```bash
.venv/bin/python tools/measure.py "Chopin - Fantasia in F minor, Op. 49 (Olga Gurevich).flac" "Other.ogg"
.venv/bin/python tools/measure.py --url "https://upload.wikimedia.org/wikipedia/commons/…/x.mp3"
.venv/bin/python tools/measure.py --cards 1-120 --out tools/baseline_2026-12-26.csv   # start = card's SKIP
.venv/bin/python tools/measure.py "File.ogg" --start 25 --dur 40 --json
```

For each file it downloads the MP3 transcode (fallback: the original, like the game) with curl into a
temporary folder under `/private/tmp/claude-502/s/323147901966/scratchpad/audio/` (override with `--tmp` or `KH_AUDIO_TMP`), only as
many bytes as the window needs (`(start+dur+8 s) × 320 kbps + 300 kB`; FLAC/OGG originals from the
Commons size/duration; more is fetched automatically if the decode comes out short; never more than
60 MB). `--bytes 3500000` reproduces check.html's fixed range. It decodes with
`afconvert -f WAVE -d LEI16@44100`, analyses the window `[start, start+dur]` and deletes the temp files.
The CSV goes to stdout or `--out` (rows are written as they finish); progress goes to stderr.

The analysis is a line-by-line port of `analyse()` in `site/check.html`; on cards 8, 16, 21, 41, 89, 99
it reproduces the browser's numbers to within rounding / ~1 dB (checked by running the real check.html in
headless Chromium on the same files; small differences come from afconvert vs. browser decoding/resampling).

### Columns

| Column | Meaning |
|---|---|
| Nr, Stueck | card number and piece (only with `--cards`) |
| Name | Commons file name |
| HTTP, Quelle | status of the download that was analysed; `transcode` or `original` |
| Gesamt_s | length of the whole file (Commons API, else afinfo) |
| Fenster_s, Sek | requested window; seconds actually analysed |
| StilleAnfang_s | silence at the start of the window: 50 ms blocks quieter than Pegel − 35 dB, before the first louder one. > ~2 s needs a `SKIP` entry |
| Pegel_dB | loudness: 90th percentile of the 50 ms RMS values (dBFS) of the mid signal (L+R)/2 |
| Spitze_dB | sample peak, dBFS |
| Dynamik_dB | Pegel minus the 5th percentile of the 50 ms RMS values |
| Hoehen99.9_Hz | frequency below which 99.9 % of the spectral energy lies (Hann-windowed 4096-point FFT of every other block) |
| Anteil8-16k_dB | energy 8–16 kHz / total, dB (air, brilliance; very low = dull) |
| Anteil4-8k_dB | energy 4–8 kHz / total, dB (presence; very low = dull) — extra, not in check.html |
| Anteil<200Hz_dB | energy below 200 Hz / total, dB (very low = thin/tinny) — extra, not in check.html |
| Brumm_dB | energy 40–70 Hz / total, dB (mains hum; also normal bass) |
| Clip_pro10k | samples with \|x\| >= 0.985 per 10 000 |
| StereoKorr | L/R correlation: 1.00 = mono, near 0 = wide stereo, negative = out of phase |
| Kanaele | channels of the decoded file |
| Urteil | coarse verdict, see below |
| Fehler | download/decode problem or a window that ran past the end of the file |
| URL | the URL that was analysed |

### Urteil

Computed by rule; thresholds are named constants at the top of `measure.py`. Several flags are joined
with `+`.

| Flag | Rule | Meaning |
|---|---|---|
| `MONO` | StereoKorr >= 0.995 | mono (old transfers, simple recordings – owner rejected these as dull) |
| `PHASE` | StereoKorr < −0.2 | channels out of phase, hollow on a phone speaker |
| `DUMPF` | Hoehen99.9_Hz < 5500 or Anteil8-16k_dB < −62 | little high-frequency content |
| `CLIP` | Clip_pro10k > 5 | clipping |
| `LEISE` | Pegel_dB < −38 | very quiet |
| `ok` | none of the above | |
| `FEHLER` | could not be measured | see Fehler |

**Caution (thresholds not yet tuned):** in the baseline (`baseline_2026-12-26.csv`, all 120 live
cards) `DUMPF` fires on 88 cards, including every piano recording and the Musopen Symphony, Neeman,
Gurevich, Pitman and Ishizaka files the owner accepted as good. Piano solo recordings land at
Hoehen99.9 1400–3600 Hz and Anteil8-16k −47 to −71 dB; orchestra at 1500–5400 Hz / −36 to −54 dB.
So `DUMPF` is no verdict on its own: compare a candidate with baseline cards of the same kind
(piano vs. piano, orchestra vs. orchestra), and listen. `MONO` at 0.995 misses the 1930s shellac
transfer on card 89 (StereoKorr 0.983, a mono source with slightly different channels); the highest
correlation of a real stereo recording in the baseline is 0.944 (card 84).
