#!/usr/bin/env python3
"""Imperial small parts of the forge: star cores, ring core, padding, end steel, rods and the hot wok and stockpot.

Usage: gen_imperial_parts.py <assets/kaleidoscope_smithing>   (needs numpy, scipy, pillow)
"""
import math
import sys
from multiprocessing import Pool

import numpy as np
from scipy.ndimage import distance_transform_edt

import gen_imperial_armor as art
from gen_imperial_armor import CLOTH, DARK, GEM, N, NETHERITE, Model
from gen_imperial_weapons import FLAT, TIERS, Part, blank, extrude


def hot_rod(root, tier):
    art.start(tier, None, True)
    m = Model(f"imperial_hot_{tier}_rod_head", FLAT)
    turn = art.rz(-45, 8, 8, 8)
    m.add((7.2, 0, 7.2), (8.8, 16, 8.8), rot=turn)
    for y in (.6, 4.6, 10.6, 14.6):  # hammered collars
        m.add((6.9, y, 6.9), (9.1, y + .8, 9.1), mat="gold", rot=turn)
    m.write(root)


def hot_pot(root, kind):
    art.start("iron", None, True)
    m = Model(f"imperial_hot_iron_{kind}_head", FLAT)
    body, belly, trim, hole = Part(), Part(), Part(), Part()
    if kind == "wok":
        shape = body.both((0, 1.4), (4.6, 1.4), (6, 3.4), (6.2, 9), (0, 9))
        body.plate(body.both((0, 10.2), (5.2, 10.2), (4.2, 12.4), (1.8, 13.4), (0, 13.4)), bevel=1.4)
        trim.gold(trim.both((0, 8.8), (6.8, 8.8), (6.8, 10.3), (0, 10.3)) | trim.both((0, 13.2), (1.2, 13.2), (1.2, 14.8), (0, 14.8)), bevel=.5)
        trim.gold(trim.stroke([(6, 8), (7.4, 7.4), (7.4, 4.6), (6, 4)], 1), bevel=.4)
    else:
        shape = body.both((0, 2.6), (3.8, 2.6), (5, 4.4), (5.2, 11.6), (0, 11.6))
        trim.gold(trim.both((0, 11.2), (5.8, 11.2), (5.8, 13), (0, 13)), bevel=.5)
        trim.gold(trim.both((2.6, 1.2), (4, 1.2), (4, 3.4), (2.6, 3.4)) | trim.both((0, 5.6), (5.3, 5.6), (5.3, 6.6), (0, 6.6)), bevel=.4)
        trim.gold(trim.stroke([(5, 10), (6.6, 9.6), (6.6, 8), (5, 7.6)], .9), bevel=.4)
        hole.plate(hole.both((0, 11.7), (4.6, 11.7), (4.6, 12.5), (0, 12.5)), DARK, bevel=.4, base=.2)
    body.plate(shape, bevel=1.6)
    belly.plate(shape & (np.abs(belly.x) < 4), bevel=1.2, base=.62)
    extrude(m, body, 6.2, 9.8)
    extrude(m, belly, 5.4, 10.6)
    extrude(m, trim, 5.8, 10.2)
    extrude(m, hole, 5.7, 10.3)
    m.write(root)


def star(p, long, short, turn=0.0):
    """Four points"""
    at = lambda k: ((long, short)[k % 2], math.tau * k / 8 + turn)
    return p.shape_of(*[(r * math.sin(a), 8 + r * math.cos(a)) for r, a in map(at, range(8))])


def star_core(root, hot):
    art.start("netherite", "end", hot)
    if not hot:
        NETHERITE.use("2a0e4a 4b1f7e 7435b4 9d5ce0 c08ff4 dfc4ff f8f0ff")
        GEM.use("7a3fd0 a878ee cfb0ff ead9ff fbf6ff ffffff")
    art.DESIGN = None  # no specks, the heart glows
    m = Model("imperial_glowing_star_core" if hot else "imperial_nether_star_core", FLAT)
    back, body, trim, heart = Part(), Part(), Part(), Part()
    back.gold(star(back, 4.8, 2.6, math.pi / 4), bevel=.6)
    angle = np.arctan2(body.x, body.y - 8) % (math.pi / 2)
    body.facets(star(body, 7.6, 2.8), angle < math.pi / 4)
    trim.gold(star(trim, 5.4, 2.4), bevel=.3)
    heart.plate(star(heart, 4.2, 1.7), GEM, bevel=1, base=.6, grain=0, shadow=0)
    extrude(m, back, 7.3, 8.7)
    extrude(m, body, 6.9, 9.1)
    extrude(m, trim, 6.5, 9.5)
    extrude(m, heart, 6.2, 9.8, 12)
    m.write(root)


def ring_core(root):
    art.start("netherite", None)
    m = Model("imperial_ring_core", FLAT)
    stone, trim, heart = Part(), Part(), Part()
    ax, ay = np.abs(stone.x), np.abs(stone.y - 8)
    octagon = lambda a: (ax < a) & (ay < a) & (ax + ay < a * 1.45)
    stone.plate(octagon(5), DARK, bevel=1.2, base=.5)
    trim.gold(octagon(5) & ~octagon(4.1), bevel=.4)
    trim.gold((ax < .7) & (ay < 5) & (ay > 2.4) | (ay < .7) & (ax < 5) & (ax > 2.4), bevel=.3)
    heart.plate(ax + ay < 2.9, GEM, bevel=1.2, base=.5, grain=0, shadow=0)
    extrude(m, stone, 6.9, 9.1)
    extrude(m, trim, 6.6, 9.4)
    extrude(m, heart, 6.2, 9.8, 12)
    m.write(root)


def wing_core(root):
    """Star heart in a gold ring between two folded wings"""
    art.start("netherite", None)
    CLOTH.use("2c2140 47366a 6a5596 9a86c2 c8b8e4 ece4fa")
    GEM.use("7a3fd0 a878ee cfb0ff ead9ff fbf6ff ffffff")
    m = Model("imperial_wing_core", FLAT)
    wing, bone, ring, heart = Part(), Part(), Part(), Part()
    for k, (tip, low) in enumerate((((7.4, 14.6), 9.4), ((7.2, 11), 6.6), ((6.2, 7.2), 4), ((4.6, 3.6), 1.8))):  # feathers, the upper ones on top
        wing.plate(wing.both((1.2, 11.4 - k * 1.4), tip, (tip[0] - .6, tip[1] - 2.4), (1.2, low)), CLOTH, bevel=.7, base=.62 - .07 * k, shadow=.4)
    bone.gold(bone.stroke([(1.6, 9.6), (4, 12.6), (7.2, 14.8)], 1), bevel=.4)
    d = np.hypot(ring.x, ring.y - 8)
    ring.gold((d < 3.4) & (d > 1.8), bevel=.5)
    ring.gold(ring.both((0, 2.6), (.9, 3.6), (.7, 5), (0, 5)) | ring.both((0, 13.4), (.9, 12.4), (.7, 11), (0, 11)), bevel=.4)
    heart.plate(star(heart, 3.1, 1.5), GEM, bevel=1, base=.6, grain=0, shadow=0)
    extrude(m, wing, 7.2, 8.8)
    extrude(m, bone, 6.9, 9.1)
    extrude(m, ring, 6.5, 9.5)
    extrude(m, heart, 6.2, 9.8, 12)
    m.write(root)


def padding(root):
    """Quilted leather vest"""
    art.start("iron", None)
    CLOTH.use("3a2212 5e3a1f 86582f a97843 c9995f e4c08c")
    DARK.use("1c0f08 2e1a0e 452817 5e3a22 7a5030 966a44")
    m = Model("imperial_armor_padding", FLAT)
    vest, seam, trim = Part(), Part(), Part()
    shape = vest.both((0, 1), (5.2, 1), (4.8, 4), (4.4, 8), (6, 10.6), (5.8, 13.6), (4, 15), (2, 15), (1.4, 13), (0, 12.2))
    stitch = lambda v: np.abs(v % 4 - 2) > 1.65
    vest.plate(shape, DARK, bevel=.5, base=.4)
    vest.plate(shape & ~stitch(vest.x + vest.y) & ~stitch(vest.x - vest.y), CLOTH, bevel=1.1, base=.55, grain=.015, shadow=0)
    seam.plate(shape & (distance_transform_edt(shape) / N < .8), DARK, bevel=.4, base=.6)
    seam.plate(seam.both((0, 4.4), (4.9, 4.4), (4.7, 5.8), (0, 5.8)), DARK, bevel=.4, base=.7)
    trim.gold(trim.both((0, 4.1), (1.1, 4.1), (1.1, 6.1), (0, 6.1)), bevel=.3)
    extrude(m, vest, 6.8, 9.2)
    extrude(m, seam, 6.5, 9.5)
    extrude(m, trim, 6.2, 9.8)
    m.write(root)


def shard(root):
    """Splinter of end steel, a small one at its side"""
    art.start("netherite", "end")
    NETHERITE.use("241638 43295f 654389 8a66b0 b094d2 d6c4ec f6effc")
    m = Model("imperial_end_steel_shard", FLAT)
    body, side, vein = Part(), Part(), Part()
    c, s = math.cos(.6), -math.sin(.6)  # leans right in the inventory
    lean = lambda *pts: [(x * c + y * s, 8 - x * s + y * c) for x, y in pts]
    across = body.x * c - (body.y - 8) * s
    body.facets(body.shape_of(*lean((-1.8, -7.6), (.8, -6.8), (2.1, -2), (1.7, 3.4), (.2, 8.2), (-1.5, 3), (-2.2, -2.4))), across < 0)
    side.facets(side.shape_of(*lean((1.6, -6.4), (3.4, -5), (3.9, -1.6), (3, 2), (1.8, -2))), across < 2.7)
    vein.plate(vein.shape_of(*lean((-.5, -4.6), (.3, -4), (.35, 1.6), (-.1, 4.4), (-.5, 1.4))), GEM, bevel=.5, base=.6, grain=0, shadow=0)
    extrude(m, side, 7.3, 8.7)
    extrude(m, body, 6.9, 9.1)
    extrude(m, vein, 6.6, 9.4, 10)
    m.write(root)


def run(job):
    job[0](sys.argv[1], *job[1:])


if __name__ == "__main__":
    jobs = [(hot_rod, t) for t in TIERS] + [(blank, "rod", t) for t in TIERS]
    jobs += [(blank, k, "iron") for k in ("wok", "stockpot", "star_core")] + [(hot_pot, "wok"), (hot_pot, "stockpot"), (star_core, False), (star_core, True), (ring_core,), (wing_core,), (padding,), (shard,)]
    with Pool(6) as pool:
        pool.map(run, jobs, 1)
