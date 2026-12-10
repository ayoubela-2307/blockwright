"""Minecraft Java data versions.

Source: https://minecraft.wiki/w/Data_version (read 2026-12-09).
A newer game upgrades older data automatically; the reverse is not true,
so pick the oldest version your players use when sharing files.
"""
from typing import Dict, Optional

VERSIONS: Dict[str, int] = {
    "1.20.1": 3465,
    "1.20.4": 3700,
    "1.20.6": 3839,
    "1.21.1": 3955,
    "1.21.4": 4189,
    "1.21.5": 4325,
    "1.21.8": 4440,
    "1.21.10": 4556,
    "1.21.11": 4671,
    "26.1": 4786,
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
