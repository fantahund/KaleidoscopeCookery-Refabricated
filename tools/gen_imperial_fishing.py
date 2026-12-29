#!/usr/bin/env python3
"""Imperial fishing rods, rod shafts, lines, bobbers and the fishing table.

Usage: gen_imperial_fishing.py <assets/kaleidoscope_smithing>   (needs numpy, scipy, pillow)

Rods stand upright here, grip y -2..3.6 like on the first models, and the display turns them, so hand and table poses stay the same.
"""
import json
import math
import sys
from multiprocessing import Pool

import numpy as np

import gen_imperial_armor as art
from gen_imperial_armor import CLOTH, DARK, GEM, GOLD, NETHERITE, Model, Panel, rz
from gen_imperial_stations import around, block_display, planks, start as station
from gen_imperial_weapons import Part, extrude

TIERS = ("bamboo", "copper", "iron", "gold", "diamond", "netherite")
TOP = dict(zip(TIERS, (21, 22, 23, 24, 25.5, 27)))
REEL = dict(zip(TIERS, (1.2, 1.4, 1.5, 1.7, 1.9, 2.2)))
AT = 4.4  # height of the reel
LINE = 1.25  # distance of the line from the pole


def begin(tier):
    art.start("copper" if tier == "bamboo" else tier, None)
    if tier == "bamboo":
        NETHERITE.use("2c3a10 465a1a 65802a 86a43c a8c256 cbdc84 eef4c0")
        GOLD.use("4a3a22 6e5834 93794b b59a66 d2ba88 eadab0 f8efd2")  # twine
        DARK.use("1c1008 38220f 563618 755026 95703c b8935a")
    elif tier == "iron":
        GOLD.use(GOLD.default)


def rod_display(top):
    size = round(min(.95, 21.4 / (top + 4)), 3)
    move = -round(size * .707 * ((top - 3.5) / 2 - 8), 2)
    pose = lambda r, t, s: {"rotation": r, "translation": t, "scale": [s] * 3}

    def hand(side, lean, y, z, old):
        """Grip and tip end where they did on the first rods (tip 19.6), because the client draws the cast line to that point"""
        new = old * (19.6 - .7) / (top - .7)
        up, a = -(8 - .7) * (old - new), math.radians(lean)
        return pose([0, 90 * side, lean * side], [0, round(y + up * math.cos(a), 2), round(z + up * math.sin(a), 2)], round(new, 3))

    return {
        "thirdperson_righthand": hand(1, 10, 4, 2.5, .85), "thirdperson_lefthand": hand(-1, 10, 4, 2.5, .85),
        "firstperson_righthand": hand(1, -20, 1.6, .8, .68), "firstperson_lefthand": hand(-1, -20, 1.6, .8, .68),
        "gui": pose([18, -24, -45], [move, move, 0], size), "ground": pose([0, 0, -45], [0, 2, 0], .5),
        "fixed": pose([0, 180, -45], [-move, move, 0], size)}


def disc(p, x, y, r):
    """Circle in the coordinates of a Part"""
    return np.hypot(p.x - x, p.y - y) <= r


def pole(m, tier, low):
    top, rich = TOP[tier], tier in ("diamond", "netherite")
    cuts = (low, 12, 18, top)
    for i, w in enumerate((1.25, 1.0, .5)):
        y0, y1 = cuts[i], cuts[i + 1]
        p = Panel(w, y1 - y0)
        p.plate(p.all(), bevel=.5, base=.55)
        if rich and i < 2:  # golden vine around the pole
            for y in np.arange(1, y1 - y0 - .4, 2.4):
                p.gold(p.line([(-.2, y + .4), (w + .2, y - .4)], .5), bevel=.3)
        m.add((8 - w / 2, y0, 8 - w / 2), (8 + w / 2, y1, 8 + w / 2), paint=around(p))
    if tier == "bamboo":  # nodes
        for y in (7.4, 9.8, 14, 16, 19.4):
            m.add((7.2, y, 7.2), (8.8, y + .5, 8.8))
    for y, w in ((11.6, 1.75), (17.6, 1.5)):  # sleeves where the pole gets thinner
        m.add((8 - w / 2, y, 8 - w / 2), (8 + w / 2, y + (1 if rich else .75), 8 + w / 2), mat="gold")
    # guides for the line, smaller towards the tip
    p = Part()
    for y, r in ((9.5, 1), (15, .75), (19.6, .75)):
        p.gold((disc(p, -LINE, y, r) & ~disc(p, -LINE, y, r - .5)) | ((np.abs(p.y - y) < .25) & (p.x < 0) & (p.x > -LINE + r - .3)), bevel=.3)
    extrude(m, p, 7.75, 8.25)
    # tip
    tip = Part()
    tip.gold(disc(tip, -LINE, top, .75) & ~disc(tip, -LINE, top, .25), bevel=.3)
    tip.gold(tip.shape_of((.5, top - .6), (.5, top + .2), (0, top + (1.6 if rich else .8)), (-.5, top + .2), (-1, top + .2), (-1, top - .25), (-.5, top - .6)), bevel=.4)
    extrude(m, tip, 7.5, 8.5)
    if rich:
        m.add((7.5, top - 1.9, 7.4), (8.5, top - .9, 8.6), mat="gem", rot=rz(45, 8, top - 1.4, 8), emit=12)


def grip(m, tier):
    p = Panel(1.75, 5.6)
    p.plate(p.all(), DARK, bevel=.5, base=.55)
    for y in np.arange(.8, 5.6, 1.4):
        if tier in ("gold", "diamond", "netherite"):
            p.gold(p.line([(-.2, y + .3), (2, y - .3)], .5), bevel=.3)
        else:
            p.plate(p.line([(-.2, y + .3), (2, y - .3)], .5), DARK, bevel=.3, base=.85, shadow=0)
    m.add((7.125, -2, 7.125), (8.875, 3.6, 8.875), paint=around(p))
    w = 1.0 if tier in ("bamboo", "copper") else 1.2
    m.add((8 - w, 3.3, 8 - w), (8 + w, 4, 8 + w), mat="gold")
    m.add((8 - w, -2.4, 8 - w), (8 + w, -1.8, 8 + w), mat="gold")
    m.add((8 - w, 5.6, 8 - w), (8 + w, 6.2, 8 + w), mat="gold")
    if tier in ("gold", "diamond", "netherite"):  # fish tail as pommel
        out = {"gold": 1.6, "diamond": 2.1, "netherite": 2.6}[tier]
        p = Part()
        p.gold(p.both((0, -2), (.6, -2.2), (out, -3.4), (out - .1, -4), (0, -3.2)), bevel=.4)
        extrude(m, p, 7.4, 8.6)
        r = .5 if tier == "gold" else .6
        m.add((8 - r, -2.6 - r, 7), (8 + r, -2.6 + r, 9), mat="gem", rot=rz(45, 8, -2.6, 8), emit=12)


def reel(m, tier):
    """Two side plates with the spool between them, crank on the front"""
    r, x = REEL[tier], -REEL[tier] - .9
    p, spool, hub = Part(), Part(), Part()
    plate = disc(p, x, AT + .4, r)
    if tier in ("gold", "diamond", "netherite"):  # cog or thorns around the plate
        a = np.arctan2(p.y - AT - .4, p.x - x)
        plate |= disc(p, x, AT + .4, r + (.4 if tier == "gold" else .6)) & (np.cos(a * (8 if tier != "diamond" else 6)) > .1)
    p.gold(plate, bevel=.5)
    p.plate(disc(p, x, AT + .4, r - .5), NETHERITE, bevel=.5, base=.5, shadow=0)
    if tier in ("bamboo", "copper", "iron"):
        hub.gold(disc(hub, x, AT + .4, .55), bevel=.4)
    else:
        hub.plate(disc(hub, x, AT + .4, .55 if tier == "gold" else .75), GEM, bevel=.5, base=.6, grain=0)
    CLOTH.use("8a8474 aaa492 c8c2b0 e0dccc f0ede2 ffffff")
    spool.plate(disc(spool, x, AT + .4, r - .25), CLOTH, bevel=.3, base=.55)
    z = .9 if tier in ("bamboo", "copper", "iron") else 1.2
    extrude(m, spool, 8 - z, 8 + z)
    extrude(m, p, 7.5 - z, 8 - z)
    extrude(m, p, 8 + z, 8.5 + z)
    extrude(m, hub, 7.2 - z, 8.8 + z, 0 if tier in ("bamboo", "copper", "iron") else 12)
    # foot on the pole
    m.add((8.4, AT - .1, 7.5), (9.6, AT + .9, 8.5), mat="gold")
    # crank
    cx, cy = 8 - x, AT + .4
    m.add((cx - .3, cy - .3, 6.7 - z), (cx + r + .5, cy + .3, 7.1 - z), mat="gold")
    m.add((cx + r, cy - .5, 5.6 - z), (cx + r + 1, cy + .5, 6.7 - z), mat="dark")
    if tier in ("gold", "diamond", "netherite"):
        m.add((cx + r - .05, cy - .55, 5.3 - z), (cx + r + 1.05, cy + .55, 5.7 - z), mat="gold")


def crest(m, tier):
    """Ornament above the reel: waves on gold, crystal fins on diamond, a sea dragon's fins on netherite"""
    p = Part()
    if tier == "gold":
        p.gold(p.stroke([(0, 6), (1.6, 6.2), (2.2, 7.2), (1.5, 7.6)], .7, False), bevel=.35)
    elif tier == "diamond":
        for y, l in ((5.6, 2.2), (7.2, 1.7)):
            p.gold(p.shape_of((.4, y), (l + .5, y + 1.6), (l + .3, y + 2.2), (.4, y + 1.4)), bevel=.4)
    elif tier == "netherite":
        for y, l in ((5.2, 3.1), (7.0, 2.5), (8.8, 1.9)):
            p.plate(p.shape_of((.4, y), (l + .5, y + 2), (l + .1, y + 3), (.4, y + 1.7)), bevel=.4, base=.6)
            p.gold(p.stroke([(.4, y), (l + .4, y + 2.1)], .5, False), bevel=.3)
    if p.a.any():
        extrude(m, p, 7.4, 8.6)
    if tier in ("diamond", "netherite"):
        m.add((7.3, 6.5, 6.8), (8.7, 7.9, 9.2), mat="gem", rot=rz(45, 8, 7.2, 8), emit=12)


def tackle(m, tier):
    """Line from the reel through the guides, a small float and the hook hanging from the tip"""
    top = TOP[tier]
    CLOTH.use("a8a494 c4c0b0 dedace f0ede2 fafaf4 ffffff")
    p = Panel(.5, top - 5)
    p.plate(p.all(), CLOTH, bevel=.3, base=.6, grain=0)
    m.add((8 + LINE - .12, 5.6, 7.88), (8 + LINE + .12, top, 8.12), paint=around(p), skip=("up", "down"))
    x = 8 + LINE + 2
    thread = Panel(.5, 5.5)
    thread.plate(thread.all(), CLOTH, bevel=.3, base=.6, grain=0)
    m.add((8 + LINE + .4, top - .12, 7.88), (x + .12, top + .12, 8.12), paint={k: Panel(1.5, .5).plate(np.ones((8, 24), bool), CLOTH, base=.6, grain=0) for k in ("north", "south", "up", "down")}, skip=("east", "west"))
    m.add((x - .12, top - 6, 7.88), (x + .12, top, 8.12), paint=around(thread), skip=("up", "down"))
    # float
    CLOTH.use("5a0a0a 8a1414 b82020 dc3a30 f06a54 ffb09a")
    red, white = Panel(1.5, 1), Panel(1.5, 1)
    red.plate(red.all(), CLOTH, bevel=.4, base=.55)
    CLOTH.use("9a948a bcb6aa d8d4c8 eceae0 f8f7f2 ffffff")
    white.plate(white.all(), CLOTH, bevel=.4, base=.6)
    m.add((x - .75, top - 3.6, 7.25), (x + .75, top - 2.6, 8.75), paint=around(red) | {"up": red})
    m.add((x - .75, top - 4.6, 7.25), (x + .75, top - 3.6, 8.75), paint=around(white) | {"down": white})
    m.add((x - .35, top - 2.6, 7.65), (x + .35, top - 2, 8.35), mat="gold")
    # hook
    h, y = Part(20), top - 6.2
    c = 8 - x
    h.gold(h.stroke([(c, y), (c, y - 1.4), (c - .5, y - 2), (c - 1.1, y - 1.6), (c - 1.2, y - .8)], .5, False), bevel=.25)
    extrude(m, h, 7.75, 8.25)


def rod(root, tier, cast):
    begin(tier)
    m = Model(f"imperial_{tier}_fishing_rod" + "_cast" * cast, rod_display(TOP[tier]))
    pole(m, tier, 3.6)
    grip(m, tier)
    crest(m, tier)
    reel(m, tier)
    if not cast:
        tackle(m, tier)
    m.write(root)
    if not cast:
        # like the first rods: the cast model while the line is out
        name = f"kaleidoscope_smithing:item/imperial_{tier}_fishing_rod"
        with open(f"{root}/items/imperial_{tier}_fishing_rod.json", "w") as f:
            json.dump({"model": {"type": "minecraft:condition", "property": "minecraft:fishing_rod/cast",
                                 "on_true": {"type": "minecraft:model", "model": name + "_cast"},
                                 # flag set by the plugin: a line of its own hides the hook from the client
                                 "on_false": {"type": "minecraft:condition", "property": "minecraft:custom_model_data",
                                              "on_true": {"type": "minecraft:model", "model": name + "_cast"},
                                              "on_false": {"type": "minecraft:model", "model": name}}}}, f, separators=(",", ":"))


def shaft(root, tier):
    begin(tier)
    m = Model(f"imperial_{tier}_rod_shaft", rod_display(TOP[tier]))
    pole(m, tier, -2)
    m.add((7, -2.4, 7), (9, -1.6, 9), mat="gold")
    m.write(root)


# ------------------------------------------------------------------ lines and bobbers
SMALL = {"gui": {"rotation": [20, -35, 0], "translation": [0, 0, 0], "scale": [1.05] * 3}, "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [.5] * 3},
         "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [1] * 3}, "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [.5] * 3},
         "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 2, 0], "scale": [.6] * 3}}
LINES = {  # line, wheel, gem
    "silk_line": ("8f8a98 b0acba ccc9d6 e4e2ec f4f3f8 ffffff", "24140a 3f2512 5e3a1e 7d522d 9b6d40 bd8e5c dcb688", None),
    "copper_wire": ("5a2410 8a3f1e b8623a dc8458 f4ad82 ffd9bc", "26282b 4a4e53 73787e 9da3a8 c3c8cb e2e6e7 ffffff", None),
    "prismarine_line": ("164a46 246e64 3c9484 62b8a4 94d8c4 ccf4e6", "0d3338 17525a 23737c 3a98a0 68bfc2 a4e0dc e0fbf6", "0b4a58 128296 1fb8c8 5fe4e6 aaf8f2 ecfffc"),
    "phantom_line": ("2c3764 465594 6678bc 8c9ed8 b6c4ee e4eaff", "10121e 1c2036 2c3252 414a72 5f6a98 8c98c4 c4cdec", "1c6a10 36a01e 66d036 9cf060 ccff9c f2ffe0")}


def spool(root, name):
    line, wheel, gem = LINES[name]
    art.start("netherite", None)
    NETHERITE.use(wheel), CLOTH.use(line)
    if gem:
        GEM.use(gem)
    m = Model(f"imperial_{name}", SMALL)
    body, plate, rim, hub = Part(), Part(), Part(), Part()
    body.plate(disc(body, 0, 8, 4), CLOTH, bevel=.4, base=.55)
    plate.plate(disc(plate, 0, 8, 5.6), bevel=.5, base=.5)
    if name == "phantom_line":  # wings
        plate.plate(plate.both((4, 9), (7.6, 12.6), (7, 8.6), (7.4, 7), (4.4, 5)), bevel=.5, base=.5)
    a = np.arctan2(rim.y - 8, rim.x)
    edge = disc(rim, 0, 8, 6.1) & ~disc(rim, 0, 8, 5.1)
    spokes = disc(rim, 0, 8, 5.4) & (np.abs(np.sin(a * 2)) * np.hypot(rim.x, rim.y - 8) < .9)
    rim.gold(edge | spokes | disc(rim, 0, 8, 1.9), bevel=.4)
    if gem:
        hub.plate(disc(hub, 0, 8, 1.1), GEM, bevel=.8, base=.6, grain=0)
    else:
        hub.plate(disc(hub, 0, 8, 1.1), DARK, bevel=.6, base=.6)
    # windings: rings of slightly different thickness
    for i, z in enumerate(np.arange(5.5, 10.5, 1)):
        turn = Part()
        turn.plate(disc(turn, 0, 8, 4.5 if i % 2 else 4.1), CLOTH, bevel=.5, base=.6 if i % 2 else .45)
        extrude(m, turn, z, z + 1)
    for z0, z1, s in ((4.5, 5.5, -1), (10.5, 11.5, 1)):
        extrude(m, plate, z0, z1)
        extrude(m, rim, *((z0 - .3, z1) if s < 0 else (z0, z1 + .3)))
    extrude(m, hub, 3.8, 12.2, 12 if gem else 0)
    loose = Panel(.5, 4)  # loose end
    loose.plate(loose.all(), CLOTH, bevel=.3, base=.65)
    m.add((12.1, 4.2, 7.3), (12.5, 8.2, 7.7), paint=around(loose))
    m.write(root)


def rounded(m, layers, paint, emit=0):
    """Stack of octagons: (y0, y1, radius)"""
    for y0, y1, r in layers:
        for a, b in ((r, r * .53), (r * .53 - .07, r), (r * .8, r * .8 + .07)):
            m.add((8 - a, y0, 8 - b), (8 + a, y1, 8 + b), mat=paint, emit=emit)


def bobber(root, kind):
    art.start("netherite", None)
    if kind == "amethyst":
        NETHERITE.use("2a1048 47207a 6b38ac 9058d0 b684ec dab6fc f6e8ff"), GEM.use("5a1f9c 8a44d4 b474f4 d4a4ff eccfff ffffff")
    elif kind == "glowstone":
        NETHERITE.use("3a2410 5c3a18 80552a a47640 c49a62 e0c08e f8e8c4"), GEM.use("b0600c dc8a18 f8b42e ffd75c ffee9c fffbe0")
    elif kind == "pumpkin":
        NETHERITE.use("6a2404 9c3e08 cc5e10 ec8020 fca440 ffc878 ffe8b8"), GEM.use("d06a00 f49a10 ffc42c ffe25c fff49c fffde0"), DARK.use("16240a 28400f 3e5e18 587e26 78a03a a0c45c")
    else:
        NETHERITE.use("6a3a34 965c50 c08a76 e0b49c f2d6c0 fbeee0 ffffff"), GEM.use("0b4a58 128296 1fb8c8 5fe4e6 aaf8f2 ecfffc")
    m = Model(f"imperial_{kind}_bobber", SMALL)
    # eyelet and thorn below the float
    low = Part()
    low.gold(disc(low, 0, 1.4, 1.1) & ~disc(low, 0, 1.4, .5), bevel=.3)
    extrude(m, low, 7.6, 8.4)
    if kind == "nautilus":
        shell, dark, trim, eye = Part(), Part(), Part(), Part()
        x, y = shell.x, shell.y - 8
        r, a = np.hypot(x + .3, y), np.arctan2(y, x + .3)
        body = r < 3.6 + 1.9 * ((a / math.tau + .28) % 1)
        shell.plate(body, bevel=1.3, base=.6)
        turn = (np.log(np.maximum(r, .2)) * 2.4 - a) % math.tau
        dark.plate(body & (np.abs(np.sin(a * 5 + r * .7)) < .33) & (r > 2.6), GOLD, bevel=.4, base=.35, shadow=0)
        trim.gold(body & (turn < 1.0) & (r > .9), bevel=.35)
        eye.plate(disc(eye, -.3, 8, 1.1), GEM, bevel=.8, base=.6, grain=0)
        extrude(m, shell, 5.8, 10.2)
        extrude(m, dark, 5.6, 10.4)
        extrude(m, trim, 5.3, 10.7)
        extrude(m, eye, 4.8, 5.3, 12)
        extrude(m, eye, 10.7, 11.2, 12)
        m.add((7.2, 2.2, 7.2), (8.8, 4, 8.8), mat="gold")
        m.add((7.4, 12.5, 7.4), (8.6, 13.6, 8.6), mat="gold")
        m.add((7.65, 13.6, 7.65), (8.35, 15.6, 8.35), mat="gem", emit=12)
    elif kind == "pumpkin":
        for a, b in ((4.6, 2.5), (2.7, 4.6), (3.7, 3.8)):  # ribs
            m.add((8 - a, 3.4, 8 - b), (8 + a, 9.6, 8 + b))
        rounded(m, ((2.8, 3.4, 3.2), (9.6, 10.2, 3.2)), "netherite")
        face = Part()
        carved = face.both((1, 7), (2.4, 7), (1.7, 8.7)) | face.both((0, 5), (2.8, 5.9), (2.8, 5), (1.8, 4.1), (1.2, 4.7), (.6, 4.1), (0, 4.1))
        face.plate(carved, GEM, bevel=.5, base=.6, grain=0, shadow=0)
        extrude(m, face, 3.2, 12.8, 13)
        m.add((4.9, 10, 4.9), (11.1, 10.65, 11.1), mat="gold")
        m.add((7.2, 10.6, 7.2), (8.8, 12.2, 8.8), mat="dark")
        m.add((7.5, 12, 7.5), (8.5, 14, 8.5), mat="dark", rot=rz(-22.5, 8, 12, 8))
        m.add((8.6, 11, 7.6), (11, 11.5, 9.4), mat="dark", rot=rz(22.5, 8.6, 11, 8))
    elif kind == "glowstone":
        rounded(m, ((2.4, 3.4, 2.6), (11, 12, 2.8)), "gold")
        rounded(m, ((3.4, 4.6, 4.2), (9.8, 11, 4.2)), "netherite")
        for y0, y1, w in ((4.6, 9.8, 3.2),):
            m.add((8 - w, y0, 8 - w), (8 + w, y1, 8 + w), mat="gem", emit=15)
        for x in (4.5, 10.5):
            for z in (4.5, 10.5):
                m.add((x, 4.2, z), (x + 1, 10.2, z + 1), mat="gold")
        for z in (4.4, 11.0):
            m.add((7.5, 4.6, z), (8.5, 9.8, z + .6), mat="gold")
            m.add((z, 4.6, 7.5), (z + .6, 9.8, 8.5), mat="gold")
        m.add((7.4, 12, 7.4), (8.6, 13.2, 8.6), mat="gold")
        m.add((7.65, 13.2, 7.65), (8.35, 15, 8.35), mat="gem", emit=15)
    else:
        rounded(m, ((2.4, 3.2, 2.4), (6.6, 7.4, 4.6)), "gold")
        rounded(m, ((3.2, 4.4, 3.4), (4.4, 6.6, 4.3)), "dark")
        for x, z, w, h, turn in ((8, 8, 1.2, 7, 0), (6, 7, .9, 4.6, 22.5), (10, 9, .9, 5, -22.5), (7.2, 10, .8, 3.6, 22.5), (9.4, 6.2, .8, 4, -22.5)):
            o = rz(turn, x, 7.2, z) if turn else None
            m.add((x - w, 7, z - w), (x + w, 7.2 + h, z + w), mat="gem", rot=o, emit=9)
            m.add((x - w * .5, 7.2 + h, z - w * .5), (x + w * .5, 7.9 + h, z + w * .5), mat="gem", rot=o, emit=9)
        for x, z in ((8, 3.3), (8, 12.7), (3.3, 8), (12.7, 8)):
            m.add((x - .7, 4.8, z - .7), (x + .7, 6.2, z + .7), mat="gem", emit=9)
    m.write(root)


# ------------------------------------------------------------------ fishing table
def fish(p, x, y, s, flip=1):
    """Emblem: leaping fish, x and y its middle on a panel"""
    at = lambda *pts: p.poly(*[(x + a * s * flip, y - b * s) for a, b in pts])
    p.gold(at((-3.6, 0), (-2, 1.4), (.4, 1.7), (2, .4), (3.8, 1.9), (3.3, 0), (3.8, -1.9), (2, -.4), (.4, -1.7), (-2, -1.4)) | at((-1, 1.4), (.8, 2.8), (1, 1.2)), bevel=.4)
    return p


def table(root):
    m = station("imperial_fishing_table", block_display(1))
    GEM.use("0b4a58 128296 1fb8c8 5fe4e6 aaf8f2 ecfffc")
    leg = planks(2.4, 10, pw=9)
    for z in (1, 12.6):
        m.add((1, 1.2, z), (3.4, 11, z + 2.4), paint=around(leg), mirror=True, skip=("up", "down"))
        m.add((.6, 0, z - .4), (3.8, 1.6, z + 2.8), mat="gold", mirror=True)
        m.add((.7, 8.8, z - .3), (3.7, 9.6, z + 2.7), mat="gold", mirror=True)
    m.add((2, 3, 2), (14, 4, 14), paint={"up": planks(12, 12), **around(planks(12, 1, False))})
    # worktop with a sea green runner where the rod lies
    top = planks(16, 16, False, 4, .56)
    top.gold(~top.poly((.75, .75), (15.25, .75), (15.25, 15.25), (.75, 15.25)), bevel=.4)
    CLOTH.use("04222a 083a44 0e5660 18747c 2f989c 62c0be")
    top.gold(top.poly((.75, 5), (15.25, 5), (15.25, 11), (.75, 11)), bevel=.3)
    top.plate(top.poly((.75, 5.5), (15.25, 5.5), (15.25, 10.5), (.75, 10.5)), CLOTH, bevel=.3, base=.5, shadow=0)
    cloth = Panel(6, 4)
    cloth.gold(cloth.poly((0, 0), (6, 0), (6, 2.6), (3, 4), (0, 2.6)), bevel=.3)
    cloth.plate(cloth.poly((.5, 0), (5.5, 0), (5.5, 2.3), (3, 3.4), (.5, 2.3)), CLOTH, bevel=.3, base=.5, shadow=0)
    cloth.gem(3, 1.5, .5, .6, .2)
    CLOTH.use("1e1109 382011 533218 704724 8f6038 b27f4d")
    side = planks(16, 3, False, 3)
    side.gold(side.sym((0, 0), (1.5, 0), (1.5, 3), (0, 3)), bevel=.4)
    front = planks(16, 3, False, 3)
    front.gold(front.sym((0, 0), (1.5, 0), (1.5, 3), (0, 3)), bevel=.4)
    plaque = Panel(8.5, 5.5)
    shield = plaque.poly((0, 0), (8.5, 0), (8.5, 4.4), (4.25, 5.5), (0, 4.4))
    plaque.gold(shield, bevel=.3)
    CLOTH.use("04222a 083a44 0e5660 18747c 2f989c 62c0be")
    plaque.plate(plaque.poly((.5, .5), (8, .5), (8, 4), (4.25, 5), (.5, 4)), CLOTH, bevel=.3, base=.45, shadow=0)
    fish(plaque, 4.25, 2.5, .95)
    CLOTH.use("1e1109 382011 533218 704724 8f6038 b27f4d")
    m.add((3.75, 9, -.5), (12.25, 14.5, .1), paint={"north": plaque, "south": plaque}, skip=("up", "down", "east", "west"))
    m.add((3.75, 14, -.5), (12.25, 14.5, .4), mat="gold")
    m.add((0, 11, 0), (16, 14, 16), paint={"up": top, "north": front, "south": side, "east": side, "west": side})
    empty = cloth.image()
    m.add((15.95, 10, 5), (16.3, 14.05, 11), paint={"east": empty, "west": empty}, mirror=True, skip=("up", "down", "north", "south"))
    # tackle box at the back, open drawer in front
    box = lambda w, h: planks(w, h, False, 9)
    lid = box(6, 4)
    lid.gold(~lid.poly((.5, .5), (5.5, .5), (5.5, 3.5), (.5, 3.5)), bevel=.3)
    m.add((1, 14, 11.6), (7, 16.6, 15.6), paint=around(box(6, 2.6)) | {"up": lid})
    for x in (1, 6.2):
        m.add((x - .2, 13.95, 11.4), (x + 1, 17, 15.8), mat="gold")
    m.add((3.4, 15, 11.2), (4.6, 16.4, 11.8), mat="gold")
    m.add((3.7, 15.3, 11), (4.3, 15.9, 11.4), mat="gem", emit=10)
    # line spool and a bowl with lures
    for y0, y1, r, mat in ((14, 14.5, 1.7, "gold"), (14.5, 16, 1.2, None), (16, 16.5, 1.7, "gold")):
        if mat is None:
            CLOTH.use("8a8474 aaa492 c8c2b0 e0dccc f0ede2 ffffff")
            thread = Panel(2.4, 1.5)
            thread.plate(thread.all(), CLOTH, bevel=.3, base=.45)
            for y in (.25, .75, 1.25):
                thread.plate(thread.line([(0, y), (2.4, y)], .25), CLOTH, bevel=.2, base=.7, shadow=0)
            m.add((10 - r, y0, 13.6 - r), (10 + r, y1, 13.6 + r), paint=around(thread), skip=("up", "down"))
        else:
            m.add((10 - r, y0, 13.6 - r), (10 + r, y1, 13.6 + r), mat=mat)
    m.add((12.4, 14, 12.2), (15, 14.6, 14.8), mat="gold")
    m.add((12.8, 14.6, 12.6), (13.7, 15.5, 13.5), mat="gem", emit=8)
    m.add((13.8, 14.6, 13.4), (14.6, 15.8, 14.2), mat="gold")
    # hooks on the front edge
    p = Part()
    for x in (-6, 4.8):
        p.gold(p.stroke([(x, 11.8), (x, 9.6), (x + .6, 8.9), (x + 1.2, 9.4), (x + 1.2, 10.2)], .5, False), bevel=.25)
    extrude(m, p, -.5, 0)
    # creel with two fish on the shelf
    CLOTH.use("3a2a12 5a4420 7c6232 a08248 c4a566 e2ca92")
    def wicker(w, h):
        q = Panel(w, h)
        q.plate(q.all(), CLOTH, bevel=.1, base=.2, shadow=0)
        yy, xx = np.mgrid[:q.shape[0], :q.shape[1]] / art.N
        for odd in (0, 1):
            q.plate((np.floor(yy) % 2 == odd) & ((xx + odd * .75) % 1.5 > .4) & (yy % 1 > .15), CLOTH, bevel=.4, base=.6 - .1 * odd, shadow=0, grain=.02)
        return q
    m.add((3.6, 4, 5), (10.6, 7.6, 11), paint={"north": wicker(7, 3.6), "south": wicker(7, 3.6), "east": wicker(6, 3.6), "west": wicker(6, 3.6), "up": Panel(7, 6).plate(np.ones((96, 112), bool), DARK, bevel=.2, base=.25)})
    m.add((3.3, 7.4, 4.7), (10.9, 8, 5.5), mat="gold")
    m.add((3.3, 7.4, 10.5), (10.9, 8, 11.3), mat="gold")
    NETHERITE.use("0d3338 17525a 2a7f8c 4aa8b4 84d0d4 c0f0ec f4fffc")
    for z, y in ((6.2, 7.2), (8.6, 7.5)):
        m.add((4.4, y, z), (8.8, y + 1.5, z + 1.3))
        m.add((8.8, y + .4, z + .3), (9.6, y + 1.1, z + 1))
        m.add((9.6, y - .1, z + .4), (10.5, y + 1.7, z + .9), mat="gold")
    m.write(root)


JOBS = [(rod, t, c) for t in TIERS for c in (False, True)] + [(shaft, t) for t in TIERS[1:]] + [(spool, k) for k in LINES] + \
       [(bobber, k) for k in ("amethyst", "glowstone", "nautilus", "pumpkin")] + [(table,)]


def run(i):
    make, *args = JOBS[i]
    make(sys.argv[1], *args)


if __name__ == "__main__":
    with Pool(6) as pool:
        pool.map(run, range(len(JOBS)), 1)
