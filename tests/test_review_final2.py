"""Regression tests for the final review of plan 2."""
import unittest

import _paths  # noqa: F401
from mcbuild import Build, Material
from mcbuild import elements, nature


class FinalReviewTests(unittest.TestCase):
    def test_path_width_exact(self):
        for width in (1, 2, 3, 4):
            b = Build()
            nature.path(b, [(0, 0), (10, 0)], width, spec="gravel", y=0)
            zs = {z for (x, y, z), _ in b if x == 5}
            self.assertEqual(len(zs), width, width)

    def test_shutters_accept_family_name(self):
        b = Build()
        b.fill(0, 0, 0, 10, 5, 0, "stone_bricks")
        elements.window(b, 5, 2, 0, "north", shutters="spruce")
        self.assertTrue(b.get(4, 2, -1).startswith("minecraft:spruce_trapdoor["))

    def test_window_needs_a_wall(self):
        with self.assertRaises(ValueError):
            elements.window(Build(), 0, 0, 0, "north")

    def test_leaves_do_not_overwrite_builds(self):
        b = Build()
        b.fill(-6, 0, -6, 6, 20, 6, "stone_bricks")
        b.fill(-1, 0, -1, 1, 20, 1, "air")              # a shaft for the trunk
        before = {p for p, s in b if s == "minecraft:stone_bricks"}
        nature.tree(b, 0, 0, 0, kind="oak", size="large", seed=1)
        nature.bush(b, 0, 0, 0, size=2, seed=1)
        nature.tree(b, 0, 0, 0, kind="spruce", size="medium", seed=1)
        after = {p for p, s in b if s == "minecraft:stone_bricks"}
        lost = before - after
        self.assertTrue(all(abs(x) <= 1 and abs(z) <= 1 for x, y, z in lost), lost)   # only the trunk column

    def test_bush_kind_validated(self):
        with self.assertRaises(ValueError):
            nature.bush(Build(), 0, 0, 0, kind="stone")

    def test_tree_height_zero_rejected(self):
        with self.assertRaises(ValueError):
            nature.tree(Build(), 0, 0, 0, height=0)

    def test_mangrove_roots_grounded(self):
        b = Build()
        nature.tree(b, 0, 0, 0, kind="mangrove", seed=1)
        roots = {p for p, s in b if "mangrove_roots" in s}                  # they arch, and all reach the ground
        todo = [p for p in roots if p[1] == 0]
        self.assertGreaterEqual(len(todo), 3)
        seen = set(todo)
        for x, y, z in todo:
            for n in ((x + i, y + j, z + k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)):
                if n in roots and n not in seen:
                    seen.add(n)
                    todo.append(n)
        self.assertEqual(seen, roots)

    def test_single_block_material_is_constant(self):
        m = Material(["stone"])
        self.assertEqual({m(x, 0, x * 3) for x in range(50)}, {"minecraft:stone"})


if __name__ == "__main__":
    unittest.main()
