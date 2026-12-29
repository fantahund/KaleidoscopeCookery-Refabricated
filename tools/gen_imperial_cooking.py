#!/usr/bin/env python3
"""Imperial cookbook and stone kitchen knife. The metal knives come from gen_imperial_weapons.

Usage: gen_imperial_cooking.py <assets dir>   (needs numpy, scipy, pillow)
"""
import sys

import gen_imperial_armor as art
from gen_imperial_armor import DARK, GOLD, NETHERITE, Model, rz
from gen_imperial_weapons import KNIVES, Part, book, cleaver, display, extrude, hilt


def stone_knife(root):
    """First knife of the game: smaller than copper, knapped spine, bound with twine instead of gold"""
    art.start("copper", None)
    NETHERITE.use("2b2b2d 454548 626266 808084 9d9da1 bcbcc0 dededf")
    GOLD.use("4a3a22 6e5834 93794b b59a66 d2ba88 eadab0 f8efd2")
    DARK.use("1c1008 38220f 563618 755026 95703c b8935a")
    t = KNIVES["copper"] | dict(top=16.5, back=1.5, edge=3.0)
    m = Model("imperial_stone_kitchen_knife", display(t | {"top": t["top"] + 6}))
    cleaver(m, "copper", None, t)
    chips = Part(20)
    for y in (11.6, 14.4):  # flakes along the spine, the edge stays straight
        chips.plate(chips.shape_of((-1, y - 1), (-2, y - .5), (-2, y + .5), (-1, y + 1)), bevel=.5, base=.52, shadow=.2)
    for x, y in ((.9, 11.2), (.3, 12.9)):
        chips.plate(chips.shape_of((x - .6, y - .5), (x + .5, y - .5), (x + .5, y + .1), (x - .6, y + .5)), bevel=.4, base=.36, shadow=0)
    extrude(m, chips, 7.5, 8.5)
    for turn in (-22.5, 22.5):  # crossed lashing over the root of the blade
        m.add((6.5, 9.1, 7.1), (9.5, 9.7, 8.9), mat="gold", rot=rz(turn, 8, 9.4, 8))
    hilt(m, "copper", None, t)
    m.write(root)


if __name__ == "__main__":
    book(sys.argv[1], "imperial_cookbook", "cook")
    stone_knife(sys.argv[1])
