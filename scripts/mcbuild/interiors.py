"""Furnished rooms: what separates a house from an empty shell.

furnish() fills one room with furniture that suits its use. It only writes into free air inside
the rectangle, keeps every door, stair and window usable and leaves the whole floor walkable.
Furnish after the walls, floors, ceilings, doors and windows are in place.
"""
from .blockstate import AIR, block_id
from .build import Build
from .connect import is_full
from .elements import DIRS, OPPOSITE
from .families import family
from .noise import hash01

ROOMS = ("living", "bedroom", "kitchen", "dining", "tavern", "library", "workshop", "storage", "bathroom")
_TURN = {"north": "east", "east": "south", "south": "west", "west": "north"}


class _Room:
    def __init__(self, b, x0, z0, x1, z1, y, wood, accent, hearth, keep, seed):
        self.b, self.y, self.seed, self.accent = b, y, seed, accent
        self.wood = family(wood)
        self.stone = family(hearth) if hearth else None
        self.x0, self.x1, self.z0, self.z1 = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
        self.cells = [(x, z) for x in range(self.x0, self.x1 + 1) for z in range(self.z0, self.z1 + 1)]
        self.free = {c for c in self.cells if self.air(c, 0) and self.air(c, 1) and not self.air(c, -1)}
        left, best = set(self.free), set()           # a turret or a chimney may cut a corner off: the room is the rest
        while left:
            piece = [left.pop()]
            for x, z in piece:
                for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                    if n in left:
                        left.discard(n)
                        piece.append(n)
            best = max(best, set(piece), key=len)
        self.free = best
        self.keep = set(keep) & self.free
        self.used, self.carpet, self.count = set(), set(), 0
        self.slots = []                              # (x, z, side of the wall, has a window)
        for x, z in sorted(self.free):
            for side, (dx, dz) in DIRS.items():
                n = (x + dx, z + dz)
                if n in self.free:
                    continue
                ids = [block_id(b.get(n[0], y + k, n[1])).partition(":")[2] for k in (0, 1, 2)]
                if any("door" in i and "trapdoor" not in i or "gate" in i for i in ids[:2]):
                    self.keep |= {(x, z), (x - dx, z - dz)} & self.free
                elif self.air(n, 0) or "stairs" in ids[0]:
                    self.keep.add((x, z))
                elif is_full(b.get(n[0], y, n[1])) or "glass" in ids[0]:
                    self.slots.append((x, z, side, any("glass" in i or "pane" in i for i in ids)))
        self.window = {(x, z) for x, z, _, w in self.slots if w}

    def air(self, c, up):
        return self.b.get(c[0], self.y + up, c[1]) == AIR

    def rnd(self, *key):
        return hash01(*(list(key) + [0, 0, 0])[:3], self.seed * 31 + 7)

    def put(self, piece, soft=False) -> bool:
        """piece: {(x, up, z): state}. False (and nothing placed) when it does not fit or would
        cut off part of the floor. soft=True for carpets: they can be walked on."""
        floor = {(x, z) for x, up, z in piece}
        if not floor <= self.free or floor & (self.used | self.carpet):
            return False
        if any(not self.air((x, z), up) for x, up, z in piece):
            return False
        if not soft:
            if floor & self.keep:
                return False
            if any(up >= 1 and (x, z) in self.window for x, up, z in piece):
                return False
            left = self.free - self.used - floor
            if len(left) < max(4, 0.42 * len(self.free)) or not _one_piece(left):
                return False
            self.used |= floor
        else:
            self.carpet |= floor
        for (x, up, z), state in piece.items():
            self.b.set(x, self.y + up, z, state)
            self.count += 1
        return True

    def along_walls(self, length=1, salt=0):
        """Runs of `length` cells against one wall: [(cells, side)], in a seeded order that
        starts with the middle of blank walls."""
        by = {(x, z, s): w for x, z, s, w in self.slots}
        out = []
        for x, z, s, _ in self.slots:
            ax, az = DIRS[_TURN[s]]
            run = [(x + ax * i, z + az * i) for i in range(length)]
            if all((cx, cz, s) in by for cx, cz in run):
                glass = sum(by[(cx, cz, s)] for cx, cz in run)
                out.append((glass, self.rnd(x * 7 + z, salt, "nesw".index(s[0])), run, s))
        return [(run, s) for _, _, run, s in sorted(out, key=lambda t: (t[0], t[1], t[2]))]

    def try_walls(self, length, make, salt=0) -> bool:
        return any(self.put(make(run, s)) for run, s in self.along_walls(length, salt))

    # pieces ------------------------------------------------------------------------------
    def stair(self, facing, half="bottom"):
        return f"{self.wood.get('stairs')}[facing={facing},half={half},shape=straight]"

    def top(self):
        return f"{self.wood.get('slab')}[type=top]"

    def bed(self, salt=0):
        def make(run, s):
            (hx, hz), (nx, nz) = run
            dx, dz = DIRS[s]
            c = f"{self.accent}_bed"
            return {(hx, 0, hz): f"{c}[facing={s},part=head]", (hx - dx, 0, hz - dz): f"{c}[facing={s},part=foot]",
                    (nx, 0, nz): "barrel[facing=up]", (nx, 1, nz): "lantern[hanging=false]"}

        def bare(run, s):
            return {k: v for k, v in make(run + [run[0]], s).items() if "bed" in v}
        return self.try_walls(2, make, salt) or self.try_walls(1, bare, salt)

    def shelves(self, n, salt=0, tall=2):
        return self.try_walls(n, lambda run, s: {(x, up, z): "bookshelf" for x, z in run for up in range(tall)}, salt)

    def low(self, block, salt=0, on=None):
        """One low block against a wall, with something on it if the wall has no window."""
        def make(run, s):
            x, z = run[0]
            face = block.replace("{in}", OPPOSITE[s])
            p = {(x, 0, z): face}
            if on and (x, z) not in self.window:
                p[(x, 1, z)] = on.replace("{in}", OPPOSITE[s])
            return p
        return self.try_walls(1, make, salt)

    def counter(self, n, salt=0, items=("smoker[facing={in},lit=false]", "barrel[facing=up]", "water_cauldron[level=3]",
                                        "crafting_table", "furnace[facing={in},lit=false]", "barrel[facing=up]")):
        def make(run, s):
            p = {}
            for i, (x, z) in enumerate(run):
                p[(x, 0, z)] = items[i % len(items)].replace("{in}", OPPOSITE[s])
                if i % 3 == 1 and (x, z) not in self.window:
                    p[(x, 1, z)] = ("potted_fern", "lantern[hanging=false]")[i % 2]
            return p
        return self.try_walls(n, make, salt)

    def bar(self, n, salt=0):
        """A wall of barrels, room for the keeper, a counter with stools; open at one end."""
        def make(run, s):
            dx, dz = DIRS[s]
            p = {}
            for i, (x, z) in enumerate(run):
                for up in (0, 1):
                    if up == 0 or (x, z) not in self.window:
                        p[(x, up, z)] = f"barrel[facing={OPPOSITE[s]}]"
                if i < len(run) - 1:
                    c = (x - 2 * dx, z - 2 * dz)
                    p[(c[0], 0, c[1])] = self.top()
                    if i % 2 == 0:
                        p[(c[0], 1, c[1])] = ("candle[candles=3,lit=true]", "potted_fern", "brewing_stand")[i // 2 % 3]
                        p[(x - 3 * dx, 0, z - 3 * dz)] = self.stair(OPPOSITE[s])
            return p
        return self.try_walls(n, make, salt)

    def hearth(self, salt=0):
        if self.stone is None:
            return False
        block, slab = self.stone.get("block"), self.stone.get("slab")

        def make(run, s):
            p = {}
            for i, (x, z) in enumerate(run):
                for up in (0, 1):
                    if i != 1:
                        p[(x, up, z)] = block
                p[(x, 2, z)] = block if i == 1 else f"{slab}[type=bottom]"
            x, z = run[1]
            p[(x, 0, z)] = f"campfire[facing={OPPOSITE[s]},lit=true]"
            up = 3
            while up < 8 and self.air((x, z), up):
                p[(x, up, z)] = block
                up += 1
            return p
        return self.try_walls(3, make, salt)

    def table(self, cx, cz, length, along_x, chairs=True, on="potted_poppy"):
        ax, az = (1, 0) if along_x else (0, 1)
        px, pz = az, ax
        cells = [(cx + ax * i, cz + az * i) for i in range(length)]
        p = {(x, 0, z): self.top() for x, z in cells}
        p[(cells[length // 2][0], 1, cells[length // 2][1])] = on
        if chairs:
            for x, z in cells:
                p[(x + px, 0, z + pz)] = self.stair("east" if px else "south")
                p[(x - px, 0, z - pz)] = self.stair("west" if px else "north")
        return self.put(p)

    def tables(self, want, length, chairs=True, on="potted_poppy"):
        """Up to `want` tables, starting at the middle of the room."""
        mx, mz = (self.x0 + self.x1) / 2, (self.z0 + self.z1) / 2
        done, wide = 0, self.x1 - self.x0 >= self.z1 - self.z0
        spots = sorted(self.free, key=lambda c: (abs(c[0] - mx) + abs(c[1] - mz), c))
        for x, z in spots:
            for size in range(length, 0, -1):
                for along in (wide, not wide):
                    if done < want and self.table(x - (size // 2 if along else 0), z - (0 if along else size // 2),
                                                  size, along, chairs, on):
                        done += 1
        return done

    def desk(self, salt=0):
        def make(run, s):
            x, z = run[0]
            dx, dz = DIRS[s]
            p = {(x, 0, z): self.top(), (x - dx, 0, z - dz): self.stair(OPPOSITE[s])}
            if (x, z) not in self.window:
                p[(x, 1, z)] = "candle[candles=3,lit=true]"
            return p
        return self.try_walls(1, make, salt)

    def sofa(self, n, salt=0):
        return self.try_walls(n, lambda run, s: {(x, 0, z): self.stair(s) for x, z in run}, salt)

    def bath(self, n, salt=40):
        """A tub along a wall: cauldrons of water (nothing can flow away) behind a low rim of trapdoors."""
        rim = self.wood.get("trapdoor")

        def make(run, s):
            dx, dz = DIRS[s]
            p = {(x, 0, z): "water_cauldron[level=3]" for x, z in run}
            p.update({(x - dx, 0, z - dz): f"{rim}[facing={OPPOSITE[s]},half=bottom,open=true]" for x, z in run[1:]})
            return p
        return self.try_walls(n, make, salt)

    def rug(self, w, l):
        mx, mz = (self.x0 + self.x1) / 2, (self.z0 + self.z1) / 2
        left = self.free - self.used - self.carpet
        for x, z in sorted(left, key=lambda c: (abs(c[0] + (w - 1) / 2 - mx) + abs(c[1] + (l - 1) / 2 - mz), c)):
            p = {(x + i, 0, z + j): (f"{self.accent}_carpet" if i in (0, w - 1) or j in (0, l - 1) else "white_carpet")
                 for i in range(w) for j in range(l)}
            if self.put(p, soft=True):
                return True
        return False

    def lights(self):
        """Lanterns hanging from the ceiling, about one every 5 blocks, above head height."""
        w, l = self.x1 - self.x0 + 1, self.z1 - self.z0 + 1
        nx, nz = max(1, round(w / 5.5)), max(1, round(l / 5.5))
        placed = 0
        for i in range(nx):
            for j in range(nz):
                x = self.x0 + int((i + 0.5) * w / nx)
                z = self.z0 + int((j + 0.5) * l / nz)
                up = 2
                while up < 12 and self.air((x, z), up):
                    up += 1
                above = self.b.get(x, self.y + up, z)
                if up < 3 or up == 12 or not (is_full(above) or "slab" in above or "stairs" in above):
                    continue
                low = max(2, min(up - 1, 3))
                for k in range(low + 1, up):
                    self.b.set(x, self.y + k, z, "iron_chain[axis=y]")
                self.b.set(x, self.y + low, z, "lantern[hanging=true]")
                self.count += up - low
                placed += 1
        if not placed:
            self.low("barrel[facing=up]", 90, "lantern[hanging=false]") or self.low("lantern[hanging=false]", 91)


def _one_piece(cells) -> bool:
    start = min(cells)
    seen, todo = {start}, [start]
    for x, z in todo:
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n in cells and n not in seen:
                seen.add(n)
                todo.append(n)
    return len(seen) == len(cells)


_FILL = {
    "living": (("barrel[facing=up]", "potted_fern"), ("chest[facing={in}]", None), ("bookshelf", "potted_azure_bluet")),
    "bedroom": (("chest[facing={in}]", None), ("bookshelf", "candle[candles=2,lit=true]"), ("barrel[facing=up]", "potted_oxeye_daisy")),
    "kitchen": (("barrel[facing=up]", "potted_red_mushroom"), ("composter", None), ("hay_block", None)),
    "dining": (("barrel[facing=up]", "lantern[hanging=false]"), ("bookshelf", "potted_fern"), ("chest[facing={in}]", None)),
    "tavern": (("barrel[facing={in}]", "barrel[facing={in}]"), ("barrel[facing=up]", "potted_fern"), ("hay_block", None)),
    "library": (("bookshelf", "bookshelf"), ("chiseled_bookshelf[facing={in}]", "candle[candles=3,lit=true]"), ("bookshelf", "potted_fern")),
    "workshop": (("barrel[facing=up]", "lantern[hanging=false]"), ("chest[facing={in}]", None), ("composter", None)),
    "storage": (("barrel[facing={in}]", "barrel[facing=up]"), ("chest[facing={in}]", None), ("hay_block", "hay_block"), ("barrel[facing=up]", None)),
    "bathroom": (("potted_fern", None), ("composter", "potted_azalea_bush")),
}


def furnish(b: Build, x0, z0, x1, z1, y, room: str = "living", wood: str = "spruce", accent: str = "red",
            hearth="brick", keep=(), seed: int = 0) -> int:
    """Furnish the room whose interior (between the walls) is x0..x1, z0..z1 and whose first air
    layer is y. room: one of ROOMS. wood: the furniture's family; accent: a dye colour for beds
    and rugs; hearth: the stone family of the fireplace (None for a room without one); keep: (x, z) cells to leave free, such as those staircase() returns."""
    if room not in ROOMS:
        raise ValueError(f"unknown room {room!r} (use one of {', '.join(ROOMS)})")
    r = _Room(b, x0, z0, x1, z1, y, wood, accent, hearth, keep, seed)
    if not r.free:
        raise ValueError(f"no free floor at y={y}: y must be the first air layer above the floor")
    area, big = len(r.free), len(r.free) >= 40
    if room == "living":
        r.hearth()
        r.sofa(3 if big else 2, 1)
        r.tables(1, 2 if big else 1, chairs=big)
        r.shelves(2, 2)
        r.rug(4 if big else 3, 3 if big else 2)
    elif room == "bedroom":
        r.bed()
        if area >= 60:
            r.bed(3)
        r.desk(4)
        r.shelves(2 if big else 1, 5)
        r.rug(3, 3 if big else 2)
    elif room == "kitchen":
        r.counter(5) or r.counter(4) or r.counter(3)
        r.tables(1, 2 if big else 1, on="cake")
    elif room == "dining":
        r.tables(1, max(1, min(6, max(r.x1 - r.x0, r.z1 - r.z0) - 4)), on="candle[candles=3,lit=true]")
        if big:
            r.hearth(6)
    elif room == "tavern":
        (big and r.bar(5, 7)) or r.bar(4, 7) or r.counter(5, 7, ("barrel[facing={in}]", "barrel[facing=up]", "barrel[facing={in}]")) or r.counter(3, 7)
        if big:
            r.hearth(8)
        r.tables(max(1, area // 22), 2, on="candle[candles=2,lit=true]")
    elif room == "library":
        for i in range(max(2, area // 14)):
            r.shelves(3 if big else 2, 10 + i, 3 if r.air((r.x0, r.z0), 2) and big else 2)
        r.low("lectern[facing={in}]", 20)
        r.desk(21)
        r.rug(3, 2)
    elif room == "workshop":
        for i, w in enumerate(("crafting_table", "smithing_table", "blast_furnace[facing={in},lit=false]",
                               "grindstone[face=floor,facing={in}]", "stonecutter[facing={in}]", "anvil[facing=north]")):
            r.low(w, 30 + i)
        r.tables(1, 2, chairs=False, on="lantern[hanging=false]")
    elif room == "bathroom":
        r.bath(3) or r.bath(2)
        r.low("water_cauldron[level=3]", 41)
        r.low(r.top(), 42, "candle[candles=2,lit=true]")
        r.sofa(1, 43)
        r.rug(2, 2)
    r.lights()
    goal = (0.15 if room == "bathroom" else 0.3) * area + 1                            # real houses: 20 to 50 furnishings per 100 cells
    for i in range(24):
        if len(r.used) >= goal:
            break
        kinds = _FILL[room]
        low, on = kinds[i % len(kinds)]
        if not r.low(low, 50 + i, on):
            r.low(low, 50 + i)
    return r.count


def staircase(b: Build, x, y, z, facing: str, rise: int, wood: str = "spruce", railing: bool = True):
    """A straight flight climbing towards `facing`: first step at (x, y, z), `rise` steps, the last
    one level with the upper floor (its floor blocks are at y + rise - 1). Opens the floor above
    and rails the opening. Returns the (x, z) cells to pass as `keep` to furnish() on both floors."""
    if facing not in DIRS:
        raise ValueError("facing must be north, south, east or west")
    dx, dz = DIRS[facing]
    sx, sz = DIRS[_TURN[facing]]
    fam = family(wood)
    keep = {(x - dx, z - dz), (x + dx * rise, z + dz * rise)}
    for i in range(rise):
        cx, cz = x + dx * i, z + dz * i
        keep.add((cx, cz))
        for up in range(1, 4):
            b.set(cx, y + i + up, cz, "air")
        b.set(cx, y + i, cz, f"{fam.get('stairs')}[facing={facing},half=bottom,shape=straight]")
        if i:
            b.set(cx, y + i - 1, cz, f"{fam.get('stairs')}[facing={OPPOSITE[facing]},half=top,shape=straight]")
    if railing:
        top = y + rise
        hole = [i for i in range(rise - 1) if y + i + 3 >= top - 1]
        spots = [(x + dx * i + sx * s, z + dz * i + sz * s) for i in hole for s in (-1, 1)]
        if hole:
            spots.append((x + dx * (hole[0] - 1), z + dz * (hole[0] - 1)))
        for cx, cz in spots:
            if b.get(cx, top, cz) == AIR and is_full(b.get(cx, top - 1, cz)):
                b.set(cx, top, cz, fam.get("fence"))
    return keep
