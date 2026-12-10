import unittest

import _paths  # noqa: F401
from mcbuild.render.models import model_for
from mcbuild.render.textures import TextureChain

CHAIN = TextureChain()


def faces(box):
    return set(box.faces.values())


class ModelTests(unittest.TestCase):
    def test_full_cube_textures(self):
        m = model_for("minecraft:stone", CHAIN)
        self.assertEqual(len(m), 1)
        self.assertEqual((m[0].frm, m[0].to), ((0, 0, 0), (16, 16, 16)))
        self.assertEqual(faces(m[0]), {"block/stone"})
        self.assertEqual(set(m[0].faces), {"up", "down", "north", "south", "east", "west"})

    def test_thin_posts(self):
        for state in ("iron_chain[axis=y]", "copper_chain[axis=y]", "lightning_rod[facing=up]"):
            m = model_for("minecraft:" + state, CHAIN)
            self.assertEqual(len(m), 1, state)
            (x0, _, z0), (x1, _, z1) = m[0].frm, m[0].to
            self.assertLessEqual(x1 - x0, 4, state)
            self.assertLessEqual(z1 - z0, 4, state)

    def test_dried_kelp_block(self):
        f = model_for("minecraft:dried_kelp_block", CHAIN)[0].faces
        self.assertEqual((f["up"], f["north"], f["down"]),
                         ("block/dried_kelp_top", "block/dried_kelp_side", "block/dried_kelp_bottom"))

    def test_banners(self):
        wall = model_for("minecraft:blue_wall_banner[facing=south]", CHAIN)
        self.assertEqual(wall[0].faces["south"], "block/blue_wool")
        self.assertEqual((wall[0].frm[2], wall[0].to[2]), (0, 2))      # hangs on the north wall
        stand = model_for("minecraft:red_banner[rotation=0]", CHAIN)
        self.assertEqual(len(stand), 2)                                # pole + cloth

    def test_potted_plants(self):
        for state in ("potted_poppy", "potted_azalea_bush", "potted_fern"):
            m = model_for("minecraft:" + state, CHAIN)
            self.assertEqual(len(m or []), 2, state)
            self.assertEqual(m[0].faces["north"], "block/flower_pot")

    def test_crops(self):
        for state, tex in (("wheat[age=7]", "block/wheat_stage7"), ("carrots[age=7]", "block/carrots_stage3"),
                           ("potatoes[age=4]", "block/potatoes_stage2"), ("beetroots[age=3]", "block/beetroots_stage3")):
            m = model_for("minecraft:" + state, CHAIN)
            self.assertEqual(m[0].faces["north"], tex, state)

    def test_magma_block(self):
        self.assertEqual(model_for("minecraft:magma_block", CHAIN)[0].faces["up"], "block/magma")

    def test_log_axis(self):
        up = model_for("minecraft:oak_log[axis=y]", CHAIN)[0].faces
        self.assertEqual((up["up"], up["north"]), ("block/oak_log_top", "block/oak_log"))
        side = model_for("minecraft:oak_log[axis=x]", CHAIN)[0].faces
        self.assertEqual((side["east"], side["up"]), ("block/oak_log_top", "block/oak_log"))

    def test_top_side_bottom(self):
        f = model_for("minecraft:sandstone", CHAIN)[0].faces
        self.assertEqual((f["up"], f["north"], f["down"]),
                         ("block/sandstone_top", "block/sandstone", "block/sandstone_bottom"))

    def test_front_face(self):
        f = model_for("minecraft:furnace[facing=south,lit=false]", CHAIN)[0].faces
        self.assertEqual((f["south"], f["north"], f["up"]),
                         ("block/furnace_front", "block/furnace_side", "block/furnace_top"))

    def test_stairs_material(self):
        m = model_for("minecraft:oak_stairs[facing=north,half=bottom,shape=straight]", CHAIN)
        self.assertEqual(len(m), 2)
        self.assertEqual(set().union(*(faces(b) for b in m)), {"block/oak_planks"})
        upper = [b for b in m if b.frm[1] == 8][0]
        self.assertEqual((upper.frm[2], upper.to[2]), (0, 8))

    def test_stairs_material_names(self):
        for state, tex in (("stone_brick_stairs", "block/stone_bricks"),
                           ("brick_slab[type=bottom]", "block/bricks"),
                           ("cobblestone_wall", "block/cobblestone"),
                           ("spruce_fence", "block/spruce_planks"),
                           ("deepslate_tile_stairs[facing=east]", "block/deepslate_tiles")):
            with self.subTest(state=state):
                self.assertIn(tex, faces(model_for("minecraft:" + state, CHAIN)[0]))

    def test_slab_top(self):
        m = model_for("minecraft:oak_slab[type=top]", CHAIN)
        self.assertEqual((m[0].frm[1], m[0].to[1]), (8, 16))

    def test_pane_arms(self):
        m = model_for("minecraft:glass_pane[east=true,north=false,south=false,west=false]", CHAIN)
        self.assertEqual(len(m), 2)
        self.assertEqual(max(b.to[0] for b in m), 16)
        self.assertIn("block/glass", faces(m[0]))

    def test_door_halves(self):
        low = model_for("minecraft:oak_door[facing=east,half=lower,hinge=left,open=false]", CHAIN)
        self.assertIn("block/oak_door_bottom", faces(low[0]))
        self.assertEqual((low[0].frm[0], low[0].to[0]), (0, 3))

    def test_leaves_tinted_when_grey(self):
        m = model_for("minecraft:oak_leaves", CHAIN)[0]
        self.assertIsNotNone(m.tint)
        self.assertIsNone(model_for("minecraft:stone", CHAIN)[0].tint)

    def test_cross_plant(self):
        m = model_for("minecraft:poppy", CHAIN)
        self.assertEqual(len(m), 2)
        self.assertIn("block/poppy", faces(m[0]))

    def test_unknown_block_fallback(self):
        self.assertIsNone(model_for("minecraft:stonee", CHAIN))
        self.assertEqual(len(CHAIN.color_for_block("minecraft:stonee")), 3)
        self.assertIsNone(model_for("create:andesite_casing", CHAIN))

    def test_air_has_no_model(self):
        self.assertEqual(model_for("minecraft:air", CHAIN), [])


if __name__ == "__main__":
    unittest.main()
