"""The Build: a sparse grid of block states."""
from typing import Dict, Iterator, List, Tuple

from .blockstate import AIR, normalize

Pos = Tuple[int, int, int]


class Build:
    def __init__(self, name: str = "build", author: str = "mcbuild"):
        self.name = name
        self.author = author
        self.blocks: Dict[Pos, str] = {}

    # --- editing ---------------------------------------------------------
    def set(self, x: int, y: int, z: int, state: str) -> None:
        self.blocks[(x, y, z)] = normalize(state)

    def get(self, x: int, y: int, z: int) -> str:
        return self.blocks.get((x, y, z), AIR)

    def fill(self, x1, y1, z1, x2, y2, z2, state: str) -> None:
        s = normalize(state)
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.blocks[(x, y, z)] = s

    def walls(self, x1, y1, z1, x2, y2, z2, state: str) -> None:
        """The four walls of a box (no floor, no ceiling)."""
        xa, xb, za, zb = min(x1, x2), max(x1, x2), min(z1, z2), max(z1, z2)
        self.fill(xa, y1, za, xb, y2, za, state)
        self.fill(xa, y1, zb, xb, y2, zb, state)
        self.fill(xa, y1, za, xa, y2, zb, state)
        self.fill(xb, y1, za, xb, y2, zb, state)

    def hollow(self, x1, y1, z1, x2, y2, z2, state: str) -> None:
        """Hollow box: walls, floor and ceiling."""
        self.walls(x1, y1, z1, x2, y2, z2, state)
        self.fill(x1, y1, z1, x2, y1, z2, state)
        self.fill(x1, y2, z1, x2, y2, z2, state)

    def clear(self, x1, y1, z1, x2, y2, z2) -> None:
        self.fill(x1, y1, z1, x2, y2, z2, AIR)

    def paste(self, other: "Build", dx: int = 0, dy: int = 0, dz: int = 0) -> None:
        """Copy every block of `other` (air included) shifted by (dx, dy, dz)."""
        for (x, y, z), s in other.blocks.items():
            self.blocks[(x + dx, y + dy, z + dz)] = s

    def copy(self) -> "Build":
        b = Build(self.name, self.author)
        b.blocks = dict(self.blocks)
        return b

    # --- inspection --------------------------------------------------------
    def __iter__(self) -> Iterator[Tuple[Pos, str]]:
        for pos, s in self.blocks.items():
            if s != AIR:
                yield pos, s

    def bounds(self) -> Tuple[Pos, Pos]:
        """(min corner, size). Raises ValueError on an empty build."""
        if not self.blocks:
            raise ValueError("build is empty")
        xs, ys, zs = zip(*self.blocks)
        lo = (min(xs), min(ys), min(zs))
        size = (max(xs) - lo[0] + 1, max(ys) - lo[1] + 1, max(zs) - lo[2] + 1)
        return lo, size

    def palette(self) -> List[str]:
        """Distinct states, air first, the rest sorted."""
        return [AIR] + sorted({s for s in self.blocks.values() if s != AIR})
