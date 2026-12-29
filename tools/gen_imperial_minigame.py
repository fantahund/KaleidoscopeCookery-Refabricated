#!/usr/bin/env python3
"""Imperial look for the reeling minigame: same glyphs, code points and widths as kaleidoscope_fishing:minigame.

Usage: gen_imperial_minigame.py <assets/kaleidoscope_smithing>   (needs pillow)

Two texels per font pixel, a row is 10 high. The crest and the foot span tube and pipe: tube_top and tube_bottom carry the
picture (18 wide), pipe_top and pipe_bottom are only a step back, so the line keeps its 19 pixels and the plugin code fits both looks.
"""
import json
import math
import os
import sys

from PIL import Image

NS, S = "kaleidoscope_smithing", 2
GOLD = ["#3a1c06", "#7a430c", "#b87716", "#e0a62a", "#f7cf57", "#fff0a8"]
STEEL = ["#0e0d11", "#1f1c22", "#312d35", "#464149", "#5c5660", "#807a86"]
WATER = ["#04121f", "#07203a", "#0b3157", "#114876", "#1b6496", "#58a8d0"]
GLASS = {"in": ["#0a5a4c", "#12947c", "#22c8a4", "#5ff0cc", "#b4ffe8", "#f2fffb"], "out": ["#33230c", "#5a3f16", "#7d5a24", "#9c7636", "#bd9850", "#dcbf80"]}
LIQUID = {"red": ["#5a0808", "#9a1414", "#d42a22", "#ff6a50", "#ffc0a8"], "amber": ["#6a3004", "#b4600a", "#ee9618", "#ffc848", "#fff0b0"],
          "green": ["#08501c", "#0f8a34", "#22c452", "#74f08c", "#d8ffd8"], "empty": ["#0a0a10", "#101018", "#171620", "#201f2a", "#3a3846"]}


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


class Pic:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h))
        self.w, self.h = w, h

    def dot(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.im.putpixel((x, y), rgb(c) if c else (0, 0, 0, 0))

    def box(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.dot(x, y, c)

    def columns(self, x, colors, y0=0, y1=None):
        for i, c in enumerate(colors):
            self.box(x + i, y0, x + i, self.h - 1 if y1 is None else y1, c)

    def art(self, x, y, rows, colors):
        for j, row in enumerate(rows):
            for i, k in enumerate(row):
                if k in colors:
                    self.dot(x + i, y + j, colors[k])

    def gem(self, x, y, r, c):
        """Cut stone in a golden setting"""
        for j in range(-r - 1, r + 2):
            for i in range(-r - 1, r + 2):
                d = abs(i) + abs(j)
                if d <= r:
                    self.dot(x + i, y + j, c[min(4, max(0, 2 + (i + j < 0) + (i + j < -r // 2) - (i + j > r // 2)))])
                elif d == r + 1:
                    self.dot(x + i, y + j, GOLD[4 if i + j < 0 else 1])


RAIL = [STEEL[0], GOLD[2], GOLD[4], GOLD[1]]


def tube(p, y0=0, y1=None):
    """Golden rails left and right, water between them"""
    p.columns(4, [WATER[0], WATER[1], WATER[3], WATER[2]] + [WATER[1]] * 6 + [WATER[0], WATER[0]], y0, y1)
    p.columns(0, RAIL, y0, y1)
    p.columns(16, [GOLD[1], GOLD[3], GOLD[2], STEEL[0]], y0, y1)


def water():
    p = Pic(20, 20)
    tube(p)
    for x, y in ((9, 4), (12, 13)):  # bubbles
        p.dot(x, y, WATER[4]), p.dot(x + 1, y, WATER[3]), p.dot(x, y + 1, WATER[3])
    for x in range(12, 16):  # scale of ten per row
        p.dot(x, 0, WATER[4 if x > 13 else 3])
    for y in (9, 10):  # rivet on the rails
        for x in (1, 2, 17, 18):
            p.dot(x, y, GOLD[5 if y == 9 else 3])
    return p


def zone(state, end=None):
    """Catch chamber: glass over the full width of the tube, golden claws at both ends"""
    c, p = GLASS[state], Pic(20, 20)
    rim = GOLD if state == "in" else ["#241a0c", "#463414", "#6a5020", "#87692e", "#a88848", "#c8ac70"]
    p.columns(3, [c[1], c[3], c[4], c[3]] + [c[2]] * 5 + [c[1], c[2], c[1], c[0], c[0]])
    p.columns(0, [STEEL[0], rim[3], rim[4]])
    p.columns(17, [rim[3], rim[2], STEEL[0]])
    for x, y in ((8, 6), (11, 15)):
        p.dot(x, y, c[4])
    if end:
        flip = end == "bottom"
        at = lambda x, y, col: p.dot(x, 19 - y if flip else y, col)
        for x in range(20):
            for y, k in enumerate((0, 5, 4, 3, 1) if not flip else (0, 1, 2, 4, 1)):
                at(x, y, STEEL[0] if k == 0 or x in (0, 19) else rim[k])
        for x, w in ((3, 3), (14, 3)):  # claws
            for i in range(w):
                for y in range(5, 9 - abs(i - 1)):
                    at(x + i, y, rim[3 if i < 2 else 1])
        for x in range(8, 12):  # stone in the middle
            at(x, 2, c[5 if x < 10 else 4]), at(x, 3, c[4 if x < 10 else 2])
    return p


def pipe(kind):
    p, c = Pic(12, 20), LIQUID[kind]
    p.columns(0, [STEEL[0], GOLD[3], GOLD[1], c[1], c[3], c[2], c[2], c[1], c[0], GOLD[1], GOLD[3], STEEL[0]])
    if kind != "empty":
        for x, y in ((4, 3), (5, 11), (4, 12)):
            p.dot(x, y, c[4])
    for x in range(1, 11):  # ring between the segments
        p.dot(x, 19, GOLD[(4, 3, 2, 3, 4, 5, 4, 3, 2, 1)[x - 1]] if kind != "empty" else GOLD[(2, 2, 1, 1, 2, 3, 2, 1, 1, 1)[x - 1]])
        p.dot(x, 0, GOLD[1])
    return p


def outline(p):
    """Dark edge around everything drawn so far"""
    a = p.im.getchannel("A").load()
    edge = [(x, y) for x in range(p.w) for y in range(p.h) if a[x, y] < 9 and any(0 <= x + i < p.w and 0 <= y + j < p.h and a[x + i, y + j] > 9 for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge:
        p.dot(x, y, STEEL[0])


def beam(p, y):
    """Golden cornice over tube and pipe, 6 texels high"""
    for i, k in enumerate((5, 4, 3, 2, 3, 1)):
        p.box(1, y + i, 34, y + i, GOLD[k])
    for x in range(4, 33, 4):
        p.dot(x, y + 3, GOLD[5]), p.dot(x + 1, y + 3, GOLD[0])


def top():
    """Crown with two waves around a blue stone"""
    p = Pic(36, 40)
    beam(p, 33)
    p.box(3, 30, 32, 32, STEEL[2])
    p.box(3, 30, 32, 30, STEEL[4])
    for side in (-1, 1):
        X = lambda x: 17 + side * x + (side > 0)
        for n in range(200):  # wave: rises from the middle, curls in at the end
            t = n / 199
            x, y = 3 + 11 * t, 28 - 9 * math.sin(t * 2.4) - 2 * t
            for k in range(4):
                p.dot(X(round(x)), round(y) + k, GOLD[(5, 4, 3, 1)[k]])
        for n in range(80):
            a = n / 79 * 4.6 - 1.2
            for k in (0, 1):
                p.dot(X(round(12 + (3.2 - k) * math.cos(a))), round(22 - (3.2 - k) * math.sin(a)), GOLD[4 - 2 * k])
        for i, h in enumerate((7, 5, 3)):  # points of the crown
            for y in range(h):
                w = 1 if y < h - 2 else 0
                for d in range(-w, w + 1):
                    p.dot(X(3 + i * 4) + d, 17 + i * 3 - y, GOLD[4 - (d * 1 > 0) * 2])
    p.box(15, 18, 20, 29, GOLD[2])
    p.gem(17, 20, 6, ["#0a2f6a", "#124ea8", "#2b80e0", "#7cc0ff", "#e4f6ff"])
    p.gem(17, 6, 2, ["#7a0c0c", "#b01a1a", "#e23a2c", "#ff8a6a", "#ffe0d0"])
    p.box(17, 9, 18, 12, GOLD[3])
    outline(p)
    return p


def bottom():
    """Foot with a hanging fish hook"""
    p = Pic(36, 40)
    beam(p, 1)
    p.box(3, 7, 32, 9, STEEL[2])
    p.box(3, 9, 32, 9, STEEL[1])
    for i, (w, k) in enumerate(((14, 4), (13, 3), (12, 2), (10, 3), (8, 2), (6, 1), (5, 1))):
        p.box(17 - w, 10 + i, 18 + w, 10 + i, GOLD[k])
        p.box(17 - w + 1, 10 + i, 17 - w + 3, 10 + i, GOLD[min(5, k + 1)])
    p.gem(17, 13, 3, ["#0a2f6a", "#124ea8", "#2b80e0", "#7cc0ff", "#e4f6ff"])
    p.box(17, 18, 18, 27, GOLD[4])
    p.box(18, 18, 18, 27, GOLD[2])
    for n in range(90):  # hook
        a = math.pi * n / 89
        for k in (0, 1):
            p.dot(round(13.5 + (4.4 - k) * math.cos(a)), round(27 + (4.6 - k) * math.sin(a)), GOLD[4 - 2 * k])
    p.art(8, 22, ("..o", ".oo", "ooo", ".o.", ".o.", ".o."), {"o": GOLD[4]})
    for side in (-1, 1):
        for i in range(4):  # small drops at the ends
            p.box(17 + side * 14 + (side > 0) - (i in (1, 2)), 10 + i, 17 + side * 14 + (side > 0) + (i in (1, 2)), 10 + i, GOLD[4 - i])
    outline(p)
    return p


FISH = ("....................", "....................", "........gGg.........", ".......gGGGg........", "......dDDDDDd......g", "....dDhhhLLLDd....gG",
        "...DhhhLLLLLLLDd.gGg", "..DhWkhLLLLLLLLDdGGg", ".DhhkkhLgLLLLLLLDGg.", ".DhhhhhLLgLsLsLLDGg.", ".dDmmhLLLGgLLsLLDGg.", "..dDDLLLGGgsLLLdDGGg",
        "...dDDLLLgLLLsdd.gGg", "....ddDDDLLddd....gG", "......ddggddd......g", ".......gGg..........", "........g...........", "....................", "....................", "....................")
CHEST = ("....................", "....................", "...gGGGGGGGGGGGGg...", "..gGhwwwGGwwwwwGGg..", "..GhwwwwGGwwwwwwGg..", "..GwwwwwGGwwwwwbGg..", "..GwwwwGGGGwwwbbGg..", "..GGGGGGrrGGGGGGGg..",
         "..gggggGrRGggggggg..", "..GwwwwGRRGwwwwbGg..", "..GwwwwgGGgwwwwbGg..", "..GwwwwwggwwwwwbGg..", "..GwwwwwwwwwwwbbGg..", "..GwwwwwwwwwwwbbGg..", "..GGGGGGGGGGGGGGGg..", "..gGg..........gGg..",
         "....................", "....................", "....................", "....................")
BOOT = ("....................", "....................", "...ttttttt..........", "...tTTTTTt..........", "...lLLLLLm..........", "...lLLLLLm..........", "...lLLsLLm..........", "...lLsLLLm..........", "...lLLsLLm..........",
        "...lLsLLLmm.........", "...lLLLLLLlmmm......", "...lLLLLLLLLLlmm....", "...lLgLLLLLLLLLlm...", "...mLLgLLLLLLLLLm...", "...mmmmmmmmmmmmmm...", "...bbbbbbbbbbbbbb...", "...bbb....bbbbbb....", "....................", "....................",
        "....................")
BITE = ("..oooooo..", ".oGGGGGGo.", "oGhRRRRrGo", "oGhRRRRrGo", "oGhRRRRrGo", "oGhRRRRrGo", ".oGhRRrGo.", ".oGhRRrGo.", ".oGhRRrGo.", ".oGRRRrGo.", "..oGRrGo..", "..oGRrGo..", "...oGGo...", "...oooo...", "..oGGGGo..", ".oGhRRrGo.", ".oGRRRrGo.",
        ".oGRrrrGo.", "..oGGGGo..", "...oooo...")


def sprite(rows, colors, edge=True):
    p = Pic(len(rows[0]), 20)
    p.art(0, 0, rows, colors)
    if edge:
        outline(p)
    return p


GLYPHS = {
    0xE000: ("tube_water", water()), 0xE001: ("tube_zone_in", zone("in")), 0xE002: ("tube_zone_out", zone("out")),
    0xE003: ("tube_zone_in_top", zone("in", "top")), 0xE004: ("tube_zone_out_top", zone("out", "top")),
    0xE005: ("tube_zone_in_bottom", zone("in", "bottom")), 0xE006: ("tube_zone_out_bottom", zone("out", "bottom")),
    0xE010: ("fish_fish", sprite(FISH, dict(g="#b87716", G="#f7cf57", d="#0c4a86", D="#1670b8", h="#c8f4ff", L="#4cb8f0", s="#1f86cc", W="#ffffff", k="#0e0d11", m="#0c4a86"))),
    0xE011: ("fish_treasure", sprite(CHEST, dict(g="#a8690f", G="#ffd95c", h="#c08a50", w="#8a5226", b="#5e3414", r="#ff6a50", R="#c41c1c"))),
    0xE012: ("fish_junk", sprite(BOOT, dict(t="#6b6f74", T="#a4a9ae", l="#a07a52", L="#7c5a38", m="#543a20", s="#d8cba8", g="#4f7a34", b="#3a3c42"))),
    0xE020: ("pipe_empty", pipe("empty")), 0xE021: ("pipe_red", pipe("red")), 0xE022: ("pipe_amber", pipe("amber")), 0xE023: ("pipe_green", pipe("green")),
    0xE030: ("tube_top", top()), 0xE031: ("tube_bottom", bottom()),
    0xE040: ("bite", sprite(BITE, dict(o=STEEL[0], G="#f7cf57", h="#ffb09a", R="#e8301f", r="#9a1414"), False)),
}


def main(root):
    folder = f"{root}/textures/font"
    os.makedirs(folder, exist_ok=True), os.makedirs(f"{root}/font", exist_ok=True)
    providers = [{"type": "space", "advances": {" ": 1, "\uE032": -1, "\uE033": -1}}]
    for code, (name, p) in GLYPHS.items():
        # the client measures a glyph to its last visible column, an almost clear texel keeps the full width
        if p.im.getpixel((p.w - 1, 0))[3] == 0:
            p.im.putpixel((p.w - 1, 0), (0, 0, 0, 1))
        p.im.save(f"{folder}/imperial_{name}.png", optimize=True)
        high = p.h // S
        providers.append({"type": "bitmap", "file": f"{NS}:font/imperial_{name}.png", "ascent": 18 if name == "tube_top" else 8, "height": high, "chars": [chr(code)]})
    with open(f"{root}/font/imperial_minigame.json", "w") as f:
        json.dump({"providers": providers}, f, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1])
