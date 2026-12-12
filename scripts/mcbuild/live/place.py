"""How a block turns when it is placed by hand: the rules of the game, without the game."""
from typing import Optional

from ..blockstate import format_state, parse_state
from ..connect import TALL_PLANTS

DIRS = {"north": (0, 0, -1), "east": (1, 0, 0), "south": (0, 0, 1), "west": (-1, 0, 0),
        "up": (0, 1, 0), "down": (0, -1, 0)}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}
_PILLARS = ("_log", "_wood", "_stem", "_hyphae", "_pillar", "basalt", "bamboo_block", "froglight", "chain")
_PILLAR_IDS = {"hay_block", "bone_block", "deepslate", "muddy_mangrove_roots", "infested_deepslate", "creaking_heart"}
_FACES_PLAYER = ("chest", "furnace", "smoker", "barrel", "lectern", "loom", "stonecutter", "carved_pumpkin",
                 "jack_o_lantern", "beehive", "bee_nest", "chiseled_bookshelf", "decorated_pot", "_shelf",
                 "glazed_terracotta", "dispenser", "dropper", "observer", "vault", "heavy_core")
_TORCHES = {"torch": "wall_torch", "soul_torch": "soul_wall_torch", "redstone_torch": "redstone_wall_torch",
            "copper_torch": "copper_wall_torch"}
REPLACEABLE = {"short_grass", "grass", "fern", "tall_grass", "large_fern", "dead_bush", "water", "lava", "vine",
               "snow", "leaf_litter", "seagrass", "tall_seagrass", "fire", "air", "cave_air", "void_air", "light"}
_KINDS = ("_stairs", "_slab", "_wall", "_fence_gate", "_fence", "_trapdoor", "_door", "_pane", "_bed", "_button",
          "_log", "_wood", "_wall_banner", "_banner", "_wall_sign", "_sign", "_leaves", "chest", "furnace", "lantern")


def short(state: str) -> str:
    """'minecraft:oak_stairs[...]' -> 'oak_stairs'."""
    return parse_state(state)[0].partition(":")[2]


def replaceable(state: str) -> bool:
    """Grass, water, snow...: what a new block takes the place of."""
    return short(state) in REPLACEABLE


def oriented(state: str, face: str, frac, looking: str) -> str:
    """`state` as placed on side `face` of a block, at the point `frac` (0..1) of that block, by
    someone looking towards `looking`. Properties already given win."""
    name, given = parse_state(state)
    s = name.partition(":")[2]
    flat = face in ("up", "down")
    high = face == "down" or not flat and frac[1] > 0.5
    p = {}
    if s.endswith("_stairs"):
        p = {"facing": looking, "half": "top" if high else "bottom"}
    elif s.endswith("_slab"):
        p = {"type": "top" if high else "bottom"}
    elif s in _TORCHES:
        if not flat:
            name, p = "minecraft:" + _TORCHES[s], {"facing": face}
    elif s.endswith("_trapdoor"):
        p = {"facing": OPPOSITE[looking] if flat else face, "half": "top" if high else "bottom", "open": "false"}
    elif s.endswith("_door"):
        p = {"facing": looking, "half": "lower", "hinge": "left", "open": "false"}
    elif s.endswith("_fence_gate"):
        p = {"facing": looking, "open": "false"}
    elif s.endswith("_bed"):
        p = {"facing": looking, "part": "foot"}
    elif s.endswith("lantern") and s not in ("sea_lantern", "jack_o_lantern"):
        p = {"hanging": "true" if face == "down" else "false"}
    elif s.endswith(_PILLARS) or s in _PILLAR_IDS:
        p = {"axis": "y" if flat else "x" if face in ("east", "west") else "z"}
    elif s.endswith("_banner") and not s.endswith("_wall_banner"):
        if flat:
            p = {"rotation": {"north": "0", "east": "4", "south": "8", "west": "12"}[looking]}
        else:
            name, p = name.replace("_banner", "_wall_banner"), {"facing": face}
    elif s == "ladder" or "_wall_" in s or s.startswith("wall_"):
        p = {"facing": OPPOSITE[looking] if flat else face}
    elif s.endswith("_button") or s in ("lever", "grindstone"):
        p = {"face": {"up": "floor", "down": "ceiling"}.get(face, "wall"), "facing": looking if flat else face}
    elif s.endswith(("campfire", "anvil")) or s in ("bell", "repeater", "comparator"):
        p = {"facing": looking}
        if s.endswith("campfire"):
            p["lit"] = "true"
    elif s.endswith(_FACES_PLAYER):
        p = {"facing": OPPOSITE[looking]}
    elif s.endswith(("_rod", "amethyst_cluster")):
        p = {"facing": face}
    elif s in ("icicle", "pointed_dripstone", "sulfur_spike"):
        p = {"thickness": "tip", "vertical_direction": "down" if face == "down" else "up"}
    elif s == "ice_crystal":
        p = {"facing": face}
    elif s.endswith("leaves"):
        p = {"persistent": "true"}
    elif s in TALL_PLANTS:
        p = {"half": "lower"}
    p.update(given)
    return format_state(name, p)


def _kind(name: str) -> Optional[str]:
    return next((k for k in _KINDS if name.endswith(k)), None)


def swapped(old: str, new: str) -> str:
    """`new` in the place of `old`: the same orientation when both are the same kind of block."""
    old_name, old_props = parse_state(old)
    name, props = parse_state(new)
    a, b = _kind(old_name), _kind(name)
    if a is not None and a == b or a in ("_log", "_wood") and name.endswith(("_log", "_wood", "_stem", "_hyphae", "_pillar")):
        props = {**old_props, **props}
    return format_state(name, props)


def partner(pos, state: str):
    """(position, state) of the other half of a door, a bed or a tall plant; None for other blocks."""
    name, props = parse_state(state)
    s = name.partition(":")[2]
    x, y, z = pos
    if props.get("half") in ("lower", "upper") and (s.endswith("_door") or s in TALL_PLANTS):
        low = props["half"] == "lower"
        return (x, y + (1 if low else -1), z), format_state(name, dict(props, half="upper" if low else "lower"))
    if s.endswith("_bed") and props.get("part") in ("head", "foot"):
        foot = props["part"] == "foot"
        dx, _, dz = DIRS[props.get("facing", "north")]
        k = 1 if foot else -1
        return (x + k * dx, y, z + k * dz), format_state(name, dict(props, part="head" if foot else "foot"))
    return None
