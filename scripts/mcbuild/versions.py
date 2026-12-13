"""Minecraft Java data versions.

Source: https://minecraft.wiki/w/Data_version (read 2026-12-09).
A newer game upgrades older data automatically; the reverse is not true,
so pick the oldest version your players use when sharing files.
"""
import functools
import os
from typing import Dict, List, Optional, Tuple

VERSIONS: Dict[str, int] = {
    "1.20.1": 3465,
    "1.20.2": 3578,
    "1.20.3": 3698,
    "1.20.4": 3700,
    "1.20.5": 3837,
    "1.20.6": 3839,
    "1.21": 3953,
    "1.21.1": 3955,
    "1.21.2": 4080,
    "1.21.3": 4082,
    "1.21.4": 4189,
    "1.21.5": 4325,
    "1.21.6": 4435,
    "1.21.7": 4438,
    "1.21.8": 4440,
    "1.21.9": 4554,
    "1.21.10": 4556,
    "1.21.11": 4671,
    "26.1": 4786,
    "26.1.1": 4788,
    "26.1.2": 4790,
    "26.2": 4903,
    "26.3": 5023,
    "26.4": 5136,
}
DEFAULT_VERSION = "26.4"


def data_version(version: Optional[str]) -> int:
    """DataVersion for a release name; None means DEFAULT_VERSION."""
    if version is None:
        version = DEFAULT_VERSION
    try:
        return VERSIONS[version]
    except KeyError:
        known = ", ".join(VERSIONS)
        raise ValueError(f"unknown Minecraft version {version!r} (known: {known})") from None


# Blocks renamed by Mojang: (data version of the rename, new id, old id). Files for an older
# version get the old id; files loaded from an older version get the new one.
RENAMES = [
    (3698, "short_grass", "grass"),            # 1.20.3
    (4554, "iron_chain", "chain"),             # 1.21.9
]
_OLD = {new: (dv, old) for dv, new, old in RENAMES}
_NEW = {old: new for _, new, old in RENAMES}


def _split(state: str):
    name, bracket, props = state.partition("[")
    ns, _, short = name.rpartition(":")
    return (ns or "minecraft"), short, bracket + props


def upgrade_state(state: str) -> str:
    """The current id for a block state read from an older file."""
    ns, short, rest = _split(state)
    if ns == "minecraft" and short in _NEW:
        return f"minecraft:{_NEW[short]}{rest}"
    return state


def downgrade_state(state: str, version: Optional[str]) -> str:
    """The id `version` knows for a block state written with current ids."""
    ns, short, rest = _split(state)
    if ns == "minecraft" and short in _OLD and data_version(version) < _OLD[short][0]:
        return f"minecraft:{_OLD[short][1]}{rest}"
    if ns == "minecraft" and short.endswith("copper_chain") and data_version(version) < _OLD["iron_chain"][0]:
        return f"minecraft:chain{rest}"                  # copper chains came with the rename
    return state


def for_version(build, version: Optional[str]):
    """A copy of `build` whose block ids exist in `version` (renamed blocks get their old id)."""
    out = build.copy()
    if data_version(version) >= max(dv for dv, _, _ in RENAMES):
        return out
    for pos, state in list(out.blocks.items()):
        old = downgrade_state(state, version)
        if old != state:
            out.blocks[pos] = old
    return out


# --- which version brought each block ---------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def _blocks() -> Dict[str, Optional[str]]:
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "..", "..", "textures", "block_ids.txt"), encoding="utf-8") as f:
        pairs = [line.split() for line in f if line.strip()]
    return {p[0]: (p[1] if len(p) > 1 else None) for p in pairs}


def block_names() -> List[str]:
    """Every block of the game, up to the latest version known here."""
    return sorted(_blocks())


def block_version(name: str) -> Optional[str]:
    """The release that brought a block; None when 1.20.1 already had it, or for an unknown block."""
    return _blocks().get(name.partition("[")[0].rpartition(":")[2])


def _numbers(version: str) -> Tuple[int, ...]:
    return tuple(int(n) for n in version.split("."))


def newer(a: Optional[str], b: Optional[str]) -> bool:
    """Is release a later than release b? None stands for "any version"."""
    if a is None:
        return False
    return b is None or _numbers(a) > _numbers(b)


def needs(build, version: Optional[str] = None) -> Tuple[Optional[str], List[str]]:
    """The oldest release that has every block of `build` (a Build, or block states), and the blocks
    that ask for it: ("26.4", ["snow_bricks"]). (None, []) when 1.20.1 is enough. `version`: the release a
    file is written for; its names count too: an iron_chain was called chain before 1.21.9."""
    renamed = {new: next(v for v, n in sorted(VERSIONS.items(), key=lambda i: i[1]) if n >= dv) for dv, new, _ in RENAMES
               if version is not None and data_version(version) >= dv}
    states = set(build.blocks.values()) if hasattr(build, "blocks") else set(build)
    best, blocks = None, set()
    for state in states:
        name = state.partition("[")[0]
        if not name.startswith("minecraft:"):
            continue
        v = block_version(name) or renamed.get(name[len("minecraft:"):])
        if newer(v, best):
            best, blocks = v, set()
        if v is not None and v == best:
            blocks.add(name[len("minecraft:"):])
    return best, sorted(blocks)
