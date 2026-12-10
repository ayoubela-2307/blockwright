import os
import tempfile
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.connect import finalize
from mcbuild.formats import load, save
from mcbuild.versions import for_version, upgrade_state


class RenameTests(unittest.TestCase):
    def test_old_versions_get_old_ids(self):
        b = Build()
        b.set(0, 0, 0, "iron_chain[axis=y]")
        b.set(1, 0, 0, "short_grass")
        old = for_version(b, "1.20.1")
        self.assertEqual(old.get(0, 0, 0), "minecraft:chain[axis=y]")
        self.assertEqual(old.get(1, 0, 0), "minecraft:grass")
        mid = for_version(b, "1.21.8")
        self.assertEqual(mid.get(0, 0, 0), "minecraft:chain[axis=y]")
        self.assertEqual(mid.get(1, 0, 0), "minecraft:short_grass")
        b.set(2, 0, 0, "weathered_copper_chain[axis=x]")
        self.assertEqual(for_version(b, "1.21.4").get(2, 0, 0), "minecraft:chain[axis=x]")
        self.assertEqual(for_version(b, None).get(0, 0, 0), "minecraft:iron_chain[axis=y]")

    def test_saved_and_loaded_back(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 0, "stone")
        b.set(1, 1, 0, "iron_chain[axis=y]")
        with tempfile.TemporaryDirectory() as d:
            for ext in ("schem", "litematic", "nbt"):
                p = os.path.join(d, "x." + ext)
                save(b, p, version="1.20.4")
                with open(p, "rb") as f:
                    pass
                back = load(p)
                self.assertIn("minecraft:iron_chain[axis=y]", {s for _, s in back}, ext)

    def test_upgrade(self):
        self.assertEqual(upgrade_state("minecraft:chain[axis=x]"), "minecraft:iron_chain[axis=x]")
        self.assertEqual(upgrade_state("minecraft:grass"), "minecraft:short_grass")
        self.assertEqual(upgrade_state("minecraft:grass_block"), "minecraft:grass_block")

    def test_thin_blocks_do_not_connect(self):
        for other in ("iron_chain[axis=y]", "chain[axis=y]", "wheat[age=7]", "carrots[age=3]",
                      "potatoes[age=7]", "beetroots[age=3]", "sweet_berry_bush[age=2]"):
            b = Build()
            b.set(0, 0, 0, "oak_fence")
            b.set(1, 0, 0, other)
            self.assertIn("east=false", finalize(b).get(0, 0, 0), other)


if __name__ == "__main__":
    unittest.main()
