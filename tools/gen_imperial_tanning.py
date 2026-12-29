#!/usr/bin/env python3
"""Imperial tanning frame with its hides, the hide on the chopping board and all tanning items.

Usage: gen_imperial_tanning.py <assets dir>   (needs numpy, scipy, pillow)

The plugin shows frame and hide as two models on the same block: the hide keeps to x 3..13, y 4..13 and brings its own ropes.
"""
import math
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

import gen_imperial_armor as art
from gen_imperial_armor import CLOTH, DARK, GOLD, N, NETHERITE, SUPER, Model, Panel, rz
from gen_imperial_stations import around, block_display, planks, steel
from gen_imperial_weapons import FLAT, Part, extrude

FUR = "1d120a 33210f 4c3319 694826 8a6438 ab8451"
ROPE = "4a3a22 6e5834 93794b b59a66 d2ba88 eadab0"
HIDES = {"raw": "5a2024 8a3f42 b56464 d08a84 e4ada3 f2cbbf fbe6dc", "scraped": "86694a ae9066 cdb48a e2cfa8 efe2c4 f8f0dc fffaf0",
         "tanning": "2e1d0e 4c3218 6b4a26 876236 a37c4a bd9765 d6b685", "crude": "2a231b 443a2d 5e5141 776854 8f7f69 a89982 c2b59f",
         "normal": "3a1c0d 5c3018 7f4725 9f6036 b97a4c d29a6c e9bf96", "fine": "4a1405 7a2808 ad4710 d56c1e ee9238 fbbd6a ffe6b4"}
PELT = ((0, 1.6), (2.6, 1.6), (4.2, 2.4), (5.4, 1), (6.6, 1.6), (6.2, 3.2), (4.6, 5), (4.2, 8), (4.6, 10.6), (6.4, 11.4), (6.2, 13), (4.6, 13.2), (3, 12.4), (2.2, 13.6), (1.4, 15), (0, 15))


def start(look):
    art.start("iron", None)
    NETHERITE.use(HIDES[look])
    DARK.use(FUR)
    CLOTH.use(ROPE)
    GOLD.use(GOLD.default)


def mix(a, b, t):
    pair = zip(*([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in HIDES[k].split()] for k in (a, b)))
    return " ".join("%02x%02x%02x" % tuple(round(p + (q - p) * t) for p, q in zip(x, y)) for x, y in pair)


def pelt(p, sx=1.0, sy=1.0, low=1.0):
    return p.both(*[(x * sx, low + (y - 1) * sy) for x, y in PELT])


def noise(p, sy, sx, seed):
    n = gaussian_filter(np.random.default_rng(seed).normal(size=p.shape), (sy * SUPER, sx * SUPER))
    return n / n.std()


def hide(m, look, size, z0, z1, fur=0.0):
    """Layers of a pelt: skin, and on top fur, scars or a gilded seam. fur is the share still on it, from the tail up"""
    skin, top, seam = Part(), Part(), Part()
    shape = pelt(skin, *size)
    d = distance_transform_edt(shape) / N
    tone = .4 + .2 * np.exp(-(skin.x / 2.2) ** 2) + .035 * noise(skin, 3, 1.2, 3)
    if look == "tanning":
        tone = tone - .1 * (noise(skin, 5, 5, 5) > .5)
    if look == "crude":
        shape &= ~((noise(skin, 2.5, 2.5, 11) > 1.3) & (d < 1.6))  # frayed edge
        tone = tone + .06 * noise(skin, 1.5, 1.5, 7)
    skin.plate(shape, bevel=.9, base=tone, grain=.02)
    if look == "crude":
        for x, y in ((-2.2, 9), (1.8, 5.4)):
            x, y = x * size[0], size[2] + (y - 1) * size[1]
            top.plate(top.stroke([(x - 1.1, y - .9), (x + 1.1, y + .9)], .5, False) & shape, DARK, bevel=.3, base=.25)
            for k in (-.7, .1, .9):
                seam.plate(seam.stroke([(x + k - .5, y + k * .8 + .5), (x + k + .4, y + k * .8 - .5)], .5, False) & shape, CLOTH, bevel=.3, base=.7)
    if look == "fine":
        edge = (d > .6) & (d < 1.15)
        seam.gold(edge & shape & ((skin.y + np.abs(skin.x)) % 1.6 < 1.05), bevel=.25)
        mid = size[2] + 6.6 * size[1]
        seam.gold(np.abs(skin.x) / 1.7 + np.abs(skin.y - mid) / 2.3 < 1, bevel=.8)
    if fur:
        low, high = size[2], size[2] + 14 * size[1]
        left = (high - skin.y) / (high - low) - .16 * noise(skin, 3, 3, 21) < fur * 1.1 - .03
        coat = shape & left & (d > .45)
        top.plate(coat, DARK, bevel=.7, base=.5 + .11 * noise(top, 4, .5, 9), grain=0)
    extrude(m, skin, z0, z1)
    extrude(m, top, *((z0 - .35, z1 + .35) if fur else (z0 - .15, z1 + .15)))
    extrude(m, seam, z0 - .25, z1 + .25)


def hide_item(root, name, look, fur=0.0):
    start(look)
    m = Model(f"imperial_{name}", FLAT)
    hide(m, look, (1, 1, 1), 7.1, 8.9, fur)
    m.write(root)


def frame_hide(root, look):
    start(look)
    m = Model(f"imperial_frame_hide_{look}", block_display(1))
    hide(m, look, (.74, .62, 4.2), 7.7, 8.3)
    # ropes from the legs to the corners of the frame, straight ones to the beams
    rope = lambda a, b, rot=None: m.add(a, b, mat="cloth", paint=ropes(b[0] - a[0], b[1] - a[1], b[2] - a[2]), rot=rot, mirror=True)
    for y, turn in ((11.7, 45), (5.2, -45)):
        rope((1.7, y - .2, 7.8), (4.1, y + .2, 8.2), rz(-turn, 4, y, 8))
    for x in (4.4, 6.4):
        rope((x, 11.4 if x < 6 else 12, 7.8), (x + .4, 14, 8.2))
        rope((x, 3.5, 7.8), (x + .4, 4.8, 8.2))
    m.write(root)


def ropes(w, h, d):
    def side(a, b):
        p = Panel(max(a, .5), max(b, .5))
        return p.plate(p.all(), CLOTH, bevel=.2, base=.6, shadow=0)
    return {"north": side(w, h), "south": side(w, h), "east": side(d, h), "west": side(d, h), "up": side(w, d), "down": side(w, d)}


def frame(root):
    art.start("netherite", None)
    NETHERITE.use("131418 24262c 393c44 535761 727783 9aa0ac d3d8e0")
    CLOTH.use("1e1109 382011 533218 704724 8f6038 b27f4d")
    m = Model("imperial_tanning_frame", block_display(1))
    post = planks(2, 13, pw=9)
    post.gold(post.poly((0, 1), (2, 1), (2, 1.6), (0, 1.6)) | post.poly((0, 10.6), (2, 10.6), (2, 11.2), (0, 11.2)), bevel=.25)
    post.gold(post.sym((1, 4), (1.5, 5), (1, 8), (.5, 5)), bevel=.25)
    m.add((0, 2, 7), (2, 15, 9), paint=around(post), mirror=True, skip=("up", "down"))
    m.add((-.2, 14.6, 6.8), (2.2, 16, 9.2), mat="gold", mirror=True)
    m.add((-.2, 1.6, 6.6), (2.2, 3, 9.4), mirror=True)
    # sled feet with steel shoes
    foot = {k: planks(2 if k in ("north", "south") else 7, 1.6, False) for k in ("north", "south", "east", "west")} | {"up": planks(2, 7, pw=9)}
    m.add((0, 0, 4.5), (2, 1.6, 11.5), paint=foot, mirror=True)
    for z in (3.8, 10.8):
        m.add((-.2, 0, z), (2.2, 1.9, z + 1.4), trim=.5, mirror=True)
    for s, z in ((-1, 5.6), (1, 10.4)):  # braces
        m.add((.4, 1, z - .4), (1.6, 6, z + .4), paint={k: planks(1.2 if k in ("north", "south") else .8, 5, pw=9) for k in ("north", "south", "east", "west")}, rot=art.rx(-22.5 * s, 1, 1, z), mirror=True)
    # carved beams
    top, low = planks(12, 1.7, False, 9), planks(12, 1.5, False, 9)
    top.gold(top.sym((1, .85), (2.2, .4), (4, .85), (2.2, 1.3)), bevel=.25)
    m.add((2, 13.9, 7.2), (14, 15.6, 8.8), paint={"north": top, "south": top, "up": planks(12, 1.6, False, 9), "down": planks(12, 1.6, False, 9)}, skip=("east", "west"))
    m.add((2, 2, 7.2), (14, 3.5, 8.8), paint={"north": low, "south": low, "up": planks(12, 1.6, False, 9), "down": planks(12, 1.6, False, 9)}, skip=("east", "west"))
    m.add((6.6, 13.6, 6.8), (9.4, 15.9, 9.2), trim=.5)
    # pegs for the ropes
    for x in (4.2, 6.2):
        for y in (13.6, 3.3):
            m.add((x, y, 7), (x + .8, y + .6, 9), mat="gold", mirror=True)
    # tub with tanning liquor
    stave = planks(3.6, 3.4, pw=1.2)
    m.add((10.2, 0, 2.2), (13.8, 3.4, 5.8), paint=around(stave), skip=("up",))
    for y in (.5, 2.4):
        m.add((10, y, 2), (14, y + .6, 6))
    CLOTH.use("140a04 24130a 3a2010 532f18 6e4323 8a5a33")
    brew = Panel(3.6, 3.6)
    brew.plate(brew.all(), CLOTH, bevel=.3, base=.5 + .1 * noise(brew, 4, 4, 2), grain=0)
    m.add((10.5, 2.6, 2.5), (13.5, 3.15, 5.5), paint={"up": brew}, skip=("north", "south", "east", "west", "down"))
    m.write(root)


def lie_down(m):
    """Turns a part that was built upright onto its back: its front looks up"""
    turned = {"north": ("up", lambda i: i.transpose(Image.FLIP_LEFT_RIGHT)), "south": ("down", lambda i: i.transpose(Image.FLIP_TOP_BOTTOM)), "up": ("north", lambda i: i.transpose(Image.FLIP_LEFT_RIGHT)),
              "down": ("south", lambda i: i), "east": ("east", lambda i: i.transpose(Image.ROTATE_90)), "west": ("west", lambda i: i.transpose(Image.ROTATE_270))}
    m.faces = [(e, turned[side][0], turned[side][1](img)) for e, side, img in m.faces]
    for e in m.elements:
        (x0, y0, z0), (x1, y1, z1) = e["from"], e["to"]
        e["from"], e["to"] = [x0, 16 - z1, 16 - y1], [x1, 16 - z0, 16 - y0]


BOARD = {"thirdperson_righthand": {"rotation": [66, 0, 0], "translation": [0, .5, -5], "scale": [.55] * 3}, "firstperson_righthand": {"rotation": [-175.58, -79.14, -172.05], "translation": [5.5, 1.75, 0], "scale": [.68] * 3},
         "ground": {"rotation": [0, 0, 0], "translation": [0, 2, -2.75], "scale": [.5] * 3}, "gui": {"rotation": [30, 225, 0], "translation": [0, 3, 0], "scale": [.8] * 3}, "fixed": {"rotation": [0, -180, 0], "translation": [0, -4.25, 6.5], "scale": [1] * 3}}


def board_hide(root, stage):
    """Hide on the chopping board, scraped a little further with every cut, the tallow piles up beside it"""
    start("raw")
    NETHERITE.use(mix("raw", "scraped", stage / 6))
    m = Model(f"imperial_board_raw_hide_{stage}", BOARD)
    hide(m, "raw", (.75, .57, 4), 15.55, 15.95, 1 - stage / 6)
    # keep the underside on the board
    for e in m.elements:
        e["to"][2] = 16
    lie_down(m)
    if stage > 1:
        CLOTH.use(TALLOW)
        w, h = .5 + .25 * stage, .6 + .15 * stage
        for a, b in (((2.5 - w, 0, 9), (2.5, h * .6, 9 + w)), ((2.5 - w * .8, h * .6, 9 + w * .15), (2.5 - w * .2, h, 9 + w * .8))):
            m.add(a, b, paint=ropes(*(q - p for p, q in zip(a, b))))
    m.write(root)


TALLOW = "8c8048 b5aa6c d6cd94 ebe4b6 f6f2d2 fffdec"


def tallow(root):
    start("scraped")
    NETHERITE.use(TALLOW)
    m = Model("imperial_tallow", FLAT)
    for r, z in ((5.4, 2), (4.4, 3), (2.8, 3.7)):
        p = Part()
        p.plate(np.hypot(p.x * .94, p.y - 7.6) + .12 * noise(p, 3, 3, 4) < r, bevel=1.6, base=.55, grain=.02)
        extrude(m, p, 8 - z, 8 + z)
    string = Part()
    string.plate((np.abs(string.x + .12 * (string.y - 8)) < .5) & (np.abs(string.y - 7.6) < 5.5) | (np.abs(string.y - 7.4) < .5) & (np.abs(string.x) < 5.7), DARK, bevel=.4, base=.7)
    extrude(m, string, 4, 12)
    for x, turn in ((6.9, 45), (9.1, -45)):  # bow
        m.add((x - .5, 12.2, 7.4), (x + .5, 14.4, 8.6), mat="dark", rot=rz(turn, 8, 12.6, 8))
    m.write(root)


def soap(root):
    start("scraped")
    NETHERITE.use("5a4688 8069b0 a692cf c4b4e4 dccff2 eee6fb ffffff")
    CLOTH.use("7fa8c8 a2c6de c2deee d8ecf6 ecf7fc ffffff")
    m = Model("imperial_soap", FLAT)
    bar, frame_, seal = Part(), Part(), Part()
    outer = bar.both((0, 2.4), (5.4, 2.4), (6.2, 3.2), (6.2, 8.2), (5.4, 9), (0, 9))
    d = distance_transform_edt(outer) / N
    bar.plate(outer, bevel=1.1, base=.55, grain=.015)
    frame_.plate(outer & (d > .7) & (d < 1.3), bevel=.3, base=.75)
    seal.plate(seal.both((0, 3.9), (1.4, 4.3), (1.7, 5.4), (0, 7.9)), bevel=.6, base=.8)
    extrude(m, bar, 5.6, 10.4)
    extrude(m, frame_, 5.3, 10.7)
    extrude(m, seal, 5.2, 10.8)
    for x, y, z, s in ((4, 10.6, 8, 1.1), (6.8, 9.6, 6.6, .7), (9.4, 11.8, 8.6, 1.4), (12, 9.8, 7.4, .8), (7.2, 13.6, 7.8, .7), (11.6, 14, 8.2, .5)):  # foam
        a, b = (x - s, y - s, z - s), (x + s, y + s, z + s)
        m.add(a, b, paint=ropes(2 * s, 2 * s, 2 * s), rot=rz(45, x, y, z) if s < 1 else None)
    m.write(root)


def grip(root):
    """Coiled leather strap with a buckle"""
    start("normal")
    m = Model("imperial_leather_grip", FLAT)
    coil, inner, stitch, buckle = Part(), Part(), Part(), Part()
    r = np.hypot(coil.x, coil.y - 9.4)
    tail = coil.stroke([(4.2, 9), (4.4, 5.4), (2.6, 2.8), (-1.2, 2)], 2, False)
    coil.plate((r > 3.2) & (r < 5.4) | tail, bevel=.7, base=.5)
    inner.plate((r > 1.6) & (r < 3.4), bevel=.6, base=.4)
    dots = (np.arctan2(coil.x, coil.y - 9.4) / math.tau * 18) % 1 < .5
    stitch.plate((np.abs(r - 4.3) < .3) & dots, CLOTH, bevel=.25, base=.75, shadow=0)
    buckle.gold(buckle.shape_of((-4.6, .4), (-1.4, .4), (-1.4, 3.8), (-4.6, 3.8)) & ~buckle.shape_of((-3.8, 1.3), (-2.2, 1.3), (-2.2, 2.9), (-3.8, 2.9)), bevel=.4)
    buckle.gold(buckle.stroke([(-4.4, 2.1), (-1, 2.1)], .5, False), bevel=.25)
    extrude(m, coil, 6.5, 9.5)
    extrude(m, inner, 7, 9)
    extrude(m, stitch, 6.2, 9.8)
    extrude(m, buckle, 6.6, 9.4)
    m.write(root)


def bark(root, oak):
    """Bundle of peeled bark. Oak is lighter and carries acorns"""
    start("normal")
    NETHERITE.use("241a0c 3f2f17 5c4622 7a5f30 967843 b0935c ccb27e" if oak else "0c0704 1b110a 2c1c10 402a18 553a22 6d4d30 8a6643")
    m = Model("imperial_oak_bark" if oak else "imperial_bark", FLAT)
    rng = np.random.default_rng(5)
    for x0, x1, low, high, z0, z1 in ((-6, -1.6, 2.4, 13.4, 7, 9), (-2.2, 2.6, 1.4, 14.6, 6.4, 9.6), (2, 6.2, 2.8, 12.8, 6.9, 9.1)):
        p, ridge = Part(), Part()
        xs = np.linspace(x0, x1, 6)
        pts = [(x, high + rng.uniform(-.9, .9)) for x in xs] + [(x, low + rng.uniform(-.9, .9)) for x in xs[::-1]]
        shape = p.shape_of(*pts)
        grain = noise(p, 5, .9, int(x0 * 10) + 100)
        p.plate(shape, bevel=.8, base=.45 + .1 * grain, grain=.02)
        ridge.plate(shape & (grain > .75), bevel=.4, base=.7)
        extrude(m, p, z0, z1)
        extrude(m, ridge, z0 - .4, z1 + .4)
    twine = Part()
    twine.plate((np.abs(twine.y - 8.6) < .5) & (np.abs(twine.x) < 6.4) | (np.abs(twine.y - 7.2) < .5) & (np.abs(twine.x) < 6.4), CLOTH, bevel=.4, base=.55)
    extrude(m, twine, 5.8, 10.2)
    if oak:
        CLOTH.use("4a2a0a 6f4212 98601f c08534 e0ac58 f6d694")
        for x, y in ((6, 4.6), (9, 3.6)):
            for z0, z1 in ((4.4, 6), (10, 11.6)):
                m.add((x, y, z0), (x + 1.8, y + 2.2, z1), paint=ropes(1.8, 2.2, 1.6))
                m.add((x - .2, y + 2, z0 - .2), (x + 2, y + 2.9, z1 + .2), mat="dark")
    m.write(root)


def run(job):
    job[0](sys.argv[1], *job[1:])


if __name__ == "__main__":
    jobs = [(frame,), (tallow,), (soap,), (grip,), (bark, False), (bark, True), (hide_item, "raw_hide", "raw", .62), (hide_item, "scraped_hide", "scraped"), (hide_item, "crude_leather", "crude"), (hide_item, "fine_leather", "fine")]
    jobs += [(frame_hide, k) for k in ("scraped", "tanning", "crude", "normal", "fine")] + [(board_hide, k) for k in range(7)]
    with Pool(6) as pool:
        pool.map(run, jobs, 1)
