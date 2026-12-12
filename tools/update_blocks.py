"""Refresh what the skill knows about the game's blocks from client jars (maintainers, after each
Minecraft release): python tools/update_blocks.py <folder that holds <version>/...client.jar>

Writes textures/block_ids.txt (every block, with the version that brought it when it is recent)
and textures/recent_colors.json (mean colours of the textures the bundled pack does not have yet).
Only names and colours are written: no file of the game is copied."""
import glob
import json
import os
import re
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
from mcbuild.render.textures import TextureChain, _decode  # noqa: E402

BASE = "1.20.1"                                      # blocks of this version and before carry no version
# Jars are rarely at hand for every release: the release of blocks that came in between.
KNOWN = (
    ("1.21", r"(chiseled_|polished_)?tuff(_brick)?.*|.*(copper_bulb|copper_door|copper_grate|copper_trapdoor|chiseled_copper)"
             r"|crafter|heavy_core|trial_spawner|vault"),
    ("1.21.4", r".*(pale_oak|eyeblossom|resin|pale_moss|pale_hanging).*|creaking_heart"),
    ("1.21.5", r"bush|cactus_flower|firefly_bush|leaf_litter|(short|tall)_dry_grass|wildflowers|test_.*"),
    ("1.21.6", r"dried_ghast"),
    ("1.21.9", r".*_shelf|.*copper_(bars|chain|chest|golem_statue|lantern|torch|wall_torch)|.*lightning_rod"),
    ("26.1", r"(potted_)?golden_dandelion"),
)
RENAMED = {"short_grass", "iron_chain"}              # old blocks under a new name


def numbers(v):
    return [int(n) for n in v.split(".")]


def main(folder):
    jars = {}
    for path in glob.glob(os.path.join(folder, "*", "*client.jar")):
        v = os.path.basename(os.path.dirname(path))
        if re.fullmatch(r"\d+(\.\d+)+", v) and numbers(v) >= numbers(BASE):
            jars[v] = zipfile.ZipFile(path)
    order = sorted(jars, key=numbers)
    if BASE not in jars or len(order) < 2:
        sys.exit(f"need the jars of {BASE} and of newer versions below {folder}")
    seen, lines = set(), {}
    for v in order:
        names = {n.split("/")[-1][:-5] for n in jars[v].namelist() if re.fullmatch(r"assets/minecraft/blockstates/\w+\.json", n)}
        for name in names - seen:
            since = None if v == BASE or name in RENAMED else next((k for k, rx in KNOWN if re.fullmatch(rx, name)), v)
            if since and numbers(since) > numbers(v):
                since = v
            lines[name] = since
        seen |= names
        last = names
    with open(os.path.join(REPO, "textures", "block_ids.txt"), "w", encoding="utf-8", newline="\n") as f:
        for name in sorted(last):
            f.write(name + (f" {lines[name]}" if lines[name] else "") + "\n")
    bundled, newest, colours = TextureChain("bundled"), jars[order[-1]], {}
    bundled.recent = {}
    for n in newest.namelist():
        m = re.fullmatch(r"assets/minecraft/textures/(block/\w+)\.png", n)
        if m and bundled.get(m.group(1)) is None:
            tex = _decode(newest.read(n))
            if tex is not None:
                colours[m.group(1)] = list(tex.average()[:3])
    with open(os.path.join(REPO, "textures", "recent_colors.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(colours, f, indent=0, sort_keys=True)
        f.write("\n")
    print(f"{len(last)} blocks up to {order[-1]}, {len(colours)} colours; jars: {', '.join(order)}")
    recent = {}
    for name in last:
        recent.setdefault(lines[name], []).append(name)
    for v in sorted(filter(None, recent), key=numbers):
        print(f"  {v}: {len(recent[v])}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
