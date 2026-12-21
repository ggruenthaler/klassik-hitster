import urllib.parse, math, random
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from pieces import PIECES
from lineart import draw_motif, blob, catmull, expand

import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
F = _os.path.join(_HERE, "fonts2") + _os.sep
for name, f in [("Hand", "caveat-latin-600-normal"), ("HandB", "caveat-latin-700-normal"), ("HandR", "caveat-latin-400-normal"),
                ("Gar", "cormorant-garamond-latin-600-normal"), ("GarB", "cormorant-garamond-latin-700-normal"),
                ("GarM", "cormorant-garamond-latin-500-normal"), ("GarI", "cormorant-garamond-latin-500-italic"),
                ("GarSI", "cormorant-garamond-latin-600-italic")]:
    pdfmetrics.registerFont(TTFont(name, F + f + ".ttf"))

INK = HexColor("#2E2B33"); SOFT = HexColor("#8A8490"); PAPER = HexColor("#FDFBF6")
WASH = [HexColor(h) for h in ["#EDB8A6", "#AFC8DE", "#CDBCE0", "#B9D1B4", "#EBD09A", "#F2C6C9"]]
ERA = {  # wash, ink
    "Barock":   (HexColor("#E9C88A"), HexColor("#94692A")),
    "Klassik":  (HexColor("#A9C6E0"), HexColor("#3C6890")),
    "Romantik": (HexColor("#EDB1B6"), HexColor("#A24E5B")),
    "Moderne":  (HexColor("#B5D3AE"), HexColor("#477A50")),
}
MOTIF_ORDER = ["violin", "piano", "composer", "harp", "opera", "diva", "clef", "horn", "cello"]

W, H = A4
CARD = 62*mm; GAP = 4*mm; COLS, ROWS = 3, 4
GW = COLS*CARD + (COLS-1)*GAP; GH = ROWS*CARD + (ROWS-1)*GAP
X0 = (W - GW)/2; Y0 = (H - GH)/2
def pos(col, row): return X0 + col*(CARD+GAP), Y0 + (ROWS-1-row)*(CARD+GAP)

def crop_marks(c):
    c.setStrokeColor(SOFT); c.setLineWidth(0.3)
    xs = sorted({X0+i*(CARD+GAP) for i in range(COLS)} | {X0+i*(CARD+GAP)+CARD for i in range(COLS)})
    ys = sorted({Y0+i*(CARD+GAP) for i in range(ROWS)} | {Y0+i*(CARD+GAP)+CARD for i in range(ROWS)})
    L = 5*mm
    for x in xs: c.line(x, Y0-3*mm-L, x, Y0-3*mm); c.line(x, Y0+GH+3*mm, x, Y0+GH+3*mm+L)
    for y in ys: c.line(X0-3*mm-L, y, X0-3*mm, y); c.line(X0+GW+3*mm, y, X0+GW+3*mm+L, y)

def clip_card(c, x, y):
    p = c.beginPath(); p.rect(x - 1.5*mm, y - 1.5*mm, CARD + 3*mm, CARD + 3*mm); c.clipPath(p, stroke=0, fill=0)

def sketch_line(c, pts, color, width=0.6, seed=0):
    """draw a smooth stroke (supports curl markers)"""
    pts = expand(pts)
    c.setStrokeColor(color); c.setLineWidth(width); c.setLineCap(1)
    p = c.beginPath(); p.moveTo(*pts[0])
    for (p0, c1, c2, p1) in catmull(pts): p.curveTo(*c1, *c2, *p1)
    c.drawPath(p, stroke=1, fill=0)

def sketch_rect(c, x, y, w, h, color, seed=0, width=0.55):
    rnd = random.Random(seed)
    j = lambda: rnd.uniform(-0.5, 0.5)*mm
    for k in range(2):
        corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        pts = []
        for (ax, ay), (bx2, by2) in zip(corners, corners[1:]):
            for t in (0.0, 0.33, 0.66):
                pts.append((ax + (bx2 - ax) * t + j() * (0.3 if t else 1), ay + (by2 - ay) * t + j() * (0.3 if t else 1)))
        pts.append((x + 1.5*mm + j(), y + 0.4*mm + j()))
        c.setStrokeAlpha(1 if k == 0 else 0.45)
        sketch_line(c, pts, color, width if k == 0 else 0.35)
    c.setStrokeAlpha(1)

def flourish(c, cx, y, w, color, seed=0):
    pts = [(cx - w/2, y), (cx - w/4, y + 0.6*mm), (cx - 1*mm, y - 0.2*mm), ("C", 1.3*mm, 1),
           (cx + w/4, y + 0.4*mm), (cx + w/2, y - 0.3*mm)]
    sketch_line(c, pts, color, 0.55)

def qr(c, url, x, y, size):
    w = QrCodeWidget(url); w.barLevel = "M"; w.barBorder = 0; w.barFillColor = INK
    b = w.getBounds(); bw, bh = b[2]-b[0], b[3]-b[1]
    d = Drawing(size, size, transform=[size/bw, 0, 0, size/bh, 0, 0]); d.add(w)
    renderPDF.draw(d, c, x, y)

def front(c, x, y, n, piece):
    rnd = random.Random(n * 7)
    motif = MOTIF_ORDER[(n * 5) % len(MOTIF_ORDER)]
    wash = WASH[(n * 3) % len(WASH)]
    c.saveState(); clip_card(c, x, y)
    # watercolor + line drawing on the left / top
    blob(c, x + 16*mm, y + 40*mm, 14*mm, wash, seed=n, alpha=0.55)
    blob(c, x + 50*mm, y + 51*mm, 7*mm, WASH[(n * 3 + 2) % len(WASH)], seed=n + 99, alpha=0.4)
    draw_motif(c, motif, x + 1*mm, y + 23*mm, 31*mm, INK, width=0.75)
    c.restoreState()
    # title
    c.saveState(); c.translate(x + CARD - 5*mm, y + CARD - 10*mm); c.rotate(-4)
    c.setFillColor(INK); c.setFont("HandB", 15); c.drawRightString(0, 0, "Klassik")
    c.setFont("HandB", 15); c.drawRightString(-1*mm, -5.2*mm, "Hitster")
    c.restoreState()
    # QR with sketched frame
    q = 24.5*mm; qx, qy = x + CARD - q - 6*mm, y + 6*mm
    c.setFillColor(white); c.rect(qx - 1.6*mm, qy - 1.6*mm, q + 3.2*mm, q + 3.2*mm, stroke=0, fill=1)
    qr(c, f"https://ggruenthaler.github.io/klassik-hitster/?n={n}", qx, qy, q)
    sketch_rect(c, qx - 2.3*mm, qy - 2.3*mm, q + 4.6*mm, q + 4.6*mm, INK, seed=n)
    c.setFillColor(SOFT); c.setFont("HandR", 10)
    c.drawString(x + 5*mm, y + 6*mm, f"Nr. {n}")

def wrap(c, text, font, size, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if c.stringWidth(t, font, size) <= maxw: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def fit(c, t, font, size, maxw, mn):
    while size > mn and c.stringWidth(t, font, size) > maxw: size -= 0.25
    return size

def back(c, x, y, n, piece):
    comp, work, extra, year, era, _ = piece
    wash, ink = ERA[era]
    cx = x + CARD/2; maxw = CARD - 10*mm
    c.saveState(); clip_card(c, x, y)
    blob(c, cx, y + CARD - 22*mm, 17*mm, wash, seed=n + 300, alpha=0.6, squash=0.75)
    blob(c, x + CARD - 6*mm, y + 6*mm, 8*mm, wash, seed=n + 600, alpha=0.35)
    c.restoreState()
    # era
    c.setFillColor(ink); c.setFont("Hand", 11.5)
    c.drawCentredString(cx, y + CARD - 9*mm, era)
    # year
    if year.startswith("um "):
        c.setFont("HandR", 13); c.drawRightString(cx - 12*mm, y + CARD - 25*mm, "um")
        year = year[3:]
    c.setFont("HandB", 40); c.drawCentredString(cx, y + CARD - 26*mm, year)
    flourish(c, cx, y + CARD - 29.5*mm, 26*mm, ink)
    # title
    s = 16
    lines = wrap(c, work, "GarB", s, maxw)
    if len(lines) > 2: s = 13.5; lines = wrap(c, work, "GarB", s, maxw)
    ty = y + CARD - 36.5*mm
    c.setFillColor(INK)
    for ln in lines:
        c.setFont("GarB", fit(c, ln, "GarB", s, maxw, 10)); c.drawCentredString(cx, ty, ln); ty -= s * 0.95
    if extra:
        c.setFillColor(SOFT); fs = fit(c, extra, "GarI", 10.5, maxw, 8)
        c.setFont("GarI", fs); c.drawCentredString(cx, ty + 0.6*mm, extra)
    # composer
    c.setFillColor(INK); fs = fit(c, comp, "Hand", 15, maxw, 10)
    c.setFont("Hand", fs); c.drawCentredString(cx, y + 6.2*mm, comp)
    c.setFillColor(SOFT); c.setFont("HandR", 8); c.drawRightString(x + CARD - 3.5*mm, y + 3*mm, str(n))

def rules_page(c):
    # hero illustration
    hero = [("piano", 16*mm, H - 70*mm, 52*mm, WASH[1]), ("composer", 79*mm, H - 68*mm, 50*mm, WASH[4]),
            ("violin", 142*mm, H - 71*mm, 52*mm, WASH[0])]
    for i, (m, x, y, s, col) in enumerate(hero):
        blob(c, x + s*0.5, y + s*0.55, s*0.42, col, seed=i + 40, alpha=0.55)
        draw_motif(c, m, x, y, s, INK, width=1.0)
    c.setFillColor(INK); c.setFont("HandB", 46); c.drawCentredString(W/2, H - 88*mm, "Klassik Hitster")
    flourish(c, W/2, H - 93*mm, 70*mm, INK)
    c.setFillColor(SOFT); c.setFont("GarI", 14)
    c.drawCentredString(W/2, H - 101*mm, "120 Werke von Bach bis Holst – erkennst du sie?")

    m = 26*mm; y = H - 115*mm
    def head(t, col):
        nonlocal y
        c.saveState(); clip = None
        blob(c, m + 18*mm, y + 2*mm, 7*mm, col, seed=len(t), alpha=0.5, squash=0.45)
        c.restoreState()
        c.setFillColor(INK); c.setFont("HandB", 22); c.drawString(m, y, t); y -= 9*mm
    def para(t, size=12.5, indent=0, bullet=None, lead=None):
        nonlocal y
        full = (lead + " " + t) if lead else t
        for i, ln in enumerate(wrap(c, full, "GarM", size, W - 2*m - indent)):
            if bullet and i == 0:
                c.setFillColor(SOFT); c.setFont("HandB", size + 2); c.drawString(m, y, bullet)
            c.setFillColor(INK)
            if lead and i == 0:
                c.setFont("GarB", size); c.drawString(m + indent, y, lead)
                c.setFont("GarM", size); c.drawString(m + indent + c.stringWidth(lead + " ", "GarB", size), y, ln[len(lead)+1:])
            else:
                c.setFont("GarM", size); c.drawString(m + indent, y, ln)
            y -= size * 1.3
        y -= 1.6*mm

    head("So wird gespielt", WASH[1])
    para("Mischt die Karten und legt sie als Stapel mit der QR-Seite nach oben hin. Ihr braucht nur ein Handy mit Internet – keine App, kein Konto.")
    para("Scanne die oberste Karte mit der Handykamera und tippe auf Play. Auf dem Bildschirm steht nur die Kartennummer. Nach 30 Sekunden stoppt die Musik; sind alle einverstanden, geht es mit „Weiterhören“ weiter.", indent=7*mm, bullet="1")
    para("Du rätst den Komponisten, das Werk oder beides.", indent=7*mm, bullet="2")
    para("Dreht die Karte um und prüft die Antwort. Notiert die Punkte, dann ist die nächste Person an der Reihe.", indent=7*mm, bullet="3")

    y -= 2*mm; head("Punkte", WASH[0])
    for a, b in [("Komponist richtig", "1 Punkt"), ("Werk richtig", "1 Punkt"), ("Beides richtig", "3 Punkte")]:
        c.setFillColor(INK); c.setFont("GarM", 13); c.drawString(m + 7*mm, y, a)
        c.setFont("HandB", 16); c.drawRightString(m + 95*mm, y, b)
        c.setStrokeColor(HexColor("#DDD6CC")); c.setLineWidth(0.4); c.line(m + 7*mm, y - 2.4*mm, m + 95*mm, y - 2.4*mm)
        y -= 7.6*mm
    y -= 1.5*mm
    para("Sinngemäß richtig reicht: „Mondscheinsonate“ zählt genauso wie „Klaviersonate cis-Moll“. Opus-Nummern muss niemand kennen. Wer zuerst 15 Punkte hat, gewinnt.")

    y -= 2*mm; head("Varianten", WASH[3])
    para("Weißt du keine Antwort, dürfen die anderen reinrufen. Wer als Erstes richtig liegt, bekommt 1 Punkt.", indent=7*mm, bullet="~", lead="Klauen:")
    para("Nennst du zusätzlich die richtige Epoche, gibt es 1 Extrapunkt. Die Epoche steht oben auf der Rückseite.", indent=7*mm, bullet="~", lead="Epochen-Bonus:")
    para("Wer beruflich Klavier unterrichtet, punktet nur, wenn Komponist und Werk beide stimmen.", indent=7*mm, bullet="~", lead="Profi-Handicap:")

    # era legend
    y -= 0*mm; bx = m + 6*mm; step = (W - 2*m - 12*mm) / 4
    for i, (era, (wash, ink)) in enumerate(ERA.items()):
        blob(c, bx + step/2, y, 9*mm, wash, seed=i + 70, alpha=0.6, squash=0.55)
        c.setFillColor(ink); c.setFont("HandB", 15); c.drawCentredString(bx + step/2, y - 1.8*mm, era)
        bx += step
    c.setFillColor(SOFT); c.setFont("GarI", 9.5)
    c.drawCentredString(W/2, 8*mm, "Die QR-Codes öffnen eine kleine Abspielseite ohne Werbung. Die Aufnahmen sind frei lizenziert und stammen von Wikimedia Commons.")


def _writer(c, m, y0):
    st = {"y": y0}
    def head(t, col):
        st["y"] -= st.get("gap", 0)
        blob(c, m + 18*mm, st["y"] + 2*mm, 7*mm, col, seed=len(t), alpha=0.5, squash=0.45)
        c.setFillColor(INK); c.setFont("HandB", 22); c.drawString(m, st["y"], t); st["y"] -= 9*mm
    def para(t, size=12.5, indent=0, bullet=None, lead=None):
        full = (lead + " " + t) if lead else t
        for i, ln in enumerate(wrap(c, full, "GarM", size, W - 2*m - indent)):
            if bullet and i == 0:
                c.setFillColor(SOFT); c.setFont("HandB", size + 2); c.drawString(m, st["y"], bullet)
            c.setFillColor(INK)
            if lead and i == 0:
                c.setFont("GarB", size); c.drawString(m + indent, st["y"], lead)
                c.setFont("GarM", size); c.drawString(m + indent + c.stringWidth(lead + " ", "GarB", size), st["y"], ln[len(lead)+1:])
            else:
                c.setFont("GarM", size); c.drawString(m + indent, st["y"], ln)
            st["y"] -= size * 1.3
        st["y"] -= 1.6*mm
    return st, head, para

def timeline_page(c):
    hero = [("clef", 20*mm, H - 52*mm, 34*mm, WASH[3]), ("opera", W - 58*mm, H - 53*mm, 38*mm, WASH[2])]
    for i, (mo, x, y, sz, col) in enumerate(hero):
        blob(c, x + sz*0.5, y + sz*0.55, sz*0.42, col, seed=i + 80, alpha=0.55)
        draw_motif(c, mo, x, y, sz, INK, width=0.9)
    c.setFillColor(INK); c.setFont("HandB", 40); c.drawCentredString(W/2, H - 36*mm, "Zeitstrahl-Modus")
    flourish(c, W/2, H - 41*mm, 60*mm, INK)
    c.setFillColor(SOFT); c.setFont("GarI", 14)
    c.drawCentredString(W/2, H - 49*mm, "Die zweite Spielart, nach den Regeln des Originals")
    m = 26*mm
    st, head, para = _writer(c, m, H - 66*mm)
    head("Vorbereitung", WASH[4])
    para("Alle bekommen 2 Token und ziehen eine Startkarte. Die Startkarte liegt offen mit der Jahreszahl nach oben vor euch: Das ist der Anfang eures Zeitstrahls. Die übrigen Karten bilden den Stapel, QR-Seite nach oben.")
    st["y"] -= 1*mm; head("Dein Zug", WASH[1])
    para("Scanne die oberste Karte und höre zu. Die Rückseite bleibt verdeckt.", indent=7*mm, bullet="1")
    para("Lege die Karte verdeckt an die Stelle deines Zeitstrahls, an die sie nach ihrem Entstehungsjahr gehört: vor, nach oder zwischen deine Karten.", indent=7*mm, bullet="2")
    para("Dreh die Karte um. Stimmt die Stelle, bleibt sie liegen. Stimmt sie nicht, kommt die Karte aus dem Spiel.", indent=7*mm, bullet="3")
    para("Bei gleicher Jahreszahl ist jede Seite richtig. Ein „um“ vor dem Jahr zählt wie das Jahr selbst.", size=11.5, indent=7*mm)
    st["y"] -= 1*mm; head("Token", WASH[0])
    para("Nennst du in deinem Zug Komponist und Werk richtig, bekommst du 1 Token, auch wenn die Karte falsch liegt. Mehr als 5 Token darf niemand besitzen.", indent=7*mm, bullet="~", lead="Verdienen:")
    para("Für 1 Token legst du die Karte ungeraten zurück in die Schachtel und scannst die nächste.", indent=7*mm, bullet="~", lead="Überspringen:")
    para("Glaubst du, dass jemand falsch gelegt hat, ruf „Hitster!“ und lege 1 Token an die Stelle im fremden Zeitstrahl, die du für richtig hältst. Liegst du richtig und die andere Person falsch, gehört die Karte dir. Der Token ist in jedem Fall weg.", indent=7*mm, bullet="~", lead="Klauen:")
    para("Für 3 Token nimmst du die oberste Karte, ohne sie anzuhören, und legst sie offen an die richtige Stelle. Das musst du vor dem Scannen entscheiden.", indent=7*mm, bullet="~", lead="Kaufen:")
    st["y"] -= 1*mm; head("Ziel", WASH[3])
    para("Wer zuerst 10 Karten richtig in seinem Zeitstrahl liegen hat, gewinnt.")
    para("Auch hier gilt: Nach 30 Sekunden stoppt die Musik, „Weiterhören“ nur, wenn alle einverstanden sind.", size=11.5)
    c.setFillColor(SOFT); c.setFont("GarI", 9.5)
    c.drawCentredString(W/2, 8*mm, "Token zum Ausschneiden findet ihr auf der letzten Seite. Münzen oder Knöpfe tun es auch.")

def tokens_page(c):
    c.setFillColor(INK); c.setFont("HandB", 26); c.drawCentredString(W/2, H - 20*mm, "Token")
    c.setFillColor(SOFT); c.setFont("GarI", 11); c.drawCentredString(W/2, H - 26*mm, "einseitig drucken und rund ausschneiden")
    cols, rows, d = 5, 8, 26*mm
    px = (W - 30*mm) / cols; py = (H - 50*mm) / rows
    k = 0
    for r in range(rows):
        for q in range(cols):
            cx = 15*mm + px*(q + 0.5); cy = H - 34*mm - py*(r + 0.5)
            blob(c, cx, cy, d*0.42, WASH[k % len(WASH)], seed=900 + k, alpha=0.6)
            rnd = random.Random(700 + k)
            for j in range(2):
                pts = []
                for a in range(0, 380, 30):
                    rr = d/2 + rnd.uniform(-0.35, 0.35)*mm
                    pts.append((cx + rr*math.cos(math.radians(a + 20*j)), cy + rr*math.sin(math.radians(a + 20*j))))
                c.setStrokeAlpha(1 if j == 0 else 0.45); sketch_line(c, pts, INK, 0.6 if j == 0 else 0.35)
            c.setStrokeAlpha(1)
            mo = ["clef", "notes"][k % 2]
            sz = 15*mm; draw_motif(c, mo, cx - sz/2, cy - sz/2, sz, INK, width=0.7)
            k += 1


def _points(c, m, st, rows):
    for a, b in rows:
        c.setFillColor(INK); c.setFont("GarM", 12.5); c.drawString(m + 7*mm, st["y"], a)
        c.setFont("HandB", 15); c.drawRightString(m + 95*mm, st["y"], b)
        c.setStrokeColor(HexColor("#DDD6CC")); c.setLineWidth(0.4); c.line(m + 7*mm, st["y"] - 2.2*mm, m + 95*mm, st["y"] - 2.2*mm)
        st["y"] -= 6.6*mm
    st["y"] -= 1*mm

def rules_v2(c):
    hero = [("piano", 26*mm, H - 42*mm, 32*mm, WASH[1]), ("composer", 89*mm, H - 41*mm, 31*mm, WASH[4])]
    q = 21*mm; qx = 158*mm; qy = H - 36*mm
    blob(c, qx + q/2, qy + q/2, 17*mm, WASH[0], seed=42, alpha=0.5)
    c.setFillColor(white); c.rect(qx - 1.5*mm, qy - 1.5*mm, q + 3*mm, q + 3*mm, stroke=0, fill=1)
    qr(c, "https://ggruenthaler.github.io/klassik-hitster/", qx, qy, q)
    sketch_rect(c, qx - 2.2*mm, qy - 2.2*mm, q + 4.4*mm, q + 4.4*mm, INK, seed=5)
    c.setFillColor(INK); c.setFont("Hand", 11); c.drawCentredString(qx + q/2, qy - 7*mm, "Zur Startseite")
    c.setFillColor(SOFT); c.setFont("GarI", 8.5); c.drawCentredString(qx + q/2, qy - 10.5*mm, "Kartennummer selbst eintippen")
    for i, (mo, x, y, sz, col) in enumerate(hero):
        blob(c, x + sz*0.5, y + sz*0.55, sz*0.42, col, seed=i + 40, alpha=0.55)
        draw_motif(c, mo, x, y, sz, INK, width=0.9)
    c.setFillColor(INK); c.setFont("HandB", 40); c.drawCentredString(W/2, H - 54*mm, "Klassik Hitster")
    flourish(c, W/2, H - 58.5*mm, 64*mm, INK)
    c.setFillColor(SOFT); c.setFont("GarI", 13)
    c.drawCentredString(W/2, H - 65*mm, "120 Werke von Bach bis Holst. Wer erkennt sie?")
    m = 24*mm; S = 11.2
    st, head, para = _writer(c, m, H - 76*mm); st['gap'] = 1.6*mm
    para("Ihr braucht die Karten und ein Handy mit Internet. Es gibt zwei Spielarten: den Punkte-Modus auf dieser Seite und den Zeitstrahl-Modus auf der Rückseite.", size=S)
    head("Punkte-Modus: So läuft dein Zug", WASH[1])
    para("Nimm die oberste Karte vom Stapel. Die Rückseite mit der Lösung bleibt verdeckt.", size=S, indent=7*mm, bullet="1")
    para("Scanne den QR-Code mit der Handykamera und tippe auf Play. Auf dem Bildschirm steht nur die Kartennummer.", size=S, indent=7*mm, bullet="2")
    para("Nach 30 Sekunden stoppt die Musik. „Weiterhören“ lässt sie weiterlaufen, aber nur, wenn alle einverstanden sind.", size=S, indent=7*mm, bullet="3")
    para("Sag laut, was du gehört hast: den Komponisten, das Werk oder beides.", size=S, indent=7*mm, bullet="4")
    para("Dreh die Karte um und vergleicht. Schreibt deine Punkte auf und legt die Karte beiseite. Danach ist die Person links von dir dran.", size=S, indent=7*mm, bullet="5")
    head("Punkte", WASH[0])
    _points(c, m, st, [("Komponist richtig", "1 Punkt"), ("Werk richtig", "1 Punkt"), ("Beides richtig", "3 Punkte")])
    para("Wer zuerst 15 Punkte hat, gewinnt.", size=S, lead="Ziel:")
    head("Was zählt als richtig?", WASH[2])
    para("Der Nachname reicht.", size=S, indent=7*mm, bullet="~", lead="Komponist:")
    para("Der Titel oder der Beiname reicht. „Mondscheinsonate“ zählt genauso wie „Klaviersonate cis-Moll“. Satz, Tonart und Opus-Nummer muss niemand nennen.", size=S, indent=7*mm, bullet="~", lead="Werk:")
    head("Wenn ihr mögt", WASH[3])
    para("Unter jedem Stück lässt sich ein kleiner Hinweis aufklappen. Macht vorher aus, ob er etwas kostet, zum Beispiel einen Punkt.", size=S, indent=7*mm, bullet="~", lead="Hinweis:")
    para("Weißt du nichts, dürfen die anderen raten. Wer zuerst richtig liegt, bekommt 1 Punkt.", size=S, indent=7*mm, bullet="~", lead="Reinrufen:")
    para("Nennst du zusätzlich die Epoche, gibt es 1 Extrapunkt. Sie steht oben auf der Rückseite.", size=S, indent=7*mm, bullet="~", lead="Epochen-Bonus:")
    para("Wer beruflich Klavier unterrichtet, bekommt nur Punkte, wenn Komponist und Werk beide stimmen.", size=S, indent=7*mm, bullet="~", lead="Profi-Handicap:")
    y = 17*mm; bx = m + 6*mm; step = (W - 2*m - 12*mm) / 4
    for i, (era, (wash, ink)) in enumerate(ERA.items()):
        blob(c, bx + step/2, y, 8*mm, wash, seed=i + 70, alpha=0.6, squash=0.5)
        c.setFillColor(ink); c.setFont("HandB", 14); c.drawCentredString(bx + step/2, y - 1.6*mm, era)
        bx += step
    c.setFillColor(SOFT); c.setFont("GarI", 9.5)
    c.drawCentredString(W/2, 7*mm, "Die QR-Codes öffnen eine kleine Abspielseite ohne Werbung. Die Aufnahmen sind frei lizenziert und stammen von Wikimedia Commons.")
    return st["y"]

def timeline_v2(c):
    hero = [("clef", 20*mm, H - 50*mm, 32*mm, WASH[3]), ("opera", W - 56*mm, H - 51*mm, 36*mm, WASH[2])]
    for i, (mo, x, y, sz, col) in enumerate(hero):
        blob(c, x + sz*0.5, y + sz*0.55, sz*0.42, col, seed=i + 80, alpha=0.55)
        draw_motif(c, mo, x, y, sz, INK, width=0.9)
    c.setFillColor(INK); c.setFont("HandB", 40); c.drawCentredString(W/2, H - 34*mm, "Zeitstrahl-Modus")
    flourish(c, W/2, H - 39*mm, 60*mm, INK)
    c.setFillColor(SOFT); c.setFont("GarI", 13)
    c.drawCentredString(W/2, H - 46*mm, "nach den Regeln des Originals")
    m = 24*mm; S = 11.6
    st, head, para = _writer(c, m, H - 60*mm); st['gap'] = 3*mm
    para("Hier zählt nicht, wie das Stück heißt, sondern wann es entstanden ist. Ihr sortiert die Karten nach Jahreszahl in eine Reihe: euren Zeitstrahl.", size=S)
    head("Vorbereitung", WASH[4])
    para("Jede Person zieht eine Karte und legt sie offen vor sich, Jahreszahl nach oben. Das ist der Anfang ihres Zeitstrahls.", size=S, indent=7*mm, bullet="1")
    para("Jede Person bekommt 2 Token.", size=S, indent=7*mm, bullet="2")
    para("Die übrigen Karten bilden den Stapel, QR-Seite nach oben.", size=S, indent=7*mm, bullet="3")
    head("So läuft dein Zug", WASH[1])
    para("Scanne die oberste Karte und höre zu. Die Musik stoppt wie immer nach 30 Sekunden.", size=S, indent=7*mm, bullet="1")
    para("Lege die Karte verdeckt in deinen Zeitstrahl: links von allem, was später entstand, rechts von allem, was früher entstand.", size=S, indent=7*mm, bullet="2")
    para("Dreh die Karte um. Liegt sie richtig, bleibt sie liegen. Liegt sie falsch, kommt sie aus dem Spiel.", size=S, indent=7*mm, bullet="3")
    para("Danach ist die Person links von dir dran.", size=S, indent=7*mm, bullet="4")
    para("Vor dir liegen 1787 und 1875. Du legst die neue Karte dazwischen. Auf der Rückseite steht 1830: richtig, die Karte bleibt.", size=S, indent=7*mm, lead="Beispiel:")
    para("Bei gleicher Jahreszahl sind beide Seiten richtig. „um 1700“ zählt als 1700.", size=S, indent=7*mm, lead="Sonderfälle:")
    head("Token", WASH[0])
    para("Nennst du in deinem Zug Komponist und Werk richtig, bekommst du 1 Token. Das gilt auch, wenn deine Karte falsch liegt. Niemand darf mehr als 5 Token haben.", size=S, indent=7*mm, bullet="~", lead="Verdienen:")
    para("Gib 1 Token ab. Die Karte kommt ungeraten aus dem Spiel, und du scannst die nächste.", size=S, indent=7*mm, bullet="~", lead="Überspringen (1 Token):")
    para("Glaubst du, dass jemand falsch gelegt hat? Ruf „Hitster!“, bevor die Karte umgedreht wird, und lege 1 Token an die Stelle in diesem Zeitstrahl, die du für richtig hältst. Hast du recht und die andere Person nicht, bekommst du die Karte für deinen Zeitstrahl. Dein Token ist in jedem Fall weg.", size=S, indent=7*mm, bullet="~", lead="Klauen (1 Token):")
    para("Entscheide dich vor dem Scannen. Gib 3 Token ab, nimm die oberste Karte ungehört und lege sie offen an die richtige Stelle.", size=S, indent=7*mm, bullet="~", lead="Kaufen (3 Token):")
    head("Ziel", WASH[3])
    para("Wer zuerst 10 Karten in seinem Zeitstrahl hat, gewinnt.", size=S)
    c.setFillColor(SOFT); c.setFont("GarI", 9.5)
    c.drawCentredString(W/2, 7*mm, "Token zum Ausschneiden findet ihr auf der letzten Seite. Münzen oder Knöpfe tun es auch.")
    return st["y"]

c = canvas.Canvas(_os.path.join(_HERE, "Klassik-Hitster.pdf"), pagesize=A4)
c.setTitle("Klassik-Hitster – Spielkarten")
print('y1',rules_v2(c)/mm); c.showPage()
print('y2',timeline_v2(c)/mm); c.showPage()
per = COLS * ROWS
for s in range(0, len(PIECES), per):
    chunk = PIECES[s:s+per]
    for i, p in enumerate(chunk): front(c, *pos(i % COLS, i // COLS), s+i+1, p)
    crop_marks(c); c.showPage()
    for i, p in enumerate(chunk): back(c, *pos(COLS-1-i % COLS, i // COLS), s+i+1, p)
    crop_marks(c); c.showPage()
tokens_page(c); c.showPage()
c.save(); print("ok")
