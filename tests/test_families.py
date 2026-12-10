import unittest

import _paths  # noqa: F401
from mcbuild.families import VARIANTS, all_families, family
from mcbuild.render.models import model_for
from mcbuild.render.textures import TextureChain

# Ids the bundled pack (Pixel Perfection Fidelity, MC <= 1.21.11) cannot draw.
# Woods newer than the bundled pack (Fidelity covers up to 1.21.11).
MISSING_IN_DEFAULT_PACK = {"minecraft:poplar_" + v for v in (
    "planks", "stairs", "slab", "fence", "fence_gate", "door", "trapdoor", "button",
    "pressure_plate", "log", "wood")} | {"minecraft:stripped_poplar_log"}


class FamilyTests(unittest.TestCase):
    def test_poplar_family(self):
        f = family("poplar")
        self.assertEqual((f.stairs, f.log, f.wood), ("minecraft:poplar_stairs", "minecraft:poplar_log",
                                                     "minecraft:poplar_wood"))

    def test_wood_family(self):
        f = family("spruce")
        self.assertEqual(f.stairs, "minecraft:spruce_stairs")
        self.assertEqual(f.planks, "minecraft:spruce_planks")
        self.assertEqual(f.block, "minecraft:spruce_planks")
        self.assertEqual(f.log, "minecraft:spruce_log")
        self.assertEqual(f.stripped_log, "minecraft:stripped_spruce_log")
        self.assertEqual(f.door, "minecraft:spruce_door")
        self.assertEqual(family("crimson").log, "minecraft:crimson_stem")
        self.assertEqual(family("crimson").wood, "minecraft:crimson_hyphae")
        self.assertEqual(family("oak_planks").stairs, "minecraft:oak_stairs")

    def test_stone_families(self):
        self.assertEqual(family("stone_brick").block, "minecraft:stone_bricks")
        self.assertEqual(family("stone_bricks").wall, "minecraft:stone_brick_wall")
        self.assertIsNone(family("smooth_stone").stairs)
        self.assertEqual(family("smooth_stone").slab, "minecraft:smooth_stone_slab")
        self.assertEqual(family("deepslate_tile").stairs, "minecraft:deepslate_tile_stairs")
        self.assertEqual(family("cobblestone").wall, "minecraft:cobblestone_wall")
        self.assertEqual(family("purpur").block, "minecraft:purpur_block")
        self.assertEqual(family("nether_brick").fence, "minecraft:nether_brick_fence")
        self.assertEqual(family("waxed_weathered_cut_copper").stairs,
                         "minecraft:waxed_weathered_cut_copper_stairs")

    def test_missing_variant_raises(self):
        with self.assertRaisesRegex(ValueError, "stairs"):
            family("smooth_stone").get("stairs")
        with self.assertRaises(ValueError):
            family("glass")
        self.assertEqual(family("cobblestone").get("slab"), "minecraft:cobblestone_slab")
        with self.assertRaises(ValueError):
            family("oak").get("chimney")

    def test_unknown_family_suggests(self):
        with self.assertRaisesRegex(ValueError, "spruce"):
            family("spruse")

    def test_all_ids_render(self):
        chain = TextureChain()
        missing = []
        for f in all_families():
            for v in VARIANTS:
                bid = getattr(f, v)
                if bid and bid not in MISSING_IN_DEFAULT_PACK and model_for(bid, chain) is None:
                    missing.append(bid)
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
