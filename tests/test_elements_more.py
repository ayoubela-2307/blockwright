import math
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild import elements
from mcbuild.blockstate import parse_state
from mcbuild.shapes import _disc

DIRS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


class MoreElementTests(unittest.TestCase):
    def test_battlements_pattern_and_corners(self):
        b = Build()
        elements.battlements(b, 0, 0, 8, 6, 10, "stone_bricks")
        c = {(x, z) for (x, y, z), _ in b}
        self.assertEqual({y for (x, y, z), _ in b}, {10})
        for corner in ((0, 0), (8, 0), (0, 6), (8, 6)):
            self.assertIn(corner, c)
        self.assertNotIn((1, 0), c)
        self.assertIn((2, 0), c)
        self.assertTrue(all(x in (0, 8) or z in (0, 6) for x, z in c))

    def test_battlements_wider_merlons(self):
        b = Build()
        elements.battlements(b, 0, 0, 11, 4, 0, "stone_bricks", merlon=2, gap=1)
        row = "".join("S" if b.get(x, 0, 0) != "minecraft:air" else "_" for x in range(12))
        self.assertTrue(row.startswith("SS_SS_SS_"), row)

    def test_battlements_ring(self):
        b = Build()
        elements.battlements_ring(b, 0, 0, 5, 5, "stone_bricks")
        disc = set(_disc(0, 0, 5))
        ring = {(x, z) for x, z in disc if any((x + dx, z + dz) not in disc
                                                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
        placed = {(x, z) for (x, y, z), _ in b}
        self.assertTrue(placed <= ring)
        self.assertTrue(0.4 <= len(placed) / len(ring) <= 0.6)

    def _steps(self, b):
        steps = sorted(((y, x, z, s) for (x, y, z), s in b if s.partition("[")[0].endswith("_stairs")))
        return steps

    def test_spiral_stairs_walkable(self):
        b = Build()
        elements.spiral_stairs(b, 0, 0, 0, 11, 2, "stone_brick")
        steps = self._steps(b)
        self.assertEqual([y for y, *_ in steps], list(range(12)))
        for (y0, x0, z0, s0), (y1, x1, z1, _) in zip(steps, steps[1:]):
            self.assertEqual(abs(x1 - x0) + abs(z1 - z0), 1)              # next step is beside this one
            facing = parse_state(s0)[1]["facing"]
            self.assertEqual(DIRS[facing], (x1 - x0, z1 - z0))            # tall half towards the climb
        for y in range(12):
            self.assertNotEqual(b.get(0, y, 0), "minecraft:air")           # core
        self.assertTrue(all(math.hypot(x, z) <= 2.5 for _, x, z, _ in steps))

    def test_spiral_stairs_direction(self):
        def turn(clockwise):
            b = Build()
            elements.spiral_stairs(b, 0, 0, 0, 3, 2, "oak", clockwise=clockwise)
            (_, x0, z0, _), (_, x1, z1, _) = self._steps(b)[:2]
            return x0 * z1 - z0 * x1                                      # sign of the turn
        self.assertNotEqual(math.copysign(1, turn(True)), math.copysign(1, turn(False)))

    def test_spiral_stairs_errors(self):
        with self.assertRaises(ValueError):
            elements.spiral_stairs(Build(), 0, 0, 0, 5, 0, "stone_brick")
        with self.assertRaisesRegex(ValueError, "glass"):
            elements.spiral_stairs(Build(), 0, 0, 0, 5, 2, "glass")



class SpiralCentreTests(unittest.TestCase):
    def test_half_integer_centre_is_a_clear_error(self):
        from mcbuild import Build
        from mcbuild.elements import spiral_stairs
        with self.assertRaisesRegex(ValueError, "integer centre"):
            spiral_stairs(Build(), 5.5, 5.5, 0, 6, 3, "oak")


class CutSpecTests(unittest.TestCase):
    def test_render_accepts_cut_string(self):
        import os
        import tempfile
        from mcbuild.render import render
        b = Build()
        b.fill(0, 0, 0, 3, 6, 3, "stone")
        with tempfile.TemporaryDirectory() as d:
            render(b, os.path.join(d, "a.png"), scale=2, cut="y:2")
            render(b, os.path.join(d, "b.png"), scale=2, cut=("y", 2))
            with open(os.path.join(d, "a.png"), "rb") as fa, open(os.path.join(d, "b.png"), "rb") as fb:
                self.assertEqual(fa.read(), fb.read())
            with self.assertRaisesRegex(ValueError, "y:3"):
                render(b, os.path.join(d, "c.png"), scale=2, cut="height 3")


if __name__ == "__main__":
    unittest.main()
