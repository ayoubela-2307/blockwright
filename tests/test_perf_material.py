import hashlib
import os
import time
import unittest
from unittest import mock

import _paths  # noqa: F401
from mcbuild import Build, Material
from mcbuild import material as material_mod

GOLDEN = [
    (dict(blocks=[("stone", 3), ("andesite", 1)], seed=4,
          gradient=(0, 10, ["mossy_cobblestone", "cobblestone"])),
     "406252364860c531fc6ed36c653bc3e0fddefc09d3c521d54b3a9ce95709a31e"),
    (dict(blocks=[("stone", 3), ("andesite", 1)], scale=1.5, seed=9),
     "70a12d942692e6f2fae31cefcbb4e9d571a43980d22b87a2e68a748888b99edc"),
]


class MaterialPerfTests(unittest.TestCase):
    def test_material_output_unchanged(self):
        for kwargs, digest in GOLDEN:
            m = Material(**kwargs)
            s = "|".join(m(x, y, z) for x in range(-10, 10) for y in range(0, 20) for z in range(-10, 10))
            self.assertEqual(hashlib.sha256(s.encode()).hexdigest(), digest)

    def test_single_block_material_skips_noise(self):
        m = Material(["stone"])
        with mock.patch.object(material_mod, "value_noise3", side_effect=AssertionError("noise called")):
            self.assertEqual(m(1, 2, 3), "minecraft:stone")

    @unittest.skipUnless(os.environ.get("MCBUILD_PERF") == "1", "set MCBUILD_PERF=1 to run")
    def test_material_fill_speed(self):
        b = Build()
        t = time.perf_counter()
        b.fill(0, 0, 0, 49, 49, 49, Material(["stone", "andesite"]))
        self.assertLess(time.perf_counter() - t, 1.2)


if __name__ == "__main__":
    unittest.main()
