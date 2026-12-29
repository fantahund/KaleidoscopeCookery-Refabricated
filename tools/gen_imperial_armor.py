#!/usr/bin/env python3
"""Imperial armor (netherite, diamond, gold, iron and copper, each with its designs) for KaleidoscopeSmithing: relief-shaded worn textures (2x), a 3D helmet and 3D item icons.

Shapes are drawn 16 samples per model pixel, lit as a relief and scaled down to 2 texels per model pixel.
Needs numpy, scipy, pillow. Usage: gen_imperial_armor.py <assets/kaleidoscope_smithing>
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

NS = "kaleidoscope_smithing"
TEXELS, SUPER = 2, 8
N = TEXELS * SUPER
RNG = np.random.default_rng(7)


class Ramp:
    """Colours from dark to bright; a design swaps them in place"""

    def __init__(self, colors):
        self.default = colors
        self.use(colors)

    def use(self, colors):
        self.c = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in colors.split()], float)

    def __call__(self, t):
        return np.stack([np.interp(t, np.linspace(0, 1, len(self.c)), self.c[:, i]) for i in range(3)], -1)


NETHERITE = Ramp("0e0d11 1f1c22 312d35 464149 5c5660 807a86 beb8c4")
DARK = Ramp("080507 140e12 20171d 2e232a 3f323a 55464f")
GOLD = Ramp("3a1c06 7a430c b87716 e0a62a f7cf57 fff0a8 fffce6")
GEM = Ramp("1d0640 4a1194 7a2bd6 a556f5 cf96ff f3e2ff")
CLOTH = Ramp("0b0512 160a26 24113c 341a55 472672 5d3691")
# Designs keep the plates netherite (only a hint of colour); trim, gems, mantle and the shape of the helmet change
DESIGNS = {
    "end": {NETHERITE: "0f0c13 201a26 322a3a 473d50 5d5167 81738b beb1c8", GOLD: "3b3524 6f6643 a59c69 cfc68f e9e3b5 f8f5d8 ffffff",
            GEM: "3a0440 7a0f86 c32bd0 ef5cf5 ff9dff ffe6ff", CLOTH: "030208 07050f 0d0918 150e26 1f1536 2d1f4b"},
    "nether": {NETHERITE: "100c0c 221c1c 352d2d 4a4040 605454 847676 c2b5b3", GOLD: "2e0a06 5e170b 94290f c24a18 e3752a f7ae5a ffe0a8",
               GEM: "7a1600 c23600 f56200 ff9416 ffcb3d fff3b0", CLOTH: "140203 2a0506 430a0a 610f0e 841814 a82a1e"},
    "sculk": {NETHERITE: "0b0d11 1a2026 282f37 3a434c 4d5862 6e7c86 adbcc4", GOLD: "04181c 08323a 0d535e 14798a 1d9fae 5fd6d8 c8ffff",
              GEM: "004a50 008088 00b8b4 1fe8d4 86ffee e6fffb", CLOTH: "01080b 031217 062028 0a303b 0f4452 175f70"},
    "vote": {GEM: "060f3a 10248a 1f47d8 4a82ff 93bdff e6f1ff", CLOTH: "040816 08112e 0d1c4c 142a70 1d3b96 2c52bf"},
}
# Diamond plates stay diamond; trims that would vanish on them get darker
DIAMOND = {NETHERITE: "0e464d 1a7a83 29adb1 42d3cf 78ede4 b6faf2 f2fffd", DARK: "04181d 08262d 0d363f 124a55 1a626e 2a8391", GEM: "02260f 06491d 0c7a30 1fb04a 5fe07e d2ffd9"}
DIAMOND_DESIGNS = {
    "end": {GOLD: DESIGNS["end"][GOLD], GEM: DESIGNS["end"][GEM]},
    "nether": {GOLD: "1d0508 3c0c10 64161a 8c2522 b84030 e07050 ffc0a0", GEM: DESIGNS["nether"][GEM]},
    "sculk": {GOLD: "01070a 03141a 06252e 0a3743 114e5c 1f7585 6fd0d8", GEM: DESIGNS["sculk"][GEM]},
    "vote": {GEM: DESIGNS["vote"][GEM]},
}
# Iron is plain: brass edges, no gems (only the designs bring some)
IRON = {NETHERITE: "26282b 4a4e53 73787e 9da3a8 c3c8cb e2e6e7 ffffff", DARK: "121315 1f2124 2e3135 40444a 565b62 747a82",
        GOLD: "2a1d0e 543b1b 86622f b38a48 d2ad68 ecd196 fff2cf"}
IRON_DESIGNS = DIAMOND_DESIGNS | {
    "end": {GOLD: "2a1230 4c2456 733b80 9a5aa6 bd82c6 dcb0e2 f8e6fa", GEM: DESIGNS["end"][GEM]},
    "vote": {GOLD: GOLD.default, GEM: DESIGNS["vote"][GEM]},
}
# Gold between iron and diamond: silver edges and rubies, no ornaments on the helmet
GOLDEN = {NETHERITE: "6e3d08 a8690f dba01f f6c93a fde262 fff3a0 ffffe0", DARK: "140705 240e0a 371812 4c241b 653428 84493a",
          GOLD: "24262b 474b52 737982 a3a9b0 ccd1d5 e8ebed ffffff", GEM: "3a0208 7a0616 bb1226 ee3346 ff8088 ffe0e0"}
GOLDEN_DESIGNS = IRON_DESIGNS | {
    "vote": {GOLD: "060d2c 0d1c55 163085 2448b5 4a74dc 8fb0f5 dfe9ff", GEM: "1d3f9a 3f78e8 7db0ff b5d4ff e2efff ffffff"},
}
# Copper is the first tier: dark bronze edges, no gems, no emblems, no crest
COPPER = {NETHERITE: "3a1508 74301a ab4f2c d4754a eb9a70 f8c3a2 fff0e2", DARK: "120a07 21130d 322018 463025 5d4336 7b5c4b",
          GOLD: "150c08 2c1a11 48301f 664731 85634a a98a6e dcc6ae"}
COPPER_DESIGNS = GOLDEN_DESIGNS | {"end": {GOLD: DESIGNS["end"][GOLD], GEM: DESIGNS["end"][GEM]}}
TIERS = {"netherite": ({}, DESIGNS), "diamond": (DIAMOND, DIAMOND_DESIGNS), "gold": (GOLDEN, GOLDEN_DESIGNS), "iron": (IRON, IRON_DESIGNS), "copper": (COPPER, COPPER_DESIGNS)}
TIER, DESIGN, NAME = "netherite", None, ""  # what is being generated
MATERIALS = [NETHERITE, DARK, CLOTH, GOLD, GEM]


# freshly cast: the whole piece glows, whatever metal it is
HOT = False
HEAT = {NETHERITE: "6a1200 b52a00 e84e08 ff7a18 ffa638 ffd070 fff0b8", DARK: "4a0a00 7d1800 b02c04 d84a0c f07020 ff9a40", CLOTH: "4a0a00 7d1800 b02c04 d84a0c f07020 ff9a40",
        GOLD: "8a2400 d24a04 ff8a1c ffb43a ffd866 fff0a8 ffffe0", GEM: "d24a04 ff9a2a ffc850 ffe68a fff6c8 ffffff"}


def start(tier, design, hot=False):
    """Colours of this tier and design and a fresh, repeatable random"""
    global TIER, DESIGN, NAME, RNG, HOT
    TIER, DESIGN, NAME, RNG, HOT = tier, design, f"imperial_{tier}", np.random.default_rng(7), hot
    base, designs = TIERS[tier]
    colors = base | designs.get(design, {})
    for material in MATERIALS:
        material.use(HEAT[material] if hot else colors.get(material, material.default))


def gems():
    return TIER not in ("iron", "copper") or DESIGN is not None


def emblems():
    return TIER != "copper" or DESIGN is not None


def suffix():
    return f"_design_{DESIGN}" if DESIGN else ""


GLOW = 254  # alpha of glowing texels until the texture is saved


class Panel:
    """One face, w x h model pixels, origin top left."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.shape = (round(h * TEXELS) * SUPER, round(w * TEXELS) * SUPER)
        self.rgb = np.zeros(self.shape + (3,))
        self.a = np.zeros(self.shape)
        self.m = np.zeros(self.shape, int)  # material, so a texel never mixes gold and steel

    # --- masks
    def poly(self, *pts):
        im = Image.new("L", self.shape[::-1])
        ImageDraw.Draw(im).polygon([(x * N, y * N) for x, y in pts], fill=1)
        return np.array(im, bool)

    def sym(self, *pts):
        return self.poly(*pts) | self.poly(*[(self.w - x, y) for x, y in pts])

    def line(self, pts, width):
        im = Image.new("L", self.shape[::-1])
        d = ImageDraw.Draw(im)
        p = [(x * N, y * N) for x, y in pts]
        r = max(width, 1 / TEXELS) * N / 2  # thinner lines would only smear
        d.line(p, fill=1, width=max(1, round(2 * r)), joint="curve")
        for x, y in p:
            d.ellipse([x - r, y - r, x + r, y + r], fill=1)
        return np.array(im, bool)

    def symline(self, pts, width):
        return self.line(pts, width) | self.line([(self.w - x, y) for x, y in pts], width)

    def disc(self, x, y, r):
        yy, xx = np.mgrid[:self.shape[0], :self.shape[1]]
        return np.hypot(xx / N - x, yy / N - y) <= r

    def all(self):
        return np.ones(self.shape, bool)

    # --- painting
    def plate(self, mask, mat=NETHERITE, bevel=0.5, base=0.46, gain=0.42, grain=0.035, shadow=0.45, glow=0.1):
        if not mask.any():
            return self
        if shadow:
            s = np.zeros(self.shape)
            o = round(0.3 * N)
            s[o:] = mask[:-o]
            s = np.maximum(gaussian_filter(s, 0.16 * N), gaussian_filter(mask.astype(float), 0.12 * N))
            self.rgb *= (1 - shadow * s * ~mask)[..., None]
        d = distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1] / N
        t = np.clip(d / bevel, 0, 1)
        hgt = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * bevel
        gy, gx = np.gradient(gaussian_filter(hgt, 1.4) * N)
        lit = (0.92 * gy + 0.38 * gx) / np.sqrt(1 + gy ** 2 + gx ** 2)
        ys = np.where(mask.any(1))[0]
        span = max(1, ys[-1] - ys[0])
        fall = 0.5 - (np.arange(self.shape[0]) - ys[0]) / span
        v = base + gain * lit + glow * fall[:, None]
        if grain:
            n = gaussian_filter(RNG.normal(size=self.shape), (0.5 * SUPER, 3.2 * SUPER))
            v = v + grain * (n - n.mean()) / max(n.std(), 1e-6)
            spots = gaussian_filter(RNG.normal(size=self.shape), 1.1 * SUPER)
            v = v + grain * 0.9 * np.round((spots - spots.mean()) / max(spots.std(), 1e-6))
        self.rgb[mask] = mat(np.clip(v, 0, 1))[mask]
        self.a[mask] = 1
        self.m[mask] = MATERIALS.index(mat)
        return self

    def gold(self, mask, bevel=0.22, **kw):
        return self.plate(mask, GOLD, **{"bevel": bevel, "base": 0.5, "gain": 0.5, "grain": 0.02, "shadow": 0.6, **kw})

    def trimmed(self, mask, trim=0.4, **kw):
        """Plate with a raised gold rim"""
        self.gold(mask)
        d = distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1] / N
        return self.plate(d > max(trim, 0.9 / TEXELS), **{"shadow": 0, **kw})

    def gem(self, x, y, rx, ry, frame=0.32, points=4):
        def shape(ax, ay):
            if points == 4:
                return self.poly((x, y - ay), (x + ax, y), (x, y + ay), (x - ax, y))
            return self.poly(*[(x + ax * math.cos(math.tau * (i + .5) / points), y + ay * math.sin(math.tau * (i + .5) / points)) for i in range(points)])
        if not emblems():
            return self
        if not gems():
            return self.gold(shape(rx * .8, ry * .8), bevel=0.4)
        self.gold(shape(rx + frame * 1.4, ry + frame * 1.4))
        m = shape(rx, ry)
        yy, xx = np.mgrid[:self.shape[0], :self.shape[1]]
        dx, dy = (xx / N - x) / rx, (yy / N - y) / ry
        r = np.hypot(dx, dy)
        facet = np.floor((np.arctan2(dy, dx) / math.tau) * 8) % 8
        v = np.choose(facet.astype(int), [0.38, 0.3, 0.34, 0.46, 0.72, 0.92, 0.78, 0.5])
        v = np.where(r < 0.42, 0.62 - 0.25 * dy, v)
        v = np.where((np.hypot(dx + .22, dy + .3) < 0.17), 1, v)
        self.rgb[m] = GEM(np.clip(v, 0, 1))[m]
        self.a[m] = 1
        self.m[m] = MATERIALS.index(GEM)
        return self

    def rivets(self, pts, r=0.2):
        for x, y in pts:
            self.gold(self.disc(x, y, r), bevel=0.2, shadow=0.5)
        return self

    def scales(self, y0=0, y1=None, size=1.0, mat=DARK, x0=0, x1=None):
        y1, x1 = self.h if y1 is None else y1, self.w if x1 is None else x1
        clip = self.poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        self.plate(clip, mat, bevel=0.1, shadow=0, base=0.2)
        rows = int((y1 - y0) / (size * 0.6)) + 1
        for r in range(rows, -1, -1):
            y = y0 + r * size * 0.6
            for c in range(-1, int((x1 - x0) / size) + 2):
                x = x0 + c * size + (size / 2 if r % 2 else 0)
                self.plate(self.poly((x - size * .5, y - size * .6), (x + size * .5, y - size * .6), (x + size * .46, y + size * .2), (x, y + size * .62), (x - size * .46, y + size * .2)) & clip, mat, bevel=0.3, base=0.5, shadow=0.35, grain=0)
        return self

    def cut(self, mask):
        self.a[mask] = 0
        return self

    def inlay(self, rgb, material, solid):
        """Sparse glow in the plates and the cloth: lava cracks, sculk specks or stars. The steel has to stay dominant. Returns all glowing texels"""
        glow = solid & (material == MATERIALS.index(GEM))
        if DESIGN not in ("end", "nether", "sculk"):
            return glow
        rng = np.random.default_rng(rgb.shape[0] * 131 + rgb.shape[1])
        free = solid & ((material == MATERIALS.index(NETHERITE)) | (material == MATERIALS.index(CLOTH)))
        spots = np.argwhere(free)
        if len(spots) < 24:
            return glow
        for y, x in spots[rng.permutation(len(spots))[:max(1, len(spots) // {"end": 34, "nether": 62, "sculk": 40}[DESIGN])]]:
            steps = {"end": 1, "nether": 5, "sculk": 2}[DESIGN]
            for k in range(steps):
                if 0 <= y < free.shape[0] and 0 <= x < free.shape[1] and free[y, x]:
                    rgb[y, x] = GEM(rng.uniform(.3, .95) if DESIGN != "nether" else .15 + .5 * (1 - abs(k - 2) / 2))
                    glow[y, x] = True
                y, x = (y + 1, x + rng.integers(-1, 2)) if DESIGN == "nether" else (y + rng.integers(-1, 2), x + rng.integers(-1, 2))
        return glow

    def image(self):
        h, w = self.shape[0] // SUPER, self.shape[1] // SUPER
        def down(x):
            return x.reshape(h, SUPER, w, SUPER, -1).mean((1, 3))
        a = down(self.a)[..., 0]
        # the material covering most of a texel decides, ornaments win a little earlier
        share = np.stack([down(self.a * (self.m == k))[..., 0] * w for k, w in enumerate((1, 1, 1, 1.25, 1.5))])
        pick = share.argmax(0).repeat(SUPER, 0).repeat(SUPER, 1)
        own = self.a * (self.m == pick)
        rgb = down(self.rgb * own[..., None]) / np.maximum(down(own), 1e-6)
        glow = self.inlay(rgb, share.argmax(0), a >= 0.5) | (HOT & (a >= 0.5))
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.where(glow, GLOW, np.where(a >= 0.5, 255, 0))]).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ worn chestplate
def lames(p, x0, x1, y0, n, step, drop=0.5, trim=True):
    """Overlapping downward pointing plates, the lowest one first"""
    m = (x0 + x1) / 2
    for i in range(n - 1, -1, -1):
        y = y0 + i * step
        k = p.poly((x0, y - 0.3), (x1, y - 0.3), (x1, y + step), (m, y + step + drop), (x0, y + step))
        p.plate(k, bevel=0.55)
        if trim:
            p.gold(p.line([(x0, y + step - .08), (m, y + step + drop - .08), (x1, y + step - .08)], 0.26) & k, bevel=0.14)


def body_front():
    p = Panel(8, 12).scales()
    lames(p, 0.7, 7.3, 6.6, 2, 2.0)
    p.plate(p.sym((0, 6.0), (1.2, 6.6), (1.0, 10.4), (0, 10.8)), bevel=0.45)
    # tasset point
    p.trimmed(p.poly((2.2, 10.0), (5.8, 10.0), (5.2, 11.3), (4, 12), (2.8, 11.3)), 0.28)
    # breastplate
    p.trimmed(p.poly((0, 1.0), (1.6, 0.35), (4, 1.5), (6.4, 0.35), (8, 1.0), (8, 5.4), (6.4, 6.7), (4, 7.6), (1.6, 6.7), (0, 5.4)), 0.34, bevel=1.1, base=0.5)
    p.plate(p.sym((0.5, 1.5), (1.7, 0.95), (3.75, 2.1), (3.75, 5.6), (2.0, 6.0), (0.5, 4.9)), bevel=1.0, base=0.54, gain=0.5)
    # golden wings around the gem
    for x0, y0, x1, y1 in ((3.4, 3.1, 0.8, 1.8), (3.4, 4.2, 1.3, 3.2), (3.4, 5.3, 2.0, 4.6)):
        if TIER == "netherite":
            p.gold(p.symline([(x0, y0), (x1, y1)], 0.55), bevel=0.25)
    if TIER == "diamond":
        p.gold(p.symline([(4, 5.0), (1.6, 3.2), (1.0, 1.6)], 0.6), bevel=0.25)
    p.gold(p.line([(4, 5.2), (4, 7.2)], 0.42), bevel=0.2)
    p.gem(4, 3.6, 0.75, 1.3, 0.25)
    p.gem(4, 10.9, 0.6, 0.6, 0.2)
    # collar
    p.gold(p.poly((0, 0), (8, 0), (8, 0.55), (6.4, .45), (4, 1.35), (1.6, .45), (0, 0.55)), bevel=0.3)
    return p


def body_back():
    p = Panel(8, 12).scales()
    lames(p, 0.6, 7.4, 6.8, 2, 2.0)
    p.trimmed(p.poly((2.4, 10.4), (5.6, 10.4), (4, 12)), 0.28)
    p.trimmed(p.poly((0, .3), (8, .3), (8, 5.6), (5.6, 7.4), (4, 8.0), (2.4, 7.4), (0, 5.6)), 0.34, bevel=1.0, base=0.48)
    p.plate(p.sym((.6, 1.0), (3.3, 1.0), (3.3, 5.9), (2.4, 6.3), (.6, 4.9)), bevel=0.9, base=0.52, gain=0.5)
    # spine
    for i in range(7 if TIER not in ("iron", "copper") else 0):
        y = 0.9 + i * 0.98
        w = 0.95 - i * 0.07
        p.gold(p.poly((4 - w, y), (4, y - .35), (4 + w, y), (4 + w * .55, y + .75), (4, y + 1.05), (4 - w * .55, y + .75)), bevel=0.3)
    p.gem(4, 2.0, 0.62, 0.85, 0.26)
    p.gold(p.poly((0, 0), (8, 0), (8, .6), (0, .6)), bevel=0.28)
    return p


def body_side():
    p = Panel(4, 12).scales()
    lames(p, 0, 4, 6.4, 2, 2.0, 0.4)
    p.trimmed(p.poly((0, 1.0), (4, 1.0), (4, 5.4), (2, 6.2), (0, 5.4)), 0.3, bevel=0.7)
    for y in (2.4, 4.0):
        p.plate(p.poly((0, y), (4, y), (4, y + .7), (0, y + .7)), DARK, bevel=0.25)
        p.gold(p.poly((1.4, y - .2), (2.6, y - .2), (2.6, y + .9), (1.4, y + .9)), bevel=0.25)
        p.plate(p.poly((1.75, y + .1), (2.25, y + .1), (2.25, y + .6), (1.75, y + .6)), DARK, bevel=0.1, shadow=0)
    return p


def body_top():
    p = Panel(8, 4)
    p.trimmed(p.all(), 0.35, bevel=0.6)
    p.gold(p.line([(0, 2), (8, 2)], 0.3), bevel=0.15)
    p.rivets([(1.2, 1.1), (6.8, 1.1), (1.2, 2.9), (6.8, 2.9)], 0.25)
    return p


def body_bottom():
    return Panel(8, 4).scales()


def arm(kind):
    """kind: outer, front, inner, back. Only a pauldron, the arm below stays bare"""
    p = Panel(4, 12)
    if kind == "inner":
        p.plate(p.poly((0, 0), (4, 0), (4, 4.0), (0, 4.0)), bevel=0.5)
        return p.gold(p.poly((0, 3.7), (4, 3.7), (4, 4.2), (0, 4.2)), bevel=0.2)
    p.gold(p.poly((0, 2.6), (4, 2.6), (4, 4.2), (2, 5.4), (0, 4.2)))
    p.plate(p.poly((0.25, 2.6), (3.75, 2.6), (3.75, 3.95), (2, 5.0), (0.25, 3.95)), bevel=0.6, base=0.5, shadow=0)
    p.plate(p.poly((0, 1.2), (4, 1.2), (4, 2.7), (2, 3.8), (0, 2.7)), bevel=0.7, base=0.52)
    p.trimmed(p.poly((0, 0), (4, 0), (4, 1.3), (2, 2.5), (0, 1.3)), 0.28, bevel=0.6, base=0.56)
    if kind == "outer" and TIER == "netherite":
        p.gem(2, 1.0, 0.55, 0.65, 0.24)
    else:
        p.rivets([(2, .9)], 0.3)
    return p


def arm_top():
    p = Panel(4, 4)
    p.trimmed(p.all(), 0.34, bevel=0.8, base=0.58)
    p.gem(2, 2, 0.75, 0.75, 0.3, 8)
    return p


# ------------------------------------------------------------------ worn leggings and boots
def leg(kind):
    p = Panel(4, 12).scales(0, 12, 0.8)
    # greave
    p.plate(p.poly((0, 7.6), (4, 7.6), (4, 12), (0, 12)), bevel=0.6)
    if kind in ("outer", "front"):
        # cuisse in three lames
        p.trimmed(p.poly((0, 2.8), (4, 2.8), (4, 4.4), (2, 5.1), (0, 4.4)), 0.26, bevel=0.55, base=0.5)
        p.plate(p.poly((0, 1.1), (4, 1.1), (4, 2.8), (2, 3.6), (0, 2.8)), bevel=0.6, base=0.52)
        p.trimmed(p.poly((0, 0), (4, 0), (4, 1.3), (2, 2.2), (0, 1.3)), 0.26, bevel=0.6, base=0.54)
        if kind == "front":
            p.trimmed(p.poly((0.2, 6.1), (2, 4.7), (3.8, 6.1), (3.4, 7.5), (2, 8.3), (.6, 7.5)), 0.32, bevel=0.8, base=0.56)
            p.gem(2, 6.35, 0.62, 0.8, 0.25)
        else:
            p.trimmed(p.poly((0, 5.5), (4, 5.5), (4, 7.3), (2, 8.0), (0, 7.3)), 0.28, bevel=0.6)
            p.gem(2, 6.5, 0.6, 0.6, 0.25)
            p.rivets([(2, .8)], .28)
    else:
        p.gold(p.poly((0, 5.6), (4, 5.6), (4, 6.05), (0, 6.05)), bevel=0.2)
        p.gold(p.poly((0, 7.4), (4, 7.4), (4, 7.85), (0, 7.85)), bevel=0.2)
    return p


def belt(kind, w):
    p = Panel(w, 12).scales()
    p.trimmed(p.poly((0, 8.4), (w, 8.4), (w, 10.4), (0, 10.4)), 0.3, bevel=0.5)
    for x in np.arange(1, w, 2):
        p.rivets([(x, 9.4)], 0.5)
    if kind == "front":
        p.trimmed(p.poly((2.2, 8.0), (5.8, 8.0), (6.0, 9.6), (4, 11.9), (2.0, 9.6)), 0.34, bevel=0.6)
        p.gem(4, 9.6, 0.8, 1.05, 0.28)
    return p


def boot(kind):
    p = Panel(4, 12)
    top = {"front": (6.6, 4.9), "outer": (6.6, 5.8), "back": (6.6, 6.2), "inner": (6.8, 6.8)}[kind]
    shaft = p.poly((0, top[0]), (2, top[1]), (4, top[0]), (4, 12), (0, 12))
    p.plate(shaft, bevel=0.7, base=0.5)
    # sabaton lames
    if kind != "back":
        for y in (11.0, 9.6):
            k = p.poly((0, y - .5), (4, y - .5), (4, y + .45), (2, y + .85), (0, y + .45))
            p.plate(k, bevel=0.4, base=0.5)
            p.gold(p.line([(0, y + .4), (2, y + .8), (4, y + .4)], 0.22) & k, bevel=0.12)
    else:
        p.gold(p.line([(2, 7.4), (2, 11.4)], 0.45), bevel=0.22)
        p.rivets([(1, 8.2), (3, 8.2), (1, 10), (3, 10)])
    p.gold(p.poly((0, 11.55), (4, 11.55), (4, 12), (0, 12)), bevel=0.24)
    p.gold(p.line([(-.2, top[0] + .32), (2, top[1] + .32), (4.2, top[0] + .32)], 0.62) & shaft, bevel=0.3)
    if kind == "front":
        p.gem(2, 7.6, 0.6, 1.0, 0.27)
    elif kind == "outer" and TIER not in ("iron", "gold", "copper"):
        p.gem(2, 8.0, 0.6, 0.8, 0.27)
    return p


def sole():
    p = Panel(4, 4)
    return p.plate(p.all(), DARK, bevel=0.5)


# ------------------------------------------------------------------ mantle (elytra shaped layer)
def mantle():
    p = Panel(10, 20)
    m = p.poly((0, 0), (10, 0), (10, 18.6), (8.6, 20), (7.0, 18.7), (5.4, 20), (3.8, 18.7), (2.2, 20), (.7, 18.8), (0, 19.4))
    p.plate(m, CLOTH, bevel=0.6, base=0.44, grain=0.05, glow=0.3)
    yy, xx = np.mgrid[:p.shape[0], :p.shape[1]]
    folds = 1 + 0.28 * np.sin(xx / N * 2.3 + 0.5 * np.sin(yy / N * .25)) * np.clip(yy / N / 9, .25, 1)
    p.rgb *= np.where(m, folds, 1)[..., None]
    d = distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1] / N
    p.gold(m & (d < .5), bevel=0.24)
    # netherite collar in two rows
    for y in (4.6, 2.2):
        c = p.poly((0, y - 3), (10, y - 3), (10, y), (5, y + 2.2), (0, y)) & m
        p.gold(c)
        p.plate(p.poly((.5, y - 3), (9.5, y - 3), (9.5, y - .7), (5, y + 1.3), (.5, y - .7)) & m, bevel=0.7, shadow=0)
    if DESIGN == "end":
        # eye of ender
        p.gold(p.poly((.9, 12.2), (3, 10), (5, 9.2), (7, 10), (9.1, 12.2), (7, 14.4), (5, 15.2), (3, 14.4)), bevel=0.4)
        p.plate(p.poly((2.1, 12.2), (3.6, 10.8), (5, 10.3), (6.4, 10.8), (7.9, 12.2), (6.4, 13.6), (5, 14.1), (3.6, 13.6)), CLOTH, shadow=0)
        p.gem(5, 12.2, 0.8, 1.7, 0.1)
    elif DESIGN == "nether":
        # flames rising from the hem
        for k, scale in ((GOLD, 1), (GEM, .62)):
            for x, h in ((1.4, 5.5), (3.4, 8.2), (5.4, 6.6), (7.2, 9.2), (8.8, 5.2)):
                w = 1.25 * scale
                p.plate(p.poly((x - w, 18.9), (x - w * .8, 18.9 - h * .45 * scale), (x + .5 * scale, 18.9 - h * scale), (x + w * .7, 18.9 - h * .5 * scale), (x + w, 18.9)) & m, k, bevel=0.5, base=0.55, grain=0)
        p.gem(5, 8.6, 1.0, 1.4, 0.4)
    elif DESIGN == "sculk":
        # ribs of the warden around a soul
        for i in range(4):
            y = 9.6 + i * 2.1
            p.gold(p.symline([(4.2, y + .9), (2.6, y + .5), (1.7 + i * .25, y - .7)], .6), bevel=0.25)
        p.gold(p.line([(5, 8.6), (5, 17.6)], .7), bevel=0.3)
        p.gem(5, 12.6, 1.2, 1.7, 0.3)
    elif DESIGN == "vote":
        def star(x, y, big):
            return p.poly(*[(x + (big if i % 2 == 0 else big * .45) * math.sin(math.tau * i / 10), y - (big if i % 2 == 0 else big * .45) * math.cos(math.tau * i / 10)) for i in range(10)])
        p.gold(star(5, 11.6, 3.3), bevel=0.9)
        p.gem(5, 11.7, 0.8, 0.9, 0)
        for x, y in ((2.4, 16.2), (5, 17.2), (7.6, 16.2)):
            p.gold(star(x, y, 1.1), bevel=0.3)
    else:
        # crowned gem with two sweeping branches
        p.gold(p.symline([(5, 16.6), (3.4, 15.2), (2.6, 13.2), (3.2, 11.4)], .6) | p.symline([(5, 14.4), (3.9, 13.4), (3.9, 12.2)], .5), bevel=0.25)
        p.gold(p.line([(5, 11), (5, 16.8)], .6), bevel=0.25)
        p.gem(5, 10.0, 1.1, 1.6, 0.4)
        p.gem(5, 16.8, 0.8, 0.9, 0.3)
    return p


# ------------------------------------------------------------------ texture sheets
def put(sheet, panel, u, v):
    sheet.paste(panel.image() if isinstance(panel, Panel) else panel, (round(u * TEXELS), round(v * TEXELS)))


def box(sheet, u, v, w, h, d, right, front, left, back, top=None, bottom=None):
    put(sheet, right, u, v + d)
    put(sheet, front, u + d, v + d)
    put(sheet, left, u + d + w, v + d)
    put(sheet, back, u + 2 * d + w, v + d)
    if top:
        put(sheet, top, u + d, v)
    if bottom:
        put(sheet, bottom, u + d + w, v)


def sheet():
    return Image.new("RGBA", (64 * TEXELS, 32 * TEXELS))


# ------------------------------------------------------------------ 3D models
def apart(e, o, axis):
    """Whether two boxes, turned differently around the axis, do not overlap when seen along it"""
    u, v = (axis + 1) % 3, (axis + 2) % 3
    shapes, normals = [], []
    for b in (e, o):
        turn = b.get("rotation") or {"angle": 0, "origin": [0, 0, 0]}
        t, g = np.radians(turn["angle"]), turn["origin"]
        spin = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        shapes.append(np.array([(b[i][u] - g[u], b[j][v] - g[v]) for i in ("from", "to") for j in ("from", "to")]) @ spin + (g[u], g[v]))
        normals.append(spin)
    return any((a @ n).max() - (b @ n).min() < .02 or (b @ n).max() - (a @ n).min() < .02 for a, b in [shapes] for n in np.concatenate(normals))


class Model:
    """Box model whose faces all get their own painted texture area"""

    def __init__(self, name, display):
        self.name, self.display, self.elements, self.faces = name, display, [], []

    def add(self, a, b, mat="netherite", rot=None, paint=None, emit=0, trim=0.0, mirror=False, skip=()):
        if mat == "gem" and not gems():
            mat, emit = "netherite", 0
        for m in ((False, True) if mirror else (False,)):
            f, t, r = list(a), list(b), dict(rot) if rot else None
            if m:
                f[0], t[0] = 16 - b[0], 16 - a[0]
                if r:
                    r["origin"] = [16 - r["origin"][0], *r["origin"][1:]]
                    if r["axis"] != "x":
                        r["angle"] = -r["angle"]
            e = {"from": [round(x, 3) for x in f], "to": [round(x, 3) for x in t], "faces": {}}
            if r:
                e["rotation"] = r
            if emit:
                e["light_emission"] = emit
            dx, dy, dz = (t[i] - f[i] for i in range(3))
            for side, (w, h) in {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}.items():
                if side in skip:
                    continue
                self.faces.append((e, side, self.paint(side, w, h, mat, trim, paint)))
            self.elements.append(e)

    @staticmethod
    def paint(side, w, h, mat, trim, custom):
        w, h = max(1, round(w * TEXELS)) / TEXELS, max(1, round(h * TEXELS)) / TEXELS
        if custom and side in custom:
            img = custom[side]
            img = img.image() if isinstance(img, Panel) else img
            size = (round(w * TEXELS), round(h * TEXELS))
            if img.size == size:
                return img
            glow = np.array(img.resize(size, Image.NEAREST))[..., 3] == GLOW
            out = np.array(split(img)[0].resize(size, Image.LANCZOS))
            out[glow & (out[..., 3] == 255), 3] = GLOW
            return Image.fromarray(out, "RGBA")
        p = Panel(w, h)
        b = min(0.45, min(w, h) / 2.2)
        base = {"up": 0.1, "down": -0.14}.get(side, 0)
        if mat == "gold":
            p.gold(p.all(), bevel=b, base=0.56 + base, gain=0.5 if min(w, h) > 1 else 0.12)
        elif mat == "gem":
            p.plate(p.all(), GEM, bevel=b, base=0.55 + base, gain=0.45, grain=0)
        elif mat == "dark":
            p.plate(p.all(), DARK, bevel=b, base=0.45 + base)
        elif trim and min(w, h) > 2.2 * trim:
            p.trimmed(p.all(), trim, bevel=max(b, .5), base=0.5 + base)
        else:
            p.plate(p.all(), bevel=b, base=0.5 + base)
        return p.image()

    def settle(self):
        """Faces of two boxes on the same plane would flicker. The later box wins, as painted: it hides the face below or stands out a hair"""
        gone = set()
        for _ in range(8):  # moving a face makes its box longer, which may meet a neighbour on another plane
            before = json.dumps([(e["from"], e["to"]) for e in self.elements])
            planes = {}
            for k, (e, side, img) in enumerate(self.faces):
                axis, end = {"west": (0, "from"), "east": (0, "to"), "down": (1, "from"), "up": (1, "to"), "north": (2, "from"), "south": (2, "to")}[side]
                turn = e.get("rotation")  # turned around the axis it looks along, a face stays in its plane
                planes.setdefault((side, None if not turn or turn["axis"] == "xyz"[axis] else json.dumps(turn)), []).append((k, e, axis, end, img))
            for faces in planes.values():
                for _ in range(4):  # a lifted face may meet the next one
                    moved = False
                    for n, (k, e, axis, end, img) in enumerate(faces):
                        for i, o, _, _, _ in faces[:n]:
                            if i in gone or k in gone or abs(e[end][axis] - o[end][axis]) >= .05:
                                continue
                            span = [(max(e["from"][a], o["from"][a]), min(e["to"][a], o["to"][a]), o["from"][a], o["to"][a]) for a in range(3) if a != axis]
                            same = e.get("rotation") == o.get("rotation")
                            if any(hi - lo < .02 for lo, hi, _, _ in span) if same else apart(e, o, axis):
                                continue
                            if same and all(lo - a < .02 and b - hi < .02 for lo, hi, a, b in span) and img.getchannel("A").getextrema()[0] >= GLOW:
                                gone.add(i)
                                continue
                            out = 1 if end == "to" else -1
                            at = round(o[end][axis] + .06 * out, 3)
                            if -16 <= at <= 32:
                                e[end][axis] = at
                            else:
                                o[end][axis] = round(e[end][axis] - .06 * out, 3)
                            moved = True
                    if not moved:
                        break
            if json.dumps([(e["from"], e["to"]) for e in self.elements]) == before:
                break
        self.faces = [f for k, f in enumerate(self.faces) if k not in gone]
        used = {id(f[0]) for f in self.faces}
        self.elements = [e for e in self.elements if id(e) in used]

    def write(self, root):
        self.settle()
        # shelf packing, tallest first
        order = sorted(self.faces, key=lambda f: -f[2].height)
        area = sum((i.width + 1) * (i.height + 1) for _, _, i in order)
        size = 64
        while True:
            x = y = row = 0
            pos = []
            for _, _, i in order:
                if x + i.width > size:
                    x, y, row = 0, y + row + 1, 0
                pos.append((x, y))
                x += i.width + 1
                row = max(row, i.height)
            if y + row <= size and size * size >= area:
                break
            size *= 2
        atlas = Image.new("RGBA", (size, size))
        for (e, side, i), (x, y) in zip(order, pos):
            atlas.paste(i, (x, y))
            k = 16 / size
            if HOT:
                e["light_emission"] = 12
            e["faces"][side] = {"uv": [round(v, 4) for v in (x * k, y * k, (x + i.width) * k, (y + i.height) * k)], "texture": "#all"}
        save(atlas, f"{root}/textures/item/{self.name}.png")
        dump(f"{root}/models/item/{self.name}.json", {
            "textures": {"particle": f"{NS}:item/{self.name}", "all": f"{NS}:item/{self.name}"},
            "elements": self.elements, "display": self.display})
        dump(f"{root}/items/{self.name}.json", {"model": {"type": "minecraft:model", "model": f"{NS}:item/{self.name}"}})
        print(self.name, len(self.elements), "elements, texture", size)


def split(img):
    """Picture without the glow marks, and its labPBR map: alpha is the emission, 0 is none"""
    px = np.array(img)
    glow = px[..., 3] == GLOW
    px[glow, 3] = 255
    light = np.zeros_like(px)
    light[..., 3] = np.where(glow, (60 + 140 * (px[..., :3] @ (.3, .59, .11)) / 255) * (.5 if HOT else 1), 0)
    return Image.fromarray(px, "RGBA"), Image.fromarray(light, "RGBA")


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img, light = split(img)
    img.save(path, optimize=True)
    if light.getchannel(3).getbbox():
        light.save(path[:-4] + "_s.png", optimize=True)  # shaders read this name


def dump(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, separators=(",", ":"))


def display(gui, shift=0.0, hand=0.4):
    r3 = lambda s: [s, s, s]
    return {
        "gui": {"rotation": [18, 160, 0], "translation": [0, shift, 0], "scale": r3(gui)},
        "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": r3(hand)},
        "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": r3(gui * 1.15)},
        "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": r3(hand)},
        "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": r3(hand)},
        "firstperson_righthand": {"rotation": [0, 135, 0], "translation": [0, 2, 0], "scale": r3(hand)},
        "firstperson_lefthand": {"rotation": [0, 135, 0], "translation": [0, 2, 0], "scale": r3(hand)},
        "head": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": r3(1.06)}}


def rz(angle, *o):
    return {"origin": list(o), "axis": "z", "angle": angle}


def rx(angle, *o):
    return {"origin": list(o), "axis": "x", "angle": angle}


def small_ornament(m):
    """Diamond: one modest ornament on each side of the helmet, netherite keeps the big ones"""
    m.add((14.8, 9.0, 6.0), (15.4, 12.0, 9.0), mat="gold", mirror=True)
    if DESIGN == "nether":
        for z, h in ((6.0, 2.6), (7.2, 4.2), (8.4, 3.0)):
            m.add((15.2, 11.0, z), (16.0, 11.0 + h, z + 1.0), mat="gem", rot=rz(-22.5, 15.2, 11, z), mirror=True, emit=14)
    elif DESIGN == "sculk":
        m.add((15.2, 10.0, 7.0), (16.8, 11.2, 8.0), mat="gold", mirror=True)
        m.add((16.2, 11.2, 7.0), (17.2, 14.6, 8.0), mat="gold", mirror=True)
        m.add((16.2, 14.6, 7.0), (17.2, 16.0, 8.0), mat="gem", mirror=True, emit=12)
    elif DESIGN == "end":
        m.add((15.1, 9.8, 7.0), (16.1, 10.8, 13.0), mat="gold", rot=rx(-45, 15, 10.3, 7), mirror=True)
        m.add((15.0, 9.7, 11.6), (16.2, 10.9, 13.2), mat="gem", rot=rx(-45, 15, 10.3, 7), mirror=True, emit=12)
    else:
        for i, (l, a) in enumerate(((5.6, 45), (4.8, 22.5))):
            y = 10.8 - i * 1.3
            m.add((15.2 - i * .1, y - .65, 7.2), (15.9 - i * .1, y + .65, 7.2 + l), mat="netherite" if i else "gold", rot=rx(-a, 15, y, 7.2), mirror=True)
    m.add((15.2, 9.7, 6.7), (15.8, 11.3, 8.3), mat="gem", mirror=True, emit=8)


def helmet():
    """Front is north, the head fills about 2.5..13.5 on every axis"""
    m = Model(f"{NAME}_helmet{suffix()}", display(0.62, -0.9))
    side = Panel(10.5, 11.6)
    side.trimmed(side.all(), 0.4, bevel=1.1, base=0.5)
    if TIER == "netherite":
        side.gem(5.2, 7.6, 1.2, 1.7, 0.45)
    m.add((1, 1.6, 4.5), (1.9, 13.2, 15), paint={"west": side, "east": side}, mirror=True)
    back = Panel(12.2, 12)
    back.trimmed(back.all(), 0.4, bevel=1.1)
    if TIER not in ("iron", "copper"):
        back.gold(back.symline([(1.2, 3.0), (4.6, 5.0)], .6) | back.symline([(1.2, 5.5), (4.6, 7.5)], .6) | back.symline([(1.2, 8.0), (4.6, 10.0)], .6), bevel=.3)
    m.add((1.9, 1.2, 14.1), (14.1, 13.2, 15), paint={"south": back})
    # neck guard
    m.add((1.2, 0.6, 14.6), (14.8, 2.8, 15.4), trim=.3, rot=rx(-22.5, 8, 2.8, 15))
    # open face: the skin shows between 2 and 14, up to the hairline
    m.add((0.8, 2.4, 1.0), (1.7, 12.2, 5.0), trim=.3, mirror=True)
    m.add((0.8, 2.4, 0.7), (1.9, 12.2, 1.3), mat="gold", mirror=True)
    # dome
    m.add((1.0, 12.8, 1.0), (15.0, 14.9, 15.0))
    m.add((2.8, 14.9, 2.6), (13.2, 15.5, 13.4))
    # crown band with points
    m.add((0.6, 12.0, 0.6), (1.2, 13.3, 15.4), mat="gold", mirror=True)
    m.add((0.6, 12.0, 14.8), (15.4, 13.3, 15.4), mat="gold")
    m.add((0.6, 12.0, 0.5), (15.4, 13.3, 1.1), mat="gold")
    for x, h in ((0.9, 1.6), (3.0, 2.0), (5.1, 2.5)) if TIER == "netherite" else ((3.6, 1.2), (5.3, 1.9)) if TIER == "diamond" else ((5.2, 1.5),) if TIER == "gold" else ():
        for i, (w, k) in enumerate(((1.6, .45), (1.0, .75), (.5, 1.0))):
            c = x + 0.8
            m.add((c - w / 2, 13.3 + h * (0, .45, .75)[i], 0.5 + i * .05), (c + w / 2, 13.3 + h * k, 1.1 - i * .05), mat="gold", mirror=True)
        m.add((c - .35, 12.3, .25), (c + .35, 13.0, .6), mat="gem", mirror=True, emit=8)
    for z in (3.0, 6.3, 9.7, 13.0) if TIER == "netherite" else ():
        for w, y0, y1 in ((1.6, 13.3, 14.1), (.9, 14.1, 14.8), (.4, 14.8, 15.3)):
            m.add((0.6, y0, z - w / 2), (1.2, y1, z + w / 2), mat="gold", mirror=True)
    # brow gem
    if emblems():
        m.add((6.7, 12.2, 0.0), (9.3, 14.8, 0.8), mat="gold", rot=rz(45, 8, 13.5, 0))
        m.add((7.15, 12.65, -0.4), (8.85, 14.35, 0.4), mat="gem", rot=rz(45, 8, 13.5, 0), emit=12)
    # crest
    for z0, z1, y1 in ((2.4, 5.0, 16.0), (5.0, 8.6, 16.6), (8.6, 11.8, 16.9), (11.8, 14.6, 16.3)) if TIER in ("netherite", "diamond") else ((2.4, 14.9, 15.9),) if TIER != "copper" else ():
        m.add((7.4, 14.9, z0), (8.6, y1, z1))
        m.add((7.2, y1, z0 - .1), (8.8, y1 + .4, z1 + .1), mat="gold")
    m.add((7.2, 5.0, 14.9), (8.8, 16.3 if TIER != "copper" else 14.9, 15.5), mat="gold")
    socket = lambda: m.add((14.8, 8.6, 5.8), (15.5, 12.2, 9.4), mat="gold", mirror=True)
    if TIER != "netherite":
        if DESIGN or TIER == "diamond":
            small_ornament(m)
    elif DESIGN == "end":
        # dragon horns, swept back
        socket()
        y, z, size = 11.0, 7.0, 2.6
        for i, (a, l) in enumerate(((22.5, 3.0), (22.5, 3.0), (45, 2.8), (45, 2.6), (22.5, 2.6))):
            ny, nz = y + l * math.sin(math.radians(a)), z + l * math.cos(math.radians(a))
            cy, cz, h = (y + ny) / 2, (z + nz) / 2, size / 2
            m.add((15.2, cy - h, cz - l / 2 - .2), (15.2 + size * .8, cy + h, cz + l / 2 + .2), mat="gold" if i == 4 else "netherite", rot=rx(-a, 15, cy, cz), mirror=True)
            if i < 4:
                m.add((15.05, cy - h - .15, cz - .25), (15.35 + size * .8, cy + h + .15, cz + .25), mat="gem" if i % 2 else "gold", rot=rx(-a, 15, cy, cz), mirror=True, emit=8 if i % 2 else 0)
            y, z, size = ny, nz, size * .8
        # end crystal floating over the crown
        m.add((6.9, 18.2, 6.9), (9.1, 20.4, 9.1), mat="gem", rot={"origin": [8, 19.3, 8], "axis": "y", "angle": 45}, emit=14)
        for t in ((6.5, 17.8, 7.7), (6.5, 20.4, 7.7)):
            m.add(t, (9.5, t[1] + .4, 8.3), mat="gold")
    elif DESIGN == "nether":
        # upright demon horns with burning tips
        socket()
        x, y, size, z = 15.0, 10.4, 3.0, 7.6
        for i, (a, l) in enumerate(((22.5, 1.8), (45, 1.8), (67.5, 2.0), (90, 2.2), (90, 2.0), (112.5, 2.0))):
            nx, ny = x + l * math.cos(math.radians(a)), y + l * math.sin(math.radians(a))
            cx, cy, h, L = (x + nx) / 2, (y + ny) / 2, size / 2, l / 2 + .25
            flat = a <= 45
            m.add((cx - (L if flat else h), cy - (h if flat else L), z - h), (cx + (L if flat else h), cy + (h if flat else L), z + h), mat="gem" if i > 3 else "netherite",
                  rot=rz(a if flat else a - 90, cx, cy, z), mirror=True, emit=14 if i > 3 else 0)
            x, y, size = nx, ny, size * .86
        # flames as crest
        for z0, h in ((2.6, 1.6), (4.6, 2.8), (6.8, 2.2), (9.0, 3.4), (11.4, 2.4)):
            m.add((7.5, 16.4, z0), (8.5, 17.0 + h, z0 + 1.3), mat="gem", rot=rx(22.5, 8, 16.5, z0 + .6), emit=14)
    elif DESIGN == "sculk":
        # antlers of the warden
        socket()
        for a, b, mat, e in (((15.2, 9.6, 7.0), (17.4, 11.6, 8.4), "netherite", 0), ((16.6, 10.4, 7.0), (18.4, 17.6, 8.4), "netherite", 0), ((18.2, 12.4, 7.2), (20.6, 13.8, 8.2), "netherite", 0),
                             ((19.6, 13.4, 7.2), (20.8, 16.4, 8.2), "netherite", 0), ((18.2, 15.4, 7.2), (19.6, 16.6, 8.2), "netherite", 0), ((15.6, 14.0, 7.2), (16.8, 15.2, 8.2), "netherite", 0),
                             ((16.8, 17.6, 7.1), (18.2, 19.4, 8.3), "gem", 12), ((19.7, 16.4, 7.3), (20.7, 17.8, 8.1), "gem", 12), ((17.0, 11.4, 6.8), (18.0, 16.6, 7.0), "gem", 10), ((17.0, 11.4, 8.4), (18.0, 16.6, 8.6), "gem", 10)):
            m.add(a, b, mat=mat, emit=e, mirror=True)
    elif DESIGN == "vote":
        # wings
        socket()
        for i, (l, a) in enumerate(((9.0, 45), (8.4, 22.5), (7.2, 0))):
            y, w = 11.4 - i * 1.5, 1.7
            m.add((15.3 - i * .1, y - w / 2, 7.6), (16.1 - i * .1, y + w / 2, 7.6 + l), mat="gold" if i != 1 else "netherite", rot=rx(-a, 15, y, 7.6), mirror=True)
            m.add((15.25 - i * .1, y - w / 2 - .15, 7.6 + l - .9), (16.2 - i * .1, y + w / 2 + .15, 7.6 + l), mat="gem", rot=rx(-a, 15, y, 7.6), mirror=True, emit=8)
    else:
        # horns, segments follow a curve outwards, up and back in
        x, y, size, z = 15.0, 10.4, 2.8, 7.6
        m.add((14.8, 8.6, 5.8), (15.5, 12.2, 9.4), mat="gold", mirror=True)
        for i, (a, l) in enumerate(((0, 1.5), (22.5, 1.5), (45, 1.6), (67.5, 1.7), (90, 1.7), (112.5, 1.6), (112.5, 1.4))):
            nx, ny = x + l * math.cos(math.radians(a)), y + l * math.sin(math.radians(a))
            cx, cy, s, L = (x + nx) / 2, (y + ny) / 2, size / 2, l / 2 + .2
            if a <= 45:
                f, t, r = (cx - L, cy - s, z - s), (cx + L, cy + s, z + s), a
            else:
                f, t, r = (cx - s, cy - L, z - s), (cx + s, cy + L, z + s), a - 90
            m.add(f, t, mat="gold" if i == 6 else "netherite", rot=rz(r, cx, cy, z) if r else None, mirror=True)
            if i in (1, 3, 5):
                g = .15
                if a <= 45:
                    f, t = (cx - .22, cy - s - g, z - s - g), (cx + .22, cy + s + g, z + s + g)
                else:
                    f, t = (cx - s - g, cy - .22, z - s - g), (cx + s + g, cy + .22, z + s + g)
                m.add(f, t, mat="gold", rot=rz(r, cx, cy, z) if r else None, mirror=True)
            x, y, size = nx, ny, size * .82
        # swept back feathers behind the horns
        for i, (l, a, mat) in enumerate(((4.6, 45, "gold"), (5.0, 67.5, "netherite"), (4.2, 90, "gold"))):
            y0, w = 9.4 - i * 1.4, 1.4
            o = [15, y0, 11.6]
            if a == 45:
                m.add((15.0, y0 - .5, 11.6 - w / 2), (15.7, y0 + l, 11.6 + w / 2), mat=mat, rot={"origin": o, "axis": "x", "angle": 45}, mirror=True)
            else:
                m.add((15.0 - i * .1, y0 - w / 2, 11.1), (15.7 - i * .1, y0 + w / 2, 11.6 + l), mat=mat, rot={"origin": o, "axis": "x", "angle": a - 90}, mirror=True)
    return m


def crop(panel, x, y, w, h):
    return panel.image().crop((round(x * TEXELS), round(y * TEXELS), round((x + w) * TEXELS), round((y + h) * TEXELS)))


def chestplate(front, back, side, outer, afront, aback, atop):
    m = Model(f"{NAME}_chestplate{suffix()}", display(0.68, -0.6))
    m.add((4, 1.5, 5.6), (12, 13.5, 10.4), paint={"north": front, "south": back, "west": side, "east": side})
    for x in (0,):
        m.add((12, 7.0, 5.2), (16.4, 13.9, 10.8), paint={"north": crop(afront, 0, 0, 4, 6), "south": crop(aback, 0, 0, 4, 6), "east": crop(outer, 0, 0, 4, 6), "west": crop(outer, 0, 0, 4, 6), "up": atop}, mirror=True, skip=("down",))
    # raised parts
    m.add((11.6, 13.6, 4.8), (16.9, 14.6, 11.2), trim=.3, rot=rz(-22.5, 14, 14, 8), mirror=True)
    if emblems():
        m.add((6.9, 8.8, 4.6), (9.1, 11.0, 5.8), mat="gold", rot=rz(45, 8, 9.9, 5))
        m.add((7.25, 9.15, 4.1), (8.75, 10.65, 5.2), mat="gem", rot=rz(45, 8, 9.9, 5), emit=12)
    m.add((4.4, 13.3, 5.0), (11.6, 14.6, 5.9), mat="gold")
    m.add((4.4, 13.3, 9.8), (11.6, 15.2, 10.9), mat="gold")
    return m


def leggings(lfront, louter, lback, bfront, bside):
    m = Model(f"{NAME}_leggings{suffix()}", display(0.82, 0.2))
    m.add((3.7, 11.6, 5.4), (12.3, 15.0, 10.6), paint={"north": crop(bfront, 0, 8, 8, 3.2), "south": crop(bside, 0, 8, 4, 3.2), "east": crop(bside, 0, 8, 4, 3.2), "west": crop(bside, 0, 8, 4, 3.2)})
    m.add((8.4, 1.0, 5.7), (12.2, 12.0, 10.3), paint={"north": crop(lfront, 0, 0, 4, 11), "south": crop(lback, 0, 0, 4, 11), "east": crop(louter, 0, 0, 4, 11), "west": crop(lback, 0, 0, 4, 11)}, mirror=True)
    if emblems():
        m.add((8.9, 5.2, 4.8), (11.7, 8.0, 5.9), mat="gold", rot=rz(45, 10.3, 6.6, 5), mirror=True)
        m.add((9.5, 5.8, 4.3), (11.1, 7.4, 5.2), mat="gem", rot=rz(45, 10.3, 6.6, 5), mirror=True, emit=12)
    return m


def boots(front, outer, back, inner):
    """Straight like the worn boots, which cannot have a toe or anything else that sticks out"""
    m = Model(f"{NAME}_boots{suffix()}", display(0.9, 1.2))
    m.add((8.8, 1.0, 5.7), (13.2, 9.0, 10.3), paint={"north": crop(front, 0, 6.6, 4, 5.4), "south": crop(back, 0, 6.6, 4, 5.4), "east": crop(outer, 0, 6.6, 4, 5.4), "west": crop(inner, 0, 6.8, 4, 5.2)}, mirror=True)
    m.add((8.5, 8.4, 5.3), (13.5, 9.8, 10.7), mat="gold", mirror=True)
    if emblems():
        m.add((10.0, 9.4, 4.9), (12.0, 11.4, 5.7), mat="gold", rot=rz(45, 11, 10.4, 5.3), mirror=True)
        m.add((10.4, 9.8, 4.5), (11.6, 11.0, 5.3), mat="gem", rot=rz(45, 11, 10.4, 5.3), mirror=True, emit=12)
    m.add((8.6, 0.4, 5.5), (13.4, 1.0, 10.5), mat="dark", mirror=True)
    return m


def generate(root, tier, design=None):
    start(tier, design)
    name = NAME + suffix()
    bf, bb, bs = body_front(), body_back(), body_side()
    ao, af, ai, ab, at = arm("outer"), arm("front"), arm("inner"), arm("back"), arm_top()
    lo, lf, li, lb = leg("outer"), leg("front"), leg("inner"), leg("back")
    bo, bof, bi, bob = boot("outer"), boot("front"), boot("inner"), boot("back")
    beltf, belts = belt("front", 8), belt("side", 4)
    eq = f"{root}/textures/entity/equipment"
    s = sheet()
    box(s, 16, 16, 8, 12, 4, bs, bf, bs, bb, body_top(), body_bottom())
    box(s, 40, 16, 4, 12, 4, ao, af, ai, ab, at)
    box(s, 0, 16, 4, 12, 4, bo, bof, bi, bob, None, sole())
    save(s, f"{eq}/humanoid/{name}.png")
    s = sheet()
    box(s, 16, 16, 8, 12, 4, belts, beltf, belts, belt("back", 8))
    box(s, 0, 16, 4, 12, 4, lo, lf, li, lb)
    save(s, f"{eq}/humanoid_leggings/{name}.png")
    if TIER == "netherite":
        s = sheet()
        # The elytra box is 4 pixels thick. Only its outer face and a narrow hem are drawn, so it looks like cloth
        def hem(x):
            e = Panel(2, 20)
            return e.gold(e.poly((x, 0), (x + .5, 0), (x + .5, 18.6), (x, 18.6)), bevel=0.5)
        clear = Panel(10, 20)
        box(s, 22, 0, 10, 20, 2, hem(0), clear, hem(1.5), mantle())
        save(s, f"{eq}/wings/{name}.png")
    layer = [{"texture": f"{NS}:{name}"}]
    dump(f"{root}/equipment/{name}.json", {"layers": {"humanoid": layer, "humanoid_leggings": layer}})
    if TIER == "netherite":
        dump(f"{root}/equipment/{name}_mantle.json", {"layers": {"humanoid": layer, "humanoid_leggings": layer, "wings": layer}})
    for model in (helmet(), chestplate(bf, bb, bs, ao, af, ab, at), leggings(lf, lo, lb, beltf, belts), boots(bof, bo, bob, bi)):
        model.write(root)


if __name__ == "__main__":
    with Pool() as pool:
        pool.starmap(generate, [(sys.argv[1], t, d) for t in TIERS for d in (None, *DESIGNS)])
