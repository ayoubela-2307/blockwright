import os
import subprocess
import sys
import tempfile
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.formats import load, save

CLI = [sys.executable, os.path.join(_paths.SCRIPTS, "mcbuild")]


def run(*args):
    return subprocess.run(CLI + list(args), capture_output=True, text=True, timeout=300)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        b = Build("hut")
        b.hollow(0, 0, 0, 4, 3, 4, "oak_planks")
        b.set(2, 1, 0, "glass_pane")
        self.schem = os.path.join(self.tmp.name, "hut.schem")
        save(b, self.schem)

    def tearDown(self):
        self.tmp.cleanup()

    def test_info(self):
        r = run("info", self.schem)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("minecraft:oak_planks", r.stdout)
        self.assertIn("5 x 4 x 5", r.stdout)

    def test_info_counts_the_names_the_file_was_written_with(self):
        b = Build("lamp")
        b.set(0, 0, 0, "iron_chain[axis=y]")                # called chain before 1.21.9
        for ext in (".schem", ".litematic", ".nbt"):
            for version, least in ((None, "1.21.9"), ("1.21.1", "1.20.1")):
                path = os.path.join(self.tmp.name, "lamp" + ext)
                save(b, path, version=version)
                r = run("info", path)
                self.assertIn(f"needs Minecraft {least} or later", r.stdout, (ext, version))

    def test_convert(self):
        out = os.path.join(self.tmp.name, "hut.litematic")
        r = run("convert", self.schem, out, "--version", "1.21.1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(load(out).blocks, load(self.schem).blocks)

    def test_render(self):
        r = run("render", self.schem, "--views", "sw,top", "--out", self.tmp.name)
        self.assertEqual(r.returncode, 0, r.stderr)
        paths = r.stdout.split()
        self.assertEqual([os.path.basename(p) for p in paths], ["hut_sw.png", "hut_top.png"])
        self.assertTrue(all(os.path.exists(p) for p in paths))

    def test_render_cut(self):
        r = run("render", self.schem, "--views", "top", "--cut", "y:1", "--out", self.tmp.name)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_missing_file(self):
        r = run("info", os.path.join(self.tmp.name, "nope.schem"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("error:", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_bad_cut(self):
        r = run("render", self.schem, "--cut", "q:1")
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
