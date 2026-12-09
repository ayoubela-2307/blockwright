"""Regression tests for the mid-plan review of the builder toolkit."""
import unittest

import _paths  # noqa: F401
from mcbuild import Build, Material
from mcbuild import elements, roofs, shapes
from mcbuild.connect import finalize


class ReviewFixTests(unittest.TestCase):
    def test_cone_roof_tip_on_even_tower(self):
        b = Build()
        roofs.cone_roof(b, 0.5, 0.5, 0, 3, "oak_planks", overhang=0, tip="lightning_rod")
        rod = [p for p, s in b if "lightning_rod" in s]
        self.assertEqual(len(rod), 1)
        x, y, z = rod[0]
        self.assertNotEqual(b.get(x, y - 1, z), "minecraft:air")

    def test_cone_shape_no_gap_on_even_centre(self):
        b = Build()
        shapes.cone(b, 0.5, 0.5, 0, 6, 3, "stone")
        ys = sorted({y for (x, y, z), _ in b})
        self.assertEqual(ys, list(range(ys[0], ys[-1] + 1)))

    def test_recess_in_thin_wall_stays_in_wall(self):
        b = Build()
        b.fill(0, 0, 0, 10, 5, 0, "stone_bricks")
        elements.window(b, 5, 2, 0, "north", recess=1)
        self.assertEqual(b.get(5, 2, 0).partition("[")[0], "minecraft:glass_pane")
        self.assertEqual(b.get(5, 2, 1), "minecraft:air")

    def test_recess_in_thick_wall(self):
        b = Build()
        b.fill(0, 0, 0, 10, 5, 1, "stone_bricks")
        elements.window(b, 5, 2, 0, "north", recess=1)
        self.assertEqual(b.get(5, 2, 0), "minecraft:air")
        self.assertEqual(b.get(5, 2, 1).partition("[")[0], "minecraft:glass_pane")

    def test_window_width_zero(self):
        with self.assertRaises(ValueError):
            elements.window(Build(), 0, 0, 0, "north", width=0, shutters="oak_trapdoor")

    def test_material_weights_at_scale_1(self):
        m = Material([("stone", 9), ("andesite", 1)], scale=1.0)
        n = sum(m(x, y, z) == "minecraft:andesite" for x in range(40) for y in range(10) for z in range(40))
        self.assertAlmostEqual(n / 16000, 0.10, delta=0.02)

    def test_material_seeds_independent(self):
        a = Material(["stone", "andesite"], seed=0, gradient=(0, 10, ["moss_block", "dirt"]))
        b = Material(["stone", "andesite"], seed=7)
        same = sum(a._value(x, 3, z, 7) == b._value(x, 3, z, 0) for x in range(30) for z in range(30))
        self.assertLess(same, 50)

    def test_prism_inclusive(self):
        b = Build()
        shapes.prism(b, [(0, 0), (4, 0), (4, 4), (0, 4)], 0, 0, "stone")
        self.assertEqual(len(list(b)), 25)
        t = Build()
        shapes.prism(t, [(0, 0), (4, 0), (0, 4)], 0, 0, "stone")
        c = {(x, z) for (x, y, z), _ in t}
        self.assertTrue({(0, 0), (4, 0), (0, 4)} <= c)
        self.assertEqual({(z, x) for x, z in c}, c)            # symmetric triangle stays symmetric

    def test_hip_even_short_side_slab_ridge(self):
        b = Build()
        roofs.hip(b, 0, 0, 9, 3, 0, "oak", overhang=0)      # 10 x 4: rows meet with no gap
        top = max(y for (x, y, z), _ in b)
        top_states = [s for (x, y, z), s in b if y == top]
        self.assertEqual(len(top_states), 8 * 2)
        self.assertTrue(all("_slab" in s for s in top_states))

    def test_campfire_has_model(self):
        from mcbuild.render.models import model_for
        from mcbuild.render.textures import TextureChain
        for fire in ("campfire", "soul_campfire"):
            m = model_for(f"minecraft:{fire}[facing=north,lit=true,signal_fire=true,waterlogged=false]",
                          TextureChain())
            self.assertIsNotNone(m, fire)
            self.assertLessEqual(max(bx.to[1] for bx in m), 8)

    def test_mansard_rejects_unknown_top(self):
        with self.assertRaises(ValueError):
            roofs.mansard(Build(), 0, 0, 6, 6, 0, "stone_brick", top="dome")


if __name__ == "__main__":
    unittest.main()
