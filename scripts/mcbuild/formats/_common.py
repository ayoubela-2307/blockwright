"""Helpers shared by the format modules."""
from typing import Callable, List, Tuple

from ..blockstate import AIR, format_state, parse_state
from ..build import Build


def prepare(build: Build, finalize: bool) -> Build:
    """Copy of `build` ready to write (connection states fixed when asked)."""
    if finalize:
        try:
            from ..connect import finalize as run_finalize
        except ImportError:          # connect.py arrives later in the plan
            return build
        return run_finalize(build)
    return build


def grid(build: Build) -> Tuple[Tuple[int, int, int], List[str], Callable[[int, int, int], int]]:
    """(size, palette with air at 0, index_at(x, y, z) in local coordinates)."""
    lo, size = build.bounds()
    palette = build.palette()
    index = {s: i for i, s in enumerate(palette)}
    blocks = build.blocks

    def at(x: int, y: int, z: int) -> int:
        return index[blocks.get((x + lo[0], y + lo[1], z + lo[2]), AIR)]
    return size, palette, at


def palette_entry(state: str) -> dict:
    name, props = parse_state(state)
    entry = {"Name": name}
    if props:
        entry["Properties"] = dict(props)
    return entry


def entry_state(entry: dict) -> str:
    props = {str(k): str(v) for k, v in entry.get("Properties", {}).items()}
    return format_state(str(entry["Name"]), props)
