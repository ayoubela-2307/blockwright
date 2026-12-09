import collections
import os
import subprocess
import sys
import unittest

import _paths  # noqa: F401
from mcbuild import Build, Material
from mcbuild.material import resolve
from mcbuild.noise import fbm2, hash01, value_noise3


def share(b, bid):
    c = collections.Counter(s for _, s in b)
    return c["minecraft:" + bid] / sum(c.values())


class NoiseMaterialTests(unittest.TestCase):
    def test_hash01_range_and_repeatable(self):
        vals = [hash01(x, y, z, 7) for x in range(10) for y in range(10) for z in range(10)]
        self.assertTrue(all(0 <= v < 1 for v in vals))
        self.assertEqual(hash01(1, 2, 3), hash01(1, 2, 3))
        self.assertNotEqual(hash01(1, 2, 3), hash01(1, 2, 4))
        self.assertAlmostEqual(hash01(1, 2, 3), PINNED, places=12)
        self.assertGreater(len(set(round(v, 3) for v in vals)), 500)

    def test_value_noise_continuous(self):
        for i in range(200):
            x = i / 10
            self.assertLess(abs(value_noise3(x, 0, 0, 8) - value_noise3(x + 0.01, 0, 0, 8)), 0.01)
            self.assertTrue(0 <= value_noise3(x, 1.5, 2.5, 8) < 1)

    def test_fbm2_range(self):
        vals = [fbm2(x, z, 16, seed=3) for x in range(40) for z in range(40)]
        self.assertTrue(all(0 <= v < 1 for v in vals))
        self.assertGreater(max(vals) - min(vals), 0.3)

    def test_material_weights(self):
        b = Build()
        b.fill(0, 0, 0, 39, 0, 39, Material([("stone", 3), ("andesite", 1)]))
        self.assertTrue(0.6 <= share(b, "stone") <= 0.9)
        self.assertTrue(0.1 <= share(b, "andesite") <= 0.4)
        self.assertEqual({s for _, s in b}, {"minecraft:stone", "minecraft:andesite"})

    def test_material_gradient(self):
        m = Material(["stone_bricks"], gradient=(0, 10, ["mossy_stone_bricks"]))
        bottom, top = Build(), Build()
        bottom.fill(0, 0, 0, 19, 0, 19, m)
        top.fill(0, 10, 0, 19, 10, 19, m)
        self.assertGreaterEqual(share(bottom, "mossy_stone_bricks"), 0.8)
        self.assertLessEqual(share(top, "mossy_stone_bricks"), 0.1)

    def test_material_deterministic_across_processes(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]);"
                "from mcbuild import Build, Material;"
                "b = Build(); b.fill(0,0,0,9,0,9, Material(['stone','dirt','gravel'], seed=5));"
                "print([b.get(x,0,z) for x in range(10) for z in range(10)])")
        outs = []
        for seed in ("1", "2"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            r = subprocess.run([sys.executable, "-c", code, _paths.SCRIPTS], capture_output=True,
                               text=True, env=env, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            outs.append(r.stdout)
        self.assertEqual(outs[0], outs[1])

    def test_fill_accepts_material_and_callable(self):
        b = Build()
        b.fill(0, 0, 0, 4, 0, 4, Material(["stone", "dirt"]))
        self.assertEqual(len(list(b)), 25)
        self.assertTrue({s for _, s in b} <= {"minecraft:stone", "minecraft:dirt"})
        c = Build()
        c.fill(0, 0, 0, 3, 0, 0, lambda x, y, z: "gold_block" if x == 0 else "stone")
        self.assertEqual(c.get(0, 0, 0), "minecraft:gold_block")
        self.assertEqual(c.get(1, 0, 0), "minecraft:stone")
        c.set(9, 9, 9, Material(["dirt"]))
        self.assertEqual(c.get(9, 9, 9), "minecraft:dirt")

    def test_resolve_rejects_bad_spec(self):
        with self.assertRaises(TypeError):
            resolve(42)
        self.assertEqual(resolve("stone")(0, 0, 0), "minecraft:stone")


PINNED = 0.6296083391644061  # value of hash01(1, 2, 3), pinned

if __name__ == "__main__":
    unittest.main()
