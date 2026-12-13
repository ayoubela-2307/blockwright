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
    folder = os.path.join(REPO, "examples", "gallery")
    if folder not in sys.path:                       # for their shared _common.py
        sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, "examples", "gallery", name + ".py"))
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

    def test_hip_and_open_gable_not_floating(self):
        from mcbuild import roofs
        b = Build()
        b.fill(0, 0, 0, 9, 0, 7, "grass_block")
        b.walls(0, 1, 0, 9, 4, 7, Material(["spruce_planks", "oak_planks"]))
        roofs.hip(b, 0, 0, 9, 7, 5, "dark_oak")
        self.assertNotIn("floating", kinds(b))
        c = Build()
        c.fill(0, 0, 0, 11, 0, 11, "grass_block")
        c.walls(0, 1, 0, 11, 4, 11, Material(["spruce_planks", "oak_planks"]))
        roofs.gable(c, 0, 0, 11, 11, 5, "spruce")
        self.assertNotIn("floating", kinds(c))

    def test_inside_floors_are_not_roofs(self):
        b = Build()
        b.fill(0, 0, 0, 11, 0, 11, "grass_block")
        b.walls(0, 1, 0, 11, 9, 11, Material(["stone_bricks", "andesite"]))
        b.fill(1, 5, 1, 10, 5, 10, "spruce_planks")                 # upper floor
        b.fill(0, 10, 0, 11, 10, 11, Material(["stone_bricks", "andesite"]))
        self.assertNotIn("flat_roof", kinds(b))

    def test_real_blocks_are_known(self):
        b = Build()
        for i, s in enumerate(["chest[facing=north]", "oak_sign", "oak_wall_hanging_sign[facing=north]",
                               "red_banner", "skeleton_skull", "player_head", "shulker_box",
                               "blue_shulker_box", "decorated_pot", "fire", "pointed_dripstone",
                               "trial_spawner", "iron_chain[axis=y]", "ender_chest", "bell"]):
            b.set(i, 0, 0, s)
        self.assertEqual([i.message for i in lint(b) if i.kind == "unknown_block"], [])

    def test_former_names_are_understood(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 2, "stone")
        b.set(1, 1, 1, "chain[axis=y]")                     # renamed iron_chain in 1.21.9
        self.assertEqual(b.get(1, 1, 1), "minecraft:iron_chain[axis=y]")
        self.assertEqual([i.kind for i in lint(b)], [])

    def test_pack_makes_blocks_known(self):
        import os, tempfile, zipfile
        b = Build()
        b.fill(0, 0, 0, 2, 0, 2, "stone")
        b.set(1, 1, 1, "future_planks")
        self.assertIn("unknown_block", [i.kind for i in lint(b)])
        with tempfile.TemporaryDirectory() as d:
            pack = os.path.join(d, "p.zip")
            with zipfile.ZipFile(pack, "w") as z:
                z.writestr("assets/minecraft/textures/block/future_planks.png",
                           open(os.path.join(os.path.dirname(__file__), "..", "textures", "default", "assets",
                                             "minecraft", "textures", "block", "oak_planks.png"), "rb").read())
            self.assertEqual([i.kind for i in lint(b, pack=pack)], [])

    def test_built_walls_are_checked(self):
        for block in ("sandstone", "mud_bricks", "mossy_stone_bricks", "cut_red_sandstone", "end_stone_bricks"):
            b = Build()
            b.fill(0, 0, 0, 9, 0, 9, "grass_block")
            b.fill(0, 1, 0, 9, 7, 0, block)
            self.assertIn("flat_wall", kinds(b), block)

    def test_lint_speed(self):
        import time
        b = Build()
        b.hollow(0, 0, 0, 99, 59, 99, Material(["stone_bricks", "andesite"]))
        t = time.perf_counter()
        lint(b)
        self.assertLess(time.perf_counter() - t, 8.0)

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
        for name in ("medieval_house", "deepslate_tower", "giant_tree"):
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
