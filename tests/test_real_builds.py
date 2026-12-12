"""Tools drawn from measuring real schematics: pitched roofs with trims, dormers, interiors, study."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

from _paths import SCRIPTS  # noqa: F401
from mcbuild import Build, elements, interiors, lint, nature, roofs, study
from mcbuild.formats import save


def sid(state):
    return state.partition("[")[0].partition(":")[2]


def shell(w=11, l=9, h=4, door=True, window=True):
    """A room: floor at y=0, walls y=1..h, ceiling y=h+1; inside is 1..w, 1..l."""
    b = Build("room")
    b.fill(0, 0, 0, w + 1, h + 1, l + 1, "stone")
    b.fill(1, 1, 1, w, h, l, "air")
    if door:
        elements.door(b, w // 2 + 1, 1, 0, "north")
    if window:
        b.fill(0, 2, l // 2, 0, 3, l // 2 + 1, "glass_pane")
    return b


def leaks(b, start):
    """Can air at `start` walk out of the build?"""
    lo, (w, h, l) = b.bounds()
    hi = (lo[0] + w, lo[1] + h, lo[2] + l)
    seen, todo = {start}, [start]
    for x, y, z in todo:
        if not (lo[0] <= x < hi[0] and lo[1] <= y < hi[1] and lo[2] <= z < hi[2]):
            return True
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            n = (x + d[0], y + d[1], z + d[2])
            if n not in seen and b.get(*n) == "minecraft:air":
                seen.add(n)
                todo.append(n)
    return False


PITCHES = ("low", "classic", "steep", "swept")


class Pitched(unittest.TestCase):
    def roof(self, pitch="classic", w=14, d=10, **kw):
        b = Build("r")
        kw.setdefault("gable_fill", "calcite")
        roofs.pitched(b, 0, 0, w, d, 5, "spruce", pitch=pitch, **kw)
        return b

    def tops(self, b, x=7):
        col = {}
        for (bx, y, z) in b.blocks:
            if bx == x:
                col[z] = max(col.get(z, -99), y)
        return [col[z] for z in sorted(col)]

    def test_covers_the_house_and_keeps_the_rain_out(self):
        for pitch in PITCHES:
            for d in (6, 7, 8, 9, 10, 13):
                for ridge in "xz":
                    with self.subTest(pitch=pitch, d=d, ridge=ridge):
                        b = Build("h")
                        w, l = (14, d) if ridge == "x" else (d, 14)
                        b.fill(0, 4, 0, w, 4, l, "stone")
                        n = roofs.pitched(b, 0, 0, w, l, 5, "spruce", ridge=ridge, pitch=pitch, gable_fill="calcite")
                        self.assertGreater(n, 0)
                        self.assertGreaterEqual(min(y for _, y, _ in b.blocks), 4)
                        mid = (w // 2, 5, l // 2)
                        self.assertEqual(b.get(*mid), "minecraft:air")
                        self.assertFalse(leaks(b, mid))

    def test_symmetric(self):
        for pitch in PITCHES:
            for d in (9, 10):
                t = self.tops(self.roof(pitch, d=d))
                self.assertEqual(t, t[::-1], (pitch, d))

    def test_pitch_heights(self):
        h = {p: max(self.tops(self.roof(p))) for p in PITCHES}
        self.assertLess(h["low"], h["classic"])
        self.assertLess(h["classic"], h["swept"])
        self.assertLess(h["swept"], h["steep"])

    def test_swept_gets_steeper_towards_the_ridge(self):
        t = self.tops(self.roof("swept", d=14))
        half = t[:len(t) // 2]
        steps = [b - a for a, b in zip(half, half[1:])]
        self.assertEqual(steps, sorted(steps))
        self.assertLess(steps[0], steps[-1])

    def test_trim_frames_the_roof(self):
        b = self.roof("classic", trim="dark_oak")
        ends = {sid(s) for (x, y, z), s in b.blocks.items() if x in (-1, 15)}
        self.assertTrue(all(i.startswith("dark_oak") for i in ends), ends)
        field = {sid(s) for (x, y, z), s in b.blocks.items() if x == 7 and y < 10}
        self.assertTrue(all(i.startswith("spruce") for i in field), field)
        ridge = max(y for _, y, _ in b.blocks)
        self.assertTrue(sid(b.get(7, ridge, 5)).startswith("dark_oak"))

    def test_verge_has_an_underside(self):
        b = self.roof("classic", trim="dark_oak")
        self.assertTrue(any("half=top" in s for (x, y, z), s in b.blocks.items() if x == -1))

    def test_bands_go_from_eaves_to_ridge(self):
        b = Build("r")
        roofs.pitched(b, 0, 0, 14, 12, 5, ["deepslate_tile", "deepslate_brick"])
        low = {sid(s) for (x, y, z), s in b.blocks.items() if y == 5}
        high = {sid(s) for (x, y, z), s in b.blocks.items() if y == max(k[1] for k in b.blocks)}
        self.assertTrue(all(i.startswith("deepslate_tile") for i in low))
        self.assertTrue(all(i.startswith("deepslate_brick") for i in high))

    def test_gable_frame(self):
        for d in (10, 11):
            b = self.roof("classic", d=d, gable_frame="oak")
            logs = {(y, z): s for (x, y, z), s in b.blocks.items() if x == 0 and "oak_log" in s}
            ties = [k for k, s in logs.items() if "axis=z" in s]
            self.assertEqual(len({y for y, _ in ties}), 1)                # one tie beam
            posts = {z for (y, z), s in logs.items() if "axis=y" in s}
            self.assertEqual(posts, {d - z for z in posts})                # symmetric
            self.assertIn("minecraft:calcite", {s for (x, _, _), s in b.blocks.items() if x == 0})

    def test_errors(self):
        for kw in ({"ridge": "y"}, {"pitch": "flat"}):
            with self.assertRaises(ValueError):
                self.roof(**kw)


class Irimoya(unittest.TestCase):
    def test_closed_wide_eaves_lifted_corners(self):
        for w, l, ridge in ((14, 10, "x"), (13, 9, "x"), (9, 14, "z"), (12, 12, "x")):
            with self.subTest(w=w, l=l, ridge=ridge):
                b = Build("j")
                b.fill(0, 4, 0, w, 4, l, "stone")
                roofs.irimoya(b, 0, 0, w, l, 5, "deepslate_tile", ridge=ridge, gable_fill="white_concrete")
                self.assertFalse(leaks(b, (w // 2, 5, l // 2)))
                corner = max(y for (x, y, z) in b.blocks if (x, z) == (-2, -2))
                middle = max(y for (x, y, z) in b.blocks if (x, z) == (w // 2, -2))
                self.assertGreater(corner, middle)
                self.assertIn("minecraft:white_concrete", b.blocks.values())


class Dormer(unittest.TestCase):
    def test_sits_on_the_roof(self):
        b = Build("d")
        b.fill(0, 0, 0, 16, 4, 12, "stone")
        roofs.pitched(b, 0, 0, 16, 12, 5, "spruce", gable_fill="calcite")
        before = set(b.blocks)
        self.assertGreater(roofs.dormer(b, 8, 7, 1, "north", "spruce", "calcite"), 0)
        self.assertIn("glass_pane", {sid(s) for p, s in b.blocks.items() if p[2] == 1})
        self.assertTrue(set(b.blocks) - before)
        self.assertEqual([i for i in lint(b) if i.kind == "floating"], [])
        self.assertEqual({p[1] for p, s in b.blocks.items() if "glass" in s}, {8, 9})    # lifted off the slope
        for side, x, z in (("south", 8, 11),):
            self.assertGreater(roofs.dormer(b, x, 7, z, side, "spruce", "calcite"), 0)


class Interiors(unittest.TestCase):
    def walkable(self, b, w, l, y=1):
        return {(x, z) for x in range(1, w + 1) for z in range(1, l + 1)
                if all(b.get(x, y + k, z) == "minecraft:air" or "carpet" in b.get(x, y + k, z) for k in (0, 1))}

    def connected(self, cells):
        todo = [next(iter(cells))]
        seen = set(todo)
        for x, z in todo:
            for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if n in cells and n not in seen:
                    seen.add(n)
                    todo.append(n)
        return seen == cells

    def test_every_room_is_usable(self):
        for room in interiors.ROOMS:
            for w, l, h in ((5, 5, 3), (7, 5, 3), (9, 7, 4), (13, 9, 4), (4, 8, 3)):
                for seed in range(3):
                    with self.subTest(room=room, w=w, l=l, seed=seed):
                        b = shell(w, l, h)
                        outside = {p: s for p, s in b.blocks.items() if s != "minecraft:air"}
                        n = interiors.furnish(b, 1, 1, w, l, 1, room, seed=seed)
                        self.assertGreater(n, 4)
                        for p, s in outside.items():
                            self.assertEqual(b.blocks[p], s)           # walls, door, window untouched
                        walk = self.walkable(b, w, l)
                        self.assertIn((w // 2 + 1, 1), walk)               # in front of the door
                        self.assertTrue(self.connected(walk))
                        self.assertGreater(len(walk), 0.3 * w * l)
                        self.assertTrue(any("lantern" in s for s in b.blocks.values()))
                        for z in (l // 2, l // 2 + 1):                  # the window stays clear
                            self.assertIn(b.get(1, 3, z), ("minecraft:air",))

    def test_rooms_are_as_full_as_real_ones(self):
        for room in interiors.ROOMS:
            b = shell(9, 7, 4)
            interiors.furnish(b, 1, 1, 9, 7, 1, room)
            used = 63 - len({c for c in self.walkable(b, 9, 7) if b.get(c[0], 1, c[1]) == "minecraft:air"})
            self.assertGreaterEqual(used, 14, room)

    def test_no_invented_blocks_and_nothing_floats(self):
        for room in interiors.ROOMS:
            b = shell(11, 9, 4)
            interiors.furnish(b, 1, 1, 11, 9, 1, room, wood="dark_oak", accent="blue", seed=4)
            bad = [i for i in lint(b) if i.kind in ("unknown_block", "floating")]
            self.assertEqual(bad, [], room)

    def test_same_seed_same_room(self):
        a, b = shell(), shell()
        for r in (a, b):
            interiors.furnish(r, 1, 1, 11, 9, 1, "living", seed=2)
        self.assertEqual(a.blocks, b.blocks)

    def test_hearth_material(self):
        for stone, seen in (("cobblestone", True), (None, False)):
            b = shell()
            interiors.furnish(b, 1, 1, 11, 9, 1, "living", hearth=stone)
            self.assertNotIn("minecraft:bricks", b.blocks.values())
            self.assertEqual("minecraft:cobblestone" in b.blocks.values(), seen)

    def test_unknown_room(self):
        with self.assertRaises(ValueError):
            interiors.furnish(shell(), 1, 1, 11, 9, 1, "cockpit")

    def test_keep_cells(self):
        b = shell()
        keep = {(x, 5) for x in range(1, 12)}
        interiors.furnish(b, 1, 1, 11, 9, 1, "living", keep=keep)
        self.assertLessEqual(keep, self.walkable(b, 11, 9))


class Nature(unittest.TestCase):
    def test_big_spruces_end_in_a_point(self):
        for size in ("large", "huge"):
            for seed in range(12):
                b = Build("t")
                nature.tree(b, 0, 0, 0, "spruce", seed=seed, size=size)
                layers = {}
                for (x, y, z), _ in b:
                    layers.setdefault(y, set()).add((x, z))
                top = max(layers)
                self.assertEqual([len(layers[top - k]) for k in range(3)], [1, 1, 5], (size, seed))


class RenderColours(unittest.TestCase):
    def test_grey_water_is_tinted_and_bamboo_is_thin(self):
        from mcbuild.render import models

        class Grey:
            def get(self, name):
                return self

            def average(self):
                return 177, 177, 177, 255
        tint = models._tint_for("water_still", Grey())
        self.assertGreater(tint[2], tint[0] + 100)
        boxes = models.model_for("minecraft:bamboo[leaves=small]", Grey())
        self.assertLess(boxes[0].to[0] - boxes[0].frm[0], 5)


class FrameFamilies(unittest.TestCase):
    def test_stripped_frames(self):
        b = Build("f")
        elements.timber_frame(b, 0, 0, 8, 6, 0, 4, "stripped_dark_oak", "spruce_planks")
        self.assertEqual(b.get(0, 2, 0), "minecraft:stripped_dark_oak_log[axis=y]")
        b = Build("d")
        b.fill(0, 0, 0, 4, 4, 0, "stone")
        elements.door(b, 2, 0, 0, "north", frame="stripped_spruce")
        self.assertEqual(b.get(1, 1, 0), "minecraft:stripped_spruce_log[axis=y]")


class FurnitureModels(unittest.TestCase):
    def test_shapes_not_cubes(self):
        from mcbuild.blockstate import normalize
        from mcbuild.render.models import model_for
        from mcbuild.render.textures import TextureChain
        chain = TextureChain()
        for s, height in (("chest[facing=north]", 14), ("candle[candles=3,lit=true]", 8), ("cake", 8),
                          ("decorated_pot", 16), ("water_cauldron[level=3]", 16), ("stonecutter[facing=north]", 9),
                          ("lectern[facing=north]", 16), ("anvil[facing=north]", 16), ("lantern[hanging=true]", 9),
                          ("grindstone[face=floor,facing=north]", 16), ("brewing_stand", 14)):
            with self.subTest(state=s):
                boxes = model_for(normalize(s), chain)
                self.assertTrue(boxes)
                self.assertLessEqual(max(b.to[1] for b in boxes), height)
                self.assertNotEqual([(b.frm, b.to) for b in boxes], [((0, 0, 0), (16, 16, 16))])


class HouseRecipe(unittest.TestCase):
    def build(self, **kw):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "gallery"))
        from _common import recipe
        return recipe("house")(**kw)

    def test_chimney_just_above_the_ridge(self):
        for kw in ({}, {"width": 15, "depth": 11, "storeys": 2}, {"width": 9, "depth": 12, "pitch": "swept"}):
            b = self.build(**kw)
            roof = max(y for (_, y, _), s in b if "spruce" in s or "dark_oak_slab" in s or "dark_oak_stairs" in s)
            chimney = max(y for (_, y, _), s in b if "cobblestone_wall" in s)
            self.assertTrue(roof < chimney <= roof + 4, (kw, roof, chimney))

    def test_furnished_and_walkable(self):
        b = self.build(width=15, depth=11, storeys=3)
        self.assertGreater(study.study(b)["furniture"], 20)
        steps = [p for p, s in b if "spruce_stairs" in s and "half=bottom" in s and 2 <= p[2] <= 8 and 2 <= p[1] <= 9]
        self.assertGreaterEqual(len(steps), 8)
        self.assertEqual([i for i in lint(b) if i.kind in ("door_blocked", "floating", "unknown_block")], [])


class Staircase(unittest.TestCase):
    def test_climbs_to_the_next_floor(self):
        for facing, (dx, dz) in elements.DIRS.items():
            with self.subTest(facing=facing):
                b = Build("s")
                b.fill(-8, 0, -8, 8, 10, 8, "stone")
                b.fill(-7, 1, -7, 7, 4, 7, "air")
                b.fill(-7, 6, -7, 7, 9, 7, "air")                    # floor of the upper room is y=5
                keep = interiors.staircase(b, 0, 1, 0, facing, 5, "spruce")
                for i in range(5):
                    x, z = dx * i, dz * i
                    self.assertIn("spruce_stairs", b.get(x, 1 + i, z))
                    self.assertIn("facing=" + facing, b.get(x, 1 + i, z))
                    for k in (1, 2, 3):
                        self.assertEqual(b.get(x, 1 + i + k, z), "minecraft:air")
                self.assertEqual(b.get(dx * 5, 5, dz * 5), "minecraft:stone")    # lands on the floor
                self.assertEqual(b.get(dx * 5, 6, dz * 5), "minecraft:air")
                self.assertIn((-dx, -dz), keep)
                self.assertIn((dx * 5, dz * 5), keep)
                self.assertTrue(any("fence" in s for s in b.blocks.values()))


class FlowerBox(unittest.TestCase):
    def test_pots_on_a_ledge_outside(self):
        b = Build("f")
        b.fill(0, 0, 0, 6, 5, 0, "stone")
        elements.flower_box(b, 2, 2, 0, "north", width=2, wood="spruce")
        for x in (2, 3):
            self.assertIn("potted_", b.get(x, 2, -1))
            self.assertIn("half=top", b.get(x, 1, -1))


class Study(unittest.TestCase):
    def test_measures(self):
        flat, deep = Build("flat"), Build("deep")
        for b in (flat, deep):
            b.fill(0, 0, 0, 8, 5, 8, "stone")
            b.fill(1, 1, 1, 7, 4, 7, "air")
        for x in range(0, 9, 2):
            deep.fill(x, 0, -1, x, 5, -1, "oak_log")
        a, c = study.study(flat), study.study(deep)
        self.assertEqual(a["size"], (9, 6, 9))
        self.assertEqual(a["relief"], 0)
        self.assertGreater(c["relief"], 10)
        self.assertEqual(a["furniture"], 0)
        interiors.furnish(flat, 1, 1, 7, 7, 1, "living")
        self.assertGreater(study.study(flat)["furniture"], 15)
        self.assertIn("facade relief", study.report(a))

    def test_empty_build(self):
        b = Build("e")
        b.fill(0, 0, 0, 3, 0, 3, "grass_block")
        with self.assertRaises(ValueError):
            study.study(b)

    def test_command_line(self):
        from mcbuild.__main__ import main
        path = os.path.join(tempfile.mkdtemp(), "room.nbt")
        save(shell(), path)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["study", path]), 0)
        self.assertIn("glass", out.getvalue())


if __name__ == "__main__":
    unittest.main()
