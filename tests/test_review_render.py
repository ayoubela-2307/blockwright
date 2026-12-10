import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.blockstate import parse_state
from mcbuild.connect import finalize, is_full
from mcbuild.render import render
from mcbuild.render.models import model_for
from mcbuild.render.raster import collect_faces
from mcbuild.render.textures import TextureChain

CHAIN = TextureChain()


class ReviewRenderTests(unittest.TestCase):
    def test_straight_wall_has_no_gap(self):
        boxes = model_for("minecraft:cobblestone_wall[north=low,south=low,east=none,west=none,up=false]", CHAIN)
        covered = set()
        for b in boxes:
            covered.update(range(int(b.frm[2]), int(b.to[2])))
        self.assertEqual(covered, set(range(16)))

    def test_translucent_inner_faces_culled(self):
        b = Build()
        b.fill(0, 0, 0, 0, 2, 0, "glass")
        jobs = collect_faces(finalize(b), "iso", CHAIN)
        ups = [j for j in jobs if j[4] == "up"]
        self.assertEqual(len(ups), 1)

    def test_horizontal_log_grain_rotated(self):
        x = model_for("minecraft:oak_log[axis=x]", CHAIN)[0]
        self.assertEqual({f for f, r in x.rot.items() if r}, {"north", "south", "up", "down"})
        z = model_for("minecraft:oak_log[axis=z]", CHAIN)[0]
        self.assertEqual({f for f, r in z.rot.items() if r}, {"east", "west"})
        self.assertFalse(any(model_for("minecraft:oak_log[axis=y]", CHAIN)[0].rot.values()))

    def test_full_blocks_with_tricky_names(self):
        for bid in ("snow_block", "sea_lantern", "red_mushroom_block", "mushroom_stem",
                    "tube_coral_block", "dried_kelp_block", "chain_command_block"):
            with self.subTest(bid=bid):
                self.assertTrue(is_full("minecraft:" + bid))
        for bid in ("snow", "lantern", "red_mushroom", "tube_coral", "kelp", "iron_chain"):
            with self.subTest(bid=bid):
                self.assertFalse(is_full("minecraft:" + bid))

    def test_fence_connects_to_sea_lantern(self):
        b = Build()
        b.set(0, 0, 0, "oak_fence")
        b.set(1, 0, 0, "sea_lantern")
        self.assertEqual(parse_state(finalize(b).get(0, 0, 0))[1]["east"], "true")

    def test_mangrove_roots_and_chorus_flower_are_cubes(self):
        for bid in ("mangrove_roots", "muddy_mangrove_roots", "chorus_flower"):
            with self.subTest(bid=bid):
                m = model_for("minecraft:" + bid, CHAIN)
                self.assertTrue(m is None or len(m) == 1)

    def test_open_gate_two_leaves(self):
        self.assertEqual(len(model_for("minecraft:oak_fence_gate[facing=north,open=true]", CHAIN)), 2)

    def test_scale_limit(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        with self.assertRaises(ValueError):
            render(b, "unused.png", scale=1000)


if __name__ == "__main__":
    unittest.main()
