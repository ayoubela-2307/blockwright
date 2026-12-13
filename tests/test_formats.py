import os
import sys
import tempfile
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.formats import save, load, save_all
from mcbuild.formats.structure import save_structure
from mcbuild.nbt import write_nbt, read_nbt, Int, Short, IntArray, ByteArray

sys.path.insert(0, os.path.join(_paths.REPO, "examples", "gallery"))
from medieval_house import make_medieval_house  # noqa: E402

EXTS = (".schem", ".litematic", ".nbt")


def relative(build):
    lo, _ = build.bounds()
    return {(x - lo[0], y - lo[1], z - lo[2]): s
            for (x, y, z), s in build.blocks.items() if s != "minecraft:air"}


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def roundtrip(self, build, ext, **kw):
        path = os.path.join(self.tmp.name, "b" + ext)
        save(build, path, **kw)
        return load(path)

    def assertSameBlocks(self, a, b):
        self.assertEqual(relative(a), relative(b))

    def test_roundtrip_house(self):
        h = make_medieval_house()
        for ext in EXTS:
            with self.subTest(ext=ext):
                got = self.roundtrip(h, ext)
                # finalize may add states; compare block ids at every position
                want = {p: s.partition("[")[0] for p, s in relative(h).items()}
                have = {p: s.partition("[")[0] for p, s in relative(got).items()}
                self.assertEqual(have, want)

    def test_roundtrip_large_palette(self):
        b = Build()
        states = []
        for facing in ("north", "south", "east", "west"):
            for half in ("top", "bottom"):
                for shape in ("straight", "inner_left", "inner_right", "outer_left", "outer_right"):
                    for wood in ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry"):
                        states.append(f"minecraft:{wood}_stairs[facing={facing},half={half},shape={shape},waterlogged=false]")
        self.assertGreater(len(states), 300)
        for i, s in enumerate(states):
            b.blocks[(i % 20, 0, i // 20)] = s
        for ext in EXTS:
            with self.subTest(ext=ext):
                self.assertSameBlocks(self.roundtrip(b, ext, finalize=False), b)

    def test_roundtrip_negative_coords(self):
        b = Build()
        b.set(-20, 64, 1000, "stone")
        b.set(-18, 66, 1001, "dirt")
        for ext in EXTS:
            with self.subTest(ext=ext):
                got = self.roundtrip(b, ext)
                self.assertEqual(got.bounds()[0], (0, 0, 0))
                self.assertSameBlocks(got, b)

    def test_schem_v3_import(self):
        path = os.path.join(self.tmp.name, "v3.schem")
        write_nbt(path, {"Schematic": {
            "Version": Int(3), "DataVersion": Int(3955),
            "Width": Short(2), "Height": Short(1), "Length": Short(1),
            "Offset": IntArray([0, 0, 0]),
            "Blocks": {"Palette": {"minecraft:air": Int(0), "minecraft:stone": Int(1)},
                       "Data": ByteArray([0, 1])},
        }})
        got = load(path)
        self.assertEqual(got.get(1, 0, 0), "minecraft:stone")
        self.assertEqual(got.get(0, 0, 0), "minecraft:air")

    def test_structure_skip_air(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        b.set(2, 0, 0, "stone")
        path = os.path.join(self.tmp.name, "s.nbt")
        save_structure(b, path, include_air=False)
        _, root = read_nbt(path)
        self.assertEqual(len(root["blocks"]), 2)

    def test_unknown_ids_preserved(self):
        b = Build()
        b.set(0, 0, 0, "create:andesite_casing")
        for ext in EXTS:
            with self.subTest(ext=ext):
                self.assertEqual(self.roundtrip(b, ext).get(0, 0, 0), "create:andesite_casing")

    def test_data_version_written(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        path = os.path.join(self.tmp.name, "b.schem")
        save(b, path, version="1.21.1")
        _, root = read_nbt(path)
        self.assertEqual(root["DataVersion"], 3955)

    def test_save_all_writes_three(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        paths = save_all(b, os.path.join(self.tmp.name, "x"))
        self.assertEqual([os.path.splitext(p)[1] for p in paths], list(EXTS))
        self.assertTrue(all(os.path.exists(p) for p in paths))

    def test_bad_extension(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        with self.assertRaises(ValueError):
            save(b, os.path.join(self.tmp.name, "x.txt"))


if __name__ == "__main__":
    unittest.main()
