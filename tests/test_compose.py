import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild import compose


def lamp():
    p = Build("lamp")
    p.set(0, 0, 0, "oak_fence")
    p.set(0, 1, 0, "lantern")
    return p


class ComposeTests(unittest.TestCase):
    def test_repeat_offsets(self):
        b = Build()
        n = compose.repeat(b, lamp(), 3, dx=4, origin=(1, 10, 2))
        self.assertEqual(n, 6)
        for i in range(3):
            self.assertEqual(b.get(1 + 4 * i, 10, 2), "minecraft:oak_fence")
            self.assertEqual(b.get(1 + 4 * i, 11, 2), "minecraft:lantern")
        self.assertEqual(len(list(b)), 6)

    def test_place_along_spacing_and_rotation(self):
        part = Build()
        part.set(0, 0, 0, "stone_brick_stairs[facing=east,half=bottom,shape=straight]")
        b = Build()
        compose.place_along(b, part, [(0, 0), (10, 0), (10, 10)], 5, y=3)
        got = {(x, z): s for (x, y, z), s in b}
        self.assertEqual(set(got), {(0, 0), (5, 0), (10, 0), (10, 5), (10, 10)})
        self.assertIn("facing=east", got[(5, 0)])
        self.assertIn("facing=south", got[(10, 5)])
        self.assertTrue(all(y == 3 for (x, y, z), _ in b))

    def test_place_along_ground(self):
        b = Build()
        ground = {(x, 0): x // 3 for x in range(10)}
        compose.place_along(b, lamp(), [(0, 0), (9, 0)], 3, y=None, face_path=False, ground=ground)
        for x in (0, 3, 6, 9):
            self.assertEqual(b.get(x, ground[(x, 0)] + 1, 0), "minecraft:oak_fence")

    def test_symmetric_half_integer(self):
        part = Build()
        part.set(1, 0, 0, "oak_stairs[facing=east,half=bottom,shape=straight]")
        b = Build()
        compose.symmetric(b, part, "x", 2.5)
        self.assertIn("facing=east", b.get(1, 0, 0))
        self.assertIn("facing=west", b.get(4, 0, 0))
        c = Build()
        compose.symmetric(c, part, "z", 0)
        self.assertEqual(len(list(c)), 1)                  # on the plane: one block
        with self.assertRaises(ValueError):
            compose.symmetric(Build(), part, "x", 2.25)


if __name__ == "__main__":
    unittest.main()
