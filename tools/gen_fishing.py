"""
Generates the data and assets of KaleidoscopeFishing (own module, inspired by the VRChat map FISH!):

- src/main/resources/items.yml, recipes.yml, generated/creative_tabs.yml
- resourcepack/custom/assets/kaleidoscope_fishing: 3D rods (cast and uncast), rod shafts from the smithy, line spools,
  bobbers, the fishing table (station model), the minigame font (gen_imperial_fishing.py, gen_imperial_minigame.py) and
  the language files

Run after changes (needs pillow and numpy): python3 -I tools/gen_fishing.py (from KaleidoscopeCookery), then build KaleidoscopeFishing.
"""
import json
import subprocess
import sys
import tempfile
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


# ---- models, textures and the minigame font ----

def looks():
    """The imperial generators write imperial_* files for the smithing namespace; here they get this module's names."""
    tools = Path(__file__).resolve().parent
    for old in [*(OUT / "textures").rglob("*.png"), *(OUT / "models").rglob("*.json")]:
        old.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        for script in ("gen_imperial_fishing.py", "gen_imperial_minigame.py"):
            subprocess.run([sys.executable, str(tools / script), tmp], check=True, stdout=subprocess.DEVNULL)
        for file in sorted(Path(tmp).rglob("imperial_*")):
            target = OUT / file.relative_to(tmp).with_name(file.name.removeprefix("imperial_"))
            if target.parent.name == "items" and target.stem.endswith("_cast"):
                continue  # part of the rod's own item
            if target.name == "fishing_table.json":
                target = target.parent / "block" / target.name if target.parent.name == "items" else OUT / "models" / "block" / target.name
            target.parent.mkdir(parents=True, exist_ok=True)
            if file.suffix == ".json":
                target.write_text(file.read_text(encoding="utf-8").replace("kaleidoscope_smithing:", f"{NS}:").replace("imperial_", "")
                                  .replace(f"{NS}:item/fishing_table\"}}}}", f"{NS}:block/fishing_table\"}}}}"), encoding="utf-8")
            else:
                target.write_bytes(file.read_bytes())
    write_json(OUT / "items" / "fishing_table.json", {"model": {"type": "minecraft:model", "model": k("block/fishing_table")}})
    cast_parts()


def cast_parts():
    """Models of the cast tackle (Tackle.java): the strand of a coloured line and the plain red and white bobber."""
    def box(frm, to, texture, tint=False):
        face = {"uv": [0, 0, 16, 16], "texture": texture} | ({"tintindex": 0} if tint else {})
        return {"from": frm, "to": to, "faces": {side: face for side in ("north", "south", "east", "west", "up", "down")}}

    for name, colour in (("white", (244, 240, 230)), ("red", (206, 48, 40)), ("steel", (92, 96, 104))):
        Image.new("RGBA", (16, 16), colour + (255,)).save(OUT / "textures" / "item" / f"plain_{name}.png")
    tex = {name: k(f"item/plain_{name}") for name in ("white", "red", "steel")}
    write_json(OUT / "models" / "item" / "line.json", {"textures": {"particle": tex["white"], "all": tex["white"]},
                                                        "elements": [box([0, 0, 0], [16, 16, 16], "#all", True)]})
    write_json(OUT / "items" / "line.json", {"model": {"type": "minecraft:model", "model": k("item/line"),
                                                        "tints": [{"type": "minecraft:custom_model_data", "default": 0xFFFFFF}]}})
    write_json(OUT / "models" / "item" / "basic_bobber.json", {"textures": {"particle": tex["red"], **tex}, "elements": [
        box([5.5, 5, 5.5], [10.5, 8, 10.5], "#white"), box([5.5, 8, 5.5], [10.5, 11, 10.5], "#red"), box([6.5, 4, 6.5], [9.5, 5, 9.5], "#white"),
        box([6.5, 11, 6.5], [9.5, 12, 9.5], "#red"), box([7.5, 12, 7.5], [8.5, 14, 8.5], "#steel"),
        box([7.75, 1, 7.75], [8.25, 4, 8.25], "#steel"), box([7.75, 1, 6.25], [8.25, 1.5, 7.75], "#steel")]})
    write_json(OUT / "items" / "basic_bobber.json", {"model": {"type": "minecraft:model", "model": k("item/basic_bobber")}})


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
# Metallruten-Stäbe kommen aus der Schmiede (KaleidoscopeSmithing, Gussform Rutenstab); andere Schnüre und Schwimmer: config.yml, sources.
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
  "{NS}:copper_wire":
    type: crafting_shaped
    pattern:
      - "CSC"
    key:
      C: "minecraft:copper_ingot"
      S: "minecraft:string"
    result: "{NS}:copper_wire"
  "{NS}:pumpkin_bobber":
    type: crafting_shaped
    pattern:
      - "S"
      - "P"
      - "T"
    key:
      S: "minecraft:string"
      P: "minecraft:carved_pumpkin"
      T: "minecraft:stick"
    result: "{NS}:pumpkin_bobber"
data-version: 2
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
    looks()
    write_data()
    write_texts()
    pack_meta()
    print(f"Fishing: {len(RODS)} Ruten, {len(METALS)} Stäbe, {len(LINES)} Schnüre, {len(BOBBERS)} Schwimmer, {len(TEXTS)} Texte")


if __name__ == "__main__":
    main()
