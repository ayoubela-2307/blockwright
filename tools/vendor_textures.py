"""Copy block textures from a resource pack (folder or zip) into textures/default/
and regenerate textures/fallback_colors.json.

Usage: python tools/vendor_textures.py <pack.zip | pack_folder>
Only assets/minecraft/textures/block/*.png (no sub-folders) is copied.
"""
import json
import os
import shutil
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
from mcbuild.render.textures import TextureChain  # noqa: E402

PREFIX = "assets/minecraft/textures/block/"
OUT = os.path.join(REPO, "textures", "default")
SUFFIXES = ("", "_side", "_front", "_top", "_still")


def iter_pngs(src):
    if os.path.isdir(src):
        folder = os.path.join(src, *PREFIX.split("/"))
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if name.endswith(".png") and os.path.isfile(path):
                with open(path, "rb") as f:
                    yield name, f.read()
    else:
        with zipfile.ZipFile(src) as z:
            for info in sorted(z.infolist(), key=lambda i: i.filename):
                rel = info.filename[len(PREFIX):] if info.filename.startswith(PREFIX) else None
                if rel and rel.endswith(".png") and "/" not in rel:
                    yield rel, z.read(info.filename)


def main(src):
    target = os.path.join(OUT, *PREFIX.split("/"))
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(target)
    count = 0
    for name, data in iter_pngs(src):
        with open(os.path.join(target, name), "wb") as f:
            f.write(data)
        count += 1
    chain = TextureChain(default_dir=OUT, fallback_colors={})
    colours = {}
    for name in sorted(os.listdir(target)):
        stem = name[:-4]
        for suffix in SUFFIXES:
            if suffix and stem.endswith(suffix):
                base = stem[: -len(suffix)]
                break
        else:
            base = stem
        tex = chain.get("block/" + stem)
        if tex is not None and "minecraft:" + base not in colours:
            colours["minecraft:" + base] = list(tex.average()[:3])
    with open(os.path.join(REPO, "textures", "fallback_colors.json"), "w", encoding="utf-8") as f:
        json.dump(colours, f, indent=0, sort_keys=True)
    size = sum(os.path.getsize(os.path.join(target, n)) for n in os.listdir(target))
    print(f"{count} textures, {size / 1e6:.2f} MB, {len(colours)} fallback colours")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
