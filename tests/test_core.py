import unittest

import _paths  # noqa: F401
from mcbuild.blockstate import normalize, parse_state, format_state
from mcbuild.build import Build
from mcbuild.versions import VERSIONS, DEFAULT_VERSION, data_version


class CoreTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize("oak_stairs[half=bottom,facing=north]"),
                         "minecraft:oak_stairs[facing=north,half=bottom]")
        self.assertEqual(normalize("create:casing"), "create:casing")

    def test_parse_format_roundtrip(self):
        name, props = parse_state("minecraft:oak_log[axis=x]")
        self.assertEqual((name, props), ("minecraft:oak_log", {"axis": "x"}))
        self.assertEqual(format_state(name, props), "minecraft:oak_log[axis=x]")
        self.assertEqual(format_state("minecraft:stone", {}), "minecraft:stone")

    def test_fill_and_bounds(self):
        b = Build()
        b.fill(-2, 0, 0, 1, 2, 0, "stone")
        self.assertEqual(b.bounds(), ((-2, 0, 0), (4, 3, 1)))

    def test_palette_air_first(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        self.assertEqual(b.palette()[0], "minecraft:air")
        self.assertIn("minecraft:stone", b.palette())

    def test_empty_build_raises(self):
        with self.assertRaisesRegex(ValueError, "build is empty"):
            Build().bounds()

    def test_iter_skips_air_and_paste(self):
        a = Build()
        a.set(0, 0, 0, "stone")
        a.set(1, 0, 0, "air")
        self.assertEqual(list(a), [((0, 0, 0), "minecraft:stone")])
        b = Build()
        b.paste(a, 5, 1, 0)
        self.assertEqual(b.get(5, 1, 0), "minecraft:stone")
        c = a.copy()
        c.set(0, 0, 0, "dirt")
        self.assertEqual(a.get(0, 0, 0), "minecraft:stone")

    def test_data_version(self):
        self.assertEqual(data_version(None), VERSIONS[DEFAULT_VERSION])
        self.assertEqual(data_version("1.21.1"), 3955)
        with self.assertRaises(ValueError):
            data_version("9.99")


if __name__ == "__main__":
    unittest.main()
