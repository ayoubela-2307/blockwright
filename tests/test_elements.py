import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild import elements, roofs
from mcbuild.blockstate import parse_state


def props(state):
    return parse_state(state)[1]


def bid(state):
    return state.partition("[")[0]


def wall(b):
    b.fill(0, 0, 0, 10, 5, 0, "stone_bricks")      # wall along x, outside = north (-z)


class ElementTests(unittest.TestCase):
    def test_window_recess_and_sill(self):
        b = Build()
        b.fill(0, 0, 0, 10, 5, 1, "stone_bricks")      # 2-thick wall
        elements.window(b, 5, 2, 0, "north", width=2, height=2, sill="spruce", recess=1)
        for x in (5, 6):
            for y in (2, 3):
                self.assertEqual(b.get(x, y, 0), "minecraft:air")
                self.assertEqual(bid(b.get(x, y, 1)), "minecraft:glass_pane")
            sill = b.get(x, 1, -1)
            self.assertEqual(bid(sill), "minecraft:spruce_stairs")
            self.assertEqual(props(sill)["half"], "top")
        self.assertEqual(b.get(4, 2, 0), "minecraft:stone_bricks")
        self.assertEqual(b.get(7, 2, 0), "minecraft:stone_bricks")

    def test_window_flush(self):
        b = Build()
        wall(b)
        elements.window(b, 3, 2, 0, "north", recess=0, lintel="oak_log[axis=x]")
        self.assertEqual(bid(b.get(3, 2, 0)), "minecraft:glass_pane")
        self.assertEqual(b.get(3, 4, 0), "minecraft:oak_log[axis=x]")

    def test_window_shutters_open(self):
        b = Build()
        wall(b)
        elements.window(b, 5, 2, 0, "north", width=1, height=2, shutters="spruce_trapdoor")
        for x in (4, 6):
            for y in (2, 3):
                s = b.get(x, y, -1)
                self.assertEqual(bid(s), "minecraft:spruce_trapdoor")
                self.assertEqual((props(s)["open"], props(s)["facing"]), ("true", "north"))

    def test_window_on_east_wall(self):
        b = Build()
        b.fill(0, 0, 0, 1, 5, 10, "stone_bricks")   # 2-thick wall along z, outside = west
        elements.window(b, 0, 2, 5, "west", recess=1)
        self.assertEqual(b.get(0, 2, 5), "minecraft:air")
        self.assertEqual(bid(b.get(1, 2, 5)), "minecraft:glass_pane")

    def test_door_states(self):
        b = Build()
        wall(b)
        elements.door(b, 2, 1, 0, "north", wood="spruce", hinge="right")
        lo, up = props(b.get(2, 1, 0)), props(b.get(2, 2, 0))
        self.assertEqual(bid(b.get(2, 1, 0)), "minecraft:spruce_door")
        self.assertEqual((lo["half"], up["half"]), ("lower", "upper"))
        self.assertEqual((lo["facing"], lo["hinge"], up["hinge"]), ("south", "right", "right"))

    def test_beam_axis(self):
        b = Build()
        elements.beam(b, (0, 3, 0), (5, 3, 0), "oak")
        self.assertTrue(all(s == "minecraft:oak_log[axis=x]" for _, s in b))
        self.assertEqual(len(list(b)), 6)
        c = Build()
        elements.beam(c, (0, 0, 0), (0, 4, 0), "stripped_spruce")
        self.assertEqual(c.get(0, 2, 0), "minecraft:stripped_spruce_log[axis=y]")
        with self.assertRaises(ValueError):
            elements.beam(Build(), (0, 0, 0), (3, 1, 0), "oak")

    def test_column(self):
        b = Build()
        elements.column(b, 0, 0, 0, 5, "quartz_pillar[axis=y]", base="quartz_block", capital="chiseled_quartz_block")
        self.assertEqual(b.get(0, 0, 0), "minecraft:quartz_block")
        self.assertEqual(b.get(0, 2, 0), "minecraft:quartz_pillar[axis=y]")
        self.assertEqual(b.get(0, 4, 0), "minecraft:chiseled_quartz_block")

    def test_trim_corners(self):
        b = Build()
        elements.trim(b, 0, 0, 6, 4, 5, "stone_brick", outward=1)
        ring = {(x, z) for (x, y, z), _ in b}
        want = {(x, z) for x in range(-1, 8) for z in range(-1, 6)
                if x in (-1, 7) or z in (-1, 5)}
        self.assertEqual(ring, want)
        self.assertTrue(all(y == 5 for (x, y, z), _ in b))
        self.assertEqual(props(b.get(3, 5, -1)), {"facing": "south", "half": "top", "shape": "straight"})
        self.assertEqual(props(b.get(-1, 5, 2))["facing"], "east")
        c = Build()
        elements.trim(c, 0, 0, 3, 3, 2, "oak_planks")
        self.assertEqual(c.get(-1, 2, 0), "minecraft:oak_planks")

    def test_chimney_comes_out_of_the_roof(self):
        b = Build()
        b.walls(0, 0, 0, 10, 4, 8, "stone")
        roofs.gable(b, 0, 0, 10, 8, 5, "spruce", ridge="x")
        ridge = b.bounds()[0][1] + b.bounds()[1][1] - 1
        elements.chimney(b, 7, 5, spec="bricks")
        ys = [y for (_, y, _), s in b if s == "minecraft:bricks"]
        self.assertGreater(min(ys), 5)
        self.assertEqual(max(ys), ridge + 1)
        with self.assertRaises(ValueError):
            elements.chimney(Build(), 0, 0)

    def test_chimney_smoke_hidden(self):
        b = Build()
        elements.chimney(b, 3, 3, 0, 8, "bricks", smoke=True)
        self.assertEqual(b.get(3, 9, 3), "minecraft:air")                   # the smoke goes out
        for dx, dz in ((0, -1), (0, 1), (1, 0), (-1, 0)):
            self.assertIn("trapdoor", b.get(3 + dx, 8, 3 + dz))             # the fire does not show
        self.assertEqual(bid(b.get(3, 8, 3)), "minecraft:campfire")
        self.assertEqual(props(b.get(3, 8, 3))["signal_fire"], "true")
        self.assertEqual(b.get(3, 4, 3), "minecraft:bricks")

    def test_balcony_railing(self):
        b = Build()
        wall(b)
        elements.balcony(b, 5, 3, 0, "north", width=3, depth=2, floor="spruce_slab[type=top]", railing="spruce_fence")
        floor = {(x, z) for (x, y, z), s in b if y == 3 and "slab" in s}
        self.assertEqual(floor, {(x, z) for x in (4, 5, 6) for z in (-1, -2)})
        rail = {(x, z) for (x, y, z), s in b if y == 4 and "fence" in s}
        self.assertEqual(rail, {(4, -1), (4, -2), (5, -2), (6, -2), (6, -1)})


if __name__ == "__main__":
    unittest.main()
