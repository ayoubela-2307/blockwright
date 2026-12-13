"""Light, physics, contrast, stock and likeness: what players and pictures ask of a build."""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from _paths import REPO  # noqa: F401
from mcbuild import Build, light, likeness, lint, physics, roofs, stock, study
from mcbuild.__main__ import main
from mcbuild.connect import finalize
from mcbuild.formats import load, save
from mcbuild.render.png import write_png

AIR = "minecraft:air"


def room(w=9, h=4, roof="oak_planks"):
    b = Build("room")
    b.fill(-3, 0, -3, w + 3, 0, w + 3, "grass_block")
    b.fill(0, 0, 0, w, 0, w, "oak_planks")
    b.walls(0, 1, 0, w, h, w, "stone")
    b.fill(0, h + 1, 0, w, h + 1, w, roof)
    return b


class Light(unittest.TestCase):
    def test_levels_fall_by_one(self):
        b = Build()
        b.fill(-20, 0, 0, 20, 0, 0, "stone")
        b.set(0, 1, 0, "lantern[hanging=false]")
        lit = light.levels(b)
        self.assertEqual([lit[(x, 1, 0)] for x in (0, 1, 5, 14)], [15, 14, 10, 1])
        self.assertNotIn((15, 1, 0), lit)
        self.assertEqual(lit[(3, 2, 0)], 11)

    def test_walls_stop_it_glass_does_not(self):
        for block, through in (("stone", False), ("glass", True), ("oak_slab[type=double]", False), ("oak_leaves", True), ("glass_pane", True)):
            b = Build()
            b.hollow(0, 0, 0, 4, 4, 4, "bedrock")
            b.fill(2, 1, 1, 2, 3, 3, block)
            b.set(1, 1, 1, "lantern[hanging=false]")
            self.assertEqual((3, 1, 1) in light.levels(b), through, block)

    def test_levels_of_blocks(self):
        for state, n in (("candle[candles=3,lit=true]", 9), ("candle[candles=3]", 0), ("campfire[lit=false]", 0), ("campfire", 15), ("soul_lantern", 10),
                         ("redstone_lamp[lit=true]", 15), ("waxed_weathered_copper_bulb[lit=true]", 8), ("stone", 0), ("furnace[lit=true]", 13)):
            self.assertEqual(light.level("minecraft:" + state), n, state)

    def test_dark_room_and_its_lantern(self):
        b = room()
        self.assertEqual(len(light.dark(b)), 64)
        self.assertIn("dark", [i.kind for i in lint(b)])
        self.assertEqual(light.brighten(b), 1)
        self.assertEqual(light.dark(b), [])
        lamp = next(p for p, s in b if "lantern" in s)
        self.assertGreaterEqual(lamp[1], 3)                             # above the heads
        self.assertEqual([t for t in physics.troubles(b)], [])
        self.assertEqual(light.brighten(b), 0)

    def test_high_room_gets_a_chain(self):
        b = room(h=9)
        light.brighten(b)
        self.assertTrue(any("iron_chain" in s for _, s in b))
        self.assertEqual(physics.troubles(b), [])

    def test_outdoors_is_not_dark(self):
        b = Build()
        b.fill(0, 0, 0, 20, 0, 20, "grass_block")
        b.fill(5, 3, 5, 12, 3, 12, "oak_planks")                       # a canopy on nothing
        self.assertEqual(light.dark(b), [])

    def test_no_lamp_in_the_doorway(self):
        b = room(w=4, h=2)                                             # too low to hang one
        b.set(2, 1, 0, "oak_door[facing=south,half=lower]")
        b.set(2, 2, 0, "oak_door[facing=south,half=upper]")
        self.assertEqual(light.brighten(b), 1)
        lamp = next(p for p, s in b if "lantern" in s)
        self.assertGreater(abs(lamp[0] - 2) + lamp[2], 1)

    def test_area_and_lamp(self):
        b = room()
        self.assertEqual(light.brighten(b, area=((20, 0, 20), (30, 5, 30))), 0)
        light.brighten(b, "torch")
        self.assertTrue(any(s.startswith("minecraft:torch") for _, s in b))


class Physics(unittest.TestCase):
    def kinds(self, *cells, ground="grass_block"):
        b = Build()
        b.fill(-4, -1, -4, 4, -1, 4, "stone")
        b.fill(-4, 0, -4, 4, 0, 4, ground)
        for x, y, z, s in cells:
            b.set(x, y, z, s)
        return [(t.kind, t.message.split(" ")[0]) for t in physics.troubles(finalize(b))], b

    def test_what_holds(self):
        fine = ([(0, 1, 0, "torch")], [(0, 1, 0, "oak_fence"), (0, 2, 0, "lantern[hanging=false]")], [(0, 1, 0, "poppy")],
                [(0, 1, 0, "stone"), (1, 1, 0, "wall_torch[facing=east]")], [(0, 1, 0, "stone"), (0, 2, 0, "stone"), (1, 1, 0, "ladder[facing=east]")],
                [(0, 3, 0, "oak_slab[type=bottom]"), (0, 2, 0, "lantern[hanging=true]")], [(0, 1, 0, "white_carpet")],
                [(0, 0, 0, "sand"), (0, 1, 0, "dead_bush")], [(0, 1, 0, "oak_leaves[persistent=true]")], [(0, 0, 0, "farmland"), (0, 1, 0, "wheat[age=7]")],
                [(0, 1, 0, "stone"), (0, 1, 1, "oak_button[face=wall,facing=south]")], [(0, 1, 0, "oak_door[facing=north,half=lower]")])
        for cells in fine:
            self.assertEqual(self.kinds(*cells)[0], [], cells)

    def test_what_drops(self):
        bad = ([(0, 2, 0, "torch")], [(0, 2, 0, "lantern[hanging=true]")], [(0, 3, 0, "oak_slab[type=top]"), (0, 2, 0, "lantern[hanging=true]")],
               [(0, 3, 0, "oak_stairs[half=top]"), (0, 2, 0, "lantern[hanging=true]")], [(1, 1, 0, "wall_torch[facing=east]")], [(0, 2, 0, "sand")],
               [(0, 0, 0, "stone"), (0, 1, 0, "poppy")], [(0, 2, 0, "red_wall_banner[facing=east]")], [(0, 2, 0, "oak_leaves")],
               [(0, 1, 0, "wheat[age=7]")], [(0, 2, 0, "white_concrete_powder")], [(0, 2, 0, "white_carpet")])
        for cells in bad:
            self.assertEqual([k for k, _ in self.kinds(*cells)[0]], ["would_drop"], cells)

    def test_water(self):
        self.assertEqual([k for k, _ in self.kinds((0, 1, 0, "water"))[0]], ["would_flow"])
        self.assertEqual(self.kinds((0, 0, 0, "water"))[0], [])

    def test_ice_beside_a_lantern(self):
        self.assertEqual([k for k, _ in self.kinds((0, 1, 0, "lantern[hanging=false]"), (1, 1, 0, "ice"))[0]], ["would_melt"])
        self.assertEqual(self.kinds((0, 1, 0, "soul_lantern[hanging=false]"), (1, 1, 0, "ice"))[0], [])

    def test_path_under_a_wall_is_dirt(self):
        b = Build()
        b.fill(0, 0, 0, 2, 0, 2, "dirt_path")
        b.set(1, 1, 1, "stone")
        out = finalize(b)
        self.assertEqual((out.get(1, 0, 1), out.get(0, 0, 0)), ("minecraft:dirt", "minecraft:dirt_path"))

    def test_mend(self):
        _, b = self.kinds((0, 2, 0, "torch"), (2, 2, 0, "sand"), (-2, 2, 0, "oak_leaves"), (0, 3, 2, "lantern[hanging=false]"), (0, 4, 2, "stone"))
        self.assertEqual(physics.mend(b), 4)
        self.assertEqual(physics.troubles(b), [])
        self.assertEqual((b.get(0, 2, 0), b.get(2, 2, 0)), (AIR, "minecraft:sandstone"))
        self.assertIn("hanging=true", b.get(0, 3, 2))
        self.assertIn("persistent=true", b.get(-2, 2, 0))


class Contrast(unittest.TestCase):
    def house(self, wall, roof):
        b = Build()
        b.fill(-4, 0, -4, 16, 0, 14, "grass_block")
        b.walls(0, 1, 0, 12, 5, 10, wall)
        roofs.gable(b, 0, 0, 12, 10, 6, roof, ridge="x", gable_fill=wall)
        return b

    def test_roof_against_walls(self):
        self.assertTrue(study.contrast(self.house("calcite", "dark_oak"))["enough"])
        c = study.contrast(self.house("stone_bricks", "cobblestone"))
        self.assertFalse(c["enough"], c)
        self.assertIn("contrast", [i.kind for i in lint(self.house("stone_bricks", "cobblestone"))])

    def test_no_pitched_roof_no_opinion(self):
        self.assertIsNone(study.contrast(room()))


class Stock(unittest.TestCase):
    def test_items(self):
        for state, want in (("oak_slab[type=double]", [("oak_slab", 2)]), ("oak_door[half=upper]", []), ("wall_torch", [("torch", 1)]),
                            ("potted_fern", [("flower_pot", 1), ("fern", 1)]), ("candle[candles=3]", [("candle", 3)]), ("water", [("water_bucket", 1)]),
                            ("red_wall_banner", [("red_banner", 1)]), ("farmland", [("dirt", 1)]), ("red_bed[part=head]", [])):
            self.assertEqual(stock.items("minecraft:" + state), want, state)

    def test_the_plot_is_free(self):
        b = room()
        self.assertEqual(stock.materials(b)["oak_planks"], 200)
        self.assertNotIn("grass_block", stock.materials(b))
        self.assertIn("grass_block", stock.materials(b, ground=True))

    def test_reading_lists(self):
        s = stock.Stock("# what I have\n- Oak Planks: 2 stacks\ncobblestone x64\nstone 1 shulker\n#wool 10\n*_log\nglass_pane\n\n| Oak Slab | 12 |")
        self.assertEqual((s.count("oak_planks"), s.count("cobblestone"), s.count("stone"), s.count("red_wool"), s.count("oak_slab")), (128, 64, 1728, 10, 12))
        self.assertEqual(s.count("birch_log"), float("inf"))
        self.assertEqual(stock.Stock(["stone"]).have, {"stone": float("inf")})
        self.assertEqual(stock.Stock({"stone": 5, "dirt": None}).count("stone"), 5)
        with self.assertRaisesRegex(ValueError, "oak_planks"):
            stock.Stock("oak_plank")
        with self.assertRaises(ValueError):
            stock.Stock("\n\n")

    def test_amounts(self):
        self.assertEqual([stock.amount(n) for n in (5, 64, 200, 1860)], ["5", "1 stack", "3 stacks + 8", "1 shulker + 2 stacks + 4"])

    def test_missing_and_fit(self):
        b = room()
        b.set(4, 1, 0, "dark_oak_door[facing=north,half=lower]")
        b.set(4, 2, 0, "dark_oak_door[facing=north,half=upper]")
        b.set(2, 1, 2, "poppy")
        b.set(3, 1, 3, "spruce_stairs[facing=west,half=top]")
        have = stock.Stock({"spruce_planks": None, "cobblestone": 100, "bricks": None, "oak_door": 3, "oak_stairs": 9})
        self.assertIn(("stone", stock.materials(b)["stone"], 0), stock.missing(b, have))
        out, done = stock.fit(b, have)
        self.assertEqual(done["missing"], [])
        self.assertEqual(done["swapped"]["oak_planks"], {"spruce_planks": 200})
        self.assertEqual(done["swapped"]["stone"]["cobblestone"], 100)                    # stone first, bricks when it runs out
        self.assertTrue(done["swapped"]["stone"]["bricks"] > 0)
        self.assertEqual(out.get(3, 1, 3), "minecraft:oak_stairs[facing=west,half=top]")
        self.assertTrue(out.get(4, 1, 0).startswith("minecraft:oak_door") and "half=upper" in out.get(4, 2, 0) and "oak_door" in out.get(4, 2, 0))
        self.assertEqual(out.get(2, 1, 2), AIR)
        self.assertEqual(b.get(2, 1, 2), "minecraft:poppy")                               # the original is untouched
        finalize(out)


class Likeness(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = d.name

    def tower(self, w, h):
        b = Build()
        b.fill(-9, 0, -9, 9, 0, 9, "grass_block")
        b.fill(0, 1, 0, w - 1, h, w - 1, "stone")
        return b

    def picture(self, w, h, clear=False):
        W, H = 120, 160
        px = bytearray()
        for y in range(H):
            for x in range(W):
                inside = abs(x - 60) < w / 2 and H - 20 - h <= y < H - 20
                px += bytes((90, 70, 60, 255) if inside else (150 + y // 4, 190, 230, 0 if clear else 255))
        path = os.path.join(self.dir, "p.png")
        write_png(path, W, H, px)
        return path

    def test_same_outline(self):
        for clear in (False, True):
            r = likeness.compare(self.tower(5, 12), self.picture(50, 120, clear), above=1, out=os.path.join(self.dir, "o", "r.png"))
            self.assertGreater(r["score"], 94)
            self.assertEqual(r["notes"], [])
            self.assertTrue(os.path.isfile(r["image"]))

    def test_says_what_differs(self):
        r = likeness.compare(self.tower(10, 12), self.picture(50, 120), above=1)
        self.assertLess(r["score"], 60)
        self.assertIn("too wide", r["notes"][0])

    def test_outline_and_crop(self):
        path = self.picture(50, 120)
        r = likeness.compare(self.tower(5, 12), path, above=1, outline=[(35 / 120, 20 / 160), (85 / 120, 20 / 160), (85 / 120, 140 / 160), (35 / 120, 140 / 160)])
        self.assertGreater(r["score"], 94)
        self.assertGreater(likeness.compare(self.tower(5, 6), path, above=1, crop=(0, 0, 1, 80 / 160))["score"], 94)
        for bad in ({"crop": (0.5, 0, 0.2, 1)}, {"outline": [(0, 0), (1, 1)]}, {"view": "top"}, {"above": 99}):
            with self.assertRaises(ValueError):
                likeness.compare(self.tower(5, 12), path, **{"above": 1, **bad})

    def test_a_picture_that_is_not_one(self):
        path = os.path.join(self.dir, "x.jpg")
        with open(path, "w") as f:
            f.write("no")
        with mock.patch("mcbuild.likeness.subprocess.run"):
            with self.assertRaises((ValueError, OSError)):
                likeness.load_picture(path)


class Commands(unittest.TestCase):
    def run_it(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = main(list(args))
        return code, out.getvalue()

    def test_materials_light_compare(self):
        with tempfile.TemporaryDirectory() as d:
            path, lit, fit, have = (os.path.join(d, n) for n in ("a.schem", "lit.schem", "fit.schem", "have.txt"))
            save(room(), path)
            with open(have, "w") as f:
                f.write("spruce_planks\ncobblestone\n")
            code, text = self.run_it("materials", path, "--have", have, "--fit", fit)
            self.assertEqual(code, 0, text)
            self.assertIn("oak_planks -> spruce_planks", text)
            self.assertFalse(any("oak_planks" in s for _, s in load(fit)))
            self.assertEqual(self.run_it("light", path, lit)[0], 0)
            self.assertEqual(light.dark(load(lit)), [])
            self.assertEqual(self.run_it("light", path, lit)[0], 2)                       # never over an existing file
            px = bytes((200, 220, 240, 255)) * 20 + (bytes((200, 220, 240, 255)) * 5 + bytes((50, 40, 30, 255)) * 10 + bytes((200, 220, 240, 255)) * 5) * 5
            write_png(os.path.join(d, "p.png"), 20, 6, px)
            code, text = self.run_it("compare", path, os.path.join(d, "p.png"), "--above", "1", "--area", "0,0,9,9")
            self.assertEqual(code, 0, text)
            self.assertIn("% alike", text)
            self.assertEqual(self.run_it("compare", path, os.path.join(d, "p.png"), "--crop", "1,2")[0], 2)


class FormerName(unittest.TestCase):
    def test_old_variables_and_folder_still_work(self):
        from mcbuild import env
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"HOME": d, "USERPROFILE": d}):
            for n in ("GABLECRAFT_DIR", "BLOCKWRIGHT_DIR"):
                os.environ.pop(n, None)
            self.assertEqual(env.home(), os.path.join(d, "Gablecraft"))
            os.mkdir(os.path.join(d, "Blockwright"))
            self.assertEqual(env.home(), os.path.join(d, "Blockwright"))
            os.mkdir(os.path.join(d, "Gablecraft"))
            self.assertEqual(env.home(), os.path.join(d, "Gablecraft"))
            os.environ["BLOCKWRIGHT_DIR"] = "elsewhere"
            self.assertEqual(env.home(), "elsewhere")


if __name__ == "__main__":
    unittest.main()
