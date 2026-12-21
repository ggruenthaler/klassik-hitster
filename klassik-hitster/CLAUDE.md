# Klassik Hitster

A home-made "Hitster" party game with classical music, built as a Christmas gift for a piano teacher. 120 printed cards carry QR codes; scanning one opens a web page that plays 30 seconds of a recording without revealing the piece. The answer (year, work, composer) is printed on the card back.

The owner writes German or English. Reply in the language of his latest message. All UI text, rules and hints are German.

## What exists

The git repo root is the GitHub Pages site. The sources live in the subfolder `klassik-hitster/`; all paths and commands below are relative to that subfolder. The repo root holds copies of `site/index.html`, `site/quellen.html`, `site/check.html`, `site/README.md`, plus `Klassik-Hitster.pdf` and this file. After a build, copy the changed `site/` files to the repo root and keep both copies of `CLAUDE.md` identical.

| Path | What it is |
|---|---|
| `tracks.py` | Cards 1–48 as tuples (Komponist, Werk, Zusatz, Jahr, Epoche, Commons path), shuffled with a fixed seed |
| `extra.py` | Cards 49–120 as tuples (…, Commons filename, difficulty 1–4), shuffled with a fixed seed in `pieces.py` |
| `pieces.py` | Builds `PIECES` (the final list of 120). `OVERRIDE` swaps the recording of a card, `REPLACE` swaps the whole piece. **Later edits go here.** |
| `hints.py` | List `H` of (unique substring of "Komponist\|Werk\|Zusatz", German hint). Exactly one entry must match each piece |
| `site/template2.html` | Source of the player page. **Edit this, never `site/index.html`** |
| `build_site.py` | Builds `site/index.html` and `site/quellen.html` from the template and the data |
| `svgexport.py`, `lineart.py` | Line-art motifs and watercolour blobs, shared by the page and the PDF |
| `deck3.py` | Builds `Klassik-Hitster.pdf` (rules, 10 card sheets front/back, token sheet) |
| `fonts2/` | Caveat and Cormorant Garamond TTFs for the PDF |
| `site/check.html` | Audio measurement page (see "Checking recordings") |
| `site/README.md` | Public README of the GitHub repo |
| `tests/fit_test.py` | Layout test for the player page |
| `mk.py` | Helper that prints `check.html?u=…` links for candidate Commons filenames |

## Commands

```bash
pip install reportlab pillow playwright && playwright install chromium   # reportlab needs Python 3.10+

python3 build_site.py        # prints 120; writes site/index.html and site/quellen.html
python3 deck3.py             # prints ok; writes Klassik-Hitster.pdf (23 pages)
python3 tests/fit_test.py    # must end with "failing cases: 0"
```

Run all three after any change to the data or the template. `build_site.py` fails with an AssertionError if a piece has no hint or more than one matching hint key.

## Publishing

The live site is GitHub Pages: repo `ggruenthaler/klassik-hitster`, URL `https://ggruenthaler.github.io/klassik-hitster/`. The repo root holds the four files from `site/`: `index.html`, `quellen.html`, `check.html`, `README.md`. So far the owner has uploaded them by hand. Pages takes one to two minutes to update, and browsers cache; test with a throwaway query such as `?v=123`.

Commit `4d25ef4` ("ai", pushed) put `CLAUDE.md`, the PDF and `klassik-hitster.zip` (a zip of the sources) into the public repo, so every answer is already public there (as in `quellen.html`). The zip has since been deleted locally and unpacked into the untracked `klassik-hitster/` subfolder; neither change is committed. Ask the owner before committing, restructuring the repo or pushing.

## Rules that must not be broken

- **Card numbers are fixed.** Cards may already be printed. Never reorder `tracks.py` or `extra.py`, change the shuffle seeds, or change list lengths. To change card *n*, add an entry to `OVERRIDE` or `REPLACE` in `pieces.py`.
- **A `REPLACE` changes the card back**, so that sheet must be reprinted. Card *n* is on PDF pages `((n-1)//12)*2+3` (front) and `+4` (back). Tell the owner which pages.
- **Card backs are mirrored** left-to-right on the back pages for double-sided printing (flip on the long edge). Each back shows its card number in small print.
- **No spoilers on the card page**: no piece or composer names in visible text, title, or anything a phone might show. The drawing on the card page is the same treble clef for every card on purpose, so it cannot be read as a clue.
- **Only free recordings from Wikimedia Commons.** No YouTube, no ads, no ripped audio. The composition must be in the public domain as well (Orff and Pärt were dropped for that reason).
- Keep this line in the template exactly: `const S=__SRC__, HINT=__HINTS__, MOT=__MOTIFS__, BL=__BLOBS__;` — `check.html` parses the built page with the regex `const S=(\{.*?\}), HINT=`.
- The page is one self-contained file: no libraries, no build step beyond `build_site.py`. The only external requests are the Google font and the audio.

## How the player page works

- `index.html?n=<1..120>` shows a card; without `n` it shows the start page with a number field. The title "Klassik Hitster" links back to the start page.
- Audio streams from `upload.wikimedia.org`. For each card the page tries the MP3 transcode (`…/commons/transcoded/H/HH/NAME/NAME.mp3`) and falls back to the original file. `H/HH` is the md5 of the filename with underscores (`_p()` in `pieces.py`).
- Playback stops after `LIMIT=30` seconds, counted from `T0`. `SKIP` in the template maps card number → seconds of silence to skip at the start. When you swap a recording, update or remove that card's `SKIP` entry.
- After the stop, "30 Sekunden sind um!" appears and "Weiterhören" continues without limit. "von vorn" restarts. A ring around the play button shows the 30 seconds.
- "Hinweis" and "Andere Karte" share one reserved panel; only one is open at a time.
- `?test=1` loads all 120 recordings in turn and prints `geprüft 120/120 · OK … · Fehler … · FERTIG`.

Layout requirements from the owner: **no scrolling at all**, on any phone, portrait or landscape, in any state; controls must not move when the state changes. `tests/fit_test.py` checks both. Sizes scale with the viewport height through CSS variables (`--h`, `--t`, `--q`).

Design: light, hand-drawn one-line art in dark ink (#2E2B33) on cream paper, soft watercolour blobs in six wash colours, handwriting font Caveat. The start page uses blobs only, no line art. The tab icon is the treble clef on a salmon blob, embedded as a data URI.

## Checking recordings

Nobody has listened to all recordings. What has been checked is technical:

- `https://ggruenthaler.github.io/klassik-hitster/?test=1` — last run: 120 of 120 load.
- `check.html` measures the first ~40 seconds of each recording in the browser: silence at the start, level, high-frequency content, hum, clipping, stereo correlation. `check.html?from=A&to=B&bytes=3500000` measures live cards; `check.html?u=<url>&u=<url>` measures candidate files (`python3 mk.py list.json` prints such links, four per line).
- Reading the numbers: stereo correlation 1.00 means mono (old LP/shellac transfers and simple recordings — the owner rejected these as dull); strongly negative means out-of-phase channels (sounds hollow on a phone speaker); "StilleAnfang" above ~2 s needs a `SKIP` entry.
- Good-sounding sources so far: Musopen Symphony, Musopen String Quartet, Paul Pitman (Schubert), Olga Gurevich and Edward Neeman (Chopin), Kimiko Ishizaka (Bach), US military bands.
- Commons search goes through the API (`action=query&list=search&srnamespace=6`). It rate-limits; wait several seconds between requests.

The owner wants **no recording that sounds dull or tinny**. If he names a card, look for a better recording of the same piece first; if none exists, replace the piece (he accepts harder pieces) and tell him the card back changed.

## Current state

- 120 cards: Romantik 73, Klassik 25, Barock 16, Moderne 6. Chopin is on 21 cards, which the owner has been told about and has not objected to.
- 27 cards differ from the original lists: 9 got another recording (`OVERRIDE`), 18 got another piece (`REPLACE`), most of them for sound quality on 21 Dec 2026. The deck is clearly harder than first planned; several very well-known pieces are gone.
- The PDF matches the current data. The owner was told to reprint card sheets (PDF pages 3–22) from the latest PDF.
- The latest `site/index.html` (countdown ring, calmer "Hinweis", fixed clef, no-scroll layout, tab icon) passes the layout test with simulated playback and the real Caveat font (`failing cases: 0`, 21 Dec 2026). **It has not been verified on a real phone yet, and the changes below are not pushed.**
- Added locally on 21 Dec 2026, not yet pushed: the start page no longer scrolls on 568×320 landscape (it did with the real font); the lock screen / media notification is told "Karte n – Klassik Hitster" through `navigator.mediaSession`; after a load failure a tap on the play button retries; the play button's screen-reader label follows the state (Abspielen / Pause / Lädt).

## Open points

- Verify the latest page live: ring during real playback, banner with the real Caveat font, iPhone Safari and Android Chrome, keyboard over the "Andere Karte" field.
- The page now sets media-session metadata so the lock screen should show only the card number. Not checked on a real phone.
- Remaining UX notes the owner has seen but not asked for: grey text contrast (~3.5:1), the pale "17" placeholder on the start page, autofocus opening the keyboard, no message for card numbers above 120, a note about mirrored backs in the PDF.
- The "Zeitstrahl-Modus" token rules were compared with web sources on 21 Dec 2026: 2 start tokens, the 5-token cap, skip for 1, buy for 3 and 10 cards to win are all supported; the 1-token price for stealing was not confirmed either way.
- The PDF could not be rebuilt on the owner's Mac with the system Python 3.9 (reportlab needs 3.10+). The data has not changed since the last PDF build.

## Working with the owner

- He reviews by looking and listening on his phone. State plainly what was tested and how (simulated, measured, or live) and what was not.
- Ask before anything that changes printed cards beyond what he requested, and before any action on his GitHub account.
- This is not affiliated with the commercial game Hitster; the README carries that disclaimer.
