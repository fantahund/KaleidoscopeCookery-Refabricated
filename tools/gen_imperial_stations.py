#!/usr/bin/env python3
"""Imperial forge stations, smithing hammer and tongs.

Usage: gen_imperial_stations.py <assets/kaleidoscope_smithing>   (needs numpy, scipy, pillow)

Liquids, workpieces and hitboxes are placed by the plugin, so the surfaces they touch keep the size and height of the first models:
anvil face y 14, table top y 15, casting bed y 11, tub x 2.5..8.5 z 3.5..12.5, grindstone top y 12, crucible pit -11..27 above y 4.
"""
import math
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

import gen_imperial_armor as art
from gen_imperial_armor import CLOTH, DARK, GEM, GOLD, N, NETHERITE, SUPER, Model, Panel, rx, rz
from gen_imperial_weapons import Part, extrude, haft

SIDES = ("north", "south", "east", "west")


def r3(s):
    return [s, s, s]


def block_display(size):
    return {"gui": {"rotation": [30, 225, 0], "translation": [0, -1.5 if size < .5 else 0, 0], "scale": r3(.625 * size)},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": r3(round(.25 * size, 3))},
            "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": r3(.5 * size)},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": r3(.375 * size)},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": r3(.4 * size)}}


def hand_display(lift, near):
    side = lambda y, z: {"rotation": [0, y, z]}
    third, first = {"translation": [0, lift, .9], "scale": r3(.78)}, {"translation": [1.13, near, 1.13], "scale": r3(.64)}
    return {"gui": {"rotation": [20, -28, -45], "translation": [-1.3, -1.5, 0], "scale": r3(.74)},
            "ground": {"rotation": [0, 0, -45], "translation": [0, 2.8, 0], "scale": r3(.52)},
            "fixed": {"rotation": [0, 0, -45], "translation": [-1.2, -1.3, 0], "scale": r3(.76)},
            "thirdperson_righthand": side(-90, 15) | third, "thirdperson_lefthand": side(90, -15) | third,
            "firstperson_righthand": side(-90, -15) | first, "firstperson_lefthand": side(90, 15) | first}


def start(name, display):
    art.start("netherite", None)
    NETHERITE.use("131418 24262c 393c44 535761 727783 9aa0ac d3d8e0")
    DARK.use("0b090d 19161c 29252d 3b3640 524c58 6f6876")  # blackstone
    CLOTH.use("1e1109 382011 533218 704724 8f6038 b27f4d")  # wood
    GEM.use("7a1600 c23600 f56200 ff9416 ffcb3d fff3b0")  # embers
    return Model(name, display)


def grid(p):
    yy, xx = np.mgrid[:p.shape[0], :p.shape[1]]
    return xx / N, yy / N


def bricks(w, h, bw=4.0, bh=2.75, base=.5, mat=DARK):
    p = Panel(w, h)
    x, y = grid(p)
    row = np.floor(y / bh).astype(int)
    x = x + (row % 2) * bw / 2
    col = np.floor(x / bw).astype(int)
    joint = (x % bw < .5) | (y % bh < .5)
    tone = art.RNG.uniform(-.1, .1, (row.max() + 1, col.max() + 1))[row, col]
    p.plate(p.all(), mat, bevel=.1, base=base - .36, shadow=0)
    return p.plate(~joint, mat, bevel=.5, base=base + tone, shadow=0)


def planks(w, h, upright=True, pw=3.0, base=.5):
    p = Panel(w, h)
    x, y = grid(p)
    across = x if upright else y
    board = np.floor(across / pw).astype(int)
    grain = gaussian_filter(art.RNG.normal(size=p.shape), (4 * SUPER, .5 * SUPER) if upright else (.5 * SUPER, 4 * SUPER))
    tone = art.RNG.uniform(-.07, .07, board.max() + 1)[board] + .07 * grain / grain.std()
    p.plate(p.all(), CLOTH, bevel=.1, base=.1, shadow=0)
    return p.plate((across % pw >= .5) | (board == 0), CLOTH, bevel=.4, base=base + tone, grain=0, shadow=0)


def around(make):
    """Same panel on all four sides"""
    return {k: make for k in SIDES}


def steel(w, h, trim=.5, gem=None, base=.5):
    p = Panel(w, h)
    p.trimmed(p.all(), trim, bevel=.7, base=base)
    if gem:
        p.gem(w / 2, h * gem, min(1.1, w * .22), 1.7)
    return p


def flame(p, x, y, s):
    """Forge emblem: a flame over a golden bowl, y is its foot"""
    at = lambda *pts: p.poly(*[(x + a * s, y - b * s) for a, b in pts]) | p.poly(*[(x - a * s, y - b * s) for a, b in pts])
    p.gold(at((0, 0), (1.4, 0), (3, 2), (3, 2.8), (0, 2.8)), bevel=.4)
    return p.plate(at((0, 2.8), (2.1, 2.8), (2.4, 4.2), (1.6, 6), (1.3, 5.2), (.7, 7.4), (0, 8.8)), GEM, bevel=.8, base=.5, grain=0, shadow=0)


def crucible(root):
    m = start("imperial_forge_crucible", block_display(.384))
    # plinth and walls around the pit
    plinth = bricks(48, 4, 8, 4, .56)
    m.add((-16, 0, -16), (32, 4, 32), paint=around(plinth) | {"up": bricks(48, 48, 6, 6, .34)})
    outer = {w: bricks(w, 22) for w in (46, 38, 16)}
    inner = {w: bricks(w, 22, base=.36) for w in (46, 38, 16, 11)}
    m.add((-15, 4, 27), (31, 26, 31), mat="dark", paint={"south": outer[46], "north": inner[46]}, skip=("up", "down"))
    m.add((-15, 4, -11), (-11, 26, 27), mat="dark", paint={"west": outer[38], "east": inner[38]}, skip=("up", "down"))
    m.add((27, 4, -11), (31, 26, 27), mat="dark", paint={"east": outer[38], "west": inner[38]}, skip=("up", "down"))
    m.add((0, 4, -15), (16, 26, -11), mat="dark", paint={"north": outer[16], "south": inner[16]}, skip=("up", "down"))
    m.add((-11, 4, -13.5), (0, 26, -11), mat="dark", paint={"south": inner[11], "north": inner[11]}, mirror=True, skip=("up", "down"))
    # rim
    m.add((-15.5, 26, 26.5), (31.5, 27.2, 31.5), trim=.5)
    m.add((-15.5, 26, -10.5), (-10.5, 27.2, 26.5), trim=.5, mirror=True)
    m.add((-11, 26, -15.5), (27, 27.2, -10.5), trim=.5)
    # corner pillars
    pillar = steel(5.2, 23, .5)
    pillar.gem(2.6, 5, 1.1, 2)
    pillar.gold(pillar.sym((1.3, 9), (1.8, 9), (1.8, 20.5), (1.3, 20.5)), bevel=.3)
    for z0 in (-16, 26.8):
        m.add((-16, 4, z0), (-10.8, 27, z0 + 5.2), paint=around(pillar), mirror=True, skip=("up", "down"))
        m.add((-16, 27, z0), (-10.7, 28.2, z0 + 5.2), mat="gold", mirror=True)
        m.add((-15, 28.2, z0 + 1), (-11.8, 29.4, z0 + 4.2), mirror=True)
        m.add((-14.3, 29.4, z0 + 1.7), (-12.5, 31.4, z0 + 3.5), mat="gem", emit=10, mirror=True)
    # ribs, belt and shields on the closed sides
    belt, rib = steel(38, 2, .5), steel(2.4, 22, .5)
    shield = Panel(7, 10)
    shield.trimmed(shield.poly((0, 0), (7, 0), (7, 6.5), (3.5, 10), (0, 6.5)), .5, bevel=.8)
    flame(shield, 3.5, 7.4, .68)
    m.add((-11, 14, 31), (27, 16, 31.5), paint={"south": belt})
    for x in (-3, 16.6):
        m.add((x, 4, 31), (x + 2.4, 26, 31.7), paint={"south": rib}, skip=("up", "down"))
    m.add((4.5, 10, 31), (11.5, 20, 32), paint={"south": shield}, skip=("north", "east", "west", "up", "down"))
    for west in (True, False):
        side = lambda a, b: (16 - b, 16 - a) if west else (a, b)
        face = "west" if west else "east"
        x0, x1 = side(31, 31.5)
        m.add((x0, 14, -11), (x1, 16, 27), paint={face: belt})
        x0, x1 = side(31, 31.7)
        for z in (-3, 16.6):
            m.add((x0, 4, z), (x1, 26, z + 2.4), paint={face: rib}, skip=("up", "down"))
        x0, x1 = side(31, 32)
        m.add((x0, 10, 4.5), (x1, 20, 11.5), paint={face: shield}, skip=tuple(s for s in (*SIDES, "up", "down") if s != face))
    # open gauges: the plugin raises the lava behind the bars
    post = steel(2, 22, .5)
    for x in (-11, -2):
        m.add((x, 4, -15.3), (x + 2, 26, -13.5), paint={"north": post}, mirror=True, skip=("up", "down"))
    m.add((-9, 24, -15.3), (-2, 26, -13.5), trim=.5, mirror=True)
    for y in (8.6, 13.6, 18.6):
        m.add((-9, y, -15.7), (-2, y + .8, -15.1), mat="gold", mirror=True)
    for x in (-7, -4.5):
        m.add((x, 4, -15.5), (x + .5, 24, -15), mirror=True)
    # dragon head, the metal runs out of its mouth (stream: x 7..9, y 14.2..16.2)
    skull, horns, eyes, teeth = Part(), Part(), Part(), Part()
    mouth = skull.both((0, 13.8), (1.5, 13.8), (1.5, 16.3), (0, 16.3))
    skull.plate(skull.both((0, 11.6), (1.8, 11.6), (2.6, 13), (4.4, 15.6), (4.8, 17.6), (3.6, 19.6), (1.6, 20.6), (0, 19.8)) & ~mouth, bevel=.8)
    skull.plate(skull.both((0, 16.3), (1.2, 16.3), (1.7, 17.6), (.9, 21.4), (0, 22)), bevel=.6, base=.66)
    horns.gold(horns.stroke([(3.4, 18.6), (5.2, 20), (6.2, 22), (5.8, 24.6)], 1.3) | horns.stroke([(4.4, 16.4), (6.4, 17)], .9) | horns.stroke([(4, 14.8), (5.6, 14.6)], .8), bevel=.5)
    eyes.plate(eyes.both((1.9, 17.6), (3.8, 18.8), (3.6, 17.8), (2.6, 17.1)), GEM, bevel=.4, base=.7, grain=0, shadow=0)
    teeth.gold(teeth.both((.9, 16.3), (1.5, 16.3), (1.5, 15)), bevel=.3)
    m.add((6.5, 13.8, -15.1), (9.5, 16.3, -15), mat="dark")
    extrude(m, horns, -15.6, -15)
    extrude(m, skull, -15.8, -15)
    extrude(m, teeth, -15.9, -15.4)
    extrude(m, eyes, -16, -15.5, 12)
    m.add((6.5, 12.8, -16), (9.5, 14, -15.3), trim=.5)
    m.write(root)


def casting_table(root):
    m = start("imperial_casting_table", block_display(1))
    leg = Panel(3, 9)
    leg.plate(leg.all(), bevel=.7)
    leg.gold(leg.sym((1.5, 2), (2.1, 2.8), (1.5, 6.5), (.9, 2.8)), bevel=.3)
    for z in (1, 12):
        m.add((1, 1.2, z), (4, 9, z + 3), paint=around(leg), mirror=True, skip=("up", "down"))
        m.add((.6, 0, z - .4), (4.4, 1.2, z + 3.4), mirror=True)
    m.add((2, 3, 2), (14, 4.5, 14), paint={"up": bricks(12, 12, 4, 4), **around(bricks(12, 1.5, 4, 3))})
    # ash and a few embers below the bed
    m.add((4.5, 4.5, 4.5), (11.5, 5.2, 11.5), mat="dark")
    for x, z, s in ((5.4, 6, 1.6), (8.4, 5.2, 1.4), (6.8, 8.6, 2), (9.4, 9, 1.4)):
        m.add((x, 5, z), (x + s, 5.8, z + s), mat="gem", emit=8)
    side = steel(14, 2, .5)
    m.add((1, 9, 1), (15, 11, 15), paint={"up": bricks(14, 14, 3.5, 3.5, .62), **around(side)})
    m.add((1, 11, 1), (15, 12.5, 3))
    m.add((1, 11, 3), (3, 12.5, 13), mirror=True)
    m.add((1, 11, 13), (6.8, 12.5, 15), mirror=True)
    m.add((6, 10.6, 13), (10, 11.15, 16), mat="dark")  # channel from the crucible
    m.add((6, 11.15, 13), (6.9, 13, 16), mat="gold", mirror=True)
    for z in (.7, 12.7):
        m.add((.7, 10.8, z), (3.3, 13, z + 2.6), mat="gold", mirror=True)
    front = Panel(5, 3)
    front.trimmed(front.poly((0, 0), (5, 0), (5, 1.4), (2.5, 3), (0, 1.4)), .5)
    front.gem(2.5, 1.2, .9, .9)
    m.add((5.5, 9.2, .5), (10.5, 12.2, 1), paint={"north": front}, skip=("south", "east", "west", "up", "down"))
    m.write(root)


def anvil(root):
    m = start("imperial_smithing_anvil", block_display(1))
    bark, rings = planks(12, 5, pw=2, base=.42), Panel(12, 12)
    x, y = grid(rings)
    rings.plate(rings.all(), CLOTH, bevel=.4, base=.62 + .12 * np.sin(np.hypot(x - 6, y - 6) * 4.2), grain=.02)
    m.add((2, 0, 2), (14, 5, 14), paint={"up": rings, **around(bark)})
    band = Panel(12.6, 1.6)
    band.plate(band.all(), bevel=.5)
    band.rivets([(k, .8) for k in (1.3, 4.6, 8, 11.3)], .4)
    m.add((1.7, 1, 1.7), (14.3, 2.6, 14.3), paint=around(band))
    m.add((3, 5, 4), (13, 6, 12), mat="gold")
    m.add((3.4, 6, 4.4), (12.6, 7.4, 11.6))
    waist = Panel(6, 3)
    waist.plate(waist.all(), bevel=.6)
    waist.gem(3, 1.5, 1, 1.1)
    m.add((5, 7.4, 5), (11, 10.4, 11), paint=around(waist))
    side = steel(9, 4, .5)
    side.gold(side.sym((1.6, 2), (2.2, 1.4), (2.8, 2), (2.2, 2.6)), bevel=.3)
    face = Panel(9, 8)
    face.plate(face.all(), bevel=.7, base=.8)
    m.add((4, 10, 4), (13, 14, 12), paint={"north": side, "south": side, "up": face})
    # horn and heel, bright on top like the face
    bright = lambda w, d: {"up": Panel(w, d).plate(np.ones((round(d * 2) * SUPER, round(w * 2) * SUPER), bool), bevel=.5, base=.78)}
    m.add((2.5, 10.6, 4.7), (4, 14, 11.3), paint=bright(1.5, 6.5))
    m.add((1, 11.4, 5.7), (2.5, 13.8, 10.3), paint=bright(1.5, 4.5))
    m.add((-.5, 12.2, 6.8), (1, 13.5, 9.2), mat="gold")
    m.add((13, 11, 5), (15.5, 13.8, 11), paint=bright(2.5, 6))
    m.add((15.5, 11.6, 6), (16, 13.2, 10), mat="gold")
    m.write(root)


def basin(root):
    m = start("imperial_quenching_basin", block_display(1))
    long, short = planks(12, 11, pw=2), planks(9, 11, pw=2)
    m.add((1, 0, 2), (10, 2, 14), paint={"north": planks(9, 2, pw=2), "south": planks(9, 2, pw=2), "east": planks(12, 2, pw=2), "west": planks(12, 2, pw=2), "up": planks(9, 12, base=.3)})
    dark, edge = planks(9, 9, pw=2, base=.32), planks(1.5, 9, pw=2)
    for z0, z1 in ((2, 3.5), (12.5, 14)):
        m.add((1, 2, z0), (10, 11, z1), paint={"north": short if z0 < 8 else dark, "south": dark if z0 < 8 else short, "east": edge, "west": edge}, skip=("up", "down"))
    for x0, x1 in ((1, 2.5), (8.5, 10)):
        m.add((x0, 2, 3.5), (x1, 11, 12.5), paint={"west": long if x0 < 5 else dark, "east": dark if x0 < 5 else long}, skip=("up", "down"))
    # steel rim, hoops and golden studs
    for z in (1.6, 12.4):
        m.add((.6, 10.6, z), (10.4, 11.8, z + 2))
    for x in (.6, 8.4):
        m.add((x, 10.6, 3.6), (x + 2, 11.8, 12.4))
    for y in (1.6, 6.4):
        for z in (1.6, 14):
            m.add((.6, y, z), (10.4, y + 1.5, z + .4))
        for x in (.6, 10):
            m.add((x, y, 2), (x + .4, y + 1.5, 14))
        for z in (3.4, 11.2):
            m.add((.3, y + .15, z), (1, y + 1.35, z + 1.4), mat="gold")
        for z0 in (1.3, 14):
            m.add((4.8, y + .15, z0), (6.2, y + 1.35, z0 + .7), mat="gold")
    for x in (.4, 8.6):
        for z in (1.4, 12.6):
            m.add((x, 10.4, z), (x + 2, 12, z + 2), mat="gold")
    DARK.use("2c2a28 4a4743 6b6761 8b867e a8a299 c2bdb3")  # sandstone
    # grindstone between two trestles, in upright strips: crossed slabs would flicker where their sides meet
    cy, cz, size = 8.25, 8, 15  # texels across
    disc = Panel(size / 2, size / 2)
    disc.plate(disc.disc(3.75, 3.75, 3.8), DARK, bevel=.8, base=.62, glow=0)
    disc.plate(disc.disc(3.75, 3.75, 2.6), DARK, bevel=.3, base=.5, glow=0, shadow=.3)
    face = disc.image()
    heights = [2 * int(math.sqrt(7.6 ** 2 - (k - 7) ** 2)) + 1 for k in range(size)]
    k = 0
    while k < size:
        end = k
        while end < size and heights[end] == heights[k]:
            end += 1
        top = (size - heights[k]) // 2
        strip = face.crop((k, top, end, size - top))
        m.add((11.9, cy - heights[k] / 4, cz + (k - 7.5) / 2), (13.7, cy + heights[k] / 4, cz + (end - 7.5) / 2), mat="dark", paint={"west": strip, "east": strip.transpose(Image.FLIP_LEFT_RIGHT)})
        k = end
    m.add((10.4, cy - .6, cz - .6), (15.4, cy + .6, cz + .6))  # axle
    for x in (11.7, 13.5):
        m.add((x, cy - 1.1, cz - 1.1), (x + .5, cy + 1.1, cz + 1.1), mat="gold")
    m.add((15.3, cy - 3, cz - .5), (15.8, cy + .6, cz + .5))  # crank
    m.add((15.3, cy - 3.2, cz - .5), (16, cy - 2.2, cz + .5), mat="gold")
    bar = {k: planks(4.1, 1, False) for k in (*SIDES, "up", "down")}
    for x in (10.5, 14):
        for s, inset in ((-1, 0), (1, .25)):
            m.add((x + inset, 0, cz - .75), (x + 1.2 - inset, cy + .6, cz + .75), paint=around(planks(1.5, 9, pw=9)), rot=rx(22.5 * s, x, cy, cz))
        m.add((x - .2, cy - .9, cz - .9), (x + 1.4, cy + .9, cz + .9), trim=.5)
    m.add((10.8, .6, 4.6), (14.9, 1.6, 5.4), paint=bar)
    m.add((10.8, .6, 10.6), (14.9, 1.6, 11.4), paint=bar)
    m.write(root)


def smithing_table(root):
    m = start("imperial_smithing_table_station", block_display(1))
    leg = planks(3, 10, pw=9)
    for z in (1, 12):
        m.add((1, 1.2, z), (4, 11, z + 3), paint=around(leg), mirror=True, skip=("up", "down"))
        m.add((.6, 0, z - .4), (4.4, 1.6, z + 3.4), mirror=True)
        m.add((.7, 8.6, z - .3), (4.3, 9.6, z + 3.3), mat="gold", mirror=True)
    m.add((2, 3, 2), (14, 4.5, 14), paint={"up": planks(12, 12), **around(planks(12, 1.5, False))})
    # ingots on the shelf
    ingot = lambda x, y, z, mat: m.add((x, y, z), (x + 4.5, y + 1.4, z + 2), mat=mat)
    for x, y, z, mat in ((3, 4.5, 4.4, "gold"), (3, 4.5, 6.8, "gold"), (3, 5.9, 5.6, "gold"), (8.4, 4.5, 4.4, "netherite"), (8.4, 4.5, 6.8, "netherite"), (8.4, 5.9, 5.6, "netherite"), (5.6, 4.5, 10, "dark")):
        ingot(x, y, z, mat)
    # worktop: planks in a steel frame with golden corners, leather in the middle
    top = planks(16, 16, False, 4, .56)
    frame = ~top.poly((1, 1), (15, 1), (15, 15), (1, 15))
    top.plate(frame, bevel=.5, base=.55)
    corner = top.sym((0, 0), (3, 0), (3, 1), (1, 1), (1, 3), (0, 3)) | top.sym((0, 16), (3, 16), (3, 15), (1, 15), (1, 13), (0, 13))
    top.gold(corner, bevel=.4)
    CLOTH.use("1e0706 380d0b 561613 74231d 92352b b55448")
    mat = top.poly((3.5, 3.5), (12.5, 3.5), (12.5, 12.5), (3.5, 12.5))
    top.gold(mat, bevel=.3)
    top.plate(top.poly((4, 4), (12, 4), (12, 12), (4, 12)), CLOTH, bevel=.3, base=.5, shadow=0)
    CLOTH.use("1e1109 382011 533218 704724 8f6038 b27f4d")
    side = planks(16, 4, False, 4)
    side.plate(side.poly((0, 0), (16, 0), (16, 1), (0, 1)), bevel=.4)
    side.gold(side.sym((0, 0), (2, 0), (2, 4), (0, 4)), bevel=.4)
    front = planks(16, 4, False, 4)
    front.rgb[:] = side.rgb
    front.a[:], front.m[:] = side.a, side.m
    front.trimmed(front.poly((5, 1), (11, 1), (11, 4), (5, 4)), .5)
    flame(front, 8, 3.8, .28)
    m.add((0, 11, 0), (16, 15, 16), paint={"up": top, "north": front, "south": side, "east": side, "west": side})
    for x in (0, 14.4):
        for z in (0, 14.4):
            m.add((x - .2, 13.9, z - .2), (x + 1.8, 15.2, z + 1.8), mat="gold")
    # vise and hanging hammer
    m.add((2.5, 11.6, 16), (6.5, 15.6, 16.6), trim=.5)
    m.add((2.5, 11.6, 17), (6.5, 15.6, 17.8), trim=.5)
    m.add((4, 12.8, 16.4), (5, 13.8, 19), mat="gold")
    m.add((3, 12.9, 18.6), (6, 13.7, 19.2))
    m.add((16, 5.2, 7.6), (16.8, 12, 8.4), paint=around(planks(.8, 6.8, pw=9)))
    m.add((15.8, 10.6, 6), (17.2, 12.8, 10))
    m.add((15.7, 11, 7.4), (17.3, 12.4, 8.6), mat="gold")
    m.write(root)


def hammer(root):
    m = start("imperial_smithing_hammer", hand_display(3.2, 2.6))
    haft(m, "iron", None, 14)
    # heavy head, the same square face on both sides
    m.add((6.2, 12, 6), (9.8, 17.8, 10), mat="gold")
    m.add((3.4, 12.6, 5.6), (6.4, 17.2, 10.4), trim=.5, mirror=True)
    m.add((2.6, 13, 6), (3.4, 16.8, 10), mat="gold", mirror=True)
    m.add((.8, 12.2, 5.2), (2.6, 17.6, 10.8), mirror=True)
    m.add((7.2, 14.1, 5.4), (8.8, 15.7, 10.6), mat="gem", rot=rz(45, 8, 14.9, 8), emit=12)
    m.add((7.2, 17.8, 7.2), (8.8, 18.8, 8.8))
    m.write(root)


def tongs(root):
    m = start("imperial_smithing_tongs", hand_display(1.64, 1.32))
    grip = Panel(1.2, 6)
    grip.plate(grip.all(), CLOTH, bevel=.4, base=.5)
    for y in np.arange(.8, 6, 1.4):
        grip.plate(grip.line([(-.2, y + .3), (1.4, y - .3)], .5), CLOTH, bevel=.3, base=.85, shadow=0)
    # one arm lies in front of the other where they cross
    m.add((5.4, .4, 7.4), (6.6, 6.4, 8.6), paint=around(grip), mirror=True)
    m.add((5.2, -.4, 7.2), (6.8, .6, 8.8), mat="gold", mirror=True)
    m.add((5.3, 6.2, 7.3), (6.7, 6.9, 8.7), mat="gold", mirror=True)
    m.add((5.5, 6.4, 7.5), (6.5, 11.6, 8.5), rot=rz(-22.5, 6, 6.8, 8), mirror=True)
    m.add((6.4, 10, 7.1), (9.6, 12.8, 8.9), trim=.5)
    m.add((7.3, 10.7, 6.8), (8.7, 12.1, 9.2), mat="gem", rot=rz(45, 8, 11.4, 8), emit=12)
    m.add((6.9, 12.2, 7.4), (8, 15.2, 8.6), rot=rz(22.5, 7.4, 12.4, 8), mirror=True)
    m.add((5.6, 14.6, 7.3), (6.7, 17, 8.7), mirror=True)
    m.add((5.8, 16.8, 7.3), (7.6, 17.9, 8.7), mat="gold", mirror=True)
    m.write(root)


STATIONS = (crucible, casting_table, anvil, basin, smithing_table, hammer, tongs)


def run(k):
    STATIONS[k](sys.argv[1])


if __name__ == "__main__":
    with Pool(6) as pool:
        pool.map(run, range(len(STATIONS)), 1)
