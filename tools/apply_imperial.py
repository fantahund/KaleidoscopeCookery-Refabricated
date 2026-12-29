#!/usr/bin/env python3
"""
Gives the normal items the Imperial look: the item definitions of Smithing, Tanning and the Cookery cookbook and knives point to the
imperial_* models (gen_imperial_*.py, stored in KaleidoscopeSmithing), and so do the worn textures of the forged armor.
Tanning and Cookery get their own copies of the models, their packs must not depend on the Smithing pack.
Can run any number of times. gen_smithing.py, gen_tanning.py, gen_data.py and gen_cookbook_item.py run it at the end.

Usage: python3 -I tools/apply_imperial.py
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SMITHING = "kaleidoscope_smithing"
PACKS = {SMITHING: "KaleidoscopeSmithing", "kaleidoscope_tanning": "KaleidoscopeTanning", "kaleidoscope": "KaleidoscopeCookery",
         "kaleidoscope_cookery": "KaleidoscopeCookery"}
TIERS = ("copper", "iron", "gold", "diamond", "netherite")
TANNING_SPRITES = ("bark", "crude_leather", "fine_leather", "leather_grip", "oak_bark", "raw_hide", "scraped_hide", "soap", "tallow")
DESIGNS = ("end", "nether", "sculk", "vote")


def assets(ns, layer="custom"):
    return ROOT / PACKS[ns] / "resourcepack" / layer / "assets" / ns


SOURCE = assets(SMITHING)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def imperial_names(ns, item):
    """Possible names of the new item definition for an item (path below items/, without .json)"""
    if ns == "kaleidoscope_tanning":
        name = item.replace("block/", "").replace("chopping_board/raw_hide/", "board_raw_hide_").replace("frame_hide/", "frame_hide_")
        return [f"imperial_{name}"]
    name = item.split("/")[-1]
    names = [name, name.removeprefix("forged_")]
    heavy = re.match(r"heavy_(diamond|netherite)_pickaxe(.*)", name)
    if heavy:
        names.append(f"{heavy[1]}_heavy_pickaxe{heavy[2]}")
    return [f"imperial_{n}" for n in names]


def copy_model(reference, ns):
    """Copies a Smithing model with its textures into another namespace, returns the new reference"""
    path = reference.split(":")[1]
    model = read(SOURCE / "models" / f"{path}.json")
    if str(model.get("parent", "")).startswith(SMITHING):
        model["parent"] = copy_model(model["parent"], ns)
    for key, value in model.get("textures", {}).items():
        if not str(value).startswith(SMITHING + ":"):
            continue
        texture = value.split(":")[1]
        model["textures"][key] = f"{ns}:{texture}"
        for suffix in (".png", "_s.png", ".png.mcmeta", "_s.png.mcmeta"):
            source = SOURCE / "textures" / (texture + suffix)
            if source.exists():
                target = assets(ns) / "textures" / (texture + suffix)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
    write(assets(ns) / "models" / f"{path}.json", model)
    return f"{ns}:{path}"


def own_models(node, ns):
    if isinstance(node, list):
        return [own_models(child, ns) for child in node]
    if not isinstance(node, dict):
        return node
    return {k: copy_model(v, ns) if k in ("model", "base") and isinstance(v, str) and v.startswith(SMITHING + ":") else own_models(v, ns)
            for k, v in node.items()}


def main():
    changed = 0
    for ns in PACKS:
        items = {}
        for layer in ("imported", "custom"):
            folder = assets(ns, layer) / "items"
            items |= {p.relative_to(folder).as_posix()[:-5]: p for p in folder.rglob("*.json")}
        for item, path in sorted(items.items()):
            if item.startswith("imperial_"):
                continue
            new = next((p for n in imperial_names(ns, item) if (p := SOURCE / "items" / f"{n}.json").exists()), None)
            if new is None:
                continue
            definition = read(new)
            if ns != SMITHING:
                definition = own_models(definition, ns)
            write(assets(ns) / "items" / f"{item}.json", {**read(path), **definition})
            changed += 1
    equipment = SOURCE / "equipment"
    for tier in TIERS:
        write(equipment / f"forged_{tier}.json", read(equipment / f"imperial_{tier}.json"))
    # Armor that got its design before the looks per tier (Design.java); it is updated when worn
    for design in DESIGNS:
        write(equipment / f"forged_design_{design}.json", read(equipment / f"imperial_netherite_design_{design}.json"))
    print(f"Imperial-Look: {changed} Items")
    # the pictures of the first look are not needed any more; the flat ones of the tanning items stand in texts (SINGLE_GLYPH in build_pack.py)
    prune = [sys.executable, "-I", str(Path(__file__).with_name("prune_pack.py"))]
    subprocess.run([*prune, str(SOURCE), "item/smithing_book"], check=True)
    subprocess.run([*prune, str(assets("kaleidoscope_tanning")), *(f"item/{item}" for item in TANNING_SPRITES)], check=True)


if __name__ == "__main__":
    main()
