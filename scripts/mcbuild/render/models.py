"""Simplified block models: a list of textured boxes in 0..16 block units.

model_for(state, chain) returns
  []          for air (nothing to draw),
  [Box, ...]  for blocks we know how to draw,
  None        for blocks with no usable texture: draw a flat-coloured cube.
"""
import re
from typing import Dict, List, Optional, Tuple

from ..blockstate import parse_state
from .textures import TextureChain

FACES = ("up", "down", "north", "south", "east", "west")
SIDES = ("north", "south", "east", "west")
CCW = {"north": "west", "west": "south", "south": "east", "east": "north"}
AIRS = {"air", "cave_air", "void_air", "structure_void", "barrier", "light"}

# Hand-written texture choices that the generic rules get wrong.
TEXTURE_OVERRIDES: Dict[str, Dict[str, str]] = {
    "dispenser": {"up": "furnace_top", "down": "furnace_top", "side": "furnace_side"},
    "dropper": {"up": "furnace_top", "down": "furnace_top", "side": "furnace_side"},
    "brittle_ice": {"all": "brittle_ice_0"},
    "grass_block": {"up": "grass_block_top", "down": "dirt", "side": "grass_block_side"},
    "dried_kelp_block": {"up": "dried_kelp_top", "down": "dried_kelp_bottom", "side": "dried_kelp_side"},
    "podzol": {"up": "podzol_top", "down": "dirt", "side": "podzol_side"},
    "mycelium": {"up": "mycelium_top", "down": "dirt", "side": "mycelium_side"},
    "dirt_path": {"up": "dirt_path_top", "down": "dirt", "side": "dirt_path_side"},
    "crafting_table": {"up": "crafting_table_top", "down": "oak_planks", "side": "crafting_table_side"},
    "quartz_block": {"up": "quartz_block_top", "down": "quartz_block_bottom", "side": "quartz_block_side"},
    "smooth_quartz": {"all": "quartz_block_bottom"},
    "smooth_sandstone": {"all": "sandstone_top"},
    "smooth_red_sandstone": {"all": "red_sandstone_top"},
    "snow_block": {"all": "snow"},
    "magma_block": {"all": "magma"},
    "water": {"all": "water_still"},
    "lava": {"all": "lava_still"},
}
# Stairs/slab/wall/fence material name -> texture, when not found by rules.
MATERIAL_OVERRIDES = {
    "quartz": "quartz_block_side", "smooth_quartz": "quartz_block_bottom",
    "smooth_sandstone": "sandstone_top", "smooth_red_sandstone": "red_sandstone_top",
    "petrified_oak": "oak_planks", "smooth_stone": "smooth_stone",
    "purpur": "purpur_block", "nether_brick": "nether_bricks",
    "red_nether_brick": "red_nether_bricks", "end_stone_brick": "end_stone_bricks",
    "bamboo_mosaic": "bamboo_mosaic", "sandstone": "sandstone", "red_sandstone": "red_sandstone",
}
PILLARS = ("_log", "_stem", "_pillar", "basalt", "hay_block", "bone_block", "_bamboo_block",
           "muddy_mangrove_roots", "deepslate", "chain")
CROSS_PLANTS = ("sapling", "_flower", "short_grass", "tall_grass", "fern", "dandelion", "poppy",
                "orchid", "allium", "azure_bluet", "_tulip", "oxeye_daisy", "cornflower",
                "lily_of_the_valley", "wither_rose", "sunflower", "lilac", "rose_bush", "peony",
                "dead_bush", "_mushroom", "sweet_berry_bush", "torchflower", "pitcher",
                "_roots", "_fungus", "sugar_cane", "seagrass", "kelp", "bush", "eyeblossom")
NOT_CROSS = {"mangrove_roots", "muddy_mangrove_roots", "chorus_flower", "mushroom_stem"}
GRASS_TINT = (145, 189, 89)
FOLIAGE_TINT = (119, 171, 47)
NO_TINT = ("pale_oak_leaves", "cherry_leaves", "azalea_leaves", "flowering_azalea_leaves")
TINTS = {"water_still": (63, 118, 228), "mangrove_leaves": (146, 198, 72), "spruce_leaves": (97, 153, 97), "birch_leaves": (128, 167, 85)}
TINTABLE = ("leaves", "grass_block_top", "short_grass", "tall_grass", "fern", "vine", "lily_pad",
            "sugar_cane", "water_still")


SKULLS = (("wither", ["coal_block"]), ("skeleton", ["bone_block_side", "calcite"]), ("zombie", ["green_terracotta"]),
          ("creeper", ["lime_terracotta"]), ("dragon", ["black_concrete"]), ("piglin", ["pink_terracotta"]),
          ("", ["brown_terracotta", "oak_planks"]))
SPIKES = {"icicle", "pointed_dripstone", "sulfur_spike", "ice_crystal"}


class Box:
    def __init__(self, frm, to, faces: Dict[str, str], tint: Optional[Dict[str, tuple]] = None,
                 rot: Optional[Dict[str, int]] = None):
        self.frm: Tuple[float, float, float] = tuple(frm)
        self.to: Tuple[float, float, float] = tuple(to)
        self.faces = faces
        self.tint = tint or None
        self.rot: Dict[str, int] = rot or {}       # face -> quarter turns of the texture

    def __repr__(self):
        return f"Box({self.frm}->{self.to}, {self.faces})"


# --------------------------------------------------------------------------
# texture helpers
# --------------------------------------------------------------------------
def _has(chain: TextureChain, name: str) -> bool:
    return chain.get("block/" + name) is not None


def _first(chain: TextureChain, names) -> Optional[str]:
    for n in names:
        if n and _has(chain, n):
            return n
    return None


def _tint_for(tex_name: str, chain: TextureChain) -> Optional[tuple]:
    """Biome tint for grey foliage textures; None for already coloured ones."""
    if not any(t in tex_name for t in TINTABLE) or tex_name in NO_TINT:
        return None
    tex = chain.get("block/" + tex_name)
    if tex is None:
        return None
    r, g, b, _ = tex.average()
    if max(r, g, b) - min(r, g, b) >= 40:          # pack already coloured it
        return None
    if tex_name in TINTS:
        return TINTS[tex_name]
    return FOLIAGE_TINT if "leaves" in tex_name or "vine" in tex_name else GRASS_TINT


def _material(short: str, chain: TextureChain) -> Optional[str]:
    base = short
    for suffix in ("_stairs", "_slab", "_wall", "_fence_gate", "_fence", "_pressure_plate",
                   "_button", "_trapdoor"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
            break
    if base.startswith("waxed_"):
        base = base[len("waxed_"):]
    if base in MATERIAL_OVERRIDES and _has(chain, MATERIAL_OVERRIDES[base]):
        return MATERIAL_OVERRIDES[base]
    candidates = [base, base + "s", base + "_planks", base + "_block",
                  base.replace("_brick", "_bricks"), base.replace("_tile", "_tiles"),
                  base.replace("brick", "bricks"), base + "_top"]
    if base.startswith("smooth_"):
        candidates.append(base[len("smooth_"):] + "_top")
    return _first(chain, candidates)


def _faces_all(name: str) -> Dict[str, str]:
    return {f: "block/" + name for f in FACES}


def _orient_axis(side: str, end: str, axis: str) -> Dict[str, str]:
    ends = {"y": ("up", "down"), "x": ("east", "west"), "z": ("north", "south")}[axis]
    return {f: "block/" + (end if f in ends else side) for f in FACES}


# Faces whose side texture must turn 90 degrees so the grain follows the axis.
AXIS_ROT = {"y": (), "x": ("north", "south", "up", "down"), "z": ("east", "west")}


def _cube_faces(short: str, props: dict, chain: TextureChain) -> Optional[Dict[str, str]]:
    if short in TEXTURE_OVERRIDES:
        o = TEXTURE_OVERRIDES[short]
        if "all" in o:
            return (_faces_all(o["all"]), {}) if _has(chain, o["all"]) else None
        if _has(chain, o["side"]):
            return {"up": "block/" + o["up"], "down": "block/" + o["down"],
                    **{s: "block/" + o["side"] for s in SIDES}}, {}
    if short.endswith(("_wood", "_hyphae")):
        log = short.replace("_wood", "_log").replace("_hyphae", "_stem")
        if _has(chain, log):
            return _faces_all(log), {}
    axis = props.get("axis")
    if axis in ("x", "y", "z") or short.endswith(PILLARS):
        end = _first(chain, [short + "_top", short + "_end"])
        side = _first(chain, [short, short + "_side"])
        if side and end:
            ax = axis if axis in ("x", "y", "z") else "y"
            return _orient_axis(side, end, ax), {f: 1 for f in AXIS_ROT[ax]}
    facing = props.get("facing")
    front_name = short + ("_front_on" if props.get("lit") == "true" else "_front")
    front = _first(chain, [front_name, short + "_front"])
    if front and facing in SIDES:
        side = _first(chain, [short + "_side", short]) or front
        top = _first(chain, [short + "_top"]) or side
        bottom = _first(chain, [short + "_bottom"]) or top
        faces = {"up": "block/" + top, "down": "block/" + bottom,
                 **{s: "block/" + side for s in SIDES}}
        faces[facing] = "block/" + front
        return faces, {}
    top = _first(chain, [short + "_top"])
    side = _first(chain, [short, short + "_side"])
    if top or side:
        side = side or top
        top = top or side
        bottom = _first(chain, [short + "_bottom"]) or top
        return {"up": "block/" + top, "down": "block/" + bottom,
                **{s: "block/" + side for s in SIDES}}, {}
    return None


def _tints(faces: Dict[str, str], chain: TextureChain) -> Optional[Dict[str, tuple]]:
    out = {}
    for f, tex in faces.items():
        t = _tint_for(tex.split("/", 1)[1], chain)
        if t:
            out[f] = t
    return out or None


def _box(frm, to, tex: str, chain: TextureChain) -> Box:
    faces = _faces_all(tex)
    return Box(frm, to, faces, _tints(faces, chain))


# --------------------------------------------------------------------------
# shapes
# --------------------------------------------------------------------------
_HALF = {"north": ((0, 16), (0, 8)), "south": ((0, 16), (8, 16)),
         "east": ((8, 16), (0, 16)), "west": ((0, 8), (0, 16))}


def _region(*dirs):
    (x0, x1), (z0, z1) = (0, 16), (0, 16)
    for d in dirs:
        (a0, a1), (b0, b1) = _HALF[d]
        x0, x1, z0, z1 = max(x0, a0), min(x1, a1), max(z0, b0), min(z1, b1)
    return x0, x1, z0, z1


def _stairs(props, tex, chain):
    facing = props.get("facing", "north")
    top = props.get("half", "bottom") == "top"
    shape = props.get("shape", "straight")
    base_y, step_y = ((8, 16), (0, 8)) if top else ((0, 8), (8, 16))
    boxes = [_box((0, base_y[0], 0), (16, base_y[1], 16), tex, chain)]
    left = CCW[facing]
    right = CCW[CCW[CCW[facing]]]
    back = CCW[CCW[facing]]
    parts = {
        "straight": [(facing,)],
        "outer_left": [(facing, left)],
        "outer_right": [(facing, right)],
        "inner_left": [(facing,), (back, left)],
        "inner_right": [(facing,), (back, right)],
    }.get(shape, [(facing,)])
    for dirs in parts:
        x0, x1, z0, z1 = _region(*dirs)
        boxes.append(_box((x0, step_y[0], z0), (x1, step_y[1], z1), tex, chain))
    return boxes


def _post_and_arms(props, tex, chain, post, arm, arm_heights, side_value_on=("true",),
                   tall_value=None, to_centre=False):
    p0, p1, top = post
    if to_centre:                      # walls: arms meet in the middle even without a post
        p0 = p1 = 8
    boxes = []
    if top:
        boxes.append(_box((p0, 0, p0), (p1, top, p1), tex, chain))
    a0, a1 = arm
    for side in SIDES:
        value = props.get(side, "false")
        if value not in side_value_on and value != tall_value:
            continue
        heights = [(0, 16)] if value == tall_value and tall_value else arm_heights
        for y0, y1 in heights:
            if side == "north":
                boxes.append(_box((a0, y0, 0), (a1, y1, p0), tex, chain))
            elif side == "south":
                boxes.append(_box((a0, y0, p1), (a1, y1, 16), tex, chain))
            elif side == "west":
                boxes.append(_box((0, y0, a0), (p0, y1, a1), tex, chain))
            else:
                boxes.append(_box((p1, y0, a0), (16, y1, a1), tex, chain))
    return boxes


def _thin_by_side(side: str, thickness: float):
    t = thickness
    return {"north": ((0, 0, 0), (16, 16, t)), "south": ((0, 0, 16 - t), (16, 16, 16)),
            "west": ((0, 0, 0), (t, 16, 16)), "east": ((16 - t, 0, 0), (16, 16, 16))}[side]


OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}


def _furniture(short: str, props: Dict[str, str], chain: TextureChain) -> Optional[List[Box]]:
    """Furniture that is not a cube; None when the block is something else or has no texture."""
    def boxes(*parts):
        out = []
        for frm, to, names in parts:
            tex = _first(chain, names)
            if tex is None:
                return None
            out.append(_box(frm, to, tex, chain))
        return out
    planks, iron = ["oak_planks"], ["cauldron_side", "anvil", "iron_block"]
    x_wide = props.get("facing", "north") in ("north", "south")
    side = OPPOSITE[props.get("facing", "north")] if props.get("facing", "north") in SIDES else "south"
    if short == "cocoa":
        side = OPPOSITE[side]                        # it faces the log it grows on

    def against(depth, y0, y1, x0=0, x1=16):
        """A box on the wall behind the block."""
        a, b = _thin_by_side(side, depth)
        wide = 0 if b[0] - a[0] == 16 else 2
        a, b = list(a), list(b)
        a[1], b[1], a[wide], b[wide] = y0, y1, x0, x1
        return tuple(a), tuple(b)
    copper = re.fullmatch(r"(?:waxed_)?((?:exposed_|weathered_|oxidized_)?copper)_(chest|golem_statue)", short)
    if copper:
        metal = [copper.group(1), copper.group(1) + "_block", "copper_block"]
        size = ((1, 0, 1), (15, 14, 15)) if copper.group(2) == "chest" else ((4, 0, 4), (12, 14, 12))
        return boxes((*size, metal))
    if short.endswith(("_skull", "_head")) and short != "piston_head":
        look = next(t for k, t in SKULLS if k in short)
        if "_wall_" in short:
            return boxes((*against(8, 4, 12, 4, 12), look))
        return boxes(((4, 0, 4), (12, 8, 12), look))
    if short.endswith("_sign"):
        wood = re.sub(r"(_wall)?(_hanging)?_sign$", "", short)
        wood = [wood + "_planks", "oak_planks"]
        if short.endswith("_hanging_sign"):
            board = ((1, 0, 7), (15, 10, 9)) if x_wide or "rotation" in props else ((7, 0, 1), (9, 10, 15))
            bar = ((0, 14, 6), (16, 16, 10)) if x_wide or "rotation" in props else ((6, 14, 0), (10, 16, 16))
            return boxes((*board, wood), (*bar, wood))
        if short.endswith("_wall_sign"):
            return boxes((*against(2, 4.5, 12.5), wood))
        return boxes(((0, 9, 7), (16, 16, 9), wood), ((7, 0, 7), (9, 9, 9), wood))
    if short.endswith("candle_cake"):
        return boxes(((1, 0, 1), (15, 8, 15), ["cake_top", "white_wool"]),
                     ((7, 8, 7), (9, 14, 9), [short[:-5] if short != "candle_cake" else "candle", "white_wool"]))
    if short.endswith("_coral_wall_fan"):
        return boxes((*against(10, 4, 6), [short.replace("_wall_fan", "_block")]))
    if short == "cocoa":
        return boxes((*against(8, 3, 12, 4, 12), ["cocoa_stage2", "jungle_log", "brown_terracotta"]))
    if short in ("chest", "trapped_chest", "ender_chest"):
        wood = ["obsidian"] if short == "ender_chest" else planks
        return boxes(((1, 0, 1), (15, 14, 15), wood))
    if short.endswith("candle"):
        n = int(props.get("candles", "1"))
        spots = ((7, 7, 6), (4, 8, 5), (9, 5, 4), (8, 10, 3))[:n]
        return boxes(*(((x, 0, z), (x + 2, h, z + 2), [short, "white_wool"]) for x, z, h in spots))
    if short == "cake":
        return boxes(((1, 0, 1), (15, 8, 15), ["cake_top", "white_wool"]))
    if short == "decorated_pot":
        return boxes(((1, 0, 1), (15, 14, 15), ["terracotta"]), ((4, 14, 4), (12, 16, 12), ["terracotta"]))
    if short == "water_cauldron":
        return boxes(((0, 3, 0), (16, 15, 16), iron), ((2, 15, 2), (14, 15.5, 14), ["water_still"]))
    if short == "stonecutter":
        return boxes(((0, 0, 0), (16, 9, 16), ["stonecutter_side", "smooth_stone", "stone"]))
    if short == "lectern":
        wood = ["lectern_base", "lectern_sides"] + planks
        return boxes(((0, 0, 0), (16, 2, 16), wood), ((4, 2, 4), (12, 13, 12), wood),
                     ((1, 13, 2), (15, 16, 14), ["lectern_top"] + planks))
    if short.endswith("anvil"):
        top = ((3, 10, 0), (13, 16, 16)) if x_wide else ((0, 10, 3), (16, 16, 13))
        return boxes(((2, 0, 2), (14, 4, 14), ["anvil"] + iron), ((5, 4, 5), (11, 10, 11), ["anvil"] + iron),
                     (*top, ["anvil"] + iron))
    if short == "grindstone":
        wheel = ((4, 4, 2), (12, 16, 14))
        return boxes((*wheel, ["grindstone_side", "smooth_stone", "stone"]),
                     ((2, 0, 6), (4, 13, 10), ["dark_oak_log"]), ((12, 0, 6), (14, 13, 10), ["dark_oak_log"]))
    if short == "brewing_stand":
        return boxes(((1, 0, 1), (15, 2, 15), ["brewing_stand_base", "stone"]), ((7, 2, 7), (9, 14, 9), ["brewing_stand", "gold_block"]))
    return None


def model_for(state: str, chain: TextureChain) -> Optional[List[Box]]:
    name, props = parse_state(state)
    namespace, _, short = name.partition(":")
    if short in AIRS:
        return []
    if namespace != "minecraft":
        return None

    if short.endswith("_stairs"):
        tex = _material(short, chain)
        return _stairs(props, tex, chain) if tex else None
    if short.endswith("_slab"):
        tex = _material(short, chain)
        if not tex:
            return None
        y0, y1 = {"top": (8, 16), "double": (0, 16)}.get(props.get("type", "bottom"), (0, 8))
        return [_box((0, y0, 0), (16, y1, 16), tex, chain)]
    if short.endswith("_pane") or short == "iron_bars":
        tex = _first(chain, [short[: -len("_pane")]] if short.endswith("_pane") else []) \
            or _first(chain, [short, short + "_top"])
        if not tex:
            return None
        return _post_and_arms(props, tex, chain, (7, 9, 16), (7, 9), [(0, 16)])
    if short.endswith("_fence_gate"):
        tex = _material(short, chain)
        if not tex:
            return None
        facing = props.get("facing", "north")
        if props.get("open") == "true":
            if facing in ("north", "south"):
                return [_box((0, 5, 0), (2, 16, 8), tex, chain), _box((14, 5, 0), (16, 16, 8), tex, chain)] \
                    if facing == "north" else \
                    [_box((0, 5, 8), (2, 16, 16), tex, chain), _box((14, 5, 8), (16, 16, 16), tex, chain)]
            x0, x1 = (8, 16) if facing == "east" else (0, 8)
            return [_box((x0, 5, 0), (x1, 16, 2), tex, chain), _box((x0, 5, 14), (x1, 16, 16), tex, chain)]
        if facing in ("north", "south"):
            return [_box((0, 5, 7), (16, 16, 9), tex, chain)]
        return [_box((7, 5, 0), (9, 16, 16), tex, chain)]
    if short.endswith("_fence"):
        tex = _material(short, chain)
        return _post_and_arms(props, tex, chain, (6, 10, 16), (7, 9), [(6, 9), (12, 15)]) if tex else None
    if short.endswith("_wall") and "wall_" not in short and not short.endswith(("_sign", "_banner")):
        tex = _material(short, chain)
        if not tex:
            return None
        post_top = 16 if props.get("up", "true") == "true" else 0
        boxes = _post_and_arms(props, tex, chain, (4, 12, 0), (5, 11), [(0, 14)],
                               side_value_on=("low", "true"), tall_value="tall", to_centre=True)
        if post_top:
            boxes.insert(0, _box((4, 0, 4), (12, 16, 12), tex, chain))
        return boxes
    if short.endswith("_door"):
        half = "top" if props.get("half") == "upper" else "bottom"
        tex = _first(chain, [f"{short}_{half}", short])
        if not tex:
            return None
        facing = props.get("facing", "north")
        side = OPPOSITE[facing]
        if props.get("open") == "true":
            side = CCW[facing] if props.get("hinge") == "right" else CCW[CCW[CCW[facing]]]
            side = OPPOSITE[side]
        frm, to = _thin_by_side(side, 3)
        return [_box(frm, to, tex, chain)]
    if short == "flower_pot":
        pot = _first(chain, ["terracotta", "bricks"])
        return [_box((5, 0, 5), (11, 6, 11), pot, chain)] if pot else None
    if short.startswith("potted_"):
        plant = short[len("potted_"):]
        pot = _first(chain, ["terracotta", "bricks"])
        leaf = _first(chain, [short + "_plant", plant + "_potted", plant, plant + "_top", plant + "_stalk",
                              plant.replace("_bush", "") + "_top"])
        if not pot or not leaf:
            return None
        return [_box((5, 0, 5), (11, 6, 11), pot, chain), _box((6, 6, 6), (10, 13, 10), leaf, chain)]
    if short.endswith("_wall_banner") or short.endswith("_banner"):
        wool = _first(chain, [short.replace("_wall_banner", "_wool").replace("_banner", "_wool"), "white_wool"])
        if not wool:
            return None
        if short.endswith("_wall_banner"):                       # cloth against the wall behind
            frm, to = _thin_by_side(OPPOSITE[props.get("facing", "north")], 2)
            return [_box((max(frm[0], 1) if to[0] - frm[0] == 16 else frm[0], 0, max(frm[2], 1)
                          if to[2] - frm[2] == 16 else frm[2]),
                         (min(to[0], 15) if to[0] - frm[0] == 16 else to[0], 16,
                          min(to[2], 15) if to[2] - frm[2] == 16 else to[2]), wool, chain)]
        pole = _first(chain, ["oak_planks"])
        return [_box((7, 0, 7), (9, 16, 9), pole, chain), _box((2, 4, 9), (14, 16, 10), wool, chain)]
    if short.endswith("_trapdoor"):
        tex = _first(chain, [short]) or _material(short, chain)
        if not tex:
            return None
        if props.get("open") == "true":
            frm, to = _thin_by_side(OPPOSITE[props.get("facing", "north")], 3)
            return [_box(frm, to, tex, chain)]
        y0 = 13 if props.get("half") == "top" else 0
        return [_box((0, y0, 0), (16, y0 + 3, 16), tex, chain)]
    if short.endswith("_carpet"):
        tex = _first(chain, [short.replace("_carpet", "_wool"), short, "moss_block"])
        return [_box((0, 0, 0), (16, 1, 16), tex, chain)] if tex else None
    if short in ("campfire", "soul_campfire"):
        log = _first(chain, ["campfire_log", "oak_log"])
        top = _first(chain, [f"{short}_log_lit" if props.get("lit", "true") == "true" else "campfire_log",
                             "campfire_log_lit", log])
        if not log:
            return None
        faces = _faces_all(log)
        faces["up"] = "block/" + top
        return [Box((0, 0, 0), (16, 7, 16), faces, None)]
    furniture = _furniture(short, props, chain)
    if furniture:
        return furniture
    if short.endswith("_button"):
        tex = _material(short, chain)
        return [_box((5, 0, 6), (11, 2, 10), tex, chain)] if tex else None
    if short.endswith("_pressure_plate"):
        tex = _first(chain, {"light_weighted_pressure_plate": ["gold_block"], "heavy_weighted_pressure_plate": ["iron_block"]}.get(short, [])) \
            or _material(short, chain)
        return [_box((1, 0, 1), (15, 1, 15), tex, chain)] if tex else None
    if short.endswith("_bed"):
        tex = _first(chain, [short.replace("_bed", "_wool")])
        return [_box((0, 0, 0), (16, 9, 16), tex, chain)] if tex else None
    if short.endswith("lantern") and short not in ("sea_lantern", "jack_o_lantern"):
        # the picture of a small block is packed in a corner of its texture: draw with plain ones
        glow = _first(chain, ["sea_lantern"] if short.startswith("soul") else ["shroomlight", "glowstone"])
        iron = _first(chain, ["polished_blackstone", "blackstone", "deepslate", "stone"])
        if not glow or not iron:
            return None
        y0 = 1 if props.get("hanging") == "true" else 0
        out = [_box((5, y0 + 1, 5), (11, y0 + 6, 11), glow, chain), _box((5, y0, 5), (11, y0 + 1, 11), iron, chain),
               _box((5, y0 + 6, 5), (11, y0 + 7, 11), iron, chain), _box((6, y0 + 7, 6), (10, y0 + 9, 10), iron, chain)]
        return out + ([_box((7, y0 + 9, 7), (9, 16, 9), iron, chain)] if y0 else [])
    if short in SPIKES:
        thick = props.get("thickness", "tip")
        way = props.get("vertical_direction", "up")
        tex = _first(chain, [f"{short}_{thick}", f"{short}_{way}_{thick}", f"{short}_tip", short])
        w = {"base": 5, "middle": 4, "frustum": 3.5}.get(thick, 2.5)
        return [_box((8 - w, 0, 8 - w), (8 + w, 16, 8 + w), tex, chain)] if tex else None
    if short == "bamboo":
        tex = _first(chain, ["bamboo_stalk", "bamboo_block"])
        leaf = _first(chain, ["bamboo_large_leaves", "bamboo_small_leaves"])
        out = [_box((6.5, 0, 6.5), (9.5, 16, 9.5), tex, chain)] if tex else None
        if out and leaf and props.get("leaves", "none") != "none":
            out.append(_box((0, 0, 7.5), (16, 16, 8.5), leaf, chain))
        return out
    if short.endswith("torch") or short == "end_rod":
        if short == "end_rod":
            tex = _first(chain, ["white_wool", "calcite"])
            return [_box((7, 0, 7), (9, 16, 9), tex, chain)] if tex else None
        stick = _first(chain, ["oak_planks"])
        flame = _first(chain, {"soul": ["sea_lantern"], "reds": ["redstone_block"]}.get(short[:4], ["shroomlight", "glowstone"]))
        return [_box((7, 0, 7), (9, 8, 9), stick, chain), _box((6.8, 8, 6.8), (9.2, 10.5, 9.2), flame, chain)] if stick and flame else None
    if short.endswith("_chain") and "command" not in short:         # iron_chain, copper chains
        tex = _first(chain, ["cut_copper"] if "copper" in short else ["polished_blackstone", "blackstone", "deepslate", "stone"])
        frm, to = {"x": ((0, 7, 7), (16, 9, 9)), "z": ((7, 7, 0), (9, 9, 16))}.get(props.get("axis"), ((7, 0, 7), (9, 16, 9)))
        return [_box(frm, to, tex, chain)] if tex else None
    if short.endswith("lightning_rod"):
        tex = _first(chain, ["copper_block", "cut_copper"])
        return [_box((7, 0, 7), (9, 16, 9), tex, chain)] if tex else None
    if short in ("lily_pad", "leaf_litter", "frogspawn"):
        tex = _first(chain, [short])
        return [_box((0, 0, 0), (16, 0.5, 16), tex, chain)] if tex else None
    if short == "heavy_core":
        tex = _first(chain, ["iron_block", "polished_deepslate"])
        return [_box((4, 0, 4), (12, 8, 12), tex, chain)] if tex else None
    if short in ("wheat", "carrots", "potatoes", "beetroots"):
        age = int(props.get("age", "7" if short != "beetroots" else "3"))
        stage = age if short in ("wheat", "beetroots") else (0, 0, 1, 1, 2, 2, 2, 3)[min(age, 7)]
        tex = _first(chain, [f"{short}_stage{stage}"])
        if not tex:
            return None
        return [_box((0, 0, 4), (16, 16, 4.5), tex, chain), _box((0, 0, 11.5), (16, 16, 12), tex, chain),
                _box((4, 0, 0), (4.5, 16, 16), tex, chain), _box((11.5, 0, 0), (12, 16, 16), tex, chain)]
    if any(p in short for p in CROSS_PLANTS) and not short.endswith(("_block", "_planks")) \
            and short not in NOT_CROSS:
        half = props.get("half")
        tex = _first(chain, [f"{short}_{'top' if half == 'upper' else 'bottom'}" if half else None,
                             short, short + "_front"])
        if not tex:
            return None
        return [_box((0, 0, 7.5), (16, 16, 8.5), tex, chain),
                _box((7.5, 0, 0), (8.5, 16, 16), tex, chain)]

    if short.startswith("waxed_"):
        short = short[len("waxed_"):]          # waxed copper looks the same
    found = _cube_faces(short, props, chain)
    if found is None:
        return None
    faces, rot = found
    return [Box((0, 0, 0), (16, 16, 16), faces, _tints(faces, chain), rot)]
