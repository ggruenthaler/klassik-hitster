"""One-line-art motifs in a 100x100 box (y up) + watercolor blobs."""
import math, random

def circle_pts(cx, cy, r, a0=0, turns=1.0, n=10, cw=False):
    pts = []
    for i in range(int(n * turns) + 1):
        a = a0 + (-1 if cw else 1) * 2 * math.pi * i / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def loop_at(x, y, r=3, a0=-90, cw=False, n=9):
    """marker: cursive curl at the current point (direction from travel)"""
    return [("C", r, -1 if cw else 1)]

CURL = [(0.7, 0.15), (1.35, 0.9), (1.25, 1.85), (0.5, 2.2), (-0.15, 1.6), (0.05, 0.75), (0.9, 0.05), (1.9, -0.15)]

def expand(st):
    out = []
    for p in st:
        if isinstance(p[0], str):
            _, r, side = p
            P = out[-1]; Q = out[-2] if len(out) > 1 else (P[0] - 1, P[1])
            dx, dy = P[0] - Q[0], P[1] - Q[1]; L = math.hypot(dx, dy) or 1
            ux, uy = dx / L, dy / L; vx, vy = -uy * side, ux * side
            k = r * 1.35
            for (u, v) in CURL:
                out.append((P[0] + (ux * u + vx * v) * k, P[1] + (uy * u + vy * v) * k))
        else:
            out.append(p)
    return out

def spiral(cx, cy, r0, r1, a0, turns, n=14, cw=False):
    pts = []
    N = int(n * turns)
    for i in range(N + 1):
        t = i / N
        a = a0 + (-1 if cw else 1) * 2 * math.pi * turns * t
        r = r0 + (r1 - r0) * t
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def catmull(pts, steps=8):
    """return list of bezier segments (p0,c1,c2,p1) through pts"""
    segs = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        segs.append((p1, c1, c2, p2))
    return segs

# ---------------- motifs: list of strokes (each a point list) ----------------
def violin():
    body = [(50, 6), (60, 6.5), (68, 11), (71, 20), (69, 31), (62, 38), (60.5, 44), (63, 51), (67, 59),
            (65.5, 68), (58, 73.5), (53.5, 76), (53, 88)]
    scroll = spiral(51, 93.5, 4.2, 1.2, math.radians(-20), 1.6, n=12)
    back = [(47, 88), (46.5, 76), (42, 73.5), (34.5, 68), (33, 59), (37, 51), (39.5, 44), (38, 38),
            (31, 31), (29, 20), (32, 11), (40, 6.5), (50, 6)]
    fhole = [(50, 6), (47, 14), (42, 22)] + loop_at(42, 22, 1.4, 0, cw=True, n=7) + \
            [(41.5, 28), (43.5, 34), (41.5, 40), (42.5, 46)] + loop_at(42.5, 46, 1.4, 180, n=7)
    strings = [(42.5, 46), (47, 40), (49.5, 30), (50, 22), (50, 14), (50, 22), (50, 60), (50, 88)]
    bow = [(12, 18), (40, 52), (64, 82), (82, 98)]
    bow2 = [(14, 15), (16, 22)]
    return [body + scroll + back + fhole + strings, bow, bow2]

def piano():
    s1 = [(8, 50), (8, 56), (40, 57), (70, 58), (86, 58), (93, 55), (93, 50), (86, 47.5), (60, 47), (8, 47), (8, 50),
          (20, 50), (20, 53), (8, 53)]
    lid = [(9, 57), (35, 70), (62, 82), (82, 89), (90, 88), (88, 84), (62, 74), (40, 64), (30, 58.5)]
    prop = [(64, 58), (66, 74)]
    leg1 = [(13, 47), (13.5, 30), (13, 16)] + loop_at(13, 16, 2.2, 90, cw=True) + [(18, 12)]
    leg2 = [(84, 47.5), (84.5, 30), (84, 16)] + loop_at(84, 16, 2.2, 90, n=9) + [(78, 12)]
    lyre = [(48, 47), (47, 36), (49, 28), (51, 28), (53, 36), (52, 47)]
    floor = [(4, 11), (30, 12.5), (60, 11.5), (96, 12.5)]
    notes = [(66, 92), (70, 97)] + loop_at(70, 97, 2.5, -90, n=9) + [(73, 98), (78, 94)]
    return [s1, lid, prop, leg1, leg2, lyre, floor]

def harp():
    frame = [(30, 6), (26, 30), (25, 60), (26, 84), (30, 92)] + loop_at(30, 92, 3, 180, cw=True) + \
            [(40, 92), (52, 86), (62, 80), (72, 80), (80, 85), (85, 82)] + loop_at(85, 82, 2.5, 90, cw=True) + \
            [(82, 76), (76, 66), (64, 50), (50, 30), (38, 14), (32, 8), (30, 6)]
    # strings zigzag between neck and soundboard
    neck = lambda x: 91 - (x - 30) * 0.3
    sb = lambda x: 6 + (x - 30) * 1.36
    zz = []
    for i, x in enumerate(range(37, 80, 7)):
        top = neck(x) - 3; bot = sb(x) + 2
        zz += ([(x, bot), (x, top)] if i % 2 == 0 else [(x, top), (x, bot)])
    base = [(18, 5), (40, 4.5), (52, 6)]
    return [frame, zz, base]

def clef():
    c = [(41, 6)] + loop_at(41, 6, 3.4, 0, cw=False, n=10) + \
        [(47, 8), (51, 16), (52, 40), (54, 66), (58, 82), (57, 94), (50, 92), (47, 80), (52, 66), (61, 55),
         (65, 44), (62, 34), (54, 30), (45, 32), (40, 40), (43, 48), (51, 49), (55, 43), (53, 37)]
    staff = [[(4, y), (96, y + 0.5)] for y in (28, 36, 44, 52, 60)][:0]
    n1 = [(70, 66), (75, 70)] + loop_at(75, 70, 3.5, -60, n=10) + [(78, 72), (78, 92), (86, 86), (90, 78)]
    n2 = [(20, 60), (24, 63)] + loop_at(24, 63, 3, -60, n=10) + [(27, 64), (27, 80)]
    return [c, n1, n2]

def composer():
    # baroque gentleman in profile, curly wig, facing right
    face = [(56, 94), (62, 90), (64, 82), (63.5, 76), (66, 72), (71, 64), (65.5, 61), (67, 57), (64.5, 55),
            (66, 52.5), (63, 50), (63, 46), (58, 42), (52, 41), (48, 36), (48, 26)]
    cravat = [(48, 26), (54, 24), (58, 18)] + loop_at(58, 18, 3, 0, n=9) + [(54, 12), (50, 4)]
    coat = [(48, 26), (40, 22), (26, 18), (16, 10), (12, 3)]
    eye = [(57, 73), (60, 74.5), (62, 73)]
    brow = [(56.5, 77), (61, 78.5)]
    wig = [(56, 94), (46, 97), (36, 93)] + loop_at(36, 93, 4, 0, n=10) + [(31, 86), (30, 80)] + \
          loop_at(30, 80, 4.5, 90, cw=True, n=10) + [(28, 72), (28, 66)] + loop_at(28, 66, 4.5, 90, cw=True, n=10) + \
          [(27, 58), (28, 52)] + loop_at(28, 52, 4.5, 90, cw=True, n=10) + [(30, 44), (34, 38)] + \
          loop_at(34, 38, 4, 120, cw=True, n=10) + [(42, 40), (46, 48)]
    ear = [(46, 60), (44, 66), (48, 68), (49, 63), (47, 61)]
    bow = [(34, 54), (27, 49), (25, 54), (34, 54), (40, 48), (42, 53), (34, 54)]
    return [face + cravat, coat, wig, eye, brow, ear]

def diva():
    # opera singer in profile, facing left, singing, hair up with curls
    face = [(46, 86), (40, 80), (39, 74), (34, 66), (39, 63), (37, 58.5), (41, 57)] + \
           [(37, 55), (37.5, 52), (41, 52.5), (40.5, 48), (45, 44), (52, 43), (56, 38), (57, 28)]
    neckline = [(57, 28), (50, 20), (34, 14), (22, 6)]
    back = [(57, 28), (62, 22), (78, 16), (90, 8)]
    eye = [(42, 72.5), (45, 74), (47, 72)]
    hair = [(46, 86), (52, 92), (62, 94), (70, 90)] + loop_at(70, 90, 6, 180, cw=True, n=12) + \
           [(76, 86), (74, 76), (68, 70)] + loop_at(68, 70, 3.5, 0, n=10) + [(64, 62), (60, 56)] + \
           loop_at(60, 56, 3, 90, cw=True, n=9) + [(59, 46), (64, 40)] + loop_at(64, 40, 2.5, 0, n=9)
    notes = [(14, 68), (20, 74), (16, 78), (10, 84)] + loop_at(10, 84, 2.6, 0, n=9) + [(12, 90), (18, 96)]
    return [face + neckline, back, hair, eye, notes]

def horn():
    sp = spiral(46, 46, 30, 8, math.radians(200), 2.3, n=18, cw=True)
    mouth = [sp[0], (12, 40), (6, 44)]
    end = sp[-1]
    bell = [end, (56, 52), (66, 60), (74, 68), (80, 78), (78, 88), (88, 86), (95, 80), (86, 76), (80, 78)]
    valves = [(38, 22), (40, 34), (46, 34), (48, 22)]
    return [mouth[::-1] + sp + bell, valves]

def opera():
    dome = [(30, 62), (34, 74), (44, 82), (50, 84), (56, 82), (66, 74), (70, 62)]
    tip = [(50, 84), (50, 92)] + loop_at(50, 92, 2, -90, n=8)
    ped = [(10, 50), (50, 62), (90, 50), (10, 50)]
    cols = []
    xs = [16, 28, 40, 52, 64, 76, 86]
    for i, x in enumerate(xs):
        cols += ([(x, 49), (x, 14)] if i % 2 == 0 else [(x, 14), (x, 49)])
    base = [(4, 12), (96, 12), (94, 7), (6, 7), (4, 12)]
    door = [(45, 14), (45, 28), (50, 34), (55, 28), (55, 14)]
    return [dome + [(70, 62), (90, 50)], tip, ped, cols, base, door]

def metronome():
    m = [(30, 8), (70, 8), (60, 88), (40, 88), (30, 8)]
    arm = [(50, 22), (62, 78)] + loop_at(62, 78, 2.5, 60, n=9)
    w = [(55, 50), (61, 48), (63, 55), (57, 57), (55, 50)]
    face = [(36, 22), (64, 22)]
    ticks = [(48, 76), (46, 80), (52, 80), (54, 76)]
    return [m, arm, w, face]

def cello():
    body = [(50, 6), (60, 7), (67, 13), (68, 24), (62, 33), (61, 40), (64, 48), (63, 58), (56, 64), (52.5, 66),
            (52.5, 86), (54, 91)] + spiral(51, 93, 3.5, 1, math.radians(-10), 1.5, n=12)
    back = [(47.5, 88), (47.5, 66), (44, 64), (37, 58), (36, 48), (39, 40), (38, 33), (32, 24), (33, 13),
            (40, 7), (50, 6), (50, 2), (51, -4)]
    strings = [(50, 16), (50, 86)]
    bow = [(84, 10), (60, 40), (30, 66), (10, 86)]
    return [body + back, strings, bow]

def notes_swirl():
    s = [(6, 30), (20, 40), (34, 34), (46, 44)] + loop_at(46, 44, 5, -90, n=12) + [(58, 52), (70, 46), (82, 56), (94, 64)]
    n1 = [(28, 56), (32, 59)] + loop_at(32, 59, 3, -60, n=9) + [(35, 60), (35, 78), (48, 80), (48, 62)] + \
         loop_at(48, 62, 3, 30, cw=True, n=9)
    n2 = [(66, 70), (70, 73)] + loop_at(70, 73, 2.8, -60, n=9) + [(73, 74), (73, 92), (80, 86)]
    return [s, n1, n2]

MOTIFS = {"violin": violin, "piano": piano, "harp": harp, "clef": clef, "composer": composer,
          "diva": diva, "horn": horn, "opera": opera, "cello": cello, "notes": notes_swirl}

# ---------------- rendering ----------------
def draw_motif(c, name, x, y, size, color, width=0.7, rot=0):
    from reportlab.lib.colors import Color
    strokes = [expand(st) for st in MOTIFS[name]()]
    s = size / 100.0
    c.saveState()
    c.translate(x, y)
    if rot: c.translate(size/2, size/2); c.rotate(rot); c.translate(-size/2, -size/2)
    c.setStrokeColor(color); c.setLineWidth(width); c.setLineCap(1); c.setLineJoin(1)
    for st in strokes:
        if len(st) < 2: continue
        segs = catmull(st)
        p = c.beginPath(); p.moveTo(st[0][0] * s, st[0][1] * s)
        for (p0, c1, c2, p1) in segs:
            p.curveTo(c1[0] * s, c1[1] * s, c2[0] * s, c2[1] * s, p1[0] * s, p1[1] * s)
        c.drawPath(p, stroke=1, fill=0)
    c.restoreState()

def blob(c, cx, cy, r, color, seed=0, alpha=0.32, layers=4, squash=1.0):
    """watercolor-ish wash: several irregular translucent layers"""
    rnd = random.Random(seed)
    c.saveState(); c.setFillColor(color)
    for L in range(layers):
        n = 28
        ph = [rnd.uniform(0, 6.28) for _ in range(4)]
        amp = [rnd.uniform(0.05, 0.14) for _ in range(4)]
        rr = r * (1 - 0.12 * L) ; ox = rnd.uniform(-0.12, 0.12) * r; oy = rnd.uniform(-0.12, 0.12) * r
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1 + sum(amp[j] * math.sin((j + 2) * a + ph[j]) for j in range(4)) + rnd.uniform(-0.03, 0.03)
            pts.append((cx + ox + rr * k * math.cos(a), cy + oy + rr * k * squash * math.sin(a)))
        c.setFillAlpha(alpha * (0.55 if L == 0 else 0.45))
        segs = catmull(pts + pts[:3])[1:n + 1]
        p = c.beginPath(); p.moveTo(*segs[0][0])
        for (p0, c1, c2, p1) in segs: p.curveTo(*c1, *c2, *p1)
        p.close(); c.drawPath(p, stroke=0, fill=1)
    c.restoreState()
