import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.blockstate import parse_state
from mcbuild.transform import mirror_state, rotate_state


def props(state):
    return parse_state(state)[1]


class TransformTests(unittest.TestCase):
    def test_rotate_facing(self):
        s = "oak_stairs[facing=north,half=bottom,shape=straight]"
        self.assertEqual(props(rotate_state(s, 1))["facing"], "east")
        self.assertEqual(props(rotate_state(s, 2))["facing"], "south")
        self.assertEqual(rotate_state(s, 4), rotate_state(s, 0))

    def test_rotate_axis(self):
        self.assertEqual(props(rotate_state("oak_log[axis=x]", 1))["axis"], "z")
        self.assertEqual(props(rotate_state("oak_log[axis=x]", 2))["axis"], "x")
        self.assertEqual(props(rotate_state("oak_log[axis=y]", 1))["axis"], "y")

    def test_rotate_connections(self):
        s = "glass_pane[east=false,north=true,south=false,west=false]"
        p = props(rotate_state(s, 1))
        self.assertEqual((p["north"], p["east"], p["south"], p["west"]),
                         ("false", "true", "false", "false"))

    def test_rotate_sign_rotation(self):
        self.assertEqual(props(rotate_state("oak_sign[rotation=0]", 1))["rotation"], "4")
        self.assertEqual(props(rotate_state("oak_sign[rotation=14]", 1))["rotation"], "2")

    def test_rotate_rail_shape(self):
        self.assertEqual(props(rotate_state("rail[shape=north_south]", 1))["shape"], "east_west")
        self.assertEqual(props(rotate_state("rail[shape=north_east]", 1))["shape"], "south_east")
        self.assertEqual(props(rotate_state("rail[shape=ascending_north]", 1))["shape"], "ascending_east")

    def test_vertical_facing_untouched(self):
        self.assertEqual(props(rotate_state("piston[facing=up]", 1))["facing"], "up")

    def test_mirror_stairs_shape(self):
        p = props(mirror_state("oak_stairs[facing=east,half=bottom,shape=inner_left]", "x"))
        self.assertEqual((p["facing"], p["shape"]), ("west", "inner_right"))

    def test_mirror_door_hinge(self):
        p = props(mirror_state("oak_door[facing=north,half=lower,hinge=left,open=false]", "z"))
        self.assertEqual((p["facing"], p["hinge"]), ("south", "right"))

    def test_mirror_sign_rotation(self):
        self.assertEqual(props(mirror_state("oak_sign[rotation=4]", "x"))["rotation"], "12")
        self.assertEqual(props(mirror_state("oak_sign[rotation=0]", "z"))["rotation"], "8")

    def test_mirror_chest_type(self):
        self.assertEqual(props(mirror_state("chest[facing=north,type=left]", "x"))["type"], "right")

    def test_build_rotated_positions(self):
        b = Build()
        b.fill(10, 5, 7, 12, 5, 7, "stone")
        b.set(12, 5, 7, "oak_log[axis=x]")
        r = b.rotated(1)
        self.assertEqual(r.bounds(), ((10, 5, 7), (1, 1, 3)))
        self.assertEqual(r.get(10, 5, 9), "minecraft:oak_log[axis=z]")

    def test_build_mirrored(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        b.set(2, 0, 0, "oak_stairs[facing=east,half=bottom,shape=straight]")
        m = b.mirrored("x")
        self.assertEqual(m.bounds(), b.bounds())
        self.assertEqual(m.get(2, 0, 0), "minecraft:stone")
        self.assertEqual(props(m.get(0, 0, 0))["facing"], "west")


if __name__ == "__main__":
    unittest.main()
