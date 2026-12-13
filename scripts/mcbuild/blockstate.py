"""Block-state strings: 'minecraft:oak_stairs[facing=north,half=bottom]'."""
from typing import Dict, Tuple

AIR = "minecraft:air"
# Names a block had before: accepted everywhere, and written back for the versions that use them.
FORMER = {"minecraft:chain": "minecraft:iron_chain", "minecraft:grass": "minecraft:short_grass"}


def parse_state(state: str) -> Tuple[str, Dict[str, str]]:
    """Split a state string into (namespaced id, properties)."""
    state = state.strip()
    name, _, rest = state.partition("[")
    name = name.strip()
    if ":" not in name:
        name = "minecraft:" + name
    name = FORMER.get(name, name)
    props: Dict[str, str] = {}
    if rest:
        for part in rest.rstrip("]").split(","):
            if part.strip():
                key, _, value = part.partition("=")
                props[key.strip()] = value.strip()
    return name, props


def format_state(name: str, props: Dict[str, str]) -> str:
    """Build a canonical state string (properties sorted)."""
    if not props:
        return name
    inner = ",".join(f"{k}={props[k]}" for k in sorted(props))
    return f"{name}[{inner}]"


def normalize(state: str) -> str:
    """Add the 'minecraft:' namespace and sort properties."""
    return format_state(*parse_state(state))


def block_id(state: str) -> str:
    """'minecraft:oak_stairs[...]' -> 'minecraft:oak_stairs'."""
    return state.partition("[")[0]
