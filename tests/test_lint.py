import importlib.util
import os
import struct
import subprocess
import sys
import tempfile
import unittest

from _paths import REPO, SCRIPTS
from mcbuild import Build, Material, elements, nature
from mcbuild.formats import save
from mcbuild.lint import Issue, lint


def kinds(build):
    return [i.kind for i in lint(build)]


def example(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, "examples", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, "make_" + name)()


class LintTests(unittest.TestCase):
    def test_lint_flat_wall(self):
        b = Build()
        b.fill(0, 0, 0, 8, 0, 8, "grass_block")
        b.hollow(0, 1, 0, 8, 5, 8, "stone_bricks")
        self.assertIn("flat_wall", kinds(b))
        c = Build()
        c.fill(0, 0, 0, 8, 0, 8, "grass_block")
        c.hollow(0, 1, 0, 8, 5, 8, Material(["stone_bricks", "cracked_stone_bricks", "andesite"]))
        self.assertNotIn("flat_wall", kinds(c))

    def test_dominant_material_with_variation_is_fine(self):
        b = Build()
        b.fill(0, 0, 0, 8, 0, 8, "grass_block")
        b.hollow(0, 1, 0, 8, 8, 8, Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)]))
        self.assertNotIn("flat_wall", kinds(b))

    def test_cone_roof_connected(self):
        from mcbuild import roofs, shapes
        for rise in (1, 2, 3):
            b = Build()
            shapes.cylinder(b, 0, 0, 0, 6, 4, Material(["stone_bricks", "andesite"]), hollow=True)
            roofs.cone_roof(b, 0, 0, 7, 4, "spruce_planks", overhang=1, rise=rise, tip="lightning_rod")
            self.assertNotIn("floating", kinds(b), rise)

    def test_lint_flat_roof(self):
        b = Build()
        b.fill(0, 0, 0, 9, 0, 9, "grass_block")
        for x, z in ((0, 0), (9, 0), (0, 9), (9, 9)):
            b.fill(x, 1, z, x, 4, z, "oak_log")
        b.fill(0, 5, 0, 9, 5, 9, "oak_planks")
        self.assertIn("flat_roof", kinds(b))

    def test_lint_floating(self):
        b = Build()
        b.fill(0, 0, 0, 5, 0, 5, "stone")
        b.set(2, 10, 2, "oak_planks")
        issues = [i for i in lint(b) if i.kind == "floating"]
        self.assertEqual(len(issues), 1)
        self.assertIn("1 block", issues[0].message)
        self.assertEqual(issues[0].where, (2, 10, 2))

    def test_lint_floating_ignores_attached(self):
        b = Build()
        b.fill(0, 0, 0, 12, 0, 12, "grass_block")
        b.fill(0, 1, 0, 0, 4, 0, "oak_log")
        elements.beam(b, (0, 5, 0), (4, 5, 0), "oak")
        b.set(3, 4, 0, "lantern[hanging=true]")
        nature.tree(b, 8, 1, 8, kind="oak", seed=1)
        b.fill(0, 1, 6, 4, 3, 6, "stone_bricks")
        elements.door(b, 2, 1, 6, "north")
        self.assertNotIn("floating", kinds(b))

    def test_lint_unknown_block(self):
        b = Build()
        b.set(0, 0, 0, "minecraft:stone_brikcs")
        b.set(1, 0, 0, "mymod:thing")
        issues = [i for i in lint(b) if i.kind == "unknown_block"]
        self.assertEqual(len(issues), 1)
        self.assertIn("stone_brikcs", issues[0].message)

    def test_issue_type(self):
        self.assertEqual(Issue._fields, ("kind", "message", "where"))

    def test_examples_lint_clean(self):
        for name in ("cottage", "tower", "grove"):
            with self.subTest(example=name):
                bad = [i for i in lint(example(name)) if i.kind in ("flat_wall", "floating", "unknown_block")]
                self.assertEqual(bad, [])

    def test_cli_lint(self):
        b = Build()
        b.fill(0, 0, 0, 3, 0, 3, "stone")
        b.set(1, 1, 1, "minecraft:stone_brikcs")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.schem")
            save(b, path, finalize=False)
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "mcbuild"), "lint", path],
                               capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("unknown_block", r.stdout)


if __name__ == "__main__":
    unittest.main()
