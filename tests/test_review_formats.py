import gzip
import os
import tempfile
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.formats import load, save
from mcbuild.nbt import ByteArray, Int, IntArray, Short, read_nbt, write_nbt


class ReviewFormatTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_modified_utf8_strings(self):
        path = os.path.join(self.tmp.name, "u.nbt")
        name = "maison \U0001F3E0\x00fin"
        write_nbt(path, {"Name": name})
        with gzip.open(path) as f:
            raw = f.read()
        self.assertNotIn(b"\xf0", raw)             # no 4-byte UTF-8 sequences
        self.assertIn(b"\xc0\x80", raw)            # NUL encoded as C0 80
        self.assertEqual(read_nbt(path)[1]["Name"], name)

    def test_schem_dimension_unsigned(self):
        b = Build()
        b.fill(0, 0, 0, 39999, 0, 0, "stone")
        path = os.path.join(self.tmp.name, "wide.schem")
        save(b, path, finalize=False)
        self.assertEqual(load(path).bounds()[1], (40000, 1, 1))

    def test_schem_v3_without_blocks(self):
        path = os.path.join(self.tmp.name, "v3.schem")
        write_nbt(path, {"Schematic": {"Version": Int(3), "DataVersion": Int(3955),
                                       "Width": Short(1), "Height": Short(1), "Length": Short(1),
                                       "Offset": IntArray([0, 0, 0])}})
        self.assertEqual(load(path).blocks, {})

    def test_schem_truncated_data(self):
        path = os.path.join(self.tmp.name, "bad.schem")
        write_nbt(path, {"Version": Int(2), "DataVersion": Int(3955),
                         "Width": Short(2), "Height": Short(1), "Length": Short(1),
                         "Palette": {"minecraft:air": Int(0)},
                         "BlockData": ByteArray([-128])}, "Schematic")
        with self.assertRaisesRegex(ValueError, "truncated"):
            load(path)


if __name__ == "__main__":
    unittest.main()
