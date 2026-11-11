"""
Generates the data and assets of KaleidoscopeFishing (own module, inspired by the VRChat map FISH!):

- src/main/resources/items.yml, recipes.yml, generated/creative_tabs.yml
- resourcepack/custom/assets/kaleidoscope_fishing: 3D rods (cast and uncast), rod shafts from the smithy, line spools,
  bobbers, the fishing table (station model), material textures and the language files

Run after changes: python3 -I tools/gen_fishing.py (from KaleidoscopeCookery), then build KaleidoscopeFishing.
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FISHING = ROOT.parent / "KaleidoscopeFishing"
NS = "kaleidoscope_fishing"
OUT = FISHING / "resourcepack" / "custom" / "assets" / NS
RES = FISHING / "src" / "main" / "resources"

# 5 shades from dark to highlight, like the smithing palettes
PALETTES = {
    "bamboo": [(70, 92, 30), (104, 134, 44), (140, 170, 62), (178, 204, 92), (214, 232, 140)],
    "copper": [(88, 42, 28), (138, 66, 44), (184, 94, 62), (220, 126, 86), (246, 168, 128)],
    "iron": [(58, 62, 68), (104, 110, 118), (156, 164, 172), (204, 212, 220), (242, 246, 250)],
    "gold": [(110, 74, 18), (168, 118, 26), (222, 174, 44), (248, 216, 78), (255, 246, 154)],
    "diamond": [(24, 92, 98), (38, 142, 148), (62, 198, 200), (116, 234, 230), (198, 252, 248)],
    "netherite": [(30, 26, 30), (52, 46, 52), (76, 68, 74), (104, 94, 100), (140, 128, 132)],
    "cork": [(110, 76, 44), (150, 108, 66), (184, 140, 92), (210, 170, 120), (232, 200, 156)],
    "leather": [(52, 30, 18), (84, 50, 30), (112, 70, 42), (140, 92, 58), (168, 118, 80)],
    "reel": [(28, 28, 32), (48, 48, 54), (70, 70, 78), (98, 98, 108), (130, 130, 140)],
    "brass": [(110, 74, 18), (158, 112, 34), (204, 156, 58), (232, 196, 96), (250, 230, 160)],
    "string": [(170, 170, 170), (200, 200, 200), (224, 224, 224), (240, 240, 240), (255, 255, 255)],
    "white": [(160, 160, 160), (196, 196, 196), (222, 222, 222), (238, 238, 238), (252, 252, 252)],
    "red": [(110, 20, 20), (160, 32, 30), (204, 50, 44), (232, 84, 72), (250, 130, 116)],
    "silk": [(170, 170, 176), (204, 204, 210), (226, 226, 232), (242, 242, 246), (255, 255, 255)],
    "phantom": [(70, 84, 120), (100, 118, 160), (134, 156, 196), (170, 190, 220), (206, 220, 240)],
    "prismarine": [(36, 92, 86), (58, 130, 120), (92, 168, 152), (130, 200, 182), (176, 228, 210)],
    "pumpkin": [(128, 60, 8), (180, 90, 16), (222, 126, 28), (240, 160, 50), (252, 196, 96)],
    "stem": [(50, 70, 20), (74, 100, 30), (100, 130, 44), (130, 160, 64), (160, 190, 90)],
    "glowstone": [(150, 110, 40), (200, 150, 60), (236, 196, 96), (250, 224, 140), (255, 246, 196)],
    "amethyst": [(70, 42, 110), (104, 66, 150), (140, 98, 190), (178, 136, 222), (214, 180, 246)],
    "nautilus": [(120, 96, 80), (170, 140, 116), (206, 182, 156), (230, 212, 188), (248, 238, 222)],
    "wood": [(70, 48, 26), (104, 74, 42), (138, 102, 60), (166, 128, 80), (194, 158, 106)],
}

# rod tiers: id, material palette, grip, German and English name; bamboo is crafted, the metal ones come from the smithy
RODS = [
    ("bamboo", "bamboo", "bamboo", "Bambusrute", "Bamboo Rod"),
    ("copper", "copper", "cork", "Kupferrute", "Copper Rod"),
    ("iron", "iron", "cork", "Eisenrute", "Iron Rod"),
    ("gold", "gold", "leather", "Goldrute", "Gold Rod"),
    ("diamond", "diamond", "leather", "Diamantrute", "Diamond Rod"),
    ("netherite", "netherite", "leather", "Netheritrute", "Netherite Rod"),
]
METALS = [r for r in RODS if r[0] != "bamboo"]
DURABILITY = {"bamboo": 96, "copper": 128, "iron": 192, "gold": 80, "diamond": 384, "netherite": 512}
LINES = [
    ("silk_line", "silk", "Seidenschnur", "Silk Line", "Fische beißen schneller", "Fish bite sooner"),
    ("copper_wire", "copper", "Kupferdraht", "Copper Wire", "Hält mehr aus beim Einholen", "Holds more while reeling in"),
    ("phantom_line", "phantom", "Phantomsehne", "Phantom Line", "Mehr Glück, aber unruhig", "More luck, but restless"),
    ("prismarine_line", "prismarine", "Prismarinschnur", "Prismarine Line", "Von allem ein bisschen", "A bit of everything"),
]
BOBBERS = [
    ("pumpkin_bobber", "pumpkin", "Kürbisschwimmer", "Pumpkin Bobber", "Öfter ein großer Fang", "More big catches"),
    ("glowstone_bobber", "glowstone", "Leuchtsteinschwimmer", "Glowstone Bobber", "Lockt Fische an", "Attracts fish"),
    ("amethyst_bobber", "amethyst", "Amethystschwimmer", "Amethyst Bobber", "Bringt Glück", "Brings luck"),
    ("nautilus_bobber", "nautilus", "Nautilusschwimmer", "Nautilus Bobber", "Von allem ein bisschen", "A bit of everything"),
]

TEXTS = {
    "kaleidoscope.menu.tab.fishing": ("Fishing", "Angeln"),
    f"skill.{NS}.fishing": ("Fishing", "Angeln"),
    f"item.{NS}.fishing_table": ("Fishing Table", "Angeltisch"),
    f"tooltip.{NS}.fishing_table": ("Assemble rods from smithy shafts, change line and bobber",
                                   "Ruten aus Schmiede-Stäben bauen, Schnur und Schwimmer wechseln"),
    f"tooltip.{NS}.rod_shaft": ("Lay it on the fishing table and add string to make a rod",
                               "Auf den Angeltisch legen und mit Faden zur Rute machen"),
    f"tooltip.{NS}.line": ("Attach on the fishing table", "Am Angeltisch an die Rute knoten"),
    f"tooltip.{NS}.bobber": ("Attach on the fishing table", "Am Angeltisch an die Rute hängen"),
}


def k(value: str) -> str:
    return f"{NS}:{value}"


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def yaml_str(value) -> str:
    return json.dumps(value, ensure_ascii=False)


# ---- textures ----

def material_texture(pal, kind: str) -> Image.Image:
    """16x16 shaded material; model faces sample it from (2, 2) on, so row and column 2 are a highlight bevel."""
    img = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            lit = x == 2 or y == 2
            if kind == "bamboo":
                shade = 0 if y % 6 == 5 else (3 if lit else 2)  # dark nodes
            elif kind == "cork":
                shade = 1 if (x * 7 + y * 13) % 5 == 0 else (3 if lit else 2)
            elif kind == "leather":
                shade = 0 if (x + y) % 4 == 0 else (3 if (x + y) % 4 == 2 else 2)
            elif kind in ("silk", "phantom", "prismarine", "copper_wire_wound"):
                shade = 3 if y % 2 == 0 else 2  # wound line
            else:
                shade = 4 if lit and x + y < 12 else (3 if lit else 2)
            img.putpixel((x, y), pal[shade] + (255,))
    return img


def textures():
    folder = OUT / "textures" / "item"
    folder.mkdir(parents=True, exist_ok=True)
    for name, pal in PALETTES.items():
        material_texture(pal, name).save(folder / f"mat_{name}.png")
        img = Image.new("RGBA", (16, 16))
        for y in range(16):
            for x in range(16):
                img.putpixel((x, y), pal[1] + (255,))
        img.save(folder / f"mat_{name}_dark.png")


# ---- models ----

def box(frm, to, tex: str, rotation=None) -> dict:
    faces = {}
    dx, dy, dz = (max(0.5, min(14.0, abs(to[i] - frm[i]))) for i in range(3))
    for side in ("north", "south", "west", "east", "up", "down"):
        w, h = (dx, dy) if side in ("north", "south") else (dz, dy) if side in ("west", "east") else (dx, dz)
        faces[side] = {"texture": f"#{tex}", "uv": [2, 2, 2 + w, 2 + h]}
    element = {"from": [round(v, 3) for v in frm], "to": [round(v, 3) for v in to], "faces": faces}
    if rotation:
        element["rotation"] = rotation
    return element


def centred(y1, y2, width, tex, x=8.0, z=8.0, rotation=None):
    h = width / 2
    return box([x - h, y1, z - h], [x + h, y2, z + h], tex, rotation)


DIAGONAL = {"origin": [8, 8, 8], "axis": "z", "angle": -45}

# Vanilla fishing rod in hand (item/handheld_rod), our rod lies on the same diagonal as its sprite
ROD_DISPLAY = {
    "thirdperson_righthand": {"rotation": [0, 90, 55], "translation": [0, 4.0, 2.5], "scale": [0.85, 0.85, 0.85]},
    "thirdperson_lefthand": {"rotation": [0, -90, -55], "translation": [0, 4.0, 2.5], "scale": [0.85, 0.85, 0.85]},
    "firstperson_righthand": {"rotation": [0, 90, 25], "translation": [0, 1.6, 0.8], "scale": [0.68, 0.68, 0.68]},
    "firstperson_lefthand": {"rotation": [0, -90, -25], "translation": [0, 1.6, 0.8], "scale": [0.68, 0.68, 0.68]},
    "gui": {"rotation": [-20, 20, 0], "translation": [0, 0, 0], "scale": [0.95, 0.95, 0.95]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
    "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
}


def rod_elements(tier: str, with_handle: bool, line: bool) -> list:
    """Rod built upright (butt at y -3, tip at y 19) and tilted 45° onto the sprite diagonal: butt cap, grip, reel seat
    with reel, a thick lower and thin upper blank, guide rings, a bright tip; uncast also the hanging line."""
    rank = [r[0] for r in RODS].index(tier)
    e = []
    if with_handle:
        e.append(centred(-3.0, -2.2, 2.0, "accent", rotation=DIAGONAL))
        e.append(centred(-2.2, 3.4, 1.8, "grip", rotation=DIAGONAL))
        e.append(centred(3.4, 4.6, 1.6, "accent", rotation=DIAGONAL))
        # reel on the underside of the seat, bigger for better rods
        size = 1.6 + rank * 0.12
        e.append(box([8.8, 3.0, 8 - size / 2], [8.8 + size, 3.0 + size, 8 + size / 2], "reel", DIAGONAL))
        e.append(box([8.8 + size, 3.0 + size / 2 - 0.25, 7.75], [9.6 + size, 3.0 + size / 2 + 0.25, 8.25], "accent", DIAGONAL))
    e.append(centred(4.6 if with_handle else -2.0, 12.0, 1.2 if rank < 4 else 1.35, "metal", rotation=DIAGONAL))
    e.append(centred(12.0, 19.0, 0.8, "metal", rotation=DIAGONAL))
    for y in (7.0, 10.5, 14.0, 17.0):
        e.append(box([8.4, y, 7.8], [9.2, y + 0.4, 8.2], "accent", DIAGONAL))
    e.append(centred(19.0, 19.6, 0.9, "tip", rotation=DIAGONAL))
    if line and with_handle:
        # line from the tip down to a small hook near the reel
        e.append(box([9.15, 9.0, 7.95], [9.35, 19.0, 8.05], "string", DIAGONAL))
        e.append(box([9.0, 8.4, 7.9], [9.5, 9.0, 8.1], "accent", DIAGONAL))
    return e


def rod_textures(tier: str, mat: str, grip: str) -> dict:
    accent = {"bamboo": "wood", "copper": "copper", "iron": "iron", "gold": "brass", "diamond": "gold", "netherite": "gold"}[tier]
    tip = {"bamboo": "red", "copper": "red", "iron": "red", "gold": "white", "diamond": "diamond", "netherite": "amethyst"}[tier]
    return {"particle": f"{NS}:item/mat_{mat}", "metal": f"{NS}:item/mat_{mat}", "grip": f"{NS}:item/mat_{grip}",
            "accent": f"{NS}:item/mat_{accent}", "reel": f"{NS}:item/mat_reel", "tip": f"{NS}:item/mat_{tip}",
            "string": f"{NS}:item/mat_string"}


def rods():
    for tier, mat, grip, *_ in RODS:
        texs = rod_textures(tier, mat, grip)
        for cast in (False, True):
            name = f"{tier}_fishing_rod" + ("_cast" if cast else "")
            write_json(OUT / "models" / "item" / f"{name}.json",
                       {"textures": texs, "display": ROD_DISPLAY, "elements": rod_elements(tier, True, not cast)})
        write_json(OUT / "items" / f"{tier}_fishing_rod.json", {"model": {
            "type": "minecraft:condition", "property": "minecraft:fishing_rod/cast",
            "on_true": {"type": "minecraft:model", "model": k(f"item/{tier}_fishing_rod_cast")},
            "on_false": {"type": "minecraft:model", "model": k(f"item/{tier}_fishing_rod")}}})
    for tier, mat, grip, *_ in METALS:
        write_json(OUT / "models" / "item" / f"{tier}_rod_shaft.json",
                   {"textures": rod_textures(tier, mat, grip), "display": ROD_DISPLAY, "elements": rod_elements(tier, False, False)})
        write_json(OUT / "items" / f"{tier}_rod_shaft.json", {"model": {"type": "minecraft:model", "model": k(f"item/{tier}_rod_shaft")}})


SMALL_DISPLAY = {
    "gui": {"rotation": [30, 225, 0], "translation": [0, 0, 0], "scale": [1.1, 1.1, 1.1]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.5, 0.5, 0.5]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
    "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.5, 0.5, 0.5]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 2, 0], "scale": [0.6, 0.6, 0.6]},
}


def spools():
    for item, pal, *_ in LINES:
        elements = [box([4, 4, 5], [12, 12, 6], "wood"), box([4, 4, 10], [12, 12, 11], "wood"),
                    box([5, 5, 6], [11, 11, 10], "line"), box([7, 7, 4.5], [9, 9, 11.5], "dark")]
        write_json(OUT / "models" / "item" / f"{item}.json", {"textures": {
            "particle": f"{NS}:item/mat_{pal}", "line": f"{NS}:item/mat_{pal}", "wood": f"{NS}:item/mat_wood",
            "dark": f"{NS}:item/mat_wood_dark"}, "display": SMALL_DISPLAY, "elements": elements})
        write_json(OUT / "items" / f"{item}.json", {"model": {"type": "minecraft:model", "model": k(f"item/{item}")}})


def bobbers():
    for item, pal, *_ in BOBBERS:
        elements = [box([5.5, 3.5, 5.5], [10.5, 6.5, 10.5], "bottom"), box([6, 3, 6], [10, 3.5, 10], "bottom"),
                    box([5.5, 6.5, 5.5], [10.5, 9.5, 10.5], "top"), box([6, 9.5, 6], [10, 10, 10], "top"),
                    box([7.6, 10, 7.6], [8.4, 13, 8.4], "antenna"), box([7.75, 1.5, 7.75], [8.25, 3, 8.25], "dark")]
        if item == "pumpkin_bobber":
            elements[4] = box([7.4, 10, 7.4], [8.6, 11.5, 8.6], "stem")
        texs = {"particle": f"{NS}:item/mat_{pal}", "top": f"{NS}:item/mat_{pal}", "bottom": f"{NS}:item/mat_white",
                "antenna": f"{NS}:item/mat_{'red' if pal != 'glowstone' else 'glowstone'}", "dark": f"{NS}:item/mat_reel_dark",
                "stem": f"{NS}:item/mat_stem"}
        if item == "pumpkin_bobber":
            texs["bottom"] = f"{NS}:item/mat_pumpkin_dark"
        write_json(OUT / "models" / "item" / f"{item}.json", {"textures": texs, "display": SMALL_DISPLAY, "elements": elements})
        write_json(OUT / "items" / f"{item}.json", {"model": {"type": "minecraft:model", "model": k(f"item/{item}")}})


BLOCK_DISPLAY = {
    "gui": {"rotation": [30, 225, 0], "translation": [0, 0, 0], "scale": [0.625, 0.625, 0.625]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.25, 0.25, 0.25]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.5, 0.5, 0.5]},
    "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375, 0.375, 0.375]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [0.4, 0.4, 0.4]},
}


def table():
    """Workbench of weathered spruce: top with a tackle box, legs with a shelf, a net hanging at the back."""
    elements = [
        box([0, 12, 0], [16, 14, 16], "top"),
        box([1, 0, 1], [3, 12, 3], "leg"), box([13, 0, 1], [15, 12, 3], "leg"),
        box([1, 0, 13], [3, 12, 15], "leg"), box([13, 0, 13], [15, 12, 15], "leg"),
        box([2, 4, 2], [14, 5, 14], "top"),
        # tackle box on the top (left back) with a brass latch
        box([1.5, 14, 9.5], [7.5, 17, 14.5], "box"), box([1.5, 17, 9.5], [7.5, 17.5, 14.5], "box_top"),
        box([4, 15.5, 9.2], [5, 16.5, 9.5], "brass"),
        # spool and hooks lying on the table
        box([10, 14, 11], [13, 15.5, 14], "line"), box([10.5, 14, 2.5], [14.5, 14.3, 3], "brass"),
        # net rolled up under the top
        box([3, 5, 9], [13, 7, 13], "net"),
    ]
    model = {"textures": {"particle": "minecraft:block/spruce_planks", "top": "minecraft:block/spruce_planks",
                          "leg": "minecraft:block/stripped_spruce_log", "box": "minecraft:block/barrel_side",
                          "box_top": "minecraft:block/barrel_top", "brass": f"{NS}:item/mat_brass",
                          "line": f"{NS}:item/mat_silk", "net": "minecraft:block/cobweb"},
             "display": BLOCK_DISPLAY, "elements": elements}
    # full UVs for the vanilla textures
    for element in elements:
        for face in element["faces"].values():
            face.pop("uv", None)
    write_json(OUT / "models" / "block" / "fishing_table.json", model)
    write_json(OUT / "items" / "block" / "fishing_table.json", {"model": {"type": "minecraft:model", "model": k("block/fishing_table")}})
    write_json(OUT / "items" / "fishing_table.json", {"model": {"type": "minecraft:model", "model": k("block/fishing_table")}})


# ---- minigame font: steampunk gauge at the bobber (text display), glyphs drawn at 2x and shown 9 pixels tall ----

BRASS = [(58, 38, 12), (122, 84, 30), (181, 137, 58), (226, 186, 104), (252, 230, 164)]
COPPER = [(66, 30, 16), (128, 62, 34), (184, 101, 58), (222, 142, 92), (246, 186, 140)]
GLASS = [(10, 24, 32), (20, 48, 60), (32, 76, 90), (66, 124, 136), (130, 190, 196)]
GLOW = [(120, 58, 14), (214, 120, 30), (250, 176, 64), (255, 220, 130), (255, 246, 210)]
DIM = [(60, 38, 18), (104, 70, 32), (146, 102, 46), (180, 132, 66), (210, 170, 100)]
FILLS = {"red": [(110, 24, 18), (196, 58, 40), (240, 110, 80)], "amber": [(130, 70, 14), (232, 150, 40), (255, 214, 120)],
         "green": [(30, 90, 40), (80, 186, 90), (160, 240, 150)]}
FISH_COLOURS = {"fish": [(26, 70, 96), (64, 150, 190), (150, 220, 240)], "treasure": [(110, 70, 10), (220, 170, 40), (255, 234, 140)],
                "junk": [(60, 60, 60), (130, 130, 128), (196, 196, 190)]}
TUBE_W, PIPE_W, CELL_H = 20, 12, 20


def canvas(w, h=CELL_H):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def px(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), tuple(c) + (255,))


# clean look with depth: shading only across (x), never down a row, so the rows join into one tube
WATER = [(8, 16, 24), (14, 28, 40), (20, 40, 56), (40, 72, 92)]          # edge, shade, base, glass reflex
CHAMBER_IN = [(196, 120, 22), (236, 160, 44), (255, 196, 70), (255, 238, 160)]
CHAMBER_OUT = [(96, 56, 20), (128, 80, 32), (156, 102, 44), (196, 146, 82)]
FISH_FLAT = {"fish": [(40, 120, 170), (100, 205, 245), (180, 240, 255)], "treasure": [(190, 130, 10), (255, 218, 60), (255, 246, 170)],
             "junk": [(120, 120, 116), (196, 196, 190), (240, 240, 236)]}
OUTLINE = (8, 8, 10)
# interior x 2..17 -> shade index: dark edges, a reflex stripe on the left, a soft shade on the right
SHADE = {2: 0, 3: 1, 4: 2, 5: 3, 6: 3, 7: 2, 8: 2, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2, 15: 1, 16: 1, 17: 0}


def tube_frame(img):
    for y in range(img.height):
        for x, c in ((0, BRASS[0]), (1, BRASS[3]), (18, BRASS[1]), (19, BRASS[0])):
            px(img, x, y, c)


def tube_cell(pal, edge=None):
    img = canvas(TUBE_W)
    tube_frame(img)
    for y in range(CELL_H):
        for x in range(2, 18):
            px(img, x, y, pal[SHADE[x]])
    rim = [BRASS[4], BRASS[2], BRASS[0]]
    if edge == "top":
        for i, c in enumerate(rim):
            for x in range(2, 18):
                px(img, x, i, c)
    elif edge == "bottom":
        for i, c in enumerate(reversed(rim)):
            for x in range(2, 18):
                px(img, x, CELL_H - 3 + i, c if i else BRASS[0])
        for x in range(2, 18):
            px(img, x, CELL_H - 2, BRASS[2]); px(img, x, CELL_H - 1, BRASS[4])
    return img


def fish_mask() -> dict:
    """Round fish 16 x 15 with a forked tail: dark outline, light back, dark belly, a fin and a shiny eye"""
    body = set()
    for y in range(15):
        for x in range(16):
            if ((x - 6.0) / 6.2) ** 2 + ((y - 7.0) / 6.4) ** 2 <= 1.0:
                body.add((x, y))
            if 11 <= x <= 15 and abs(y - 7.0) <= (x - 10) * 1.1 and not (x >= 14 and abs(y - 7.0) < 1.5):
                body.add((x, y))
    cells = {}
    for (x, y) in body:
        edge = any((x + dx, y + dy) not in body for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        cells[(x, y)] = "o" if edge else ("l" if y <= 4 else ("d" if y >= 10 else "#"))
    for x, y in ((7, 6), (7, 7), (8, 7), (7, 8), (8, 8), (9, 8)):  # side fin
        cells[(x, y)] = "d"
    cells[(3, 5)] = "e"
    cells[(3, 6)] = "e"
    cells[(4, 5)] = "w"
    return cells


def fish_cell(category):
    """Only the fish (own text display over the tube, moved smoothly by the plugin)"""
    img = canvas(TUBE_W)
    img.putpixel((TUBE_W - 1, 0), (0, 0, 0, 1))  # invisible, keeps the glyph as wide as the tube (bitmap glyphs are trimmed)
    shades = FISH_FLAT[category]
    for (x, y), c in fish_mask().items():
        px(img, 2 + x, 2 + y, {"o": OUTLINE, "e": OUTLINE, "w": (255, 255, 255), "l": shades[2], "#": shades[1], "d": shades[0]}[c])
    return img


def pipe_cell(fill):
    img = canvas(PIPE_W)
    empty = [(12, 10, 10), (22, 18, 18), (30, 24, 22), (48, 40, 36)]
    pal = empty if fill is None else [FILLS[fill][0], FILLS[fill][1], FILLS[fill][1], FILLS[fill][2]]
    shade = {2: 0, 3: 3, 4: 2, 5: 2, 6: 2, 7: 2, 8: 1, 9: 0}
    for y in range(CELL_H):
        for x, c in ((0, COPPER[0]), (1, COPPER[3]), (10, COPPER[1]), (11, COPPER[0])):
            px(img, x, y, c)
        for x in range(2, 10):
            px(img, x, y, pal[shade[x]])
    return img


def tube_top():
    img = canvas(TUBE_W)
    for y in range(12, CELL_H):  # collar
        for x in range(TUBE_W):
            px(img, x, y, BRASS[3] if y == 12 else (BRASS[0] if x in (0, 19) else BRASS[2]))
    for x in (3, 16):
        px(img, x, 15, BRASS[4])
    cx, cy, r = 9.5, 6.0, 6.2  # pressure gauge
    for y in range(0, 13):
        for x in range(TUBE_W):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d <= r - 1.6:
                px(img, x, y, (236, 224, 192) if d > 1.0 else (40, 30, 20))
            elif d <= r:
                px(img, x, y, BRASS[3] if y < cy else BRASS[1])
    for i in range(1, 5):  # needle
        px(img, round(cx + i * 0.8), round(cy - i * 0.6), (190, 40, 30))
    for a in range(0, 360, 45):  # ticks
        import math
        px(img, round(cx + (r - 2.2) * math.cos(math.radians(a))), round(cy + (r - 2.2) * math.sin(math.radians(a))), (60, 50, 40))
    return img


def tube_bottom():
    img = canvas(TUBE_W)
    for y in range(0, 8):
        for x in range(TUBE_W):
            if y < 5:
                px(img, x, y, BRASS[0] if x in (0, 19) else (BRASS[1] if y == 4 else BRASS[2]))
            elif 2 <= x <= 17:
                px(img, x, y, BRASS[1] if y == 7 else BRASS[2])
    for x in (4, 10, 15):
        px(img, x, 2, BRASS[4])
    for y in range(8, 12):  # drain valve
        for x in range(8, 12):
            px(img, x, y, COPPER[2] if x < 11 else COPPER[0])
    return img


def pipe_top():
    import math
    img = canvas(PIPE_W)
    for y in range(12, CELL_H):
        for x in range(PIPE_W):
            px(img, x, y, COPPER[3] if y == 12 else (COPPER[0] if x in (0, 11) else COPPER[2]))
    cx, cy = 5.5, 6.0  # valve wheel
    for y in range(0, 12):
        for x in range(PIPE_W):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if 3.6 <= d <= 5.2:
                px(img, x, y, (170, 40, 30) if y < cy else (110, 24, 18))
            elif d < 1.5:
                px(img, x, y, BRASS[3])
    for a in (45, 135, 225, 315):
        for t in (2, 3):
            px(img, round(cx + t * math.cos(math.radians(a))), round(cy + t * math.sin(math.radians(a))), (130, 30, 22))
    return img


def pipe_bottom():
    img = canvas(PIPE_W)
    for y in range(0, 8):
        for x in range(PIPE_W):
            if y < 5:
                px(img, x, y, COPPER[0] if x in (0, 11) else (COPPER[1] if y == 4 else COPPER[2]))
            elif 1 <= x <= 10:
                px(img, x, y, COPPER[1] if y == 7 else COPPER[2])
    return img


def bite_mark():
    """Exclamation mark over the bobber when a fish bites: red enamel in a brass frame"""
    img = canvas(10)
    shape = ["..bbbbbb..", ".bRRRRRRb.", ".bRrrrrRb.", ".bRrrrrRb.", ".bRrrrrRb.", "..bRrrRb..", "..bRrrRb..", "..bRrrRb..",
             "...bRRb...", "...bbbb...", "..........", "...bbbb...", "..bRrrRb..", "..bRrrRb..", "..bRRRRb..", "...bbbb...",
             "..........", ".........."]
    for y, row in enumerate(shape):
        for x, c in enumerate(row):
            colour = {"b": BRASS[1], "R": (150, 26, 20), "r": (232, 64, 44)}.get(c)
            if colour:
                px(img, x, y, colour)
    for x, y in ((3, 2), (3, 3), (4, 12)):
        px(img, x, y, (255, 150, 120))
    return img


# glyph char -> (file name, image); the plugin uses the same code points (Minigame.java)
def minigame_glyphs():
    glyphs = {
        0xE000: ("tube_water", tube_cell(WATER)),
        0xE001: ("tube_zone_in", tube_cell(CHAMBER_IN)), 0xE002: ("tube_zone_out", tube_cell(CHAMBER_OUT)),
        0xE003: ("tube_zone_in_top", tube_cell(CHAMBER_IN, "top")), 0xE004: ("tube_zone_out_top", tube_cell(CHAMBER_OUT, "top")),
        0xE005: ("tube_zone_in_bottom", tube_cell(CHAMBER_IN, "bottom")), 0xE006: ("tube_zone_out_bottom", tube_cell(CHAMBER_OUT, "bottom")),
        0xE020: ("pipe_empty", pipe_cell(None)), 0xE021: ("pipe_red", pipe_cell("red")),
        0xE022: ("pipe_amber", pipe_cell("amber")), 0xE023: ("pipe_green", pipe_cell("green")),
        0xE030: ("tube_top", tube_top()), 0xE031: ("tube_bottom", tube_bottom()),
        0xE032: ("pipe_top", pipe_top()), 0xE033: ("pipe_bottom", pipe_bottom()),
        0xE040: ("bite", bite_mark()),
    }
    for code, category in enumerate(("fish", "treasure", "junk"), 0xE010):
        glyphs[code] = (f"fish_{category}", fish_cell(category))
    return glyphs


def minigame_font():
    folder = OUT / "textures" / "font"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    providers = [{"type": "space", "advances": {" ": 1}}]
    for code, (name, img) in sorted(minigame_glyphs().items()):
        img.save(folder / f"{name}.png")
        # 10 pixels tall: one more than the font's line, so the rows join without a gap
        providers.append({"type": "bitmap", "file": k(f"font/{name}.png"), "ascent": 8, "height": 10, "chars": [chr(code)]})
    write_json(OUT / "font" / "minigame.json", {"providers": providers})
    # preview of a whole gauge for checking the look
    rows = [(0xE030, 0xE032)] + [(0xE000, 0xE020)] * 3 + [(0xE000, 0xE020), (0xE003, 0xE022), (0xE001, 0xE022), (0xE001, 0xE022),
                                                          (0xE005, 0xE022)] + [(0xE000, 0xE022)] * 3 + [(0xE031, 0xE033)]
    glyphs = minigame_glyphs()
    sheet = Image.new("RGBA", (TUBE_W + 2 + PIPE_W, CELL_H * len(rows)), (60, 90, 110, 255))
    for i, (a, b) in enumerate(rows):
        sheet.alpha_composite(glyphs[a][1], (0, i * CELL_H))
        sheet.alpha_composite(glyphs[b][1], (TUBE_W + 2, i * CELL_H))
    sheet.alpha_composite(glyphs[0xE010][1], (0, 7 * CELL_H - CELL_H // 3))
    sheet.resize((sheet.width * 8, sheet.height * 8), Image.NEAREST).save(FISHING / "target" / "minigame_preview.png") \
        if (FISHING / "target").is_dir() else None


# ---- data ----

def item_lines(item: str, *, base: str | None = None, damage: int = 0, stack: int = 64, tooltip: str | None = None) -> list:
    lines = [f"  {yaml_str(k(item))}:", f"    model: {yaml_str(k(item))}", f"    name: {yaml_str(f'item.{NS}.{item}')}"]
    if tooltip:
        lines.append(f"    tooltip: {yaml_str(f'tooltip.{NS}.{tooltip}')}")
    if base:
        lines.append(f"    base: {yaml_str(base)}")
    if damage:
        lines.append(f"    max-damage: {damage}")
    lines.append(f"    max-stack: {stack}")
    return lines


def write_data():
    lines = ["# Generiert von tools/gen_fishing.py", "items:"]
    lines += item_lines("fishing_table", tooltip="fishing_table", stack=64)
    for tier, _, _, de, en in RODS:
        lines += item_lines(f"{tier}_fishing_rod", base="minecraft:fishing_rod", damage=DURABILITY[tier], stack=1)
        TEXTS[f"item.{NS}.{tier}_fishing_rod"] = (en, de)
    for tier, _, _, de, en in METALS:
        lines += item_lines(f"{tier}_rod_shaft", tooltip="rod_shaft", stack=1)
        TEXTS[f"item.{NS}.{tier}_rod_shaft"] = (f"{en.replace(' Rod', '')} Rod Shaft", f"{de.replace('rute', '')}-Rutenstab")
    for item, _, de, en, *_ in LINES:
        lines += item_lines(item, tooltip="line", stack=16)
        TEXTS[f"item.{NS}.{item}"] = (en, de)
    for item, _, de, en, *_ in BOBBERS:
        lines += item_lines(item, tooltip="bobber", stack=16)
        TEXTS[f"item.{NS}.{item}"] = (en, de)
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "items.yml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    (RES / "recipes.yml").write_text(f"""# Rezepte fuer KaleidoscopeFishing (generiert von tools/gen_fishing.py)
# Metallruten-Stäbe kommen aus der Schmiede (KaleidoscopeSmithing, Gussform Rutenstab); Schnüre und Schwimmer gibt es nur zu kaufen.
vanilla:
  "{NS}:fishing_table":
    type: crafting_shaped
    pattern:
      - " R "
      - "PBP"
      - "L L"
    key:
      R: "minecraft:fishing_rod"
      P: "#minecraft:planks"
      B: "minecraft:barrel"
      L: "#minecraft:logs"
    result: "{NS}:fishing_table"
  "{NS}:bamboo_fishing_rod":
    type: crafting_shaped
    pattern:
      - "  B"
      - " BS"
      - "B S"
    key:
      B: "minecraft:bamboo"
      S: "minecraft:string"
    result: "{NS}:bamboo_fishing_rod"
data-version: 1
""", encoding="utf-8")

    tab = [k("fishing_table")] + [k(f"{t}_fishing_rod") for t, *_ in RODS] + [k(f"{t}_rod_shaft") for t, *_ in METALS] \
        + [k(i) for i, *_ in LINES] + [k(i) for i, *_ in BOBBERS]
    tabs = ["# Generiert von tools/gen_fishing.py", "tabs:", "  fishing:", f"    icon: {yaml_str(k('netherite_fishing_rod'))}", "    items:"]
    tabs += [f"      - {yaml_str(i)}" for i in tab]
    (RES / "generated").mkdir(parents=True, exist_ok=True)
    (RES / "generated" / "creative_tabs.yml").write_text("\n".join(tabs) + "\n", encoding="utf-8")


def write_texts():
    for locale, index in (("en_us", 0), ("de_de", 1)):
        write_json(OUT / "lang" / f"{locale}.json", {key: value[index] for key, value in sorted(TEXTS.items())})


def pack_meta():
    root = OUT.parent.parent
    write_json(root / "pack.mcmeta", {"pack": {
        "description": [{"text": "Kaleidoscope Fishing", "color": "gold"}, {"text": "\nRuten, Schnüre und Schwimmer", "color": "gray"}],
        "min_format": 97, "max_format": 97}})
    icon = Image.new("RGBA", (16, 16))
    pal = PALETTES["diamond"]
    for i in range(12):
        icon.putpixel((2 + i, 13 - i), pal[3] + (255,))
    icon.resize((64, 64), Image.NEAREST).save(root / "pack.png")


def main():
    textures()
    rods()
    spools()
    bobbers()
    table()
    minigame_font()
    write_data()
    write_texts()
    pack_meta()
    print(f"Fishing: {len(RODS)} Ruten, {len(METALS)} Stäbe, {len(LINES)} Schnüre, {len(BOBBERS)} Schwimmer, {len(TEXTS)} Texte")


if __name__ == "__main__":
    main()
