import math
import os
import tempfile
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild import roofs
from mcbuild.blockstate import parse_state
from mcbuild.connect import finalize
from mcbuild.render import render


def props(state):
    return parse_state(state)[1]


class RoofTests(unittest.TestCase):
    def test_gable_odd_even_no_holes(self):
        for span in (5, 6, 7, 8):
            with self.subTest(span=span):
                b = Build()
                z1 = span - 1
                roofs.gable(b, 0, 0, 6, z1, 5, "spruce", ridge="x", overhang=1)
                cover = {(x, z) for (x, y, z), _ in b}
                want = {(x, z) for x in range(-1, 8) for z in range(-1, z1 + 2)}
                self.assertEqual(cover, want)
                ys = {y for (x, y, z), _ in b}
                top = max(ys)
                ridge = {s for (x, y, z), s in b if y == top}
                if (span + 2) % 2 == 1:
                    self.assertTrue(all("_slab" in s for s in ridge))
                for (x, y, z), s in b:
                    if "stairs" in s:
                        mid = z1 / 2
                        self.assertEqual(props(s)["facing"], "south" if z < mid else "north")
                        self.assertEqual(props(s)["half"], "bottom")

    def test_gable_ridge_z(self):
        b = Build()
        roofs.gable(b, 0, 0, 4, 8, 3, "oak", ridge="z", overhang=0)
        west = {props(s)["facing"] for (x, y, z), s in b if x == 0}
        self.assertEqual(west, {"east"})

    def test_gable_fill(self):
        b = Build()
        roofs.gable(b, 0, 0, 6, 6, 5, "spruce", ridge="x", overhang=1, gable_fill="oak_planks")
        fill = {(x, y, z) for (x, y, z), s in b if s == "minecraft:oak_planks"}
        self.assertTrue(fill)
        self.assertEqual({x for x, _, _ in fill}, {0, 6})
        roof_top = {}
        for (x, y, z), s in b:
            if s != "minecraft:oak_planks":
                roof_top[(x, z)] = max(roof_top.get((x, z), -1), y)
        for x, y, z in fill:
            self.assertLess(y, roof_top[(x, z)])
            self.assertTrue(0 <= z <= 6)

    def test_hip_corners(self):
        b = Build()
        roofs.hip(b, 0, 0, 6, 6, 4, "oak", overhang=1)
        f = finalize(b)
        for x, z in ((-1, -1), (7, -1), (-1, 7), (7, 7)):
            self.assertIn(props(f.get(x, 4, z))["shape"], ("outer_left", "outer_right"))
        top = max(y for (x, y, z), _ in b)
        top_cells = [(p, s) for p, s in b if p[1] == top]
        self.assertEqual(len(top_cells), 1)
        self.assertIn("_slab", top_cells[0][1])

    def test_hip_rectangle_has_ridge(self):
        b = Build()
        roofs.hip(b, 0, 0, 10, 4, 4, "oak", overhang=0)
        top = max(y for (x, y, z), _ in b)
        ridge = [p for p, s in b if p[1] == top]
        self.assertGreater(len(ridge), 1)

    def test_cone_roof_rings(self):
        b = Build()
        roofs.cone_roof(b, 0, 0, 10, 4, "dark_oak_planks", overhang=1, tip="lightning_rod")
        for k in range(5):
            layer = [(x, z) for (x, y, z), s in b if y == 10 + k]
            far = max(math.hypot(x, z) for x, z in layer)
            self.assertLessEqual(far, 5 - k + 0.5)
            self.assertGreaterEqual(far, 5 - k - 0.5)
        self.assertEqual([(x, z) for (x, y, z), s in b if y == 15 and "planks" in s], [(0, 0)])
        self.assertEqual(b.get(0, 16, 0), "minecraft:lightning_rod")

    def test_cone_roof_rise(self):
        b = Build()
        roofs.cone_roof(b, 0, 0, 0, 3, "oak_planks", overhang=0, rise=2)
        self.assertEqual(max(y for (x, y, z), _ in b), 6)      # 3 rings x 2 layers + 1-block apex
        ring0 = {(x, z) for (x, y, z), _ in b if y == 0}
        ring1 = {(x, z) for (x, y, z), _ in b if y == 1}
        self.assertEqual(ring0, ring1)

    def test_mansard(self):
        b = Build()
        roofs.mansard(b, 0, 0, 8, 8, 6, "deepslate_tile", steep_height=3)
        self.assertTrue(any("deepslate_tiles" in s for _, s in b))
        self.assertGreater(max(y for (x, y, z), _ in b), 8)

    def test_roof_never_below_y(self):
        cases = [lambda b: roofs.gable(b, 0, 0, 6, 6, 5, "oak"),
                 lambda b: roofs.hip(b, 0, 0, 6, 6, 5, "oak"),
                 lambda b: roofs.mansard(b, 0, 0, 6, 6, 5, "stone_brick"),
                 lambda b: roofs.cone_roof(b, 3, 3, 5, 3, "oak_planks")]
        for make in cases:
            b = Build()
            make(b)
            self.assertGreaterEqual(min(y for (x, y, z), _ in b), 5)

    def test_roofs_render(self):
        with tempfile.TemporaryDirectory() as d:
            for name, make in (("gable", lambda b: roofs.gable(b, 0, 0, 6, 6, 4, "spruce", gable_fill="oak_planks")),
                               ("hip", lambda b: roofs.hip(b, 0, 0, 6, 6, 4, "dark_oak")),
                               ("mansard", lambda b: roofs.mansard(b, 0, 0, 6, 6, 4, "deepslate_tile")),
                               ("cone", lambda b: roofs.cone_roof(b, 3, 3, 4, 4, "spruce_planks"))):
                b = Build(name)
                b.hollow(0, 0, 0, 6, 3, 6, "stone_bricks")
                make(b)
                render(b, os.path.join(d, name + ".png"), scale=8)


if __name__ == "__main__":
    unittest.main()
