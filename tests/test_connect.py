import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.blockstate import parse_state
from mcbuild.connect import finalize


def props(b, x, y, z):
    return parse_state(b.get(x, y, z))[1]


class ConnectTests(unittest.TestCase):
    def test_pane_row_connects(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 0, "glass_pane")
        p = props(finalize(b), 1, 0, 0)
        self.assertEqual((p["north"], p["east"], p["south"], p["west"]),
                         ("false", "true", "false", "true"))

    def test_explicit_props_kept(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 0, "glass_pane")
        b.set(1, 0, 0, "glass_pane[east=false]")
        p = props(finalize(b), 1, 0, 0)
        self.assertEqual((p["east"], p["west"]), ("false", "true"))

    def test_fence_to_solid(self):
        b = Build()
        b.set(0, 0, 0, "oak_fence")
        b.set(0, 0, 1, "stone")
        p = props(finalize(b), 0, 0, 0)
        self.assertEqual((p["south"], p["north"]), ("true", "false"))

    def test_fence_gate_across(self):
        b = Build()
        b.set(0, 0, 0, "oak_fence")
        b.set(1, 0, 0, "oak_fence_gate[facing=north]")
        b.set(0, 0, 1, "oak_fence_gate[facing=north]")
        p = props(finalize(b), 0, 0, 0)
        self.assertEqual((p["east"], p["south"]), ("true", "false"))

    def test_wall_corner_post(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 0, "cobblestone_wall")
        b.fill(0, 0, 1, 0, 0, 2, "cobblestone_wall")
        f = finalize(b)
        corner = props(f, 0, 0, 0)
        self.assertEqual((corner["up"], corner["east"], corner["south"]), ("true", "low", "low"))
        middle = props(f, 1, 0, 0)
        self.assertEqual((middle["up"], middle["east"], middle["west"], middle["north"]),
                         ("false", "low", "low", "none"))

    def test_wall_tall_under_block(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 0, "cobblestone_wall")
        b.set(1, 1, 0, "stone")
        self.assertEqual(props(finalize(b), 1, 0, 0)["east"], "tall")

    def test_stairs_corners(self):
        cases = [((0, 0, -1), "west", "outer_left"),
                 ((0, 0, 1), "west", "inner_left"),
                 ((0, 0, -1), "east", "outer_right"),
                 ((0, 0, 1), "east", "inner_right")]
        for pos, other, shape in cases:
            with self.subTest(pos=pos, other=other):
                b = Build()
                b.set(0, 0, 0, "oak_stairs[facing=north,half=bottom,shape=straight]")
                b.set(*pos, f"oak_stairs[facing={other},half=bottom,shape=straight]")
                self.assertEqual(props(finalize(b), 0, 0, 0)["shape"], shape)

    def test_stairs_different_half_stay_straight(self):
        b = Build()
        b.set(0, 0, 0, "oak_stairs[facing=north,half=bottom]")
        b.set(0, 0, -1, "oak_stairs[facing=west,half=top]")
        self.assertEqual(props(finalize(b), 0, 0, 0)["shape"], "straight")

    def test_door_completed(self):
        b = Build()
        b.set(0, 0, 0, "oak_door[facing=east,half=lower,hinge=right]")
        p = props(finalize(b), 0, 1, 0)
        self.assertEqual((p["half"], p["facing"], p["hinge"]), ("upper", "east", "right"))

    def test_bed_completed(self):
        b = Build()
        b.set(1, 0, 0, "red_bed[facing=west,part=head]")
        p = props(finalize(b), 2, 0, 0)
        self.assertEqual((p["part"], p["facing"]), ("foot", "west"))

    def test_double_block_conflict(self):
        b = Build()
        b.set(0, 0, 0, "oak_door[facing=east,half=lower]")
        b.set(0, 1, 0, "stone")
        with self.assertRaises(ValueError):
            finalize(b)

    def test_finalize_does_not_mutate(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 0, "glass_pane")
        before = dict(b.blocks)
        finalize(b)
        self.assertEqual(b.blocks, before)

    def test_empty_build_raises(self):
        with self.assertRaisesRegex(ValueError, "build is empty"):
            finalize(Build())


if __name__ == "__main__":
    unittest.main()
