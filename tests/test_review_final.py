import os
import subprocess
import sys
import tempfile
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.connect import finalize
from mcbuild.formats import load, save
from mcbuild.render import render
from mcbuild.render.png import read_png


class FinalReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def test_all_air_build_is_empty(self):
        b = Build()
        b.set(0, 0, 0, "air")
        with self.assertRaisesRegex(ValueError, "build is empty"):
            b.bounds()
        with self.assertRaisesRegex(ValueError, "build is empty"):
            save(b, self.path("a.schem"))
        with self.assertRaisesRegex(ValueError, "build is empty"):
            render(b, self.path("a.png"))

    def test_air_outside_solid_blocks_ignored(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        b.clear(-10, 0, -10, 10, 0, 10)
        b.set(0, 0, 0, "stone")
        self.assertEqual(b.bounds(), ((0, 0, 0), (1, 1, 1)))
        for ext in (".schem", ".litematic", ".nbt"):
            with self.subTest(ext=ext):
                save(b, self.path("b" + ext))
                got = load(self.path("b" + ext))
                self.assertEqual(got.bounds(), ((0, 0, 0), (1, 1, 1)))
        p = render(b, self.path("b.png"), view="top", scale=8)
        with open(p, "rb") as f:
            w, h, _ = read_png(f.read())
        self.assertEqual((w, h), (8, 8))

    def test_air_inside_bounds_kept_for_clearing(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 0, "stone")
        b.set(1, 0, 0, "air")
        save(b, self.path("c.nbt"))
        from mcbuild.nbt import read_nbt
        _, root = read_nbt(self.path("c.nbt"))
        self.assertEqual(len(root["blocks"]), 3)

    def test_convert_keeps_states(self):
        b = Build()
        b.set(0, 0, 0, "oak_door[facing=east,half=lower,hinge=left,open=false]")
        b.set(1, 0, 0, "oak_stairs[facing=north,half=bottom,shape=outer_left]")
        src = self.path("d.schem")
        save(b, src, finalize=False)
        out = self.path("d.litematic")
        cli = [sys.executable, os.path.join(_paths.SCRIPTS, "mcbuild"), "convert", src, out]
        r = subprocess.run(cli, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(load(out).blocks, load(src).blocks)

    def test_finalize_leaves_modded_blocks_alone(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 0, "mymod:fancy_stairs")
        b.set(0, 0, 1, "mymod:glass_pane")
        f = finalize(b)
        self.assertEqual(f.get(1, 0, 0), "mymod:fancy_stairs")
        self.assertEqual(f.get(0, 0, 1), "mymod:glass_pane")


if __name__ == "__main__":
    unittest.main()
