"""The Build: a sparse grid of block states."""
from typing import Dict, Iterator, List, Tuple

from .blockstate import AIR, normalize
from .material import resolve

Pos = Tuple[int, int, int]


class Build:
    def __init__(self, name: str = "build", author: str = "mcbuild"):
        self.name = name
        self.author = author
        self.blocks: Dict[Pos, str] = {}

    # --- editing ---------------------------------------------------------
    def set(self, x: int, y: int, z: int, state) -> None:
        """state: a state string, a Material or a function (x, y, z) -> state."""
        if isinstance(state, str):
            self.blocks[(x, y, z)] = normalize(state)
        else:
            self.blocks[(x, y, z)] = resolve(state)(x, y, z)

    def get(self, x: int, y: int, z: int) -> str:
        return self.blocks.get((x, y, z), AIR)

    def fill(self, x1, y1, z1, x2, y2, z2, state) -> None:
        """Fill a box; state may be a string, a Material or a function."""
        fn = resolve(state)
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.blocks[(x, y, z)] = fn(x, y, z)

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

    # --- transforms --------------------------------------------------------
    def rotated(self, quarter_turns: int) -> "Build":
        """Copy turned clockwise (seen from above); min corner kept in place."""
        from .transform import rotate_state
        q = quarter_turns % 4
        (x0, _, z0), (w, _, l) = self.bounds()
        out = Build(self.name, self.author)
        for (x, y, z), s in self.blocks.items():
            dx, dz = x - x0, z - z0
            for _ in range(q):
                dx, dz = -dz, dx
            if q == 1:
                dx += l - 1
            elif q == 2:
                dx += w - 1
                dz += l - 1
            elif q == 3:
                dz += w - 1
            out.blocks[(x0 + dx, y, z0 + dz)] = rotate_state(s, q)
        return out

    def mirrored(self, axis: str) -> "Build":
        """Copy mirrored along 'x' (east<->west) or 'z' (north<->south)."""
        from .transform import mirror_state
        (x0, _, z0), (w, _, l) = self.bounds()
        out = Build(self.name, self.author)
        for (x, y, z), s in self.blocks.items():
            if axis == "x":
                pos = (x0 + (w - 1 - (x - x0)), y, z)
            else:
                pos = (x, y, z0 + (l - 1 - (z - z0)))
            out.blocks[pos] = mirror_state(s, axis)
        return out

    # --- inspection --------------------------------------------------------
    def __iter__(self) -> Iterator[Tuple[Pos, str]]:
        for pos, s in self.blocks.items():
            if s != AIR:
                yield pos, s

    def bounds(self) -> Tuple[Pos, Pos]:
        """(min corner, size) of the non-air blocks. Raises ValueError if there are none.

        Explicit air inside that box is kept on export (it clears the site when
        pasted); air outside it is ignored.
        """
        solid = [p for p, s in self.blocks.items() if s != AIR]
        if not solid:
            raise ValueError("build is empty")
        xs, ys, zs = zip(*solid)
        lo = (min(xs), min(ys), min(zs))
        size = (max(xs) - lo[0] + 1, max(ys) - lo[1] + 1, max(zs) - lo[2] + 1)
        return lo, size

    def palette(self) -> List[str]:
        """Distinct states, air first, the rest sorted."""
        return [AIR] + sorted({s for s in self.blocks.values() if s != AIR})
