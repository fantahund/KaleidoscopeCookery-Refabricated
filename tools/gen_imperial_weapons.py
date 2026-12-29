#!/usr/bin/env python3
"""Imperial swords, spears and tools: copper, iron, gold, diamond and netherite, each plain and in four designs.

Usage: gen_imperial_weapons.py <assets/kaleidoscope_smithing>   (needs numpy, scipy, pillow)

The tier sets length, width and blade shape, the design changes blade edge and guard.
Every part is a painted silhouette that extrude() turns into boxes. Colours come from gen_imperial_armor.
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

import gen_imperial_armor as art
from gen_imperial_armor import CLOTH, DARK, GEM, GOLD, MATERIALS, N, NETHERITE, TEXELS, Model, Panel

TOP, LOW = 32, -4  # the panel covers y -4..32 of the model
GUARD = 8.5  # the blade starts here on every sword, so the hand always holds the grip

# top: tip of the blade, half: half blade width, tip: length of the point, guard: half guard width, end: lowest point
TIERS = {
    "copper": dict(top=21.5, half=1.25, tip=4.5, guard=2.5, bar=1.0, end=2.0),
    "iron": dict(top=25.5, half=1.5, tip=4.0, guard=4.0, bar=1.0, end=1.0),
    "gold": dict(top=27.5, half=1.1, tip=6.0, guard=4.0, bar=1.0, end=1.0),
    "diamond": dict(top=29.5, half=1.6, tip=5.5, guard=5.0, bar=1.1, end=0.0),
    "netherite": dict(top=32.0, half=2.0, tip=7.0, guard=6.0, bar=1.2, end=-1.5),
}


class Part(Panel):
    """Silhouette in sword coordinates: x from the middle, y upwards"""

    def __init__(self, width=16):
        super().__init__(width, TOP - LOW)
        yy, xx = np.mgrid[:self.shape[0], :self.shape[1]]
        self.half = width / 2
        self.x, self.y = (xx + .5) / N - self.half, TOP - (yy + .5) / N

    def shape_of(self, *pts):
        return self.poly(*[(self.half + x, TOP - y) for x, y in pts])

    def both(self, *pts):
        return self.shape_of(*pts) | self.shape_of(*[(-x, y) for x, y in pts])

    def stroke(self, pts, width, mirror=True):
        make = self.symline if mirror else self.line
        return make([(self.half + x, TOP - y) for x, y in pts], width)

    def facets(self, mask, left, edge=1.0):
        """Ground blade: bright on the left (lit) side, darker on the other one, polished edge"""
        d = distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1] / N
        v = np.where(left, .56, .36) + np.where(d < .5, np.where(left, .3, .22) * edge, 0) + .1 * (self.y - GUARD) / (TOP - GUARD)
        n = gaussian_filter(art.RNG.normal(size=self.shape), (3.2 * art.SUPER, .5 * art.SUPER))
        v += .03 * n / max(n.std(), 1e-6)
        self.rgb[mask] = NETHERITE(np.clip(v, 0, 1))[mask]
        self.a[mask], self.m[mask] = 1, MATERIALS.index(NETHERITE)
        return self


def rectangles(solid):
    """Rows of solid texels, equal neighbours merged: (row0, row1, col0, col1)"""
    open_, done = {}, []
    for r in range(solid.shape[0] + 1):
        runs = set()
        if r < solid.shape[0]:
            e = np.flatnonzero(np.diff(np.concatenate(([0], solid[r].astype(int), [0]))))
            runs = set(zip(e[::2].tolist(), e[1::2].tolist()))
        for run in [k for k in open_ if k not in runs]:
            done.append((open_.pop(run), r, *run))
        for run in runs:
            open_.setdefault(run, r)
    return done


def extrude(m, part, z0, z1, emit=0):
    img = part.image()
    solid = np.pad(np.array(img)[..., 3] > 127, 1)
    deep = max(1, round((z1 - z0) * TEXELS))
    for r0, r1, c0, c1 in rectangles(solid[1:-1, 1:-1]):
        # north is the front and shows x mirrored
        e = {"from": [8 + part.half - c1 / TEXELS, TOP - r1 / TEXELS, z0], "to": [8 + part.half - c0 / TEXELS, TOP - r0 / TEXELS, z1], "faces": {}}
        if emit:
            e["light_emission"] = emit
        front, w, h = img.crop((c0, r0, c1, r1)), c1 - c0, r1 - r0
        m.faces += [(e, "north", front), (e, "south", front.transpose(0))]
        for side, hidden, strip, size in (
                ("east", solid[r0 + 1:r1 + 1, c0], (0, 0, 1, h), (deep, h)), ("west", solid[r0 + 1:r1 + 1, c1 + 1], (w - 1, 0, w, h), (deep, h)),
                ("up", solid[r0, c0 + 1:c1 + 1], (0, 0, w, 1), (w, deep)), ("down", solid[r1 + 1, c0 + 1:c1 + 1], (0, h - 1, w, h), (w, deep))):
            if not hidden.all():
                m.faces.append((e, side, front.crop(strip).resize(size, 0)))
        m.elements.append(e)


def blade(m, tier, design, t):
    p, ridge, glow = Part(), Part(), Part()
    y, length = p.y, t["top"] - GUARD
    k = np.clip((y - GUARD) / length, 0, 1)
    middle = np.zeros_like(y)
    half = np.full_like(y, t["half"])
    if tier == "copper":  # leaf shaped short sword
        half += .5 * np.sin(math.pi * np.clip((k - .15) / .85, 0, 1))
    elif tier == "gold":  # slender court sword, wider at the base
        half += .5 * (k < .16)
    elif tier in ("diamond", "netherite"):
        half -= .35 * k
    if design == "nether":  # flame blade
        middle = middle + .5 * np.sin((y - GUARD) * math.tau / 5) * np.clip(k * 5, 0, 1)
    left = right = half * np.clip((t["top"] - y) / t["tip"], 0, 1) ** .8
    if design == "end":  # forked like a dragon's tongue
        left = right = half * np.minimum(1, .7 + (t["top"] - y) / 5 * .3)
    elif design == "sculk":  # broken teeth
        left = left + .75 * ((y / 3.0) % 1) * (k < .85)
        right = right + .75 * ((y / 3.0 + .5) % 1) * (k < .85)
    if tier in ("diamond", "netherite"):  # barbs above the guard
        for y0, out in ((11.0, 1.5), (14.5, 1.1))[:1 if tier == "diamond" else 2]:
            barb = out * np.clip((y - y0) / 2, 0, 1) * (y < y0 + 2)
            left, right = left + barb, right + barb
    inside = (y > GUARD - .5) & (y < t["top"])
    mask = inside & (p.x > middle - left) & (p.x < middle + right)
    if design == "end":
        fork = 4.5
        mask &= ~((np.abs(p.x - middle) < .3 + (.1 if tier == "gold" else .25) * (y - t["top"] + fork) / fork * t["half"]) & (y > t["top"] - fork))
    p.facets(mask, p.x < middle)
    core = mask & (np.abs(p.x - middle) < (.5 if t["half"] < 1.5 else 1.0)) & (y < t["top"] - (4.5 if design == "end" else t["tip"] * .6))
    ridge.facets(core, p.x < middle)
    reach = {"copper": .3, "iron": .45, "gold": .6, "diamond": .55, "netherite": .72}[tier]
    line = core & (np.abs(p.x - middle) < .5) & (k < reach)
    if design:
        glow.plate(line, GEM, bevel=.5, base=.55, grain=0, shadow=0)
    elif tier == "iron":
        ridge.plate(line, DARK, bevel=.4, base=.75, shadow=0)
    elif tier in ("gold", "diamond"):
        ridge.gold(line, bevel=.4, shadow=0)
    elif tier == "netherite":
        ridge.gold(core & (k < reach + .04), bevel=.4, shadow=0)
        glow.plate(line, GEM, bevel=.5, base=.55, grain=0, shadow=0)
    extrude(m, p, 7.7, 8.3)
    extrude(m, ridge, 7.45, 8.55)
    extrude(m, glow, 7.35, 8.65, 12)


def guard(m, tier, design, t):
    p, tips = Part(), Part()
    g, b, big = t["guard"], t["bar"], tier in ("diamond", "netherite")
    if design:
        g = max(g, 3.5)
    ends = []
    if design == "end":  # dragon horns
        p.gold(p.stroke([(0, 8), (g * .55, 7.8), (g * .95, 9.2), (g, 10.6 + big)], b), bevel=.4)
        ends = [(g, 11.2 + big)]
    elif design == "nether":  # flames
        p.gold(p.stroke([(0, 8), (g, 8)], b), bevel=.4)
        for x, h in ((g * .45, 1.8), (g * .95, 3.0 + big)):
            p.gold(p.both((x - .8, 8), (x + .8, 8), (x + .3, 8 + h)), bevel=.4)
        ends = [(g * .95, 10 + big)]
    elif design == "sculk":  # antlers
        p.gold(p.stroke([(0, 8), (g * .6, 8), (g, 9.4), (g, 11 + big)], b * .9), bevel=.4)
        p.gold(p.stroke([(g * .6, 8), (g * .6 + .3, 6.2)], .8), bevel=.3)
        ends = [(g, 11.6 + big), (g * .6 + .3, 5.9)]
    elif design == "vote":  # feathered wings
        for x, y in ((.6, 6.6), (.85, 8.2), (1, 10.0 + big)):
            p.gold(p.stroke([(0, 8), (g * x * .5, (y + 8) / 2 - .2), (g * x, y)], b * .9), bevel=.35)
    elif tier == "copper":
        p.gold(p.both((0, 7.5), (g, 7.5), (g, 8.5), (0, 8.5)), bevel=.4)
    elif tier == "iron":
        p.gold(p.both((0, 7.5), (g - 1, 7.5), (g, 7.0), (g, 9.0), (g - 1, 8.5), (0, 8.5)), bevel=.4)
    elif tier == "gold":  # curled quillons
        p.gold(p.stroke([(0, 8), (g * .6, 7.6), (g, 8.2), (g, 9.6), (g * .75, 10)], .9), bevel=.4)
    else:
        p.gold(p.stroke([(0, 7.9), (g * .5, 8.0), (g, 10.2 + (tier == "netherite"))], b), bevel=.4)
        p.gold(p.stroke([(0, 7.9), (g * .7, 6.8)], .8), bevel=.3)
        if tier == "netherite":
            p.gold(p.stroke([(g * .62, 8.6), (g * .72, 11.2)], .8), bevel=.3)
            ends = [(g, 11.6)]
    if tier != "copper" or design:  # block under the gem
        c = 1.0 if tier in ("copper", "iron") else 1.5
        p.gold(p.both((0, 8 - c), (c, 8), (0, 8 + c)), bevel=.4)
    for x, y in ends:
        r = .5 if tier in ("copper", "iron") else .75
        tips.plate(p.both((x - r, y), (x, y - r * 1.2), (x + r, y), (x, y + r * 1.5)), GEM, bevel=.4, base=.6, grain=0, shadow=0)
    extrude(m, p, 7.1, 8.9)
    extrude(m, tips, 7.35, 8.65, 12)
    if art.gems():
        r = {"copper": .7, "iron": .7, "gold": .8, "diamond": 1.0, "netherite": 1.2}[tier]
        m.add((8 - r, 8 - r, 6.8), (8 + r, 8 + r, 9.2), mat="gem", rot=art.rz(45, 8, 8, 8), emit=12)


def hilt(m, tier, design, t):
    low = t["end"] + (1.5 if tier in ("copper", "iron") else 2.0)
    high = 7.5
    wrap = Panel(1.5, high - low)
    wrap.plate(wrap.all(), DARK, bevel=.5, base=.55)
    for i, y in enumerate(np.arange(.9, high - low, 1.5)):
        if tier in ("copper", "iron"):
            wrap.plate(wrap.line([(-.2, y + .3), (1.7, y - .3)], .5), DARK, bevel=.3, base=.8, shadow=0)
        else:
            wrap.gold(wrap.line([(-.2, y + .3), (1.7, y - .3)], .5), bevel=.3)
    m.add((7.25, low, 7.25), (8.75, high, 8.75), paint={k: wrap for k in ("north", "south", "east", "west")}, skip=("up", "down"))
    p, e = Part(), t["end"]
    if tier == "copper":
        p.gold(p.both((0, e), (1, e), (1, low), (0, low)), bevel=.4)
    elif tier == "iron":
        p.gold(p.both((0, e), (.6, e), (1.2, e + .6), (1.2, low - .4), (.6, low), (0, low)), bevel=.4)
    else:
        r = 1.0 if tier == "gold" else 1.5
        p.gold(p.both((0, e), (r, low - 1.2), (r, low - .5), (.75, low + .2), (0, low + .2)), bevel=.4)
    extrude(m, p, 7.0, 9.0)
    if art.gems() and tier not in ("copper", "iron"):
        r = .5 if tier == "gold" else .65
        m.add((8 - r, low - .8 - r, 6.8), (8 + r, low - .8 + r, 9.2), mat="gem", rot=art.rz(45, 8, low - .8, 8), emit=12)


def display(t):
    """Same hand poses as the old swords, icon centred and only partly scaled, so longer swords look longer"""
    length = t["top"] - t["end"]
    s = round(.69 * (33.5 / length) ** .5, 3)
    away = -round(s * .68 * ((t["top"] + t["end"]) / 2 - 8), 2)
    hand = lambda r, move, size: {"rotation": r, "translation": move, "scale": [size] * 3}
    return {
        "gui": hand([18, -24, -45], [away, away, 0], s), "fixed": hand([0, 0, -45], [away, away, 0], s), "ground": hand([0, 0, -45], [0, 2.2, 0], .42),
        "thirdperson_righthand": hand([0, -90, 20], [0, 2.6, .8], .58), "thirdperson_lefthand": hand([0, 90, -20], [0, 2.6, .8], .58),
        "firstperson_righthand": hand([0, -90, -20], [1.13, 2.2, 1.13], .46), "firstperson_lefthand": hand([0, 90, 20], [1.13, 2.2, 1.13], .46)}


def sword(root, tier, design=None):
    art.start(tier, design)
    t = TIERS[tier]
    m = Model(f"{art.NAME}_sword{art.suffix()}", display(t))
    for part in (blade, guard, hilt):
        part(m, tier, design, t)
    m.write(root)


# ------------------------------------------------------------------ kitchen knives and binding rings
# top: end of the blade, back and edge: spine and cutting edge from the middle, end: lowest point of the grip
KNIVES = {
    "copper": dict(top=17.5, back=1.6, edge=3.2, end=1.5),
    "iron": dict(top=19.0, back=1.8, edge=4.0, end=1.0),
    "gold": dict(top=20.5, back=1.5, edge=3.8, end=1.0),
    "diamond": dict(top=21.5, back=2.0, edge=4.8, end=0.5),
    "netherite": dict(top=23.0, back=2.4, edge=5.6, end=0.0),
}


def cleaver(m, tier, design, t):
    p, bevel, trim, glow = (Part(20) for _ in range(4))
    x, y, top, back, edge = p.x, p.y, t["top"], t["back"], t["edge"]
    k = np.clip((y - GUARD) / (top - GUARD), 0, 1)
    cut = edge  # a kitchen knife needs a straight edge, so the designs only shape the spine
    spine, end = np.full_like(y, back), np.full_like(y, top)
    if tier == "copper":
        end = top - .5 * (x > edge - .5)
    elif tier == "gold":  # sloped end like a court carving knife
        end = top - .5 * (x + back)
    elif tier == "diamond":
        end = top - 1.6 * np.maximum(1 - (x + back) / 2.2, 0)
    elif tier == "netherite":  # raised corner above the spine
        end = top - 1.5 * (x > -back + 1.0)
    if tier in ("diamond", "netherite"):  # steps in the spine
        for y0, h in ((12.5, .7), (16.5, .7)) if tier == "diamond" else ((11.5, 1.0), (15.0, 1.0), (18.5, 1.0)):
            spine = spine + h * np.clip((y - y0) / 1.6, 0, 1) * (y < y0 + 1.6)
    if design == "nether":
        spine = spine + .5 + .5 * np.sin((y - GUARD) * math.tau / 3.6)
    elif design == "sculk":
        spine = spine + 1.1 * (1 - (y / 2.6) % 1)
    elif design == "vote":
        spine = spine + .9 * ((y / 2.6) % 1)
    neck = GUARD + 1.0
    mask = (y > neck) & (x > -spine) & (x < cut) & (y < end)
    if design == "end":  # split end
        mask &= ~((np.abs(x - (edge - back) / 2) < .3 + .3 * (y - top + 4)) & (y > top - 4))
    hole = np.maximum(np.abs(x - round(edge * 2 - 5.4) / 2), np.abs(y - top + 3)) < .5  # two texels wide
    if tier != "gold" and design != "end":
        mask &= ~hole
    mask |= (np.abs(x) < 1.25) & (y > GUARD - .5) & (y <= neck + .5)
    ground = mask & (x > cut - 1.3) & (y > neck)
    p.facets(mask & ~ground, x < cut)
    p.facets(ground, x < -99, edge=1.6)
    if tier in ("iron", "gold", "diamond", "netherite") or design:  # reinforced spine
        bevel.gold(mask & (x < -back + .8) & (y > neck), bevel=.4)
    line = mask & (np.abs(x - .4) < .5) & (y > neck + 1.4) & (k < {"copper": .5, "iron": .55, "gold": .6, "diamond": .62, "netherite": .7}[tier])
    if design or tier == "netherite":
        glow.plate(line, GEM, bevel=.4, base=.58, grain=0, shadow=0)
    elif tier in ("gold", "diamond"):
        trim.gold(line, bevel=.4, shadow=0)
    if tier in ("gold", "diamond", "netherite"):  # collar at the root of the blade
        trim.gold(mask & (y > neck) & (y < neck + .9), bevel=.4)
    extrude(m, p, 7.6, 8.4)
    extrude(m, bevel, 7.35, 8.65)
    extrude(m, trim, 7.4, 8.6)
    extrude(m, glow, 7.35, 8.65, 12)
    # bolster
    w = {"copper": 1.25, "iron": 1.5, "gold": 1.6, "diamond": 1.9, "netherite": 2.2}[tier]
    m.add((8 - w, 7.4, 6.9), (8 + w, 8.9, 9.1), mat="gold")
    if art.gems():
        r = {"copper": .6, "iron": .6, "gold": .7, "diamond": .85, "netherite": 1.0}[tier]
        m.add((8 - r, 8.15 - r, 6.6), (8 + r, 8.15 + r, 9.4), mat="gem", rot=art.rz(45, 8, 8.15, 8), emit=12)


def knife(root, tier, design=None):
    art.start(tier, design)
    t = KNIVES[tier]
    m = Model(f"{art.NAME}_kitchen_knife{art.suffix()}", display(t | {"top": t["top"] + 6}))
    cleaver(m, tier, design, t)
    hilt(m, tier, design, t)
    m.write(root)


def ring(root, tier, hot=False):
    """Binding ring of a heavy pickaxe: a faceted hoop with claws around a gem"""
    art.start(tier, None, hot)
    big = tier == "netherite"
    pose = lambda r, move, s: {"rotation": r, "translation": move, "scale": [s] * 3}
    m = Model(f"imperial_hot_{tier}_ring" if hot else f"{art.NAME}_binding_ring", {
        "gui": pose([12, -24, 0], [0, 0, 0], .92 if big else .95), "fixed": pose([0, 180, 0], [0, 0, 0], 1), "ground": pose([0, 0, 0], [0, 2, 0], .5),
        "thirdperson_righthand": pose([0, 0, 0], [0, 3, 1], .55), "thirdperson_lefthand": pose([0, 0, 0], [0, 3, 1], .55),
        "firstperson_righthand": pose([0, -90, 25], [1.13, 3.2, 1.13], .68), "firstperson_lefthand": pose([0, 90, -25], [1.13, 3.2, 1.13], .68)})
    hoop, rim, glow = Part(), Part(), Part()
    dx, dy = hoop.x, hoop.y - 8
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    outer, inner = (7.0, 3.7) if big else (6.6, 3.9)
    # claws grip the haft: straight ones on both tiers, netherite adds short diagonal teeth
    claw = (np.minimum(np.abs(dx), np.abs(dy)) < .75) & (r > inner - .8) & (r < outer + .9)
    tooth = big & (np.minimum(np.abs(dx - dy), np.abs(dx + dy)) < 1.2) & (r > outer - .5) & (r < outer + .9)
    body = (r < outer) & (r > inner)
    hoop.facets(body | tooth, dx - dy < 0)
    rim.gold(body & (r < inner + .75), bevel=.35)
    rim.gold(claw, bevel=.4)
    gap = np.abs(((a * 4 / math.tau) % 1) - .5) * math.tau / 4 * r
    glow.plate(body & (np.abs(r - (outer + inner) / 2 - .3) < .5) & (gap < (2.6 if big else 1.6)), GEM, bevel=.4, base=.6, grain=0, shadow=0)
    extrude(m, hoop, 7.0, 9.0)
    extrude(m, rim, 6.7, 9.3)
    extrude(m, glow, 6.85, 9.15, 12)
    # floating core, as on the old ring
    c = 1.5 if big else 1.2
    m.add((8 - c, 8 - c, 8 - c * .7), (8 + c, 8 + c, 8 + c * .7), mat="gem", rot=art.rz(45, 8, 8, 8), emit=12)
    if root:
        m.write(root)
    return m


# ------------------------------------------------------------------ tools on a haft
WOOD = "1c1008 38220f 563618 755026 95703c b8935a"
HEAD = 16.5  # height of the tool head on the haft
# span: half width of the head, thick: half height of an arm, drop: how far the tips hang down
PICKAXES = {
    "copper": dict(span=7.5, thick=1.25, drop=1.5),
    "iron": dict(span=9.0, thick=1.25, drop=1.5),
    "gold": dict(span=9.0, thick=.9, drop=2.5),
    "diamond": dict(span=10.0, thick=1.2, drop=3.2),
    "netherite": dict(span=11.5, thick=1.4, drop=3.8),
}


def haft(m, tier, design, top=HEAD):
    """Wooden or wrapped haft with grip, rings and pommel"""
    rich = tier in ("diamond", "netherite")
    low = -2.0 if rich else -1.5
    rod = Panel(1.5, top - low)
    rod.plate(rod.all(), DARK if rich else CLOTH, bevel=.5, base=.55)
    if rich:
        for y in np.arange(1.2, top - 6.5, 2.5):
            rod.gold(rod.line([(-.2, y + .4), (1.7, y - .4)], .5), bevel=.3)
    m.add((7.25, low, 7.25), (8.75, top, 8.75), paint={k: rod for k in ("north", "south", "east", "west")}, skip=("up",))
    grip = Panel(2, 5)
    grip.plate(grip.all(), DARK, bevel=.5, base=.55)
    for y in np.arange(.8, 5, 1.4):
        grip.plate(grip.line([(-.2, y + .3), (2.2, y - .3)], .5), DARK, bevel=.3, base=.85, shadow=0)
    m.add((7, .5, 7), (9, 5.5, 9), paint={k: grip for k in ("north", "south", "east", "west")})
    if tier != "copper":
        for y in (0, 5.5):
            m.add((6.8, y, 6.8), (9.2, y + .5, 9.2), mat="gold")
        m.add((6.8, low - .5, 6.8), (9.2, low + .8, 9.2), mat="gold")
    if rich:
        m.add((7.25, low - 1.1, 7.25), (8.75, low - .5, 8.75), mat="gem", emit=8)


def crown(m, tier, design, trim, tips):
    """Spike or the ornament of the design on top of the head"""
    spike = {"iron": 0, "diamond": 4.0, "netherite": 5.0}.get(tier, 0)
    base = HEAD + 1.6
    if design == "end":
        trim.gold(trim.stroke([(1.0, base), (2.4, base + 1.0), (2.6, base + 2.4)], .9), bevel=.35)
        tips.plate(tips.both((2.1, base + 2.6), (3.1, base + 2.6), (2.6, base + 3.8)), GEM, bevel=.4, base=.6, grain=0, shadow=0)
    elif design == "sculk":
        trim.gold(trim.stroke([(1.0, base - .2), (2.6, base + .8), (2.6, base + 2.6)], .8) | trim.stroke([(2.4, base + .8), (4.0, base + 1.4)], .8), bevel=.35)
        tips.plate(tips.both((2.1, base + 2.8), (3.1, base + 2.8), (3.1, base + 3.8), (2.1, base + 3.8)) | tips.both((4.0, base + 1), (5, base + 1), (5, base + 2), (4, base + 2)), GEM, bevel=.4, base=.6, grain=0, shadow=0)
    elif design == "nether":
        tips.plate(tips.both((0, base), (1.2, base), (.9, base + 1.6), (.3, base + 2.4), (0, base + 3.6)), GEM, bevel=.6, base=.55, grain=0, shadow=0)
    elif design == "vote":
        for x1, y1 in ((3.4, 1.0), (2.4, 2.4)):
            trim.gold(trim.stroke([(.6, base - .4), (x1, base + y1)], .8), bevel=.35)
    if spike and design != "nether":
        s = Part(28)
        s.facets((s.y > HEAD) & (s.y < base + spike) & (np.abs(s.x) < .25 + .9 * np.clip((base + spike - s.y) / spike, 0, 1)), s.x < 0)
        extrude(m, s, 7.4, 8.6)


def socket(m, tier, design):
    """Block around the haft with the gem"""
    w = {"copper": 1.4, "iron": 1.6, "gold": 1.6, "diamond": 1.8, "netherite": 2.0}[tier]
    m.add((8 - w, HEAD - 1.5, 6.6), (8 + w, HEAD + 1.7, 9.4), mat="netherite" if tier == "copper" and not design else "gold")
    if art.gems():
        r = {"copper": .7, "iron": .7, "gold": .8, "diamond": 1.0, "netherite": 1.2}[tier]
        m.add((8 - r, HEAD + .1 - r, 6.2), (8 + r, HEAD + .1 + r, 9.8), mat="gem", rot=art.rz(45, 8, HEAD + .1, 8), emit=12)


def pick_head(m, tier, design, t):
    p, core, trim, glow, tips = (Part(28) for _ in range(5))
    x, y, a = p.x, p.y, np.abs(p.x)
    span, rich = t["span"], tier in ("diamond", "netherite")
    k = np.clip(a / span, 0, 1)
    middle = HEAD + .3 - t["drop"] * np.clip((k - .25) / .75, 0, 1) ** 1.25  # flat at the haft, then bending down
    up = down = t["thick"] * np.clip((1 - k) * 2.2, .25, 1)
    if tier in ("copper", "iron"):  # plain forged arms: even steps and full texels, so they look straight
        middle = HEAD + .25 - np.round(t["drop"] * np.clip((k - .4) / .6, 0, 1) * 2) / 2
        up = np.where(k > .92, .25, np.where(k > .7, .75, t["thick"]))
        down = np.where(k > .92, .75, t["thick"]) if tier == "iron" else np.where(k > .85, .75, t["thick"])
    if design == "nether":
        middle = middle + .45 * np.sin(a * math.tau / 4.5) * np.clip(k * 3, 0, 1)
        for x0, h in ((.38, 2.0), (.62, 1.5)):  # flames on the back
            up = up + h * np.clip(1 - np.abs(a - x0 * span) / .9, 0, 1)
    elif design == "sculk":
        down = down + .9 * ((a / 2.4) % 1) * (k < .85)
    elif design == "vote":  # feathers, longest at the haft
        down = down + 1.5 * (1 - k) * (1 - (a / 2.5) % 1) * (k > .12)
    elif rich and not design:
        down = down + 1.4 * np.clip(1 - np.abs(a - .55 * span) / 1.0, 0, 1) * (a < .55 * span + .1)
    if design == "end":  # thick enough that both prongs of the fork survive
        up, down = np.maximum(up, 1.15), np.maximum(down, 1.15)
    mask = (y < middle + up) & (y > middle - down) & (a < span)
    if t.get("hammer"):  # the right arm is a hammer
        mask &= x < .5
    if design == "end":
        mask &= ~((np.abs(y - middle) < .3) & (k > .74))
    p.facets(mask, y > middle, .35 if tier in ("copper", "iron") else 1.0)
    inner = mask & (np.abs(y - middle) < t["thick"] * .6) & (k < .6)
    core.facets(inner, y > middle, .0 if tier in ("copper", "iron") else 1.0)
    reach = {"copper": .4, "iron": .45, "gold": .5, "diamond": .6, "netherite": .7}[tier]
    line = mask & (np.abs(y - middle) < .3) & (k < reach)
    if design or tier == "netherite":
        glow.plate(line, GEM, bevel=.4, base=.6, grain=0, shadow=0)
    if not design:
        for b in {"gold": (.45,), "diamond": (.42,), "netherite": (.36, .74)}.get(tier, ()):  # bands around the arms
            trim.gold(mask & (np.abs(a - b * span) < .55), bevel=.4)
        if tier == "gold":  # silver tips
            trim.gold(mask & (k > .86), bevel=.4)
    crown(m, tier, design, trim, tips)
    more = .5 if t.get("hammer") else 0  # the heavy one is thicker, too
    extrude(m, p, 7.4 - more, 8.6 + more)
    extrude(m, core, 7.1 - more, 8.9 + more)
    extrude(m, glow, 6.95 - more, 9.05 + more, 12)
    extrude(m, trim, 7.0 - more, 9.0 + more)
    extrude(m, tips, 7.35, 8.65, 12)
    socket(m, tier, design)


def tool_display(size):
    """Hand poses of the old tools; size only changes the icon"""
    hand = lambda r, move, s: {"rotation": r, "translation": move, "scale": [s] * 3}
    away = -round(size * 1.8, 2)
    return {
        "gui": hand([20, -28, -45], [away, away, 0], size), "fixed": hand([0, 0, -45], [away, away, 0], size), "ground": hand([0, 0, -45], [0, 2.8, 0], .52),
        "thirdperson_righthand": hand([0, -90, 15], [0, 3.2, .9], .78), "thirdperson_lefthand": hand([0, 90, -15], [0, 3.2, .9], .78),
        "firstperson_righthand": hand([0, -90, -15], [1.13, 2.6, 1.13], .64), "firstperson_lefthand": hand([0, 90, 15], [1.13, 2.6, 1.13], .64)}


def leaf_head(m, tier, design, t, neck, width):
    """Flat head on the end of the haft (shovel, spear); width(tier, k, half) gives the outline from neck to tip"""
    p, core, trim, glow = (Part() for _ in range(4))
    y, a, h = p.y, np.abs(p.x), t["half"]
    k = np.clip((y - neck) / (t["top"] - neck), 0, 1)
    w = width(tier, k, h)
    if design == "nether":
        w = np.maximum(w + .5 * np.sin((y - neck) * math.tau / 3) * (k < .9), .6 * (k < .97))
    elif design == "sculk":
        w = w + .8 * ((y / 2.4) % 1) * (k < .8)
    elif design == "vote":
        w = w + .9 * (1 - (y / 2.0) % 1) * (k < .45)
    fork = design == "end" and neck == SPEAR
    if fork:  # two long prongs, a narrow tip would vanish between them
        h = max(h, 2.0) + .25
        w = h * (.8 + .35 * np.sin(math.pi * np.clip(k * 1.1, 0, 1)))
    mask = (y > neck) & (y < t["top"]) & (a < w)
    if fork:
        mask &= ~((a < .5 + (w - .9) * np.clip((k - .4) / .6, 0, 1) ** 1.3) & (k > .4))
    elif design == "end":
        mask &= ~((a < .3 + .6 * np.clip((k - .7) / .3, 0, 1)) & (k > .7))
    p.facets(mask, p.x < 0)
    rib = mask & (a < 1) & (k < .62)
    core.facets(rib, p.x < 0)
    line = mask & (a < .5) & (k < {"copper": .3, "iron": .4, "gold": .5, "diamond": .55, "netherite": .6}[tier])
    if design or tier == "netherite":
        glow.plate(line, GEM, bevel=.4, base=.6, grain=0, shadow=0)
    elif tier in ("gold", "diamond"):
        trim.gold(line, bevel=.4, shadow=0)
    if not design and tier in ("gold", "netherite"):  # metal rim along the lower half
        d = distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1] / N
        trim.gold(mask & (d < .5) & (k < .5), bevel=.3, shadow=0)
    extrude(m, p, 7.5, 8.5)
    extrude(m, core, 7.2, 8.8)
    extrude(m, trim, 7.1, 8.9)
    extrude(m, glow, 7.05, 8.95, 12)
    collar = design or tier not in ("copper", "iron")
    c = 1.0 if collar else 1.2
    m.add((8 - c, neck - 1.7, 8 - c), (8 + c, neck + .6, 8 + c), mat="netherite" if tier == "copper" and not design else "gold")
    if collar:  # small sword guard
        n = len(m.elements)
        guard(m, tier, design, {"guard": max(3.0, t["half"]), "bar": .8})
        for e in m.elements[n:]:
            for v in (e["from"], e["to"], *([e["rotation"]["origin"]] if "rotation" in e else [])):
                v[1] += neck - 8.6


def shovel_width(tier, k, h):
    if tier == "copper":  # small rounded spade
        return h * np.minimum(1, np.sqrt((1 - k) * 3))
    if tier == "iron":  # square shoulders, pointed
        return h * np.minimum(1, ((1 - k) * 2.4)) ** .7
    if tier == "gold":  # slender leaf
        return h * np.sin(math.pi * np.clip(k * .84 + .14, 0, 1)) ** .7
    if tier == "diamond":  # cut like a crystal
        return h * np.minimum(.6 + k * 1.2, .25 + (1 - k) * 1.7).clip(0, 1)
    # broad with barbs on the shoulders
    return h * np.minimum(1, (1 - k) * 2.4) ** .7 + 1.0 * np.clip(1 - k / .2, 0, 1) * (k < .2)


def spear_width(tier, k, h):
    if tier == "copper":  # small leaf
        return h * np.sin(math.pi * np.clip(k * .85 + .13, 0, 1)) ** .8
    if tier == "iron":  # plain triangle
        return h * np.minimum(1, (1 - k) * 1.5) ** .9
    if tier == "gold":  # long and slender
        return h * np.minimum(.6 + k * 2, (1 - k) * 1.35 + .1).clip(0, 1)
    if tier == "diamond":  # crystal with a waist
        return h * np.minimum(1, .15 + (1 - k) * 1.5) - .9 * np.clip(1 - np.abs(k - .22) / .12, 0, 1)
    # partisan with two side blades
    return h * np.minimum(1, .1 + (1 - k) * 1.4) + 1.5 * np.clip(1 - np.abs(k - .3) / .1, 0, 1) * (k < .3)


def shovel_head(m, tier, design, t):
    leaf_head(m, tier, design, t, NECK, shovel_width)


def axe_head(m, tier, design, t):
    p, core, trim, glow, tips = (Part(28) for _ in range(5))
    y, mid = p.y, HEAD + .1
    out = np.zeros(p.shape, bool)
    inlay = np.zeros(p.shape, bool)
    big = t
    for side in (1, -1) if tier == "netherite" else (1,):
        x = p.x * side
        t = big if side == 1 else dict(reach=5.5, neck=.7, up=2.8, down=3.4, bow=1.6)  # small second blade
        u = np.clip(x / t["reach"], 0, 1)
        up, down = (t["neck"] + (v - t["neck"]) * u ** (2 if tier == "iron" else 1.3) for v in (t["up"], t["down"]))
        off = np.where(y > mid, (y - mid) / t["up"], (mid - y) / t["down"])
        edge = t["reach"] - t["bow"] * off ** 2
        if design == "nether":
            edge = edge + .5 * np.sin((y - mid) * math.tau / 3.2)
        elif design == "sculk":
            edge = edge + .9 * ((y / 2.2) % 1) - .3
        elif design == "end":  # split edge
            edge = np.where(np.abs(y - mid) < .5, edge - 1.5, edge)
        elif design == "vote":  # feathered beard
            down = down + 1.2 * (1 - (x / 2.0) % 1) * (u > .25)
        blade_ = (x > 0) & (x < edge) & (y < mid + up) & (y > mid - down)
        out |= blade_
        inlay |= (side == 1) & blade_ & (np.abs(x - edge + 2.0) < .35) & (off < .62)
    t = big
    if tier in ("iron", "gold", "diamond"):  # poll or back spike
        back = -p.x
        if tier == "iron":
            out |= (back > 0) & (back < 3) & (np.abs(y - mid) < 1.1)
        else:
            length = 4.5 if tier == "gold" else 5.5
            out |= (back > 0) & (back < length) & (np.abs(y - mid + .05 * np.maximum(back, 0) ** 1.6) < 1.2 * (1 - back / length) + .2)
    p.facets(out, y > mid)
    core.facets(out & (np.abs(p.x) < t["reach"] * .5) & ((p.x > -2.2) | (tier != "netherite")) & (np.abs(y - mid) < t["neck"]), y > mid)
    if design or tier == "netherite":
        glow.plate(inlay, GEM, bevel=.4, base=.6, grain=0, shadow=0)
    elif tier in ("gold", "diamond"):
        trim.gold(inlay, bevel=.4, shadow=0)
    if tier == "netherite" and not design:
        trim.gold(out & (np.abs(p.x - 2.8) < .5), bevel=.4)
    crown(m, tier, design, trim, tips)
    extrude(m, p, 7.5, 8.5)
    extrude(m, core, 7.1, 8.9)
    extrude(m, glow, 7.25, 8.75, 12)
    extrude(m, trim, 7.0, 9.0)
    extrude(m, tips, 7.35, 8.65, 12)
    socket(m, tier, design)


def heavy_head(m, tier, design, t):
    """Pick on one side, hammer on the other"""
    pick_head(m, tier, design, t)
    h, w, y = t["hammer"], t["thick"], HEAD + .1
    d, end = h * .85, 8 - 3.0 - h * 1.7  # half depth and outer end of the hammer; x runs mirrored: low x is right
    m.add((5.0, y - w, 8 - w), (7, y + w, 8 + w))
    m.add((5.6, y - 2.1, 5.8), (10.4, y + 2.3, 10.2), mat="gold")  # stronger socket
    r = 1.3 if tier == "diamond" else 1.6
    m.add((8 - r, y - r, 5.4), (8 + r, y + r, 10.6), mat="gem", rot=art.rz(45, 8, y, 8), emit=12)
    m.add((end, y - h, 8 - d), (5.0, y + h, 8 + d), trim=.5)
    m.add((end - .8, y - h + .6, 8.6 - d), (end, y + h - .6, 7.4 + d))  # striking face
    for x in (end + .5, 3.7):
        m.add((x, y - h - .3, 7.7 - d), (x + .9, y + h + .3, 8.3 + d), mat="gold")
    m.add((end + 1.9, y - .7, 7.7 - d), (3.2, y + .7, 8.3 + d), mat="gem", emit=12)
    if design == "end":
        m.add((end - 1.8, y - .9, 7.1), (end - .8, y + .9, 8.9), mat="gem", emit=12)
    elif design == "nether":
        for i, k in enumerate((1.6, 2.8, 2.0)):
            m.add((end + 1.4 + i, y + h, 7.4), (end + 2.3 + i, y + h + k, 8.6), mat="gem", emit=14)
    elif design == "sculk":
        for a in (y - h + .7, y + h - 1.8):
            for z in (8.8 - d, 6.1 + d):
                m.add((end - 1.6, a, z), (end - .8, a + 1.1, z + 1.1), mat="gem", emit=12)
    elif design == "vote":
        m.add((end - 1.2, y - 1.4, 6.6), (end - .8, y + 1.4, 9.4), mat="gem", emit=12)


def hoe_head(m, tier, design, t):
    """Copper, iron and gold: hoe blade on a short arm. Diamond and netherite: scythe"""
    p, core, trim, glow, tips = (Part(28) for _ in range(5))
    x, y, mid, reach, drop = p.x, p.y, HEAD + .1, t["reach"], t["drop"]
    u = np.clip(x / reach, 0, 1)
    if tier in ("copper", "iron", "gold"):
        left, low = reach - t["wide"], mid - drop
        if design == "nether":
            left = left + .4 * np.sin((mid - y) * math.tau / 2.5)
        elif design == "sculk":
            left = left - .7 * ((y / 1.6) % 1)
        elif design == "vote":
            low = low + .5 * np.floor((reach - x).clip(0, 3) / .7)
        mask = (x > 0) & (x < reach) & (np.abs(y - mid) < .8)
        mask |= (x > left) & (x < reach) & (y < mid + .8) & (y > low)
        mask |= (x > left - 1) & (x < reach) & (y < mid) & (y > mid - .8 - 1.0 * (x - left + 1))
        if design == "end":
            mask &= ~((np.abs(x - reach + t["wide"] / 2) < .3) & (y < mid - drop + 1.6))
        line = mask & (np.abs(x - reach + t["wide"] / 2) < .3) & (y < mid + .3) & (y > mid - drop + 2.0)
        lit = x > reach - t["wide"] / 2
        if tier == "gold" and not design:
            trim.gold(mask & (y < mid - drop + .8), bevel=.3)
    else:
        middle = mid + .3 - drop * u ** 1.9
        up, down = (t["thick"] * f * (1 - u) ** .6 for f in (.9, 1.1))
        if design == "nether":
            down = down + .5 + .5 * np.sin(x * math.tau / 3)
        elif design == "sculk":
            down = down + .9 * ((x / 2.0) % 1) * (u < .85)
        elif design == "vote":
            down = down + 1.3 * (1 - (x / 2.2) % 1) * (u < .7)
        elif design == "end":
            up, down = np.maximum(up, 1.15), np.maximum(down, 1.15)
        mask = (x > 0) & (x < reach) & (y < middle + up) & (y > middle - down)
        if design == "end":
            mask &= ~((np.abs(y - middle) < .3) & (u > .7))
        line = mask & (np.abs(y - middle) < .3) & (u < .65)
        lit = y > middle
        if not design:
            trim.gold(mask & (np.abs(x - reach * .34) < .5), bevel=.4)
        core.facets(mask & (np.abs(y - middle) < .7) & (u < .5), lit)
    if tier != "copper":  # counterweight
        back = {"iron": 2.5, "gold": 3.0, "diamond": 3.5, "netherite": 4.5}[tier]
        mask |= (x < 0) & (-x < back) & (np.abs(y - mid) < np.where(-x > back - 1, .5, .9))
    p.facets(mask, lit, .5 if tier in ("copper", "iron") else 1.0)
    if design or tier == "netherite":
        glow.plate(line, GEM, bevel=.4, base=.6, grain=0, shadow=0)
    elif tier == "diamond":
        trim.gold(line, bevel=.4, shadow=0)
    crown(m, tier, design, trim, tips)
    extrude(m, p, 7.4, 8.6)
    extrude(m, core, 7.1, 8.9)
    extrude(m, glow, 6.95, 9.05, 12)
    extrude(m, trim, 7.0, 9.0)
    extrude(m, tips, 7.35, 8.65, 12)
    socket(m, tier, design)


def spear_haft(m, tier, design, low):
    rich = tier in ("diamond", "netherite")
    rod = Panel(1.5, SPEAR - low)
    rod.plate(rod.all(), DARK if rich else CLOTH, bevel=.5, base=.55)
    if rich:
        for y in np.arange(1.5, SPEAR - low - .5, 3):
            rod.gold(rod.line([(-.2, y + .4), (1.7, y - .4)], .5), bevel=.3)
    m.add((7.25, low, 7.25), (8.75, SPEAR, 8.75), paint={k: rod for k in ("north", "south", "east", "west")}, skip=("up",))
    grip = Panel(2, 6)
    grip.plate(grip.all(), DARK, bevel=.5, base=.55)
    for y in np.arange(.8, 6, 1.4):
        grip.plate(grip.line([(-.2, y + .3), (2.2, y - .3)], .5), DARK, bevel=.3, base=.85, shadow=0)
    m.add((7, 3, 7), (9, 9, 9), paint={k: grip for k in ("north", "south", "east", "west")})
    if tier != "copper":
        for y in (2.5, 9):
            m.add((6.8, y, 6.8), (9.2, y + .5, 9.2), mat="gold")
        m.add((6.9, low - .5, 6.9), (9.1, low + 1, 9.1), mat="gold")
    if rich:
        m.add((7.25, low - 1.7, 7.25), (8.75, low - .5, 8.75), mat="gem", emit=8)


def tilt(m):
    """Vanilla holds spears by a diagonal model, so everything turns 45 degrees around the middle"""
    for e in m.elements:
        own = e.get("rotation")
        if own:  # a rhombus on the haft: turned once more it is an upright square, only its place moves
            assert own["axis"] == "z" and abs(own["angle"]) == 45
            cx, cy = own["origin"][0] - 8, own["origin"][1] - 8
            q = math.sqrt(.5)
            for i, d in enumerate((8 + (cx - cy) * q - own["origin"][0], 8 + (cx + cy) * q - own["origin"][1])):
                e["from"][i], e["to"][i] = round(e["from"][i] + d, 3), round(e["to"][i] + d, 3)
            del e["rotation"]
        else:
            e["rotation"] = art.rz(45, 8, 8, 8)


def spear_display():
    """Hand poses of the old spears"""
    s = .74
    pose = lambda r, move, f: {"rotation": r, "translation": move, "scale": [round(s * f, 3)] * 3}
    return {
        "firstperson_righthand": pose([-20, 90, -35], [3.13, 2, .13], 1), "firstperson_lefthand": pose([-20, -90, 35], [3.13, 2, .13], 1),
        "thirdperson_righthand": pose([5, 270, -40], [0, 2, 2], 1.25), "thirdperson_lefthand": pose([5, -270, 40], [0, 2, 2], 1.25),
        "ground": pose([0, 0, 0], [0, 2, 0], .37), "fixed": pose([0, 180, 0], [0, 0, 0], .735), "gui": pose([0, 0, -90], [.12, .12, 0], .65)}


SPEAR = 20.0  # the spear head starts here
SPEARS = {
    "copper": dict(top=25.5, half=1.5, low=-8.0),
    "iron": dict(top=27.0, half=2.0, low=-9.5),
    "gold": dict(top=29.0, half=1.6, low=-10.5),
    "diamond": dict(top=30.0, half=2.4, low=-11.5),
    "netherite": dict(top=31.5, half=2.5, low=-12.5),
}
HEAVY = {
    "diamond": dict(span=11.0, thick=2.0, drop=3.6, hammer=3.3),
    "netherite": dict(span=13.0, thick=2.4, drop=4.6, hammer=3.9),
}
HOES = {
    "copper": dict(reach=5.5, wide=1.5, drop=3.0),
    "iron": dict(reach=6.5, wide=2.0, drop=4.0),
    "gold": dict(reach=7.5, wide=2.0, drop=5.0),
    "diamond": dict(reach=10.0, thick=1.4, drop=5.0),
    "netherite": dict(reach=12.5, thick=1.6, drop=6.5),
}
NECK = 15.0  # the shovel blade starts here
SHOVELS = {
    "copper": dict(top=20.5, half=3.0),
    "iron": dict(top=22.5, half=3.5),
    "gold": dict(top=23.5, half=3.5),
    "diamond": dict(top=24.5, half=4.0),
    "netherite": dict(top=25.5, half=4.5),
}
# reach: haft to cutting edge, neck: half height at the haft, up and down: height of the edge, bow: how round it is
AXES = {
    "copper": dict(reach=5.5, neck=1.2, up=1.8, down=2.8, bow=.4),
    "iron": dict(reach=6.0, neck=1.3, up=2.0, down=4.8, bow=.8),
    "gold": dict(reach=6.5, neck=1.0, up=4.0, down=4.4, bow=2.2),
    "diamond": dict(reach=7.5, neck=1.3, up=4.2, down=5.8, bow=2.6),
    "netherite": dict(reach=8.5, neck=1.3, up=5.0, down=6.2, bow=3.2),
}


def pickaxe(root, tier, design=None):
    tool(root, "pickaxe", pick_head, PICKAXES, tier, design)


def shovel(root, tier, design=None):
    tool(root, "shovel", shovel_head, SHOVELS, tier, design, NECK)


def axe(root, tier, design=None):
    tool(root, "axe", axe_head, AXES, tier, design)


def hoe(root, tier, design=None):
    tool(root, "hoe", hoe_head, HOES, tier, design)


def heavy_pickaxe(root, tier, design=None):
    if tier in HEAVY:
        tool(root, "pickaxe", heavy_head, HEAVY, tier, design, name="imperial_heavy")


def spear(root, tier, design=None):
    art.start(tier, design)
    CLOTH.use(WOOD)
    t = SPEARS[tier]
    m = Model(f"{art.NAME}_spear{art.suffix()}", spear_display())
    spear_haft(m, tier, design, t["low"])
    leaf_head(m, tier, design, t, SPEAR, spear_width)
    tilt(m)
    m.write(root)
    path = f"{root}/items/{m.name}.json"
    with open(path) as f:
        item = json.load(f)
    art.dump(path, item | {"swap_animation_scale": 1.95})  # as vanilla


def tool(root, kind, head, sizes, tier, design, top=HEAD, name="imperial"):
    art.start(tier, design)
    CLOTH.use(WOOD)
    m = Model(f"{name}_{tier}_{kind}{art.suffix()}", tool_display({"copper": .8, "iron": .76, "gold": .75}.get(tier, .66 if head is heavy_head else .72)))
    haft(m, tier, design, top)
    head(m, tier, design, sizes[tier])
    m.write(root)


# ------------------------------------------------------------------ heads and plates between casting and assembly
def part_display(m, tilt=-35):
    """Old poses of the cast parts, but centred on the part: the stations show the fixed pose"""
    ends = np.array([(x, y, z) for e in m.elements for x in (e["from"][0], e["to"][0]) for y in (e["from"][1], e["to"][1]) for z in (e["from"][2], e["to"][2])], float) - 8

    def fit(rotation, room, limit):
        a, b, c = np.radians(rotation)
        turn = (np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
                @ np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
                @ np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]))
        seen = ends @ turn.T
        low, high = seen.min(0), seen.max(0)
        s = min(limit, room / max(high[:2] - low[:2]))
        return {"rotation": rotation, "translation": [round(-v * s, 2) for v in (low + high) / 2], "scale": [round(s, 3)] * 3}
    return {"gui": fit([20, -28, tilt], 15.5, 1.3), "fixed": fit([0, 0, -35], 19, .88), "ground": {"rotation": [0, 0, 0], "translation": [0, 1, 0], "scale": [.52] * 3},
            "thirdperson_righthand": {"rotation": [45, -45, 0], "translation": [0, -2, 0], "scale": [.58] * 3}, "firstperson_righthand": {"rotation": [0, -45, 0], "translation": [0, -2.5, 0], "scale": [.52] * 3}}


def tool_head(root, kind, tier, hot):
    """The finished tool without its haft or grip"""
    make = {"sword": lambda m: (blade(m, tier, None, TIERS[tier]), guard(m, tier, None, TIERS[tier])),
            "spear": lambda m: leaf_head(m, tier, None, SPEARS[tier], SPEAR, spear_width), "knife": lambda m: cleaver(m, tier, None, KNIVES[tier]),
            "pickaxe": lambda m: pick_head(m, tier, None, PICKAXES[tier]), "heavy_pickaxe": lambda m: heavy_head(m, tier, None, HEAVY[tier]),
            "shovel": lambda m: shovel_head(m, tier, None, SHOVELS[tier]), "axe": lambda m: axe_head(m, tier, None, AXES[tier]), "hoe": lambda m: hoe_head(m, tier, None, HOES[tier])}[kind]
    if kind == "heavy_pickaxe" and tier not in HEAVY or kind == "knife" and tier == "copper":
        return
    art.start(tier, None, hot)
    if not hot:
        CLOTH.use(WOOD)
    m = Model(f"imperial_{'hot_' * hot}{tier}_{kind}_head", None)
    make(m)
    m.display = part_display(m)
    if root:
        m.write(root)
    return m


def armor_plate(root, kind, tier, hot):
    """Bare forged plate, richer with the tier but without the gems of the finished piece"""
    art.start(tier, None, hot)
    rich, top = tier in ("gold", "diamond", "netherite"), tier == "netherite"
    p, raised, trim = Part(), Part(), Part()
    base, bosses, bands, spikes = {
        "helmet": (
            p.both((0, 14.5), (3.2, 13.8), (5.4, 11.6), (6.2, 8.5), (6.2, 3), (3.6, 2), (3.2, 7), (0, 7)),
            p.both((1.4, 13.2), (3, 12.6), (4.6, 11), (5.2, 9.2), (1.4, 9.2)),
            p.both((0, 15.2), (.75, 15.2), (.75, 6), (0, 6)) | p.both((0, 8.6), (6.4, 8.2), (6.4, 7.2), (0, 7.4)),
            [(5.8, 9.5), (7.4, 12), (7.2, 15)] if top else [(5.8, 9.5), (7.2, 12.2)]),
        "chestplate": (
            p.both((0, 11.8), (1.8, 12.4), (2.8, 14.5), (7.4, 14), (7.8, 9.5), (5, 9), (4.8, 2.5), (3, 1.2), (0, 1)),
            p.both((.6, 11), (2.6, 12), (4.4, 12), (4.4, 7.6), (.6, 6.6)) | p.both((5, 14), (7.4, 13.6), (7.5, 10.2), (5.2, 10.2)),
            p.both((0, 5.6), (4.8, 6), (4.8, 5.1), (0, 4.7)) | p.both((0, 3.4), (4.7, 3.8), (4.7, 2.9), (0, 2.5)),
            None),
        "leggings": (
            p.both((0, 14.5), (5.2, 14.5), (5.8, 11), (5.4, 1.5), (1.2, 1.5), (.7, 9), (0, 9)),
            p.both((1.6, 11), (4.6, 11), (4.6, 8), (1.6, 8)) | p.both((1.9, 6.4), (4.7, 6.4), (4.4, 2.4), (2.2, 2.4)),
            p.both((0, 14.5), (5.3, 14.5), (5.5, 12.4), (0, 12.4)) | p.both((1.1, 7.7), (5.4, 7.7), (5.4, 6.8), (1.1, 6.8)),
            None),
        "boots": (
            p.both((1.2, 13.5), (5, 13.5), (5, 1.5), (1.2, 1.5)),
            p.both((2, 11), (4.2, 11), (4.2, 5.6), (2, 5.6)) | p.both((2, 4.6), (4.2, 4.6), (4.2, 2.6), (2, 2.6)),
            p.both((.9, 13.8), (5.4, 13.8), (5.4, 12.2), (.9, 12.2)) | p.both((.9, 2.2), (5.4, 2.2), (5.4, 1.2), (.9, 1.2)),
            None),
    }[kind]
    if rich:
        p.trimmed(base, .5)
    else:
        p.plate(base, bevel=.8)
    raised.plate(bosses, bevel=.9, base=.52)
    if tier != "copper":
        trim.gold(bands, bevel=.4)
    if spikes and tier in ("diamond", "netherite"):  # only the helmet: the worn armor has nothing that sticks out
        trim.gold(trim.stroke(spikes, 1.0 if top else .8), bevel=.4)
    m = Model(f"imperial_{'hot_' * hot}{tier}_{kind}_plate", None)
    extrude(m, p, 7.3, 8.7)
    extrude(m, raised, 6.9, 9.1)
    extrude(m, trim, 6.6, 9.4)
    m.display = part_display(m) | {"fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]}}
    m.display["gui"] = {"rotation": [12, -24, 0], "translation": [0, 0, 0], "scale": [.95, .95, .95]}
    if root:
        m.write(root)
    return m


FLAT = {"gui": {"rotation": [12, -24, 0], "translation": [0, 0, 0], "scale": [.95] * 3}, "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [1] * 3},
        "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [.5] * 3}, "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 3, 1], "scale": [.55] * 3},
        "firstperson_righthand": {"rotation": [0, -90, 25], "translation": [1.13, 3.2, 1.13], "scale": [.68] * 3}}
TOOL_KINDS = ("sword", "spear", "pickaxe", "heavy_pickaxe", "shovel", "axe", "hoe", "knife")
PLATE_KINDS = ("helmet", "chestplate", "leggings", "boots")
SPRITES = {"rod": "hot_iron_rod_head", "wok": "hot_iron_wok_head", "stockpot": "hot_iron_stockpot_head", "star_core": "heated_star_core"}  # their molds follow the first sprites
ITEMS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../KaleidoscopeSmithing/resourcepack/custom/assets/kaleidoscope_smithing/textures/item")


def outline(kind, tier, room, whole=False):
    """Silhouette of a part, fitted into the casting mold. Mold and blank share it, so the metal fills the imprint. whole adds the haft"""
    p = Part()
    if kind in SPRITES:
        alpha = np.array(Image.open(f"{ITEMS}/{SPRITES[kind]}.png").convert("RGBA"))[..., 3] > 0
        quads = [np.array([(c, 16 - r), (c + 1, 16 - r), (c + 1, 15 - r), (c, 15 - r)], float) - 8 for r, c in np.argwhere(alpha)]
    else:
        m = ring(None, tier) if kind == "ring" else armor_plate(None, kind, tier, False) if kind in PLATE_KINDS else tool_head(None, kind, tier, False)
        quads = []
        for e in m.elements[:-1] if kind == "ring" else m.elements:  # without the core of the ring
            (x0, y0, _), (x1, y1, _) = e["from"], e["to"]
            q = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
            if "rotation" in e:
                a, o = math.radians(e["rotation"]["angle"]), np.array(e["rotation"]["origin"][:2], float)
                q = (q - o) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + o
            quads.append(q - 8)
        if whole:
            low, top = (1, 9) if kind == "sword" else (0, SPEAR) if kind == "spear" else (2, HEAD)
            quads.append(np.array([(7, low), (9, low), (9, top), (7, top)], float) - 8)
        if kind in TOOL_KINDS:  # diagonal, tip up right
            h = math.sqrt(.5)
            quads = [q @ np.array([[h, -h], [h, h]]) for q in quads]
    points = np.concatenate(quads)
    low, high = points.min(0), points.max(0)
    size, mid = min(1.25, room / max(high - low)), (low + high) / 2
    mask = np.zeros(p.shape, bool)
    for q in quads:
        mask |= p.shape_of(*[(-x, y + 8) for x, y in (q - mid) * size])
    # molten metal closes small gaps and rounds the corners
    grown = distance_transform_edt(~mask) / N < .45
    return distance_transform_edt(grown) / N > .3


def blank(root, kind, tier):
    if kind in ("heavy_pickaxe", "ring") and tier not in HEAVY or kind == "knife" and tier == "copper":
        return
    mask = outline(kind, tier, 11.5)
    art.start(tier, None, True)
    p, core = Part(), Part()
    p.plate(mask, bevel=.9, base=.5)
    slag = gaussian_filter(art.RNG.normal(size=p.shape), .45 * N)
    p.plate(mask & (slag > 1.35 * slag.std()), DARK, bevel=.4, base=.3, shadow=0)  # cooling crust
    core.plate(distance_transform_edt(mask) / N > .8, GOLD, bevel=1.2, base=.5, grain=.06, shadow=0)  # still liquid inside
    m = Model("imperial_heated_star_core" if kind == "star_core" else f"imperial_heated_{tier}_{kind}_blank", FLAT)
    extrude(m, p, 7.1, 8.9)
    extrude(m, core, 6.8, 9.2)
    m.write(root)


def mold(root, kind, clay):
    mask = outline(kind, "diamond" if kind in ("heavy_pickaxe", "ring") else "iron", 11.5)
    art.start("copper", None)
    NETHERITE.use("2b3140 4a5264 6b7488 8791a3 a0a9b8 b9c0cc d9dee5" if clay else "240d07 451a0f 672b1b 86402d a0563f ba745a dba287")
    DARK.use("1c212c 333a49 4c5466 636c80 7a8497 949db0" if clay else "160704 2c0f08 451a10 5c2719 743626 8d4a37")
    GOLD.use("15161a 2c2e34 484b53 666a73 868b94 abb0b8 d5d9de")
    p, floor, metal = Part(), Part(), Part()
    slab = p.both((0, 1), (6.4, 1), (7, 1.6), (7, 14.4), (6.4, 15), (0, 15))
    floor.plate(mask, DARK, bevel=.8, base=.42, shadow=0)
    p.plate(slab & ~mask, bevel=.7, base=.52)
    # imprint on both sides, so it never matters which one lies up
    m = Model(f"imperial_{'clay_' * clay}{kind}_mold", FLAT)
    extrude(m, floor, 7.6, 8.4)
    extrude(m, p, 7.0, 9.0)
    if not clay:  # iron corners hold the fired mold
        for y0, y1 in ((.8, 3.2), (12.8, 15.2)):
            m.add((.8, y0, 6.75), (2.0, y1, 9.25), mat="gold", mirror=True)
            m.add((2.0, y0 if y0 < 8 else y1 - 1.2, 6.75), (3.2, y0 + 1.2 if y0 < 8 else y1, 9.25), mat="gold", mirror=True)
    m.write(root)


# ------------------------------------------------------------------ books and handles
LEATHER = {"end": "1c0f24 34203f 523561 735087 9670a8 bb98c8", "nether": "1e0406 3a080b 5c0f13 7e1a1d 9f2a2a c04a42", "sculk": "02141a 05252d 0a3b45 125560 1c7480 3a9aa4",
           "vote": "080f2e 10205a 1a358a 274fb5 3f70d8 78a0f0", "folio": "1e0e06 361b0d 522b16 6f3d20 8c5230 ad7046", "guide": "1e0706 380d0b 561613 74231d 92352b b55448", "cook": "3a0708 640f0f 8f1a17 b52a21 d2452f ea7050"}
FOLIOS = ("sword", "spear", "pickaxe", "shovel", "axe", "hoe")


def emblem(kind, trim, glow):
    """Sign on the cover: the ornament of the design, the anvil of the guide book"""
    if kind == "end":  # dragon eye under horns
        x, y = trim.x, trim.y - 7
        lens = np.abs(y) / 2.3 + (np.abs(x) / 3.9) ** 1.6
        trim.gold((lens < 1) & (lens > .5), bevel=.4)
        trim.gold(trim.stroke([(1.2, 9.6), (2.8, 10.2), (3.4, 12.2)], .9), bevel=.35)
        glow.plate((np.abs(x) / .8 + np.abs(y) / 1.7 < 1) | (lens < .5) & (np.abs(x) < .5), GEM, bevel=.5, base=.6, grain=0, shadow=0)
    elif kind == "nether":  # flame in a bowl
        trim.gold(trim.both((0, 3), (1.6, 3), (3.4, 5.2), (3.4, 6), (0, 6)), bevel=.4)
        glow.plate(glow.both((0, 6), (2.4, 6), (2.7, 7.6), (1.7, 9.4), (1.5, 8.6), (.7, 11), (0, 12.6)), GEM, bevel=.9, base=.5, grain=0, shadow=0)
    elif kind == "sculk":  # antlers around a soul
        trim.gold(trim.stroke([(0, 4), (1.6, 5.2), (2.6, 7.2), (2.4, 9.4), (3.2, 12)], .9) | trim.stroke([(2.5, 9), (3.9, 9.8)], .8) | trim.stroke([(2.6, 7.2), (4, 6.8)], .8), bevel=.35)
        glow.plate(np.abs(glow.x) / 1.4 + np.abs(glow.y - 8.2) / 2.2 < 1, GEM, bevel=.6, base=.6, grain=0, shadow=0)
    elif kind == "vote":  # winged star
        for x0, y0, x1, y1 in ((1.0, 7.6, 4.3, 11.4), (1.0, 6.6, 4.4, 9.2), (1.0, 5.6, 3.9, 7.0), (1.0, 4.8, 3.0, 5.0)):
            trim.gold(trim.stroke([(x0, y0), ((x0 + x1) / 2 + .3, (y0 + y1) / 2 - .5), (x1, y1)], 1.0), bevel=.3)
        star = [((2.7 if i % 2 == 0 else 1.25) * math.sin(math.tau * i / 10), 8 + (2.7 if i % 2 == 0 else 1.25) * math.cos(math.tau * i / 10)) for i in range(10)]
        trim.gold(trim.shape_of(*star), bevel=.8)
        glow.plate(np.hypot(glow.x, glow.y - 8) < .95, GEM, bevel=.6, base=.6, grain=0, shadow=0)
    elif kind == "cook":  # steaming bowl
        trim.gold(trim.both((0, 3), (1.4, 3), (1.4, 3.8), (3, 5), (3.8, 7.2), (0, 7.2)), bevel=.8)
        trim.gold(trim.both((0, 6.6), (4.4, 6.6), (4.4, 7.6), (0, 7.6)), bevel=.35)
        for x in (-2.2, 0, 2.2):
            high = 1.2 if x == 0 else 0
            trim.plate(trim.stroke([(x, 8.6), (x + .6, 9.4), (x - .4, 10.6 + high / 2), (x + .4, 11.6 + high)], .8, False), bevel=.35, base=.75, shadow=.3)
    else:  # anvil and spark
        trim.gold(trim.shape_of((-3.2, 8), (4, 8), (3.2, 6.8), (1.4, 6.2), (1, 5), (2.4, 4.2), (2.4, 3.2), (-2.4, 3.2), (-2.4, 4.2), (-1, 5), (-1.4, 6.2), (-3.2, 6.6)), bevel=.5)
        a, b = np.abs(glow.x), np.abs(glow.y - 10.8)
        glow.plate(np.sqrt(a) + np.sqrt(b) < 1.45, GEM, bevel=.5, base=.65, grain=0, shadow=0)


def book(root, name, kind, tool=None):
    sign = outline(tool, "iron", 9.2, True) if tool else None
    art.start("netherite", kind if kind in art.DESIGNS else None)
    CLOTH.use(LEATHER[kind])
    if tool:
        GOLD.use("24262b 474b52 737982 a3a9b0 ccd1d5 e8ebed ffffff")
    if kind == "guide":
        GEM.use("7a1600 c23600 f56200 ff9416 ffcb3d fff3b0")
    if kind == "cook":
        NETHERITE.use("8f8878 b5ad9b d3cbb8 e8e1d0 f5f0e4 fdfaf2 ffffff")  # steam
    back = {"guide": 1.0, "cook": .7}.get(kind, 0)  # the big books are thicker
    m = Model(name, FLAT)
    cover, trim, glow = Part(), Part(), Part()
    cover.plate(cover.both((0, 1.5), (5, 1.5), (5, 14.5), (0, 14.5)), CLOTH, bevel=.6, base=.55)
    trim.gold(trim.both((5.2, 1.3), (5.2, 3.6), (2.9, 1.3)) | trim.both((5.2, 14.7), (5.2, 12.4), (2.9, 14.7)), bevel=.4)
    if tool:
        trim.gold(sign, bevel=.5)
    else:
        emblem(kind, trim, glow)
    for z0, z1, out in ((6.2 - back, 6.8 - back, -1), (9.2 + back, 9.8 + back, 1)):
        extrude(m, cover, z0, z1)
        outer = z0 if out < 0 else z1
        extrude(m, trim, min(outer, outer + .35 * out), max(outer, outer + .35 * out))
        extrude(m, glow, min(outer, outer + .5 * out), max(outer, outer + .5 * out), 12)
    # pages with visible sheets, spine with raised bands
    sheets = np.full((8, 8, 4), 255, np.uint8)
    sheets[..., :3] = np.where(np.arange(8)[:, None, None] % 2, (232, 218, 184), (203, 184, 144))
    across, along = Image.fromarray(sheets, "RGBA"), Image.fromarray(sheets.transpose(1, 0, 2), "RGBA")
    m.add((3.4, 2, 6.8 - back), (12.6, 14, 9.2 + back), paint={"east": along, "up": across, "down": across}, skip=("north", "south", "west"))
    m.add((2.6, 1.5, 6.4 - back), (3.4, 14.5, 9.6 + back), mat="dark", paint={k: spine(w) for k, w in (("west", 3.2 + 2 * back), ("north", .8), ("south", .8), ("up", .8), ("down", .8))})
    for y in (3.4, 7.6, 11.8):
        m.add((2.3, y, 6.2 - back), (3.2, y + .8, 9.8 + back), mat="gold")
    if kind == "cook":  # ribbon between the pages
        CLOTH.use("0f2a5c 1c4590 2f66c4 4a86e0 7aaaf2 b0cffc")
        ribbon = Panel(1.2, 3)
        ribbon.plate(ribbon.all(), CLOTH, bevel=.4, base=.55)
        m.add((9.4, -.8, 7.6), (10.6, 2.2, 8.4), paint={k: ribbon for k in ("north", "south", "east", "west", "up", "down")})
    if kind == "guide":  # clasp
        m.add((11.6, 7, 4.9), (13.5, 9, 11.1), mat="gold")
        m.add((13.2, 7.4, 7.2), (13.8, 8.6, 8.8), mat="gem", emit=12)
    m.write(root)


def spine(width):
    p = Panel(width, 13)
    return p.plate(p.all(), CLOTH, bevel=.4, base=.55)


def handle(root, reinforced):
    art.start("iron" if reinforced else "copper", None)
    CLOTH.use(WOOD)
    m = Model(f"imperial_{'reinforced' if reinforced else 'wooden'}_handle", None)
    haft(m, art.TIER, None, 14)
    if reinforced:  # steel bands and a socket for the ring
        GOLD.use("24262b 474b52 737982 a3a9b0 ccd1d5 e8ebed ffffff")
        for y, h, w in ((7.5, .8, 1.1), (10, .8, 1.1), (12.2, 2.2, 1.3)):
            m.add((8 - w, y, 8 - w), (8 + w, y + h, 8 + w), mat="gold")
    away = round(.9 * math.sqrt(.5) * (8 - (min(e["from"][1] for e in m.elements) + max(e["to"][1] for e in m.elements)) / 2), 2)
    m.display = part_display(m, -45) | {"fixed": {"rotation": [0, 180, -45], "translation": [-away, away, 0], "scale": [.9] * 3}}
    m.write(root)


if __name__ == "__main__":
    with Pool() as pool:
        for make in (sword, spear, pickaxe, heavy_pickaxe, shovel, axe, hoe, knife):
            pool.starmap(make, [(sys.argv[1], t, d) for t in TIERS for d in (None, *art.DESIGNS)])
        pool.starmap(ring, [(sys.argv[1], t, hot) for t in ("diamond", "netherite") for hot in (False, True)])
        for make, kinds in ((tool_head, TOOL_KINDS), (armor_plate, PLATE_KINDS)):
            pool.starmap(make, [(sys.argv[1], k, t, hot) for k in kinds for t in TIERS for hot in (False, True)])
        pool.starmap(blank, [(sys.argv[1], k, t) for k in (*TOOL_KINDS, *PLATE_KINDS, "ring") for t in TIERS])
        pool.starmap(mold, [(sys.argv[1], k, clay) for k in (*TOOL_KINDS, *PLATE_KINDS, "ring", *SPRITES) for clay in (False, True)])
        pool.starmap(book, [(sys.argv[1], f"imperial_design_{d}", d) for d in art.DESIGNS] + [(sys.argv[1], f"imperial_folio_{k}", "folio", k) for k in FOLIOS] + [(sys.argv[1], "imperial_smithing_book", "guide")])
        pool.starmap(handle, [(sys.argv[1], False), (sys.argv[1], True)])
