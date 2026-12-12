"""Trees that grow like real ones, woods, trails, overgrowth and the small outdoor things."""
import math
import unittest

from _paths import SCRIPTS  # noqa: F401
from mcbuild import Build, lint, nature, props, trees
from mcbuild.noise import hash01

AIR = "minecraft:air"


def grow(kind, size, seed=1, **kw):
    b = Build(kind)
    trees.tree(b, 0, 0, 0, kind, size=size, seed=seed, **kw)
    wood = {p for p, s in b if "_wood" in s}
    leaf = {p for p, s in b if "leaves" in s}
    return b, wood, leaf


def plot(r=10, amp=0):
    b = Build("plot")
    return b, nature.terrain(b, -r, -r, r, r, 0, amp, scale=12, seed=3)


class Trees(unittest.TestCase):
    def test_every_kind_and_size_stands_whole(self):
        for kind in trees.KINDS:
            for size in trees.SIZES:
                with self.subTest(kind=kind, size=size):
                    b, wood, leaf = grow(kind, size)
                    self.assertTrue(wood)
                    self.assertEqual(bool(leaf), kind != "dead")
                    self.assertEqual(min(y for (_, y, _), _ in b), 0)
                    self.assertEqual([i.message for i in lint(b) if i.kind in ("floating", "unknown_block")], [])
                    self.assertEqual(grow(kind, size)[0].blocks, b.blocks)             # same seed, same tree
                    self.assertNotEqual(grow(kind, size, seed=2)[0].blocks, b.blocks)

    def test_sizes_grow(self):
        for kind in trees.KINDS:
            h = [sum(grow(kind, s, seed)[0].bounds()[1][1] for seed in range(4)) / 4 for s in trees.SIZES]
            self.assertEqual(h, sorted(h), kind)

    def test_asked_height(self):
        for kind in ("oak", "spruce", "birch", "willow", "palm"):
            for h in (9, 20, 45):
                got = grow(kind, "huge" if h > 30 else "medium", height=h)[0].bounds()[1][1]
                self.assertLessEqual(abs(got - h), max(3, h * 0.15), (kind, h))

    def test_like_the_measured_ones(self):
        """Large broad trees: a wide foot that tapers, a lean, leaves close to the wood, sky between the tufts."""
        for kind in ("oak", "dark_oak", "cherry", "azalea"):
            with self.subTest(kind=kind):
                foot = quarter = lean = 0
                for seed in range(6):
                    b, wood, leaf = grow(kind, "large", seed)
                    h = b.bounds()[1][1]
                    foot += sum(y == 0 for _, y, _ in wood) / 6
                    quarter += sum(y == h // 4 for _, y, _ in wood) / 6
                    top = max(y for _, y, _ in wood)
                    lean += math.dist(*[[sum(p[i] for p in c) / len(c) for i in (0, 2)] for c in
                                        ([p for p in wood if p[1] == 0], [p for p in wood if p[1] >= top - 2])]) / 6
                    far = [min(math.dist(p, w) for w in wood) for p in sorted(leaf)[::40]]
                    self.assertLess(max(far), 6)
                    box = math.prod(max(p[i] for p in leaf) - min(p[i] for p in leaf) + 1 for i in range(3))
                    self.assertLess(len(leaf) / box, 0.4)                              # not a ball
                self.assertGreater(foot, quarter * 2)
                self.assertGreater(lean, 1.0)

    def test_conifers_are_narrow_and_pointed(self):
        for size in ("medium", "large", "huge"):
            b, wood, leaf = grow("spruce", size)
            w, h, l = b.bounds()[1]
            self.assertGreater(h, 2 * max(w, l))
            low = [p for p in leaf if p[1] < h * 0.4]
            high = [p for p in leaf if p[1] > h * 0.8]
            reach = [max(math.hypot(p[0], p[2]) for p in c) for c in (low, high)]
            self.assertGreater(reach[0], reach[1] + 0.8)
            top = max(y for _, y, _ in leaf)
            self.assertEqual(sum(y == top for _, y, _ in leaf), 1)

    def test_willow_weeps(self):
        _, _, leaf = grow("willow", "large")
        _, _, oak = grow("oak", "large")

        def strands(cells):
            return sum((x, y + 1, z) in cells and (x, y - 1, z) not in cells and sum((x + a, y, z + c) in cells for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1))) < 2
                       for x, y, z in cells)
        self.assertGreater(strands(leaf), 3 * strands(oak))
        self.assertLess(min(y for _, y, _ in leaf), 6)

    def test_never_grows_into_a_house(self):
        b = Build("h")
        b.fill(3, 0, -6, 14, 9, 6, "stone")
        b.fill(4, 1, -5, 13, 8, 5, "air")
        walls = {p for p, s in b}
        trees.tree(b, -1, 0, 0, "oak", size="large", seed=3)
        self.assertTrue(all("stone" in b.blocks[p] for p in walls))
        self.assertTrue(all(b.get(x, y, z) == AIR for x in range(4, 14) for y in range(1, 9) for z in range(-5, 6)))

    def test_other_leaves(self):
        b, _, _ = grow("oak", "medium", leaves=["cherry", "birch"])
        self.assertEqual({s.split("_leaves")[0] for _, s in b if "leaves" in s}, {"minecraft:cherry", "minecraft:birch"})

    def test_one_colour_per_poplar(self):
        seen = set()
        for seed in range(12):
            b, _, _ = grow("poplar", "medium", seed)
            colours = {s for _, s in b if "leaves" in s}
            self.assertEqual(len(colours), 1)
            seen |= colours
        self.assertEqual(len(seen), 3)

    def test_bad_input(self):
        for kw in ({"kind": "plastic"}, {"size": "tiny"}, {"height": 2}):
            with self.assertRaises(ValueError):
                trees.tree(Build(), 0, 0, 0, **kw)


class Woods(unittest.TestCase):
    def test_spacing_kinds_and_clear_places(self):
        b, ground = plot(30, 2)
        b.fill(-4, 1, -4, 4, 8, 4, "stone_bricks")
        keep = {(x, z) for x in range(-30, 31) for z in (14, 15, 16)}
        placed = nature.woods(b, ground, ("oak", "birch", "spruce"), 0.6, keep=keep, seed=2)
        self.assertGreater(len(placed), 12)
        self.assertGreater(len({p[3] for p in placed}), 1)
        self.assertGreater(len({p[4] for p in placed}), 1)
        for i, p in enumerate(placed):
            self.assertNotIn((p[0], p[2]), keep)
            self.assertFalse(abs(p[0]) <= 5 and abs(p[2]) <= 5)
            for q in placed[:i]:
                self.assertGreater(math.hypot(p[0] - q[0], p[2] - q[2]), 2.4)
        for x in range(-4, 5):
            self.assertEqual(b.get(x, 5, -4), "minecraft:stone_bricks")
        self.assertEqual([i.message for i in lint(b) if i.kind == "floating"], [])

    def test_denser_means_more_trees(self):
        n = []
        for d in (0.2, 0.6, 1.0):
            b, ground = plot(26)
            n.append(len(nature.woods(b, ground, density=d, clearings=0, floor=False, seed=1)))
        self.assertTrue(n[0] < n[1] < n[2], n)

    def test_floor_fits_the_trees(self):
        b, ground = plot(20)
        nature.woods(b, ground, ("spruce",), 0.8, clearings=0, seed=1)
        self.assertIn("minecraft:podzol", b.blocks.values())
        b, ground = plot(20)
        nature.woods(b, ground, ("oak",), 0.8, clearings=0, litter=False, seed=1)
        self.assertFalse(any("leaf_litter" in s for s in b.blocks.values()))
        b, ground = plot(20)
        nature.woods(b, ground, ("oak",), 0.8, clearings=0, litter=True, seed=1)
        self.assertTrue(any("leaf_litter" in s for s in b.blocks.values()))


class Ground(unittest.TestCase):
    def test_trail_goes_through_its_points_in_patches(self):
        b, ground = plot(20, 2)
        pts = [(-18, -5), (0, 3), (18, -2)]
        nature.trail(b, pts, ground, 3, seed=1)
        soil = {c: b.get(c[0], ground[c], c[1]).partition("[")[0][10:] for c in ground}
        path = {c for c, s in soil.items() if s != "grass_block"}
        for p in pts:
            self.assertTrue(any(math.dist(p, c) <= 1.5 for c in path), p)
        same = total = 0
        for x, z in path:
            for n in ((x + 1, z), (x, z + 1)):
                if n in path:
                    total += 1
                    same += soil[n] == soil[(x, z)]
        self.assertGreater(same / total, 0.5)                                          # no chessboard
        self.assertGreater(len({soil[c] for c in path}), 1)

    def test_trail_leaves_walls_alone(self):
        b, ground = plot(12)
        b.fill(-2, 0, -12, 2, 3, 12, "stone_bricks")
        nature.trail(b, [(-11, 0), (11, 0)], ground, 3)
        self.assertEqual(b.get(0, 0, 0), "minecraft:stone_bricks")

    def test_boulders_rest_on_the_ground(self):
        for seed in range(6):
            b, ground = plot(12, 2)
            self.assertGreater(nature.boulders(b, 0, 0, ground, 2.5, 4, seed=seed), 10)
            self.assertEqual([i.message for i in lint(b) if i.kind == "floating"], [])

    def test_fallen_log(self):
        for kind in ("oak", "birch", "spruce", "pine", "jungle"):
            for facing in ("north", "south", "east", "west"):
                b, ground = plot(16)
                nature.fallen_log(b, 0, 1, 0, kind, facing=facing, seed=3)
                logs = [p for p, s in b if "_log" in s]
                self.assertGreaterEqual(len(logs), 5)
                self.assertTrue(all(b.get(x, y - 1, z) != AIR for x, y, z in logs))
        with self.assertRaises(ValueError):
            nature.fallen_log(Build(), 0, 0, 0, facing="up")

    def test_pond_has_life_and_no_sand_ring(self):
        b, ground = plot(16)
        nature.pond(b, 0, 0, 8, ground, depth=3, seed=2)
        states = [s.partition("[")[0][10:] for _, s in b]
        for plant in ("lily_pad", "sugar_cane", "seagrass"):
            self.assertIn(plant, states)
        bare, g = plot(16)
        nature.pond(bare, 0, 0, 8, g, depth=3, seed=2, decor=False)
        self.assertNotIn("minecraft:lily_pad", bare.blocks.values())

    def test_bush_is_darker_below(self):
        b = Build()
        nature.bush(b, 0, 0, 0, 2, seed=1)
        kinds = {s.split("_leaves")[0][10:] for _, s in b}
        self.assertEqual(kinds, {"oak", "spruce"})
        b = Build()
        nature.bush(b, 0, 0, 0, 2, seed=1, shade=False)
        self.assertEqual({s.split("_leaves")[0][10:] for _, s in b}, {"oak"})


class Overgrow(unittest.TestCase):
    def wall(self, amount):
        b, _ = plot(10)
        b.walls(-5, 1, -5, 5, 6, 5, "stone_bricks")
        b.set(0, 1, 5, "oak_door[facing=south,half=lower]")
        b.set(0, 2, 5, "oak_door[facing=south,half=upper]")
        b.fill(3, 2, 5, 3, 3, 5, "glass_pane")
        before = {p: s for p, s in b}
        n = nature.overgrow(b, amount=amount, seed=1)
        return b, before, n

    def test_only_adds_on_walls(self):
        b, before, n = self.wall(0.5)
        self.assertGreater(n, 10)
        self.assertTrue(all(b.blocks[p] == s for p, s in before.items()))
        self.assertTrue(all(b.get(0, y, 6) == AIR for y in (1, 2)))                    # the door stays free
        sides = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
        for (x, y, z), s in b:
            if "vine" in s:
                dx, dz = sides[s.split("[")[1].split("=")[0]]
                self.assertEqual(b.get(x + dx, y, z + dz), "minecraft:stone_bricks")   # it clings to something

    def test_amount(self):
        n = [self.wall(a)[2] for a in (0.1, 0.35, 0.9)]
        self.assertTrue(n[0] < n[1] < n[2], n)

    def test_box(self):
        b, _ = plot(10)
        b.walls(-5, 1, -5, 5, 6, 5, "stone_bricks")
        nature.overgrow(b, box=((-5, 1, 5), (5, 6, 5)), amount=0.9, seed=1)
        self.assertTrue(all(z >= 4 for (x, y, z), s in b if "vine" in s))


class Props(unittest.TestCase):
    def check(self, build, least):
        b, _ = plot(9)
        before = len(b.blocks)
        build(b)
        self.assertGreaterEqual(len(b.blocks) - before, least)
        self.assertEqual([i.message for i in lint(b) if i.kind in ("floating", "unknown_block")], [])
        return b

    def test_all(self):
        self.check(lambda b: props.well(b, 0, 1, 0), 20)
        for style in props.LAMPS:
            for facing in ("north", "east"):
                b = self.check(lambda b: props.lamp_post(b, 0, 1, 0, style, facing=facing), 4)
                self.assertTrue(any("lantern" in s for s in b.blocks.values()))
        for facing in ("north", "south", "east", "west"):
            self.check(lambda b: props.bench(b, 0, 1, 0, facing, length=3), 5)
            self.check(lambda b: props.woodpile(b, 0, 1, 0, facing), 6)
            self.check(lambda b: props.scarecrow(b, 0, 1, 0, facing), 5)
            for load in props.LOADS:
                self.check(lambda b: props.cart(b, 0, 1, 0, facing, load=load), 12)
        self.check(lambda b: props.crates(b, 0, 1, 0, 6, seed=2), 4)
        self.check(lambda b: props.campfire_ring(b, 0, 1, 0), 3)
        self.check(lambda b: props.garden_bed(b, -4, -3, 4, 3, 0), 20)
        for back in ("north", "south", "east", "west"):
            self.check(lambda b: props.flower_bed(b, -3, -3, 3, 0, 0, back=back, edge="cobblestone"), 12)

    def test_fence_follows_the_ground_without_holes(self):
        b, ground = plot(12, 3)
        props.fence_line(b, [(-11, -8), (10, -8), (10, 9)], ground, worn=0, posts=0, gates=[(0, -8)])
        for x in range(-11, 11):
            s = b.get(x, ground[(x, -8)] + 1, -8)
            self.assertIn("fence", s, x)
        self.assertIn("gate", b.get(0, ground[(0, -8)] + 1, -8))

    def test_tall_flowers_at_the_back(self):
        b, _ = plot(9)
        props.flower_bed(b, -4, -3, 4, 1, 0, back="north", seed=1)
        tall = [z for (x, y, z), s in b if "half=upper" in s]
        self.assertTrue(tall and max(tall) <= -2)

    def test_wrong_names(self):
        for bad in (lambda: props.lamp_post(Build(), 0, 0, 0, "disco"), lambda: props.cart(Build(), 0, 0, 0, load="gold"),
                    lambda: props.bench(Build(), 0, 0, 0, facing="up"), lambda: props.garden_bed(Build(), 0, 0, 2, 2, 0)):
            with self.assertRaises(ValueError):
                bad()


class Deterministic(unittest.TestCase):
    def test_same_seed_same_scene(self):
        def scene():
            b, ground = plot(18, 2)
            nature.trail(b, [(-18, 0), (18, 3)], ground, 3, seed=4)
            nature.boulders(b, 5, -8, ground, 2, 3, seed=4)
            nature.woods(b, ground, ("oak", "cherry"), 0.5, seed=4)
            nature.undergrowth(b, ground, 0.2, seed=4)
            return b.blocks
        self.assertEqual(scene(), scene())
        self.assertNotEqual(hash01(1, 2, 3, 4), hash01(1, 2, 3, 5))


if __name__ == "__main__":
    unittest.main()
