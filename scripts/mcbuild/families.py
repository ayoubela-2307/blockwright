"""Block families: from a material name to its stairs, slab, wall, fence, door...

    family("spruce").stairs          -> "minecraft:spruce_stairs"
    family("stone_bricks").wall      -> "minecraft:stone_brick_wall"
    family("smooth_stone").get("stairs")  raises ValueError (no such block)
"""
import difflib
from typing import Dict, List, Optional

VARIANTS = ("block", "stairs", "slab", "wall", "fence", "fence_gate", "door", "trapdoor",
            "button", "pressure_plate", "log", "stripped_log", "wood", "planks")

WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry",
         "pale_oak", "bamboo", "crimson", "warped", "poplar")

# name -> (block id, variants present). "s"=stairs, "l"=slab, "w"=wall
STONES: Dict[str, tuple] = {
    "stone": ("stone", "sl", {"button": "stone_button", "pressure_plate": "stone_pressure_plate"}),
    "cobblestone": ("cobblestone", "slw", {}),
    "mossy_cobblestone": ("mossy_cobblestone", "slw", {}),
    "stone_brick": ("stone_bricks", "slw", {}),
    "mossy_stone_brick": ("mossy_stone_bricks", "slw", {}),
    "smooth_stone": ("smooth_stone", "l", {}),
    "andesite": ("andesite", "slw", {}),
    "polished_andesite": ("polished_andesite", "sl", {}),
    "diorite": ("diorite", "slw", {}),
    "polished_diorite": ("polished_diorite", "sl", {}),
    "granite": ("granite", "slw", {}),
    "polished_granite": ("polished_granite", "sl", {}),
    "sandstone": ("sandstone", "slw", {}),
    "smooth_sandstone": ("smooth_sandstone", "sl", {}),
    "cut_sandstone": ("cut_sandstone", "l", {}),
    "red_sandstone": ("red_sandstone", "slw", {}),
    "smooth_red_sandstone": ("smooth_red_sandstone", "sl", {}),
    "cut_red_sandstone": ("cut_red_sandstone", "l", {}),
    "brick": ("bricks", "slw", {}),
    "mud_brick": ("mud_bricks", "slw", {}),
    "cobbled_deepslate": ("cobbled_deepslate", "slw", {}),
    "polished_deepslate": ("polished_deepslate", "slw", {}),
    "deepslate_brick": ("deepslate_bricks", "slw", {}),
    "deepslate_tile": ("deepslate_tiles", "slw", {}),
    "tuff": ("tuff", "slw", {}),
    "polished_tuff": ("polished_tuff", "slw", {}),
    "tuff_brick": ("tuff_bricks", "slw", {}),
    "blackstone": ("blackstone", "slw", {}),
    "polished_blackstone": ("polished_blackstone", "slw",
                            {"button": "polished_blackstone_button",
                             "pressure_plate": "polished_blackstone_pressure_plate"}),
    "polished_blackstone_brick": ("polished_blackstone_bricks", "slw", {}),
    "nether_brick": ("nether_bricks", "slw", {"fence": "nether_brick_fence"}),
    "red_nether_brick": ("red_nether_bricks", "slw", {}),
    "end_stone_brick": ("end_stone_bricks", "slw", {}),
    "purpur": ("purpur_block", "sl", {}),
    "quartz": ("quartz_block", "sl", {}),
    "smooth_quartz": ("smooth_quartz", "sl", {}),
    "prismarine": ("prismarine", "slw", {}),
    "prismarine_brick": ("prismarine_bricks", "sl", {}),
    "dark_prismarine": ("dark_prismarine", "sl", {}),
    "resin_brick": ("resin_bricks", "slw", {}),
}
for _name in ("calcite", "polished_calcite", "cinnabar", "polished_cinnabar", "sulfur", "polished_sulfur"):
    STONES[_name] = (_name, "slw", {})
for _name in ("polished_calcite_brick", "cinnabar_brick", "sulfur_brick", "snow_brick", "packed_ice_brick"):
    STONES[_name] = (_name + "s", "slw", {})
STONES["bamboo_mosaic"] = ("bamboo_mosaic", "sl", {})
for _dye in ("white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan", "purple",
             "blue", "brown", "green", "red", "black"):
    for _stuff in ("wool", "concrete"):
        STONES[f"{_dye}_{_stuff}"] = (f"{_dye}_{_stuff}", "sl", {})
for _wax in ("", "waxed_"):
    for _age in ("", "exposed_", "weathered_", "oxidized_"):
        STONES[f"{_wax}{_age}cut_copper"] = (f"{_wax}{_age}cut_copper", "sl", {})


class Family:
    def __init__(self, name: str, ids: Dict[str, Optional[str]]):
        self.name = name
        for v in VARIANTS:
            setattr(self, v, ids.get(v))

    def get(self, variant: str) -> str:
        if variant not in VARIANTS:
            raise ValueError(f"unknown variant {variant!r} (use one of {', '.join(VARIANTS)})")
        value = getattr(self, variant)
        if value is None:
            raise ValueError(f"{self.name} has no {variant}")
        return value

    def __repr__(self):
        return f"Family({self.name!r})"


def _mc(name: Optional[str]) -> Optional[str]:
    return f"minecraft:{name}" if name else None


def _wood(w: str) -> Family:
    nether = w in ("crimson", "warped")
    if w == "bamboo":
        log, stripped, wood = "bamboo_block", "stripped_bamboo_block", None
    elif nether:
        log, stripped, wood = f"{w}_stem", f"stripped_{w}_stem", f"{w}_hyphae"
    else:
        log, stripped, wood = f"{w}_log", f"stripped_{w}_log", f"{w}_wood"
    ids = {"block": f"{w}_planks", "planks": f"{w}_planks", "stairs": f"{w}_stairs",
           "slab": f"{w}_slab", "fence": f"{w}_fence", "fence_gate": f"{w}_fence_gate",
           "door": f"{w}_door", "trapdoor": f"{w}_trapdoor", "button": f"{w}_button",
           "pressure_plate": f"{w}_pressure_plate", "log": log, "stripped_log": stripped,
           "wood": wood}
    return Family(w, {k: _mc(v) for k, v in ids.items()})


def _stone(name: str) -> Family:
    block, flags, extra = STONES[name]
    ids = {"block": block,
           "stairs": f"{name}_stairs" if "s" in flags else None,
           "slab": f"{name}_slab" if "l" in flags else None,
           "wall": f"{name}_wall" if "w" in flags else None}
    ids.update(extra)
    return Family(name, {k: _mc(v) for k, v in ids.items()})


def _key(name: str) -> str:
    n = name.split(":", 1)[-1].strip().lower()
    if n in WOODS or n in STONES:
        return n
    for suffix in ("_planks",):
        if n.endswith(suffix) and n[: -len(suffix)] in WOODS:
            return n[: -len(suffix)]
    if n.endswith("s") and n[:-1] in STONES:
        return n[:-1]
    for base, (block, _, _) in STONES.items():
        if block == n:
            return base
    return n


def family(name: str) -> Family:
    key = _key(name)
    if key in WOODS:
        return _wood(key)
    if key in STONES:
        return _stone(key)
    close = difflib.get_close_matches(key, list(WOODS) + list(STONES), n=3, cutoff=0.6)
    hint = f" (did you mean {', '.join(close)}?)" if close else ""
    raise ValueError(f"no block family called {name!r}{hint}")


def all_families() -> List[Family]:
    return [family(n) for n in list(WOODS) + list(STONES)]
