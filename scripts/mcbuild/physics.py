"""What the game does to a build once it is pasted: blocks that drop, fall, flow, decay or melt.

    for issue in physics.troubles(build): print(issue.kind, issue.message)

The rules are those of Minecraft Java, simplified on the safe side: a block is only reported when
the game certainly breaks or moves it as soon as something changes next to it."""
import functools
from typing import Dict, List, NamedTuple, Tuple

from .blockstate import AIR, parse_state
from .connect import is_full

SIDES = {"up": (0, 1, 0), "down": (0, -1, 0), "north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0)}
OPPOSITE = {"up": "down", "down": "up", "north": "south", "south": "north", "east": "west", "west": "east"}
ALL = frozenset(SIDES)
SOIL = {"grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "mycelium", "moss_block", "pale_moss_block", "mud",
        "muddy_mangrove_roots", "farmland"}
CROPS = {"wheat", "carrots", "potatoes", "beetroots", "melon_stem", "pumpkin_stem", "attached_melon_stem", "attached_pumpkin_stem", "torchflower_crop",
         "pitcher_crop"}
FLOWERS = {"dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "red_tulip", "orange_tulip", "white_tulip", "pink_tulip", "oxeye_daisy",
           "cornflower", "lily_of_the_valley", "torchflower", "wither_rose", "sunflower", "lilac", "rose_bush", "peony", "pitcher_plant", "short_grass",
           "tall_grass", "fern", "large_fern", "pink_petals", "wildflowers", "bush", "firefly_bush", "sweet_berry_bush", "closed_eyeblossom",
           "open_eyeblossom"}
TALL = {"sunflower", "lilac", "rose_bush", "peony", "pitcher_plant", "tall_grass", "large_fern"}
DRY = {"sand", "red_sand", "suspicious_sand", "terracotta"}            # dead bushes grow there too
FALLS = {"sand", "red_sand", "gravel", "suspicious_sand", "suspicious_gravel", "anvil", "chipped_anvil", "damaged_anvil", "dragon_egg"}
# Thin blocks a body walks through (doors and gates open).
THIN = ("_carpet", "_button", "_sign", "torch", "_door", "_pressure_plate", "_banner", "ladder", "vine", "rail", "_fence_gate", "_petals",
        "flower", "fern", "short_grass", "tall_grass", "_tulip", "daisy", "poppy", "snow", "leaf_litter", "lever", "bluet", "allium",
        "lantern", "chain", "_sapling", "wheat", "bush", "scaffolding", "lily_of_the_valley", "dandelion", "orchid", "lilac", "peony",
        "carrots", "potatoes", "beetroots", "wildflowers", "tripwire", "redstone_wire", "eyeblossom", "dry_grass")


class Trouble(NamedTuple):
    kind: str
    message: str
    where: Tuple[int, int, int]


@functools.lru_cache(maxsize=None)
def name(state: str) -> str:
    """"minecraft:oak_stairs[...]" -> "oak_stairs"."""
    return state.partition("[")[0].rpartition(":")[2]


@functools.lru_cache(maxsize=None)
def passable(state: str) -> bool:
    """A player walks through it."""
    n = name(state)
    return state == AIR or n.endswith(THIN) and n not in ("sea_lantern", "jack_o_lantern") or "_trapdoor" in n and "open=true" in state or "potted" in n


@functools.lru_cache(maxsize=None)
def full_faces(state: str) -> frozenset:
    """The sides that are closed squares: they hold things, and stop light."""
    n, props = name(state), parse_state(state)[1]
    if n.endswith("_slab"):
        return {"top": frozenset(("up",)), "double": ALL}.get(props.get("type", "bottom"), frozenset(("down",)))
    if n.endswith("_stairs"):
        flat, back, shape = "up" if props.get("half") == "top" else "down", props.get("facing", "north"), props.get("shape", "straight")
        if shape.startswith("outer"):
            return frozenset((flat,))
        turn = ("north", "east", "south", "west")
        more = {"inner_left": -1, "inner_right": 1}.get(shape)
        return frozenset((flat, back) if more is None else (flat, back, turn[(turn.index(back) + more) % 4]))
    if n.endswith("_trapdoor"):
        if props.get("open") == "true":
            return frozenset((OPPOSITE[props.get("facing", "north")],))
        return frozenset(("up" if props.get("half") == "top" else "down",))
    if n in ("farmland", "dirt_path"):
        return frozenset(("down",))
    return ALL if is_full(state) else frozenset()


@functools.lru_cache(maxsize=None)
def holds(state: str, side: str) -> bool:
    """Can a lantern, a torch or a candle hold on this side (its middle is enough)?"""
    n = name(state)
    if side in full_faces(state) or n in ("farmland", "dirt_path"):
        return True
    if side in ("up", "down"):
        if n.endswith(("_fence", "_wall", "_pane", "iron_bars", "_bars", "_rod", "scaffolding", "hopper")) and "wall_" not in n:
            return True
        if n.endswith("chain"):
            return "axis=x" not in state and "axis=z" not in state
        if n.endswith("anvil") or n in ("bell", "grindstone"):
            return side == "up" or n != "bell"
    return False


@functools.lru_cache(maxsize=None)
def _fussy(state: str) -> bool:
    """Does this block need something around it? Most do not."""
    n = name(state)
    return n in TALL or n in FLOWERS or n in CROPS or n in FALLS or n in ("ladder", "lever", "redstone_wire", "repeater", "comparator", "cake", "dead_bush",
                                                                           "leaf_litter", "sugar_cane", "lily_pad", "vine") \
        or n.endswith(("lantern", "torch", "_button", "tripwire_hook", "candle", "_wall_sign", "_wall_banner", "_carpet", "_pressure_plate", "rail", "_door",
                       "_sapling", "_concrete_powder"))


def _rest(blocks, p, side):
    dx, dy, dz = SIDES[side]
    return blocks.get((p[0] + dx, p[1] + dy, p[2] + dz), AIR)


def _unheld(blocks, p, s, n) -> str:
    """Why the game drops this block, or ""."""
    props = parse_state(s)[1]
    below = _rest(blocks, p, "down")
    under = name(below)
    if n.endswith("lantern") and n not in ("sea_lantern", "jack_o_lantern"):
        side = "up" if props.get("hanging") == "true" else "down"
        if not holds(_rest(blocks, p, side), OPPOSITE[side]):
            return "hangs from nothing solid" if side == "up" else "stands on nothing solid"
    elif n.endswith("wall_torch") or n == "ladder" or n.endswith(("_button", "lever", "tripwire_hook")) and props.get("face", "wall") == "wall":
        behind = OPPOSITE[props.get("facing", "north")]
        if OPPOSITE[behind] not in full_faces(_rest(blocks, p, behind)):
            return "has no solid wall behind it"
    elif n.endswith(("_button", "lever")):
        side = "down" if props.get("face") == "floor" else "up"
        if not holds(_rest(blocks, p, side), OPPOSITE[side]):
            return "is fixed to nothing"
    elif n.endswith("torch") or n.endswith("candle") and not n.endswith("cake"):
        if not holds(below, "up"):
            return "stands on nothing solid"
    elif n.endswith(("_wall_sign", "_wall_banner")):
        if passable(_rest(blocks, p, OPPOSITE[props.get("facing", "north")])):
            return "has nothing behind it"
    elif n.endswith("_carpet") or n.endswith("_pressure_plate") or n.endswith("rail") or n in ("redstone_wire", "repeater", "comparator", "cake"):
        if below == AIR or n not in ("moss_carpet", "pale_moss_carpet") and not n.endswith("_carpet") and not holds(below, "up"):
            return "lies on nothing"
    elif n.endswith("_door") or n in TALL:
        if props.get("half") in ("upper", "top"):
            if under != n:
                return "has lost its lower half"
        else:
            if name(_rest(blocks, p, "up")) != n:
                return "has lost its upper half"
            if n.endswith("_door") and "up" not in full_faces(below) and under not in ("farmland", "dirt_path"):
                return "stands on nothing solid"
            if n in TALL and under not in SOIL:
                return f"does not grow on {under}"
    elif n in CROPS:
        if under != "farmland":
            return f"does not grow on {under}"
    elif n in FLOWERS or n.endswith("_sapling"):
        if under not in SOIL:
            return f"does not grow on {under}"
    elif n == "dead_bush":
        if under not in SOIL | DRY and not under.endswith("terracotta"):
            return f"does not grow on {under}"
    elif n == "leaf_litter":
        if "up" not in full_faces(below):
            return "lies on nothing solid"
    elif n == "sugar_cane":
        if under != "sugar_cane" and (under not in SOIL | DRY | {"gravel"} or not any(
                "water" in name(blocks.get((p[0] + d[0], p[1] - 1, p[2] + d[2]), AIR)) or "waterlogged=true" in blocks.get((p[0] + d[0], p[1] - 1, p[2] + d[2]), "")
                or name(blocks.get((p[0] + d[0], p[1] - 1, p[2] + d[2]), AIR)) == "frosted_ice" for d in (SIDES["north"], SIDES["south"], SIDES["east"], SIDES["west"]))):
            return "needs soil beside water"
    elif n == "lily_pad":
        if under != "water" and not under.endswith("ice") and "waterlogged=true" not in below:
            return "floats on nothing"
    elif n == "vine":
        held = [side for side in ("north", "south", "east", "west", "up") if props.get(side) == "true"]
        above = _rest(blocks, p, "up")
        if held and not any(OPPOSITE[side] in full_faces(_rest(blocks, p, side)) or side != "up" and name(above) == "vine" and f"{side}=true" in above
                            for side in held):
            return "clings to nothing"
    return ""


def _decays(blocks, p) -> bool:
    """No trunk within six leaves of here."""
    seen, ring = {p}, [p]
    for _ in range(6):
        wider = []
        for c in ring:
            for d in SIDES.values():
                q = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
                if q in seen:
                    continue
                seen.add(q)
                n = name(blocks.get(q, AIR))
                if n.endswith(("_log", "_wood", "_stem", "_hyphae")):
                    return False
                if n.endswith("leaves"):
                    wider.append(q)
        ring = wider
    return True


def _washed(state: str) -> bool:
    n = name(state)
    return state == AIR or n in FLOWERS or n in CROPS or n.endswith(("torch", "_carpet", "_button", "rail", "snow", "leaf_litter", "_sapling"))


def _find(build) -> Dict[tuple, list]:
    """{(kind, block, why): [cells]}."""
    blocks = {p: s for p, s in build.blocks.items() if s != AIR}
    if not blocks:
        return {}
    floor = min(p[1] for p in blocks)
    lo, hi = [min(p[i] for p in blocks) for i in range(3)], [max(p[i] for p in blocks) for i in range(3)]
    lowest: Dict[tuple, int] = {}
    for x, y, z in blocks:
        if y < lowest.get((x, z), 10 ** 6):
            lowest[(x, z)] = y
    found: Dict[tuple, list] = {}
    wet = []
    for p, s in blocks.items():
        n = name(s)
        if p[1] > floor and _fussy(s):               # under the lowest layer there is the player's own ground
            why = _unheld(blocks, p, s, n)
            if not why and p[1] > lowest[(p[0], p[2])] and (n in FALLS or n.endswith("_concrete_powder")):
                below = _rest(blocks, p, "down")
                if below == AIR or _washed(below) and not n.endswith("carpet") and not name(below).endswith(("torch", "_button", "rail", "_carpet")) \
                        or name(below) in ("water", "lava"):
                    why = "falls: nothing holds it up"
            if why:
                found.setdefault(("would_drop", n, why), []).append(p)
        if n.endswith("leaves") and "persistent=true" not in s and _decays(blocks, p):
            found.setdefault(("would_drop", n, "decays: no trunk near it, and persistent=true is missing"), []).append(p)
        if n in ("water", "lava") or "waterlogged=true" in s:
            for side in ("down", "north", "south", "east", "west"):
                d = SIDES[side]
                q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
                if lowest.get((q[0], q[2]), 10 ** 6) > q[1]:
                    continue                         # the edge of the plot: the world goes on there
                if all(lo[i] <= q[i] <= hi[i] for i in range(3)) and _washed(blocks.get(q, AIR)) and side not in full_faces(s if n not in ("water", "lava") else AIR):
                    wet.append((p, "lava" if n == "lava" else "water"))
                    break
    for fluid in ("water", "lava"):
        cells = [p for p, f in wet if f == fluid]
        if cells:
            found[("would_flow", fluid, "spreads into the air beside it")] = cells
    cold = {p: s for p, s in blocks.items() if name(s) in ("ice", "snow", "snow_block", "frosted_ice")}
    if cold:
        from .light import levels
        lit = levels(build)
        warm = [p for p, s in cold.items() if name(s) != "snow_block" and
                max(lit.get((p[0] + d[0], p[1] + d[1], p[2] + d[2]), 0) for d in SIDES.values()) > (12 if name(s) == "ice" else 11)]
        if warm:
            found[("would_melt", "ice or snow", "melts beside a light: use packed_ice, snow_block or a soul_lantern")] = warm
    return found


_STEADY = {"sand": "sandstone", "red_sand": "red_sandstone", "gravel": "andesite", "suspicious_sand": "sandstone", "suspicious_gravel": "andesite"}


def mend(build) -> int:
    """Repair what `troubles` finds, when the answer is plain: a lantern turns over or goes, a plant on the
    wrong ground goes, sand in the air becomes sandstone, leaves are made to stay. Doors and ladders are
    left for you. Returns the number of blocks changed."""
    blocks, count = build.blocks, 0
    for (kind, n, why), cells in _find(build).items():
        if kind != "would_drop" or n.endswith("_door") or n in ("ladder", "anvil", "chipped_anvil", "damaged_anvil", "dragon_egg"):
            continue
        for p in cells:
            s = blocks.get(p)
            if s is None or name(s) != n:
                continue
            count += 1
            if n.endswith("leaves"):
                blocks[p] = s.replace("persistent=false", "persistent=true") if "persistent" in s else \
                    s[:-1] + ",persistent=true]" if s.endswith("]") else s + "[persistent=true]"
            elif n in _STEADY or n.endswith("_concrete_powder"):
                blocks[p] = "minecraft:" + _STEADY.get(n, n[:-7])
            elif n.endswith("lantern") and holds(_rest(blocks, p, "down" if "hanging=true" in s else "up"), "up" if "hanging=true" in s else "down"):
                blocks[p] = s.replace("hanging=true", "hanging=no").replace("hanging=false", "hanging=true").replace("hanging=no", "hanging=false") \
                    if "hanging" in s else s + "[hanging=true]"
            else:
                del blocks[p]
                for q in ((p[0], p[1] + 1, p[2]), (p[0], p[1] - 1, p[2])):
                    if n in TALL and name(blocks.get(q, AIR)) == n:
                        del blocks[q]
    return count


def troubles(build) -> List[Trouble]:
    """Everything the game would change, one line per kind of block: "would_drop" (breaks, falls, turns
    to something else), "would_flow" (water or lava that spreads), "would_melt". `mend` repairs most."""
    out = []
    for (kind, n, why), cells in _find(build).items():
        cells.sort(key=lambda c: (c[1], c[0], c[2]))
        shown = ", ".join(map(str, cells[:5])) + (f" and {len(cells) - 5} more" if len(cells) > 5 else "")
        out.append(Trouble(kind, f"{n} {why}: {shown}", cells[0]))
    return sorted(out, key=lambda t: (t.kind, t.where))
