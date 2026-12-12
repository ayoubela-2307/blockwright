import unittest

import _paths  # noqa: F401
from mcbuild import Build, Material
from mcbuild import nature
from mcbuild.blockstate import parse_state

KINDS = ("oak", "birch", "spruce", "dark_oak", "cherry", "jungle", "acacia", "pale_oak", "mangrove")


def ids(b):
    return {s.partition("[")[0] for _, s in b}


class NatureTests(unittest.TestCase):
    def test_tree_kinds(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                b = Build()
                nature.tree(b, 0, 64, 0, kind=kind, seed=3)
                logs = [p for p, s in b if s.startswith(f"minecraft:{kind}_wood")]
                leaves = [s for _, s in b if s.startswith(f"minecraft:{kind}_leaves")]
                self.assertTrue(logs)
                self.assertGreater(len(leaves), len(logs))
                self.assertTrue(all(parse_state(s)[1].get("persistent") == "true" for s in leaves))
                self.assertGreaterEqual(min(y for (x, y, z), _ in b), 64)
                c = Build()
                nature.tree(c, 0, 64, 0, kind=kind, seed=3)
                self.assertEqual(b.blocks, c.blocks)
                d = Build()
                nature.tree(d, 0, 64, 0, kind=kind, seed=4)
                self.assertNotEqual(b.blocks, d.blocks)

    def test_canopy(self):
        b = Build()
        b.set(0, 10, 0, "oak_log[axis=y]")
        n = nature.canopy(b, 0, 10, 0, 4, kind="oak", seed=1)
        cells = {p for p, s in b if "leaves" in s}
        self.assertEqual(n, len(cells))
        self.assertTrue(any(y < 10 for _, y, _ in cells) and any(y > 12 for _, y, _ in cells))
        self.assertEqual(b.get(0, 10, 0), "minecraft:oak_log[axis=y]")
        self.assertTrue(all(abs(x) <= 6 and abs(z) <= 6 for x, _, z in cells))
        with self.assertRaises(ValueError):
            nature.canopy(Build(), 0, 0, 0, 3, kind="stone")

    def test_rock_palette(self):
        b = Build()
        nature.rock(b, 0, 0, 0, 3, seed=1, palette=Material(["stone", "andesite"]))
        self.assertEqual(ids(b), {"minecraft:stone", "minecraft:andesite"})
        (_, size) = b.bounds()
        self.assertLessEqual(max(size) / min(size), 2)
        c = Build()
        nature.rock(c, 0, 0, 0, 3, seed=1)
        self.assertTrue(ids(c) <= {"minecraft:stone", "minecraft:andesite", "minecraft:cobblestone",
                                   "minecraft:mossy_cobblestone", "minecraft:moss_block", "minecraft:tuff"})

    def test_bush(self):
        b = Build()
        nature.bush(b, 0, 10, 0, size=1, seed=2)
        self.assertTrue(all(y >= 10 for (x, y, z), _ in b))
        self.assertTrue(all("leaves" in s for _, s in b))

    def test_terrain_layers(self):
        b = Build()
        ground = nature.terrain(b, 0, 0, 19, 19, 64, 4, seed=1, depth=3)
        self.assertEqual(len(ground), 400)
        for (x, z), h in ground.items():
            self.assertTrue(60 <= h <= 68)
            self.assertEqual(b.get(x, h, z), "minecraft:grass_block")
            for d in (1, 2, 3):
                self.assertEqual(b.get(x, h - d, z), "minecraft:dirt")
            self.assertEqual(b.get(x, h - 4, z), "minecraft:stone")
            self.assertEqual(b.get(x, h + 1, z), "minecraft:air")
        self.assertGreater(len(set(ground.values())), 2)
        flat = nature.terrain(Build(), 0, 0, 4, 4, 64, 4, heightmap=lambda x, z: 70)
        self.assertEqual(set(flat.values()), {70})

    def test_path_follows_ground(self):
        b = Build()
        ground = nature.terrain(b, 0, 0, 19, 19, 64, 3, seed=2)
        nature.path(b, [(0, 10), (19, 10)], 3, ground=ground)
        for x in range(20):
            s = b.get(x, ground[(x, 10)], 10)
            self.assertIn(s.partition("[")[0], {"minecraft:dirt_path", "minecraft:coarse_dirt", "minecraft:gravel"})
        with self.assertRaises(ValueError):
            nature.path(Build(), [(0, 0), (5, 0)], 2)

    def test_pond_water_below_surface(self):
        b = Build()
        ground = nature.terrain(b, 0, 0, 29, 29, 64, 3, seed=7)
        original = dict(ground)
        nature.pond(b, 15, 15, 5, ground, depth=2, seed=1)
        water = [(p, s) for p, s in b if s.startswith("minecraft:water")]
        self.assertTrue(water)
        cells = {p for p, _ in water}
        for (x, y, z), _ in water:
            self.assertLessEqual(y, original[(x, z)])
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0)):
                n = (x + dx, y + dy, z + dz)
                self.assertTrue(n in cells or b.get(*n) != "minecraft:air", n)


if __name__ == "__main__":
    unittest.main()
