import contextlib
import io
import os
import struct
import tempfile
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild import finish as _finish


def finish(*a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return _finish(*a, **k)


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


class WorkflowTests(unittest.TestCase):
    def test_finish_outputs(self):
        b = Build("hut")
        b.fill(0, 0, 0, 6, 0, 6, "cobblestone")
        b.walls(0, 1, 0, 6, 3, 6, "oak_planks")
        with tempfile.TemporaryDirectory() as d:
            r = finish(b, os.path.join(d, "hut"))
            self.assertEqual(set(r), {"files", "images", "issues", "notes", "size", "blocks"})
            self.assertEqual(sorted(os.path.splitext(f)[1] for f in r["files"]), [".litematic", ".nbt", ".schem"])
            self.assertEqual(len(r["images"]), 2)
            for f in r["files"] + r["images"]:
                self.assertTrue(os.path.isfile(f), f)
            self.assertIsInstance(r["issues"], list)
            self.assertEqual(r["size"], (7, 4, 7))

    def test_finish_large_build(self):
        b = Build("wall")
        b.fill(0, 0, 0, 59, 4, 4, "stone_bricks")
        with tempfile.TemporaryDirectory() as d:
            r = finish(b, os.path.join(d, "wall"))
            exts = sorted(os.path.splitext(f)[1] for f in r["files"])
            self.assertEqual(exts, [".litematic", ".schem"])
            self.assertTrue(any("48" in n for n in r["notes"]))
            for img in r["images"]:
                self.assertLessEqual(png_size(img)[0], 1100)

    def test_finish_cut_and_views(self):
        b = Build("box")
        b.hollow(0, 0, 0, 4, 4, 4, "stone")
        with tempfile.TemporaryDirectory() as d:
            r = finish(b, os.path.join(d, "box"), views=("sw",), cut="y:2", scale=4)
            self.assertEqual(len(r["images"]), 1)


    def test_finish_checks_views_first(self):
        b = Build("box")
        b.fill(0, 0, 0, 2, 2, 2, "stone")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "nee"):
                finish(b, os.path.join(d, "box"), views=("sw", "nee"))
            self.assertEqual(os.listdir(d), [])
            r = finish(b, os.path.join(d, "box"), views="top", scale=2)
            self.assertEqual(len(r["images"]), 1)


if __name__ == "__main__":
    unittest.main()
