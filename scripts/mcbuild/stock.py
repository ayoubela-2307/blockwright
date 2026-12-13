"""What a build costs, and how to build it with what one has: survival players count their blocks.

    stock.materials(b)                              # {"spruce_stairs": 420, ...}, the way they are carried
    have = stock.Stock("my_blocks.txt")             # or a text, a list, a dict
    stock.missing(b, have)                          # [("glass_pane", 24 needed, 10 there), ...]
    b, report = stock.fit(b, have)                  # the same build with the blocks of the stock
"""
import collections
import fnmatch
import os
import re
from typing import Dict, List, Optional, Tuple

from .blockstate import AIR, parse_state
from .build import Build
from .connect import is_full
from .physics import FALLS, FLOWERS, SIDES, TALL, name

SOIL = ("grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "mycelium", "dirt_path", "farmland", "mud")
_RENAMED = {"farmland": "dirt", "dirt_path": "dirt", "wheat": "wheat_seeds", "carrots": "carrot", "potatoes": "potato", "beetroots": "beetroot_seeds",
            "melon_stem": "melon_seeds", "attached_melon_stem": "melon_seeds", "pumpkin_stem": "pumpkin_seeds", "attached_pumpkin_stem": "pumpkin_seeds",
            "sweet_berry_bush": "sweet_berries", "cocoa": "cocoa_beans", "redstone_wire": "redstone", "tripwire": "string", "kelp_plant": "kelp",
            "bamboo_sapling": "bamboo", "cave_vines": "glow_berries", "cave_vines_plant": "glow_berries", "tall_seagrass": "seagrass",
            "weeping_vines_plant": "weeping_vines", "twisting_vines_plant": "twisting_vines", "big_dripleaf_stem": "big_dripleaf",
            "wall_torch": "torch", "potted_azalea_bush": "potted_azalea", "potted_flowering_azalea_bush": "potted_flowering_azalea"}
_COUNTED = {"candles": 1, "pickles": 1, "eggs": 1, "layers": 1, "flower_amount": 1, "segment_amount": 1}
_NOTHING = {"air", "cave_air", "void_air", "fire", "soul_fire", "piston_head", "moving_piston", "bubble_column", "structure_void", "light",
            "nether_portal", "end_portal", "frosted_ice"}
SHAPES = ("_stairs", "_slab", "_wall", "_fence_gate", "_fence", "_trapdoor", "_door", "_button", "_pressure_plate", "_leaves", "_carpet",
          "_glass_pane", "_bed", "_candle", "_banner", "_sapling", "_lantern", "_log", "_wood")


def items(state: str) -> List[Tuple[str, int]]:
    """The items one needs in hand to place this block: [("oak_slab", 2)]. Upper halves cost nothing."""
    n, props = name(state), parse_state(state)[1]
    if n in _NOTHING or props.get("half") == "upper" or props.get("part") == "head" and n.endswith("_bed"):
        return []
    if n in ("water", "lava"):
        return [(n + "_bucket", 1)] if props.get("level", "0") == "0" else []
    count = 2 if props.get("type") == "double" and n.endswith("_slab") else 1
    for key in _COUNTED:
        if key in props:
            count = int(props[key])
    if n in ("vine", "glow_lichen", "sculk_vein"):
        count = max(1, sum(v == "true" for k, v in props.items() if k != "waterlogged"))
    n = _RENAMED.get(n, n)
    if n.startswith("potted_"):
        return [("flower_pot", 1), (n[7:], 1)]
    if n.endswith("candle_cake"):
        return [("cake", 1), (n[:-5], 1)]
    if n.endswith("_cauldron"):
        return [("cauldron", 1), (n[:-9] + "_bucket", 1)]
    for wall, plain in (("_wall_torch", "_torch"), ("_wall_sign", "_sign"), ("_wall_hanging_sign", "_hanging_sign"), ("_wall_banner", "_banner"),
                        ("_wall_head", "_head"), ("_wall_skull", "_skull"), ("_coral_wall_fan", "_coral_fan")):
        if n.endswith(wall):
            n = n[:-len(wall)] + plain
    return [(n, count)]


def _terrain(build: Build) -> set:
    """The plot itself: soil, and what lies under it."""
    soil = {p for p, s in build.blocks.items() if name(s) in SOIL or name(s) in ("stone", "deepslate", "sand", "gravel")}
    top: Dict[tuple, int] = {}
    for (x, y, z), s in build.blocks.items():
        if name(s) in SOIL and y > top.get((x, z), -10 ** 6):
            top[(x, z)] = y
    return {p for p in soil if p[1] <= top.get((p[0], p[2]), -10 ** 6)}


def materials(build: Build, ground: bool = False) -> Dict[str, int]:
    """{item: how many}, the most needed first. The natural ground of the plot is left out unless ground=True."""
    skip = set() if ground else _terrain(build)
    out: collections.Counter = collections.Counter()
    cache: Dict[str, list] = {}
    for p, s in build.blocks.items():
        if p in skip:
            continue
        if s not in cache:
            cache[s] = items(s)
        for item, n in cache[s]:
            out[item] += n
    return dict(sorted(out.items(), key=lambda i: (-i[1], i[0])))


def amount(n: int) -> str:
    """1860 -> "1 shulker + 2 stacks + 4"."""
    boxes, rest = divmod(n, 27 * 64)
    stacks, left = divmod(rest, 64)
    parts = [f"{boxes} shulker{'s' * (boxes > 1)}"] * bool(boxes) + [f"{stacks} stack{'s' * (stacks > 1)}"] * bool(stacks) + [str(left)] * bool(left)
    return " + ".join(parts) or "0"


class Stock:
    """The blocks somebody has. `spec`: a file, a text with one block per line, a list, or a dict
    {block: how many}. Lines: `oak_planks`, `Oak Planks 640`, `cobblestone 5 stacks`, `glass 1 shulker`,
    `*_log`, `#wool` (every block ending in _wool); without a number there are plenty. `#` followed by a
    space starts a comment."""

    def __init__(self, spec):
        if isinstance(spec, str):
            if "\n" not in spec and os.path.isfile(spec):
                with open(spec, encoding="utf-8-sig") as f:
                    spec = f.read()
            spec = [line for line in re.split(r"[\n;]", spec)]
        if isinstance(spec, dict):
            spec = [f"{k} {v}" if v is not None else k for k, v in spec.items()]
        self.have: Dict[str, float] = {}
        for line in spec:
            self._read(line)
        if not self.have:
            raise ValueError("the list of blocks is empty")

    def _read(self, line: str) -> None:
        from .versions import block_names
        line = line.split(" #")[0].strip().strip("-•|*" if line.strip().startswith(("- ", "• ", "|", "* ")) else "").strip()
        if not line or line.startswith("# ") or line == "#" or set(line) <= set("+-=| "):
            return
        m = re.match(r"^(.*?)(?:[\s:,x|]+(\d+)\s*(stacks?|shulkers?(?:\s*box(?:es)?)?|s|x)?)?(?:\s*\|.*)?$", line, re.I)
        label, number, unit = m.group(1).strip(" |:,"), m.group(2), (m.group(3) or "").lower()
        count = float("inf") if number is None else int(number) * (64 if unit in ("stack", "stacks", "s") else 1728 if unit.startswith("shulker") else 1)
        key = re.sub(r"[\s']+", "_", label.lower().replace("minecraft:", "").strip())
        if key.startswith("#"):
            key = "*_" + key[1:].rstrip("s") if not key[1:].startswith(("*", "_")) else key[1:]
        names = set(block_names())
        if "*" in key or "?" in key:
            found = fnmatch.filter(names, key)
            if key.startswith("*_") and key[2:] in names:
                found.append(key[2:])
        else:
            found = [key] if key in names or any(key == i for i in _ITEMS) else []
        if not found:
            import difflib
            near = difflib.get_close_matches(key, list(names) + list(_ITEMS), 3)
            raise ValueError(f"no block called {label!r}" + (f": did you mean {', '.join(near)}?" if near else ""))
        for n in found:
            self.have[n] = self.have.get(n, 0) + count

    def count(self, item: str) -> float:
        return self.have.get(item, 0)


_ITEMS = set(_RENAMED.values()) | {"water_bucket", "lava_bucket", "cauldron", "torch", "flower_pot"}


def missing(build: Build, stock: Stock, ground: bool = False) -> List[Tuple[str, int, float]]:
    """[(item, needed, there)] for everything the stock does not cover, the largest gap first."""
    out = [(item, n, stock.count(item)) for item, n in materials(build, ground).items() if n > stock.count(item)]
    return sorted(out, key=lambda m: m[2] - m[1])


def _shape(n: str) -> Optional[str]:
    """What a block can be exchanged with: "_stairs", "_log", "full", "flower"... None: only itself."""
    for tail in SHAPES:
        if n.endswith(tail) and not n.endswith(("_wall_fan", "_wall_hanging_sign")):
            return "_log" if tail == "_wood" else tail
    if n in ("glass", "tinted_glass") or n.endswith("_glass"):
        return "glass"
    if n == "glass_pane" or n == "iron_bars":
        return "_glass_pane"
    if n == "lantern":
        return "_lantern"
    if n.endswith("candle"):
        return "_candle"
    if n in ("short_grass", "tall_grass", "fern", "large_fern", "bush", "firefly_bush", "dead_bush", "leaf_litter"):
        return "grass"
    if n in TALL:
        return "tall"
    if n in FLOWERS or n.endswith("_tulip"):
        return "flower"
    state = "minecraft:" + n
    if is_full(state) and n not in FALLS and not n.endswith(("_powder", "chest", "_ore", "shulker_box")) and n not in _ROLES and n not in SOIL:
        return "full"
    return None


_MATTER = (("wood", ("planks", "_log", "_wood", "_stem", "_hyphae", "mosaic", "bamboo")), ("pale", ("wool", "calcite", "quartz", "concrete", "bone_block", "snow")),
           ("stone", ("stone", "andesite", "diorite", "granite", "deepslate", "tuff", "brick", "basalt", "prismarine", "terracotta", "copper", "tiles", "purpur")))
_WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "mangrove", "cherry", "crimson", "warped", "bamboo", "poplar")


def _matter(n: str) -> str:
    """What it feels like: wood stays wood, stone stays stone, plaster stays pale."""
    if n.startswith(("white_", "light_gray_")) or n in ("calcite", "smooth_quartz", "quartz_block", "snow_block", "bone_block"):
        return "pale"
    if any(w in n for w in _WOODS) and "brick" not in n:
        return "wood"
    return next((kind for kind, words in _MATTER if any(w in n for w in words)), "other")


# Full blocks people place for what they do, never to swap with a wall.
_ROLES = {"barrel", "crafting_table", "furnace", "smoker", "blast_furnace", "bookshelf", "chiseled_bookshelf", "loom", "cartography_table", "fletching_table",
          "smithing_table", "jukebox", "note_block", "beehive", "bee_nest", "tnt", "dispenser", "dropper", "observer", "piston", "sticky_piston", "target",
          "redstone_block", "redstone_lamp", "spawner", "bedrock", "command_block", "jigsaw", "structure_block", "glowstone", "sea_lantern", "shroomlight",
          "jack_o_lantern", "ice", "melon", "hay_block", "sponge", "wet_sponge", "slime_block", "honey_block", "barrier", "respawn_anchor", "lodestone",
          "beacon", "crafter", "trial_spawner", "vault", "enchanting_table", "ender_chest", "magma_block", "reinforced_deepslate", "budding_amethyst"}


def fit(build: Build, stock: Stock, ground: bool = False, pack=None) -> Tuple[Build, dict]:
    """The build again with blocks of the stock: each block that lacks is exchanged for the nearest colour
    of the same shape, main materials first, while supplies last. Returns (build, {"swapped": {block:
    {replacement: count}}, "missing": what still lacks}). Look at the result: a close colour is not
    always a good wall."""
    from .live.place import partner, swapped
    from .paint import _rgb
    from .physics import passable
    skip = set() if ground else _terrain(build)
    left = dict(stock.have)
    by_block: Dict[str, List[tuple]] = {}
    for p, s in build.blocks.items():
        if p not in skip and s != AIR:
            by_block.setdefault(name(s), []).append(p)
    out = build.copy()
    changed: Dict[str, collections.Counter] = {}

    def cost(state):
        return [(i, n) for i, n in items(state)]

    def pay(state) -> bool:
        bill = cost(state)
        if any(left.get(i, 0) < n for i, n in bill):
            return False
        for i, n in bill:
            left[i] -= n
        return True

    def colour(n):
        for tail in ("", *(() if "_" not in n else ("s",))):
            try:
                return _rgb("minecraft:" + n + tail, pack)
            except ValueError:
                continue
        return (128, 128, 128)

    def buried(p):
        return all((s := build.blocks.get((p[0] + d[0], p[1] + d[1], p[2] + d[2]))) is not None and s != AIR and is_full(s) for d in SIDES.values())
    seen: Dict[str, list] = {}
    unseen: Dict[str, list] = {}
    for n, cells in by_block.items():                # what shows is served first
        for p in sorted(cells, key=lambda p: (p[1], p[0], p[2])):
            (unseen if is_full(build.blocks[p]) and buried(p) else seen).setdefault(n, []).append(p)
    shapes = {}
    for n in stock.have:
        shapes.setdefault(_shape(n), []).append(n)
    for part in (seen, unseen):
        owed = []
        for n, cells in sorted(part.items(), key=lambda i: -len(i[1])):
            short = [p for p in cells if not pay(build.blocks[p])]
            if short:
                owed.append((n, short))
        for n, cells in owed:
            kind, rgb = _shape(n), colour(n)
            choices = [] if kind is None else sorted((c for c in shapes.get(kind, []) if c != n),
                                                     key=lambda c: sum((a - b) ** 2 for a, b in zip(colour(c), rgb)) + 9000 * (_matter(c) != _matter(n)))
            for p in cells:
                for c in choices:
                    new = swapped(build.blocks[p], "minecraft:" + c)
                    if pay(new):
                        other, two = partner(p, build.blocks[p]), partner(p, new)
                        if other is not None and name(build.get(*other[0])) == n:
                            out.blocks.pop(other[0], None)
                        out.blocks[p] = new
                        if two is not None:              # both halves of a door, a bed, a tall plant
                            out.blocks[two[0]] = two[1]
                        changed.setdefault(n, collections.Counter())[c] += 1
                        break
                else:
                    if kind in ("flower", "grass", "tall", "_sapling", "_carpet", "_candle") or passable(build.blocks[p]) and kind is None and "ladder" not in n:
                        other = partner(p, build.blocks[p])
                        out.blocks.pop(p, None)          # a plant or a trinket: do without
                        if other is not None and name(build.get(*other[0])) == n:
                            out.blocks.pop(other[0], None)
                        changed.setdefault(n, collections.Counter())["nothing"] += 1
    return out, {"swapped": {k: dict(v) for k, v in changed.items()}, "missing": missing(out, stock, ground)}


def table(build: Build, have: Optional[Stock] = None, ground: bool = False) -> str:
    """The list of materials as text, with what lacks when a stock is given."""
    rows = []
    for item, n in materials(build, ground).items():
        there = have.count(item) if have else 0
        rows.append(f"{n:7d}  {item.replace('_', ' '):34s} {amount(n)}" + (f"   LACKS {n - int(there)}" if have and there < n else ""))
    return "\n".join(rows)
