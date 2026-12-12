"""Techniques learnt from studying professional builds: ordered gradients that never skip a
shade, slender flared spires, corbelled tower heads, rock where the ground is steep,
planting in drifts."""
import unittest

import _paths  # noqa: F401
from mcbuild import Build, elements, nature, paint, roofs, shapes
from mcbuild.lint import lint

STONES = ["calcite", "diorite", "andesite", "stone", "cobblestone"]


def short(s):
    return s.partition("[")[0].replace("minecraft:", "")


class PaintTests(unittest.TestCase):
    def wall(self):
        b = Build()
        b.fill(0, 0, 0, 23, 11, 1, "white_wool")
        elements.window(b, 12, 7, 0, "north", width=2)
        return b

    def test_order_sorts_light_to_dark(self):
        self.assertEqual(paint.order(["blackstone", "calcite", "stone"]),
                         ["calcite", "stone", "blackstone"])
        self.assertGreater(paint.shade("calcite"), paint.shade("deepslate_bricks"))

    def test_shade_reads_the_texture(self):
        from mcbuild.render.textures import TextureChain
        r, g, bl = TextureChain().get("block/calcite").average()[:3]
        self.assertAlmostEqual(paint.shade("calcite"), 0.299 * r + 0.587 * g + 0.114 * bl, places=3)

    def test_jumps_finds_colours_that_clash(self):
        self.assertEqual(paint.jumps(["calcite", "polished_diorite", "diorite", "stone", "stone_bricks"]), [])
        bad = paint.jumps(["diorite", "stone", "andesite"])          # brownish next to greenish
        self.assertEqual(len(bad), 1)
        self.assertIn("andesite", bad[0])
        self.assertTrue(paint.jumps(["calcite", "blackstone"]))      # far too dark a step

    def test_no_shade_is_skipped(self):
        b = self.wall()
        paint.weather(b, "white_wool", STONES, seed=3)
        for (x, y, z), s in list(b):
            if short(s) not in STONES:
                continue
            for n in ((x + 1, y, z), (x, y + 1, z), (x, y, z + 1)):
                t = short(b.get(*n))
                if t in STONES:
                    self.assertLessEqual(abs(STONES.index(short(s)) - STONES.index(t)), 1, (x, y, z))

    def test_darker_at_the_foot_and_below_openings(self):
        foot, top, under, beside = [], [], [], []
        for seed in range(8):
            b = self.wall()
            self.assertGreater(paint.weather(b, "white_wool", STONES, seed=seed), 400)
            self.assertNotIn("minecraft:white_wool", {s for _, s in b})

            def add(to, cells):
                to += [STONES.index(short(b.get(*c))) for c in cells]
            add(foot, [(x, 0, 0) for x in range(24)])
            add(top, [(x, 10, 0) for x in range(2, 8)])
            add(under, [(x, 6, 0) for x in (12, 13)])
            add(beside, [(x, 6, 0) for x in (4, 5, 6, 18, 19)])

        def mean(v):
            return sum(v) / len(v)
        self.assertGreater(mean(foot), mean(top) + 1.5)
        self.assertGreater(mean(under), mean(beside) + 0.7)

    def test_tall_walls_never_go_flat(self):
        for seed in range(12):
            b = Build()
            b.walls(10, 0, 10, 22, 24, 22, "white_wool")     # planes between noise lattice points
            paint.weather(b, "white_wool", STONES, seed=seed)
            self.assertEqual([i.message for i in lint(b) if i.kind == "flat_wall"], [], seed)

    def test_only_targets_inside_the_box(self):
        b = Build()
        b.fill(0, 0, 0, 9, 5, 0, "white_wool")
        b.set(3, 3, 0, "gold_block")
        paint.weather(b, "white_wool", STONES, box=(0, 0, 0, 4, 5, 0))
        self.assertEqual(b.get(9, 2, 0), "minecraft:white_wool")
        self.assertEqual(b.get(3, 3, 0), "minecraft:gold_block")
        self.assertNotEqual(b.get(1, 2, 0), "minecraft:white_wool")

    def test_bad_palette(self):
        with self.assertRaises(ValueError):
            paint.weather(Build(), "stone", [])


class SpireTests(unittest.TestCase):
    def widths(self, b):
        out = {}
        for (x, y, z), _ in b:
            out.setdefault(y, set()).add(x)
        return [max(out[y]) - min(out[y]) + 1 for y in sorted(out)]

    def test_slender_flared_and_closed(self):
        for square in (False, True):
            for c in (0, 0.5):
                with self.subTest(square=square, centre=c):
                    b = Build()
                    roofs.spire(b, c, c, 10, 4, "deepslate_tiles", square=square)
                    w = self.widths(b)
                    self.assertGreaterEqual(len(w), 12)
                    self.assertEqual(w, sorted(w, reverse=True))
                    self.assertLessEqual(w[-1], 2)
                    # flare: the first quarter loses width faster than the middle
                    q = len(w) // 4
                    self.assertGreater(w[0] - w[q], w[q] - w[2 * q])
                    self.assertEqual([i for i in lint(b) if i.kind == "floating"], [])
                    cover = {(x, z) for (x, _, z), _ in b}      # no hole seen from above
                    xs = [x for x, z in cover if z == 0]
                    self.assertEqual(len(xs), max(xs) - min(xs) + 1)

    def test_height_and_tip(self):
        b = Build()
        roofs.spire(b, 0, 0, 0, 3, "dark_oak_planks", height=9, tip="lightning_rod")
        self.assertEqual(short(b.get(0, 9, 0)), "lightning_rod")
        self.assertEqual(b.get(0, 10, 0), "minecraft:air")


class TowerHeadTests(unittest.TestCase):
    def test_square_head(self):
        b = Build()
        b.walls(0, 0, 0, 8, 10, 8, "stone_bricks")
        elements.machicolation(b, 0, 0, 8, 8, 11, "stone_bricks", corbel="stone_brick")
        self.assertIn("half=top", b.get(0, 11, -1))
        self.assertIn("facing=south", b.get(0, 11, -1))
        self.assertEqual(b.get(1, 11, -1), "minecraft:air")           # shadow gap between corbels
        for x in range(-1, 10):
            self.assertEqual(b.get(x, 12, -1), "minecraft:stone_bricks")
        self.assertEqual(b.get(-1, 14, -1), "minecraft:stone_bricks")  # merlon on the corner
        self.assertEqual([i for i in lint(b) if i.kind == "floating"], [])

    def test_round_head(self):
        b = Build()
        shapes.cylinder(b, 0, 0, 0, 10, 4, "stone_bricks", hollow=True)
        elements.machicolation_ring(b, 0, 0, 4, 11, "stone_bricks", corbel="stone_brick", battlement=False)
        self.assertIn("facing=west", b.get(5, 11, 0))
        self.assertEqual(b.get(5, 12, 0), "minecraft:stone_bricks")
        self.assertEqual(max(p[1] for p, _ in b), 13)
        self.assertEqual([i for i in lint(b) if i.kind == "floating"], [])


class GroundTests(unittest.TestCase):
    def test_big_spruce_tops_hold(self):
        for seed in range(30):
            b = Build()
            nature.tree(b, 0, 1, 0, kind="spruce", size="large", seed=seed)
            self.assertEqual([i.message for i in lint(b) if i.kind == "floating"], [], seed)

    def scene(self):
        b = Build()
        h = nature.crag(0, 0, 8, 14, reach=12, seed=2)
        ground = nature.terrain(b, -26, -26, 26, 26, 0, 1, heightmap=h)
        return b, ground

    def test_crag_has_a_flat_top_and_reaches_the_plain(self):
        _, ground = self.scene()
        self.assertEqual({ground[(x, z)] for x in range(-5, 6) for z in range(-5, 6)}, {14})
        self.assertEqual(ground[(26, 26)], 0)

    def test_rock_on_steep_ground_grass_on_flat(self):
        b, ground = self.scene()
        n = nature.rock_slopes(b, ground, seed=2)
        self.assertGreater(n, 100)
        self.assertEqual(short(b.get(0, 14, 0)), "grass_block")
        self.assertEqual(short(b.get(26, 0, 26)), "grass_block")
        for (x, z), y in ground.items():
            drop = max([y - ground.get((x + dx, z + dz), y) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))])
            if drop >= 3:
                self.assertNotIn(short(b.get(x, y, z)), ("grass_block", "dirt"))
                self.assertNotIn(short(b.get(x, y - 1, z)), ("grass_block", "dirt"))

    def test_undergrowth_in_drifts(self):
        b = Build()
        ground = nature.terrain(b, 0, 0, 40, 40, 0, 0)
        b.fill(10, 0, 10, 20, 5, 20, "stone_bricks")
        before = dict(b.blocks)
        n = nature.undergrowth(b, ground, density=0.3, seed=4)
        new = {p: s for p, s in b.blocks.items() if p not in before}
        self.assertTrue(n and all(before[p] == b.blocks[p] for p in before))   # plants only go into air
        bottoms = {p for p in new if p[1] == 1}
        self.assertTrue(0.12 < len(bottoms) / (41 * 41 - 121) < 0.5, len(bottoms))
        # drifts: a planted cell has far more planted neighbours than random scatter would give
        near = sum((x + dx, 1, z + dz) in bottoms for x, _, z in bottoms for dx, dz in ((1, 0), (0, 1)))
        self.assertGreater(near / (2 * len(bottoms)), 1.4 * len(bottoms) / (41 * 41))
        foot = [(x, 1, 9) for x in range(10, 21)] + [(9, 1, z) for z in range(10, 21)]
        self.assertGreater(sum(c in bottoms for c in foot) / len(foot), 0.4)


if __name__ == "__main__":
    unittest.main()
