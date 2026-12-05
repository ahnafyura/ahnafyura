#!/usr/bin/env python3
"""Animasi platformer dari grafik kontribusi GitHub. Hanya pustaka standar.

Pemakaian: GITHUB_TOKEN=... python generate.py --user NAMA --out dist
           python generate.py --data kalender.json --out dist   (uji lokal)
Karakter dan semua pixel art digambar sendiri di berkas ini.
"""
import argparse, json, math, os, random, urllib.request

QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()

W, H = 960, 320
GX, GY, PITCH, CELL = 45, 82, 15, 12
GROUND = 280
T = 17.0                      # detik per putaran
RUN_END, SLIDE_END, WALK_END = 0.84, 0.875, 0.915
FLAG_X, CASTLE_X = 874, 897
JUMP_W, JUMP_H = 78, 62       # lebar dan tinggi lompatan
LEAP = 0.04                   # lama lompatan ke tiang
BOUNCE_H = 34                 # tinggi pantulan setelah menginjak musuh
SCALE = 2                     # ukuran satu piksel sprite
START_X = -40

THEMES = {
    "dark": dict(sky=("#070b1d", "#18244a"), hill=("#10243a", "#163352"), cloud="#2b3860",
                 empty="#1b2440", edge="#2c375c", levels=["#0e5a35", "#128a45", "#2cbb55", "#52e37a"],
                 text="#ffffff", dim="#9fb0d8", pop="#ffe066", panel="rgba(5,9,24,.45)", brick="#8a3b1f", brick2="#b9552a", mortar="#3d160b",
                 grass="#2f9e44", grass2="#69db7c", stars=True),
    "light": dict(sky=("#5ab4ff", "#c4e8ff"), hill=("#57b86b", "#7fd08a"), cloud="#ffffff",
                  empty="#e8f2fb", edge="#b9d2e8", levels=["#63d17a", "#2fae52", "#1f8a3f", "#125c2a"],
                  text="#ffffff", dim="#0b3d66", pop="#8a2d00", panel="rgba(255,255,255,.55)", brick="#c8622d", brick2="#e8884a", mortar="#6e2f12",
                  grass="#37b24d", grass2="#8ce99a", stars=False),
}

# ---------------- pixel art ----------------
PAL = {"R": "#e5352b", "r": "#a81f19", "S": "#ffc79a", "B": "#6b3a16", "K": "#1b1210", "U": "#2457d6",
       "u": "#173a96", "Y": "#ffd43b", "W": "#ffffff", "G": "#2fbf4a", "g": "#157a2c", "O": "#ff9f1c", "T": "#b5651d", "t": "#7a3f0e", "F": "#f2d5a8"}
HEAD = ["....RRRRRR......", "...RRRRRRRRRR...", "...BBBSSSKS.....", "..BSBSSSSKSSS...",
        "..BSBBSSSSKSSS..", "..BBSSSSSKKKK...", "....SSSSSSSS...."]
RUN1 = HEAD + ["...RRURRR.......", "..RRRURRURRR....", ".RRRRUUUURRRR...", ".SSRUYUUYURSS...",
               ".SSSUUUUUUSSS...", ".SSUUUUUUUUSS...", "...UUU..UUU.....", "..BBB....BBB....", ".BBBB....BBBB..."]
RUN2 = HEAD + ["...RRRURR.......", "..RRRRUURRR.....", "..RRRRUUUURR....", "..RRSUUYUUUU....",
               "..RSSSUUUUUU....", "...SSUUUUUUU....", "....UUUUUUB.....", ".....BBBBBBB....", ".....BBBB......."]
RUN3 = HEAD + ["...RRRRUURRR....", "..SSRRRUUURRSS..", "..SSRRUYUUURRS..", "...BUUUUUUUUU...",
               "..BBUUUUUUUUU...", "..BBUUUU..UUUBB.", "..BBUU.....UUBB.", "..B.........BBB.", "..............B."]
JUMP = ["....RRRRRR...SS.", "...RRRRRRRRR.SS.", "...BBBSSSKS..SS.", "..BSBSSSSKSSSRR.",
        "..BSBBSSSSKSSRR.", "..BBSSSSSKKKKR..", "....SSSSSSSSR...", "..RRRRURRRURR...",
        ".RRRRRRURRRUR..B", "SSRRRRRUUUUUU..B", "SSS.RUUYUUYUUBBB", "SS..BUUUUUUUUBBB",
        "...BBUUUUUUUUBBB", "..BBBUUUUUUUU...", "..BB.UUUU.......", "................"]
CRIT1 = ["......TTTT......", "....TTTTTTTT....", "...TTTTTTTTTT...", "..TKKTTTTTTKKT..",
         ".TTTWKTTTTKWTTT.", ".TTTWKKKKKKWTTT.", "TTTTWKWTTWKWTTTT", "TTTTWWWTTWWWTTTT",
         "TTTTTTTTTTTTTTTT", ".TTTTFFFFFFTTTT.", "....FFFFFFFF....", "....FFFFFFFFKK..",
         "..KKFFFFFFKKKKK.", ".KKKKKFFFKKKKKK.", ".KKKKKK..KKKKK..", "..KKKKK...KKK..."]
CRIT2 = CRIT1[:11] + [r[::-1] for r in CRIT1[11:]]
FLAT = ["................"] * 11 + ["...TTTTTTTTTT...", ".TTKKWTTTTWKKTT.", "TTTTTTTTTTTTTTTT",
                                     "..FFFFFFFFFFFF..", ".KKKKK....KKKKK."]
TURT1 = ["................", "................", ".........GGG....", "........GYYYG...", "........YKYYY...",
         "........YKYYY...", "....GGG.YYYYY...", "..GGgggG.YYY....", ".GgGGgGGgYY.....", ".GGgGGgGGYY.....",
         "GgGGgGGgGGY.....", "GGgggGgggGY.....", "WWWWWWWWWWWY....", ".YYYYYYYYYY.....", "..OO....OO......", ".OOO....OOO....."]
TURT2 = TURT1[:14] + ["....OO..OO......", "....OOO.OOO....."]
SHELL = ["................"] * 8 + [".....GGGGG......", "...GGgGGGgGG....", "..GgGGgGgGGgG...", "..GGgggGgggGG...",
                                    ".GgGGGgGgGGGgG..", ".WWWWWWWWWWWWW..", "..YYYYYYYYYYY...", "................"]
PLANT = ["..RRRRRR..", ".RWRRRRWR.", "RRRRWRRRRR", "RWRRRRRRWR", "WKWKWKWKWK", ".KKKKKKKK.", "WKWKWKWKWK",
         "RRRRRRRRRR", "....GG....", "GG..GG..GG", ".GG.GG.GG.", "..GGGGGG..", "....GG...."]
FONT = {
 "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
 "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
 "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
 "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
 "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
 "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
 "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
 "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
 "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
 "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
 "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
 "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
 "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
 "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
 "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
 "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
 "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
 "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
 "+": "00000 00100 00100 11111 00100 00100 00000", "-": "00000 00000 00000 11111 00000 00000 00000",
 "!": "00100 00100 00100 00100 00100 00000 00100", " ": "00000 00000 00000 00000 00000 00000 00000",
}


def sprite(rows, s=SCALE):
    out = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            c, n = row[x], 1
            while x + n < len(row) and row[x + n] == c:
                n += 1
            if c != ".":
                out.append(f'<rect x="{x*s}" y="{y*s}" width="{n*s}" height="{s}" fill="{PAL[c]}"/>')
            x += n
    return "".join(out)


def text(msg, x, y, s=2, fill="#fff", anchor="start", shadow=True):
    width = len(msg) * 6 * s - s
    x -= width / 2 if anchor == "middle" else width if anchor == "end" else 0
    d = []
    for i, ch in enumerate(msg.upper()):
        for r, bits in enumerate(FONT.get(ch, FONT[" "]).split()):
            for c, b in enumerate(bits):
                if b == "1":
                    d.append(f"M{x+(i*6+c)*s:g} {y+r*s:g}h{s}v{s}h-{s}z")
    path = "".join(d)
    sh = f'<path d="{path}" transform="translate({s/1.5:g} {s/1.5:g})" fill="#000" opacity=".45"/>' if shadow else ""
    return f'{sh}<path d="{path}" fill="{fill}"/>'


# ---------------- animasi ----------------
def k(v):
    return f"{min(max(v, 0), 1):.5f}".rstrip("0").rstrip(".") or "0"


def anim(attr, frames, kind="animate", extra=""):
    """frames: daftar (waktu 0..1, nilai) berurutan."""
    pts = []
    for t, v in frames:
        t = min(max(t, 0), 1)
        if pts and t <= pts[-1][0]:
            t = min(pts[-1][0] + 0.00001, 1)
        pts.append((t, v))
    if pts[0][0] > 0:
        pts.insert(0, (0, pts[0][1]))
    if pts[-1][0] < 1:
        pts.append((1, pts[-1][1]))
    tag = "animateTransform" if kind == "transform" else "animate"
    name = 'attributeName="transform" type="translate"' if kind == "transform" else f'attributeName="{attr}"'
    return (f'<{tag} {name} dur="{T}s" repeatCount="indefinite" {extra} '
            f'keyTimes="{";".join(k(t) for t, _ in pts)}" values="{";".join(str(v) for _, v in pts)}"/>')


def show(intervals):
    """Tampil hanya pada rentang waktu tertentu."""
    frames = [(0, 0)]
    for a, b in intervals:
        if a <= 0:
            frames[0] = (0, 1)
        else:
            frames.append((a, 1))
        if b < 1:
            frames.append((b, 0))
    return anim("opacity", frames, extra='calcMode="discrete"')


def x_at(t):
    return START_X + (FLAG_X - 20 - START_X) * (t / RUN_END)


def t_at(x):
    return (x - START_X) / (FLAG_X - 20 - START_X) * RUN_END


# ---------------- data ----------------
def fetch(user):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "contribution-platformer"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def parse(payload):
    if payload.get("errors") or not payload.get("data", {}).get("user"):
        raise SystemExit(f"GraphQL gagal: {payload.get('errors')}")
    cal = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = []
    for w in cal["weeks"][-53:]:
        weeks.append([(d["date"], d["contributionCount"], LEVEL[d["contributionLevel"]]) for d in w["contributionDays"]])
    return cal["totalContributions"], weeks


def streak(weeks):
    days = [d for w in weeks for d in w]
    if days and days[-1][1] == 0:      # hari ini belum selesai
        days = days[:-1]
    n = 0
    for d in reversed(days):
        if d[1] == 0:
            break
        n += 1
    return n


def pick_jumps(sums):
    """Satu lompatan per jendela, di minggu tersibuk, dengan jarak aman."""
    jumps, last = [], -999
    n = len(sums)
    for start in range(1, n - 1, 7):
        cand = [i for i in range(start, min(start + 7, n - 1))
                if sums[i] > 0 and GX + i * PITCH + CELL / 2 - last >= JUMP_W + 22]
        if cand:
            i = max(cand, key=lambda j: sums[j])
            jumps.append(i)
            last = GX + i * PITCH + CELL / 2
    return jumps


def month_labels(weeks):
    """(kolom, bulan) untuk tiap awal bulan. Bulan terpotong di tepi kiri dilewati."""
    months = [int(w[0][0][5:7]) for w in weeks]
    starts = [(i, m) for i, m in enumerate(months) if i == 0 or m != months[i - 1]]
    if len(starts) > 1 and starts[1][0] < 3:
        starts = starts[1:]
    return [(i, m) for i, m in starts if i < len(weeks) - 2]


def plan(centers):
    """(lompatan, posisi injakan, posisi pipa). Lompatan = (x_awal, x_akhir, tinggi)."""
    limit = FLAG_X - 74                       # sebelum ancang-ancang ke tiang
    hops = [(c - JUMP_W / 2, c + JUMP_W / 2, JUMP_H) for c in centers]
    lands = [c + JUMP_W / 2 for c in centers if c + JUMP_W / 2 <= limit]

    def fill(start, end):                     # rantai pantulan di ruang kosong
        n = int((end - start) // 44)
        if n:
            step = min((end - start) / n, 58)
            for k_ in range(n):
                a = start + k_ * step
                hops.append((a, a + step, BOUNCE_H))
                lands.append(a + step)

    takeoffs = [c - JUMP_W / 2 for c in centers] + [limit + 4]
    fill(40, takeoffs[0] - 4)
    for c, nxt in zip(centers, takeoffs[1:]):
        fill(c + JUMP_W / 2, min(nxt - 4, limit))
    pipes = [centers[n] for n in (1, 3, 5) if n < len(centers)]
    return sorted(hops), sorted(lands), pipes


def merge(intervals):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


# ---------------- gambar ----------------
def render(user, total, weeks, th):
    p = THEMES[th]
    rnd = random.Random(7)
    sums = [sum(d[1] for d in w) for w in weeks]
    jumps = pick_jumps(sums)
    centers = [GX + i * PITCH + CELL / 2 for i in jumps]
    hit_t = [t_at(c) for c in centers]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'shape-rendering="crispEdges" role="img" aria-label="{user}: {total} contributions in the last year">',
         f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p["sky"][0]}"/>'
         f'<stop offset="1" stop-color="{p["sky"][1]}"/></linearGradient>'
         f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="12"/></clipPath></defs>',
         '<g clip-path="url(#frame)">', f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    if p["stars"]:
        for _ in range(60):
            x, y, d = rnd.randrange(W), rnd.randrange(6, 230), rnd.uniform(1.6, 4.5)
            o.append(f'<rect x="{x}" y="{y}" width="2" height="2" fill="#fff" opacity=".6">'
                     f'<animate attributeName="opacity" values=".15;.9;.15" dur="{d:.1f}s" repeatCount="indefinite"/></rect>')
    # awan bergerak
    cloud = ["......WWWW......", "....WWWWWWWW....", "..WWWWWWWWWWWW..", ".WWWWWWWWWWWWWW.", "WWWWWWWWWWWWWWWW", ".WWWWWWWWWWWWWW."]
    for n, (y, s, d) in enumerate([(196, 4, 70), (214, 3, 95), (188, 2, 120)]):
        body = sprite(cloud, s).replace(PAL["W"], p["cloud"])
        o.append(f'<g opacity=".75"><g>{body}<animateTransform attributeName="transform" type="translate" '
                 f'from="{W} {y}" to="-80 {y}" dur="{d}s" begin="-{d*(n*0.31+0.18):.1f}s" repeatCount="indefinite"/></g></g>')
    # bukit bertingkat
    for cx, hw, hh, col in [(120, 120, 62, 0), (430, 160, 48, 1), (700, 130, 70, 0), (900, 100, 40, 1)]:
        steps = hh // 8
        for s in range(steps):
            half = hw * (1 - (s / steps) ** 1.6)
            o.append(f'<rect x="{cx-half:.0f}" y="{GROUND-(s+1)*8}" width="{2*half:.0f}" height="8" fill="{p["hill"][col]}"/>')

    # papan skor
    o.append(text(user, 20, 14, 2, p["dim"]))
    score_x = 20
    bounds = [0] + hit_t + [RUN_END, 1]
    scores = [0] + [sum(sums[:i + 1]) for i in jumps] + [sum(sums)]
    scores[-1] = total
    for idx, val in enumerate(scores):
        a, b = bounds[idx], bounds[idx + 1]
        o.append(f'<g opacity="0">{text(f"{val:06d}", score_x, 34, 3, p["text"])}{show([(a, b)])}</g>')
    active = sum(1 for w in weeks for d in w if d[1])
    coin = ["..YYYY..", ".YYWWYY.", "YYWYYYYY", "YYWYYYYY", "YYWYYYYY", "YYWYYYYY", ".YYYYYY.", "..YYYY.."]
    o.append(f'<g transform="translate(336 34)">{sprite(coin, 3)}</g>')
    o.append(text(f"X{active} DAYS", 368, 36, 3, p["text"]))
    o.append(text("STREAK", 700, 14, 2, p["dim"], "middle"))
    o.append(text(f"{streak(weeks)}D", 700, 34, 3, "#ffd43b", "middle"))
    o.append(text("LAST YEAR", W - 20, 14, 2, p["dim"], "end"))
    o.append(text(f"{total}", W - 20, 34, 3, p["text"], "end"))

    # panel di belakang grafik agar kontras
    o.append(f'<rect x="{GX-9}" y="{GY-18}" width="{53*PITCH+15}" height="{7*PITCH+23}" rx="8" fill="{p["panel"]}"/>')

    # label bulan
    for i, month in month_labels(weeks):
        o.append(text(MONTHS[month - 1], GX + i * PITCH, GY - 13, 1, p["dim"], shadow=False))

    # grafik kontribusi sebagai blok
    for i, w in enumerate(weeks):
        cells = []
        offset = 7 - len(w) if i == 0 else 0
        for j, (date, count, lv) in enumerate(w):
            x, y = GX + i * PITCH, GY + (j + offset) * PITCH
            fill = p["empty"] if lv == 0 else p["levels"][lv - 1]
            cells.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{fill}"/>')
            if lv:
                cells.append(f'<path d="M{x+2} {y+2}h{CELL-4}v2h-{CELL-6}v{CELL-6}h-2z" fill="#fff" opacity=".32"/>')
            else:
                cells.append(f'<rect x="{x+.5}" y="{y+.5}" width="{CELL-1}" height="{CELL-1}" rx="2" fill="none" stroke="{p["edge"]}"/>')
        moves = []
        for n, ji in enumerate(jumps):
            d = abs(i - ji)
            if d <= 3:
                lift = [11, 7, 4, 2][d]
                s = hit_t[n] + d * 0.0045
                moves += [(s, "0 0"), (s + 0.009, f"0 -{lift}"), (s + 0.022, "0 2"), (s + 0.031, "0 0")]
        o.append(f'<g>{"".join(cells)}{anim("", [(0, "0 0")] + moves, "transform") if moves else ""}</g>')

    # kilatan, koin, dan angka saat blok dipukul
    for n, ji in enumerate(jumps):
        c, t = centers[n], hit_t[n]
        o.append(f'<g opacity="0"><rect x="{c-CELL/2-1}" y="{GY-1}" width="{CELL+2}" height="{7*PITCH-1}" rx="3" fill="#fff"/>'
                 f'{anim("opacity", [(0, 0), (t, 0), (t+.004, .75), (t+.025, 0)])}</g>')
        face = '<g transform="translate(-12 0)">' + sprite(coin, 3) + '</g>'
        spin = ('<g transform="translate(12 0)"><g>' + face + '<animateTransform attributeName="transform" type="scale" '
                'values="1 1;.15 1;1 1" dur=".42s" repeatCount="indefinite"/></g></g>')
        o.append(f'<g opacity="0"><g>{spin}{anim("", [(0, f"{c-12:.0f} {GY}"), (t, f"{c-12:.0f} {GY}"), (t+.022, f"{c-12:.0f} {GY-26}"), (t+.045, f"{c-12:.0f} {GY-16}")], "transform")}</g>{show([(t, t+.048)])}</g>')
        label = text(f"+{sums[ji]}", 0, 0, 2, p["pop"], "middle", shadow=th == "dark")
        lx = c + 34
        o.append(f'<g opacity="0"><g>{label}{anim("", [(0, f"{lx:.0f} {GY-4}"), (t, f"{lx:.0f} {GY-4}"), (t+.07, f"{lx:.0f} {GY-22}")], "transform")}</g>'
                 f'{anim("opacity", [(0, 0), (t, 0), (t+.006, 1), (t+.05, 1), (t+.07, 0)])}</g>')

    # tanah bata dan rumput
    o.append(f'<rect x="0" y="{GROUND}" width="{W}" height="{H-GROUND}" fill="{p["mortar"]}"/>')
    for row in range(3):
        for col in range(-1, W // 32 + 2):
            x, y = col * 32 + (16 if row % 2 else 0), GROUND + 8 + row * 11
            o.append(f'<rect x="{x}" y="{y}" width="30" height="9" fill="{p["brick"]}"/><rect x="{x}" y="{y}" width="30" height="2" fill="{p["brick2"]}"/>')
    o.append(f'<rect x="0" y="{GROUND}" width="{W}" height="8" fill="{p["grass"]}"/><rect x="0" y="{GROUND}" width="{W}" height="3" fill="{p["grass2"]}"/>')

    hops, lands, pipes = plan(centers)

    # tanaman pemangsa di dalam pipa, bersembunyi saat tokoh lewat
    up, down = GROUND - 48, GROUND - 22
    for c in pipes:
        a, b = max(t_at(c - 104), 0.001), t_at(c + 52)
        frames = [(0, f"{c-10} {up}"), (a, f"{c-10} {up}"), (a + .025, f"{c-10} {down}"),
                  (b, f"{c-10} {down}"), (b + .035, f"{c-10} {up}")]
        o.append(f'<g><g>{sprite(PLANT)}</g>{anim("", frames, "transform")}</g>')
        o.append(f'<g><rect x="{c-11}" y="{GROUND-16}" width="22" height="16" fill="#2f9e44"/>'
                 f'<rect x="{c-14}" y="{GROUND-24}" width="28" height="9" fill="#37b24d"/>'
                 f'<rect x="{c-8}" y="{GROUND-24}" width="4" height="24" fill="#8ce99a"/>'
                 f'<rect x="{c+6}" y="{GROUND-24}" width="4" height="24" fill="#1b6b2c"/></g>')

    # jamur dan kura-kura bergantian, terinjak saat tokoh mendarat
    kinds = [(CRIT1, CRIT2, FLAT), (TURT1, TURT2, SHELL)]
    for n, land in enumerate(lands):
        first, second, flat = kinds[n % 2]
        t = t_at(land)
        x0, y = land - 6, GROUND - 32
        walk = (f'<g>{sprite(first)}<animate attributeName="opacity" values="1;0" keyTimes="0;.5" calcMode="discrete" dur=".3s" repeatCount="indefinite"/></g>'
                f'<g opacity="0">{sprite(second)}<animate attributeName="opacity" values="0;1" keyTimes="0;.5" calcMode="discrete" dur=".3s" repeatCount="indefinite"/></g>')
        o.append(f'<g opacity="1"><g>{walk}{anim("", [(0, f"{x0:.0f} {y}"), (max(t-.09, 0), f"{x0:.0f} {y}"), (t, f"{land-16:.0f} {y}")], "transform")}</g>{show([(0, t)])}</g>')
        o.append(f'<g opacity="0" transform="translate({land-16:.0f} {y})">{sprite(flat)}{show([(t, t+.05)])}</g>')
        o.append(f'<g opacity="0">{text("+100", land, GROUND-50-(n % 2)*9, 1, "#fff", "middle")}{show([(t, t+.04)])}</g>')

    # tiang bendera dan kastel
    top = GY - 4
    o.append(f'<rect x="{FLAG_X}" y="{top}" width="4" height="{GROUND-top}" fill="#dee2e6"/>'
             f'<rect x="{FLAG_X-3}" y="{top-8}" width="10" height="10" rx="5" fill="#ffd43b"/>'
             f'<rect x="{FLAG_X-7}" y="{GROUND-10}" width="18" height="10" fill="#868e96"/>')
    flag = f'<path d="M0 0h-28l28 22z" fill="#e5352b"/><rect x="-12" y="4" width="6" height="6" fill="#fff"/>'
    o.append(f'<g>{flag}{anim("", [(0, f"{FLAG_X} {top+4}"), (RUN_END, f"{FLAG_X} {top+4}"), (SLIDE_END, f"{FLAG_X} {GROUND-34}"), (.985, f"{FLAG_X} {GROUND-34}"), (1, f"{FLAG_X} {top+4}")], "transform")}</g>')
    cx, cb = CASTLE_X, GROUND
    castle = [f'<rect x="{cx}" y="{cb-52}" width="60" height="52" fill="{p["brick"]}"/>',
              f'<rect x="{cx+12}" y="{cb-80}" width="36" height="28" fill="{p["brick2"]}"/>']
    for x in range(cx, cx + 60, 14):
        castle.append(f'<rect x="{x}" y="{cb-60}" width="8" height="8" fill="{p["brick"]}"/>')
    for x in range(cx + 12, cx + 48, 14):
        castle.append(f'<rect x="{x}" y="{cb-88}" width="8" height="8" fill="{p["brick2"]}"/>')
    castle.append(f'<path d="M{cx+20} {cb}v-24q10-14 20 0v24z" fill="#120a08"/>'
                  f'<rect x="{cx+20}" y="{cb-72}" width="6" height="10" fill="#120a08"/><rect x="{cx+34}" y="{cb-72}" width="6" height="10" fill="#120a08"/>')
    o.append("".join(castle))

    # lintasan tokoh
    path = []
    air = [(t_at(a), t_at(b)) for a, b, _ in hops]
    samples = sorted(set([i / 400 * RUN_END for i in range(401)] + [RUN_END - LEAP]
                         + [t for a in air for t in a] + [(a + b) / 2 for a, b in air] + hit_t))
    base = GROUND - 16 * SCALE
    for t in samples:
        x, h = x_at(t), 0
        for a, b, top_h in hops:
            u = (x - a) / (b - a)
            if 0 < u < 1:
                h = max(h, top_h * 4 * u * (1 - u))
        u = (t - (RUN_END - LEAP)) / LEAP
        if u > 0:                 # lompatan menuju tiang bendera
            h = max(h, 70 * math.sin(u * math.pi / 2))
            x += 8 * u
        path.append((t, f"{x-16:.1f} {base-h:.1f}"))
    # lompat ke tiang, meluncur turun, jalan ke pintu
    path += [(SLIDE_END, f"{FLAG_X-28} {base}"), (WALK_END, f"{CASTLE_X+14} {base}"), (1, f"{CASTLE_X+14} {base}")]
    near_flag = (RUN_END - LEAP, SLIDE_END)
    jump_iv = merge(air + [near_flag])
    run_iv, cur = [], 0
    for a, b in jump_iv:
        if a > cur:
            run_iv.append((cur, a))
        cur = max(cur, b)
    if cur < WALK_END:
        run_iv.append((cur, WALK_END))
    frames = ""
    for n, f in enumerate([RUN1, RUN2, RUN3, RUN2]):
        vals = ";".join("1" if m == n else "0" for m in range(4))
        frames += (f'<g opacity="0">{sprite(f)}<animate attributeName="opacity" values="{vals}" keyTimes="0;.25;.5;.75" '
                   f'calcMode="discrete" dur=".24s" repeatCount="indefinite"/></g>')
    hero = f'<g opacity="0">{frames}{show(run_iv)}</g><g opacity="0">{sprite(JUMP)}{show(jump_iv)}</g>'
    o.append(f'<g>{hero}{anim("", path, "transform")}</g>')

    # layar selesai
    done = (f'<rect x="{W/2-190}" y="198" width="380" height="58" rx="8" fill="#000" opacity=".68"/>'
            f'{text("COURSE CLEAR!", W/2, 208, 3, "#ffd43b", "middle")}'
            f'{text(f"{total} CONTRIBUTIONS", W/2, 236, 2, "#fff", "middle")}')
    o.append(f'<g opacity="0">{done}{show([(WALK_END, .99)])}</g>')
    o.append("</g></svg>")
    return "".join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="ahnafyura")
    ap.add_argument("--data", help="berkas JSON hasil query, untuk uji lokal")
    ap.add_argument("--out", default="dist")
    a = ap.parse_args()
    payload = json.load(open(a.data)) if a.data else fetch(a.user)
    total, weeks = parse(payload)
    os.makedirs(a.out, exist_ok=True)
    for th in THEMES:
        path = os.path.join(a.out, f"mario-{th}.svg")
        open(path, "w").write(render(a.user, total, weeks, th))
        print(path, os.path.getsize(path), "bytes", total, "contributions")


if __name__ == "__main__":
    main()
