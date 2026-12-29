#!/usr/bin/env python3
"""
Deletes models and pictures nothing uses any more from a namespace of a resource pack: whatever no item definition, font or equipment
asset of that namespace leads to. The generators run it at the end, so pictures replaced by a finer look do not stay in the pack.

Usage: python3 -I tools/prune_pack.py [--dry-run] <assets/namespace> [texture to keep, e.g. item/soap ...]
"""
import json
import sys
from pathlib import Path

SUFFIXES = (".png", "_s.png", ".png.mcmeta", "_s.png.mcmeta")


def strings(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)
    elif isinstance(node, str):
        yield node


def prune(root, keep=(), dry_run=False):
    ns = root.name + ":"
    names = lambda path: {s.removeprefix(ns) for s in strings(json.loads(path.read_text(encoding="utf-8")))}
    todo = [name for folder in ("items", "font") for path in (root / folder).rglob("*.json") for name in names(path)]
    used, textures = set(), {name + s for name in keep for s in SUFFIXES}
    while todo:
        name = todo.pop()
        if name in used:
            continue
        used.add(name)
        textures |= {name + s for s in SUFFIXES} | {name}  # fonts name the file with its extension
        model = root / "models" / f"{name}.json"
        if model.exists():
            todo += names(model)
    gone = [p for p in (root / "models").rglob("*.json") if p.relative_to(root / "models").as_posix()[:-5] not in used]
    gone += [p for p in (root / "textures").rglob("*.png*")
             if p.relative_to(root / "textures").parts[0] != "entity" and p.relative_to(root / "textures").as_posix() not in textures]
    worn = {name for path in (root / "equipment").glob("*.json") for name in names(path)}
    gone += [p for p in (root / "textures" / "entity" / "equipment").rglob("*.png") if p.stem.removesuffix("_s") not in worn]
    if not dry_run:
        for path in gone:
            path.unlink()
    print(f"{root.name}: {len(gone)} unbenutzte Dateien{' (nur gezählt)' if dry_run else ' entfernt'}")
    return gone


if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    for path in prune(Path(args[0]).resolve(), args[1:], dry):
        if dry:
            print("  " + path.as_posix().split("/assets/")[1])
