"""Rotate and mirror block states and whole builds.

Conventions: +x is east, +z is south, rotations are clockwise seen from above.
"""
from .blockstate import format_state, parse_state

DIRS = ("north", "east", "south", "west")            # clockwise order
_MIRROR = {"x": {"east": "west", "west": "east"},
           "z": {"north": "south", "south": "north"}}
_SWAP_LR = {"left": "right", "right": "left"}
_RAIL_STRAIGHT = {frozenset(("north", "south")): "north_south",
                  frozenset(("east", "west")): "east_west"}


def _turn(direction: str, quarter_turns: int) -> str:
    if direction not in DIRS:
        return direction
    return DIRS[(DIRS.index(direction) + quarter_turns) % 4]


def _map_words(value: str, fn) -> str:
    """Apply fn to each direction word inside values like 'north_east' or 'ascending_west'."""
    parts = [fn(p) for p in value.split("_")]
    dirs = [p for p in parts if p in DIRS]
    if len(dirs) == 2 and len(parts) == 2:
        pair = frozenset(dirs)
        if pair in _RAIL_STRAIGHT:
            return _RAIL_STRAIGHT[pair]
        ns = next(d for d in dirs if d in ("north", "south"))
        ew = next(d for d in dirs if d in ("east", "west"))
        return f"{ns}_{ew}"                            # vanilla corner naming
    return "_".join(parts)


def _remap(props: dict, fn) -> dict:
    out = {}
    for key, value in props.items():
        if key in DIRS:
            out[fn(key)] = value                       # connection sides
        elif key in ("facing", "orientation", "shape"):
            out[key] = _map_words(value, fn)
        else:
            out[key] = value
    return out


def rotate_state(state: str, quarter_turns: int) -> str:
    q = quarter_turns % 4
    name, props = parse_state(state)
    if q == 0:
        return format_state(name, props)
    new = _remap(props, lambda d: _turn(d, q))
    if "axis" in new and q % 2 == 1:
        new["axis"] = {"x": "z", "z": "x"}.get(new["axis"], new["axis"])
    if "rotation" in props:
        new["rotation"] = str((int(props["rotation"]) + 4 * q) % 16)
    return format_state(name, new)


def mirror_state(state: str, axis: str) -> str:
    """Mirror across the plane perpendicular to `axis` ('x' flips east/west)."""
    if axis not in _MIRROR:
        raise ValueError("axis must be 'x' or 'z'")
    table = _MIRROR[axis]
    name, props = parse_state(state)
    new = _remap(props, lambda d: table.get(d, d))
    shape = new.get("shape", "")
    if shape.endswith(("_left", "_right")) and shape.startswith(("inner", "outer")):
        kind, side = shape.split("_")
        new["shape"] = f"{kind}_{_SWAP_LR[side]}"
    if "hinge" in new:
        new["hinge"] = _SWAP_LR.get(new["hinge"], new["hinge"])
    if "type" in new and new["type"] in _SWAP_LR:
        new["type"] = _SWAP_LR[new["type"]]
    if "rotation" in props:
        r = int(props["rotation"])
        new["rotation"] = str((16 - r) % 16 if axis == "x" else (8 - r) % 16)
    return format_state(name, new)
