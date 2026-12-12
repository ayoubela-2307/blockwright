"""Recent blocks: which version brought them, their families, their look, what a build needs."""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from _paths import SCRIPTS  # noqa: F401
from mcbuild import Build, finish, lint, nature, versions
from mcbuild.families import all_families, family
from mcbuild.live import place, server
from mcbuild.live.session import Session
from mcbuild.render.models import model_for
from mcbuild.render.quads import quads_for
from mcbuild.render.textures import TextureChain


def of(*states):
    b = Build("t")
    for i, s in enumerate(states):
        b.set(i, 0, 0, s)
    return b


class Versions(unittest.TestCase):
    def test_who_came_when(self):
        for name, v in (("snow_bricks", "26.4"), ("calcite_stairs", "26.4"), ("icicle", "26.4"), ("poplar_planks", "26.3"),
                        ("red_wool_stairs", "26.3"), ("cinnabar", "26.2"), ("copper_bars", "1.21.9"), ("leaf_litter", "1.21.5"),
                        ("pale_oak_log", "1.21.4"), ("tuff_bricks", "1.21"), ("stone", None), ("calcite", None)):
            self.assertEqual(versions.block_version(name), v, name)

    def test_what_a_build_needs(self):
        self.assertEqual(versions.needs(of("stone", "oak_planks")), (None, []))
        self.assertEqual(versions.needs(of("stone", "cinnabar", "snow_bricks", "calcite_wall[up=true]")),
                         ("26.4", ["calcite_wall", "snow_bricks"]))
        self.assertEqual(versions.needs(of("somemod:gear")), (None, []))

    def test_every_release_people_play(self):
        for v in ("1.20.2", "1.20.3", "1.20.5", "1.21", "1.21.2", "1.21.3", "1.21.6", "1.21.7", "1.21.9", "26.1.1"):
            self.assertGreater(versions.data_version(v), 3465, v)
        numbers = [versions.VERSIONS[v] for v in sorted(versions.VERSIONS, key=versions._numbers)]
        self.assertEqual(numbers, sorted(numbers))
        self.assertTrue({b for b in map(versions.block_version, versions.block_names()) if b} - {"26.1"} <= set(versions.VERSIONS))

    def test_comparing(self):
        self.assertTrue(versions.newer("26.4", "26.3"))
        self.assertTrue(versions.newer("26.1", "1.21.11"))
        self.assertTrue(versions.newer("1.21.11", "1.21.9"))
        self.assertFalse(versions.newer("26.3", "26.3"))
        self.assertFalse(versions.newer(None, "1.20.1"))

    def test_finish_says_it(self):
        with tempfile.TemporaryDirectory() as d:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                r = finish(of("snow_bricks", "stone"), os.path.join(d, "a"), views="top", scale=2, version="26.3", formats="litematic")
            self.assertEqual(r["needs"], "26.4")
            self.assertIn("needs Minecraft 26.4 or later", out.getvalue())
            self.assertTrue(any("26.3" in n and "snow_bricks" in n for n in r["notes"]), r["notes"])
            with contextlib.redirect_stdout(io.StringIO()):
                r = finish(of("stone"), os.path.join(d, "b"), views="top", scale=2, version="26.3", formats="litematic")
            self.assertEqual((r["needs"], r["notes"]), (None, []))


class Families(unittest.TestCase):
    def test_every_stair_family_of_the_game(self):
        names = {f.name for f in all_families()}
        missing = [n for n in versions.block_names() if n.endswith("_stairs") and n[:-7] not in names]
        self.assertEqual(missing, [])

    def test_parts(self):
        self.assertEqual(family("calcite").stairs, "minecraft:calcite_stairs")
        self.assertEqual(family("snow_bricks").wall, "minecraft:snow_brick_wall")
        self.assertEqual(family("red_wool").slab, "minecraft:red_wool_slab")
        self.assertIsNone(family("white_concrete").wall)
        known = set(versions.block_names())
        for f in all_families():
            for part in ("block", "stairs", "slab", "wall"):
                state = getattr(f, part)
                if state:
                    self.assertIn(state.partition(":")[2], known, f.name)


class Look(unittest.TestCase):
    chain = TextureChain("bundled")

    def test_shapes_even_without_the_official_textures(self):
        for state, top in (("snow_bricks", 16), ("calcite_slab[type=bottom]", 8), ("packed_ice_brick_stairs[facing=north]", 16),
                           ("cinnabar_wall", 16), ("poplar_planks", 16), ("icicle[thickness=tip,vertical_direction=down]", 16),
                           ("ice_crystal[facing=up]", 16), ("calcite_pillar[axis=y]", 16), ("red_wool_slab", 8)):
            boxes = model_for("minecraft:" + state, self.chain)
            self.assertTrue(boxes, state)
            self.assertEqual(max(b.to[1] for b in boxes), top, state)
        self.assertGreater(len(model_for("minecraft:packed_ice_brick_stairs[facing=north]", self.chain)), 1)
        self.assertLess(model_for("minecraft:icicle[thickness=tip,vertical_direction=down]", self.chain)[0].to[0], 12)

    def test_small_things_are_not_cubes(self):
        for state, top in (("skeleton_skull", 8), ("zombie_head[rotation=4]", 8), ("creeper_wall_head[facing=north]", 12),
                           ("copper_chest[facing=north]", 14), ("waxed_oxidized_copper_chest", 14), ("copper_golem_statue", 14),
                           ("oak_wall_sign[facing=north]", 13), ("oak_sign[rotation=0]", 16), ("spruce_wall_hanging_sign[facing=east]", 16),
                           ("red_candle_cake", 14), ("brain_coral_wall_fan[facing=north]", 10), ("cocoa[age=2,facing=east]", 12)):
            boxes = model_for("minecraft:" + state, self.chain)
            self.assertTrue(boxes, state)
            self.assertLessEqual(max(b.to[1] for b in boxes), top, state)
            size = [max(b.to[i] for b in boxes) - min(b.frm[i] for b in boxes) for i in range(3)]
            self.assertLess(min(size), 16, state)
        self.assertEqual(len(model_for("minecraft:dispenser[facing=north]", self.chain)), 1)

    def test_colours_are_plausible(self):
        r, g, b = self.chain.get("block/snow_bricks").average()[:3]
        self.assertGreater(min(r, g, b), 190)
        r, g, b = self.chain.get("block/cinnabar").average()[:3]
        self.assertGreater(r, g + 20)

    def test_not_unknown(self):
        build = of("snow_bricks", "icicle", "poplar_log[axis=y]", "straw_bed[facing=north,part=foot]", "oak_signn")
        bad = [i.message for i in lint(build, pack="bundled") if i.kind == "unknown_block"]
        self.assertEqual(len(bad), 1)
        self.assertIn("oak_signn", bad[0])

    def test_packed_ice_is_not_see_through(self):
        self.assertEqual(quads_for("minecraft:packed_ice", self.chain)["solid"], 63)

    def test_models_turned_around_z(self):
        chain = mock.Mock(wraps=self.chain)
        chain.json = lambda path: {
            "blockstates/icicle.json": {"variants": {"vertical_direction=up": {"model": "block/i", "z": 180}, "vertical_direction=down": {"model": "block/i"}}},
            "models/block/i.json": {"textures": {"t": "block/stone"}, "elements": [{"from": [4, 10, 4], "to": [12, 16, 12], "faces": {"up": {"texture": "#t"}}}]},
        }.get(path)
        down = quads_for("minecraft:icicle[vertical_direction=down]", chain)["quads"][0]
        up = quads_for("minecraft:icicle[vertical_direction=up]", chain)["quads"][0]
        self.assertEqual({round(y, 3) for y in down["pos"][1::3]}, {1.0})
        self.assertEqual({round(y, 3) for y in up["pos"][1::3]}, {0.0})


class Icicles(unittest.TestCase):
    def thick(self, b, ys):
        return [b.get(0, y, 0).split("thickness=")[1].split(",")[0].rstrip("]") for y in ys]

    def test_hanging(self):
        b = Build("i")
        b.set(0, 9, 0, "packed_ice")
        self.assertEqual(nature.icicles(b, 0, 8, 0, 4), 4)
        self.assertEqual(self.thick(b, (8, 7, 6, 5)), ["base", "middle", "frustum", "tip"])
        self.assertIn("vertical_direction=down", b.get(0, 5, 0))

    def test_standing_short_and_other_kinds(self):
        b = Build("i")
        nature.icicles(b, 0, 0, 0, 2, up=True, kind="pointed_dripstone")
        self.assertEqual(self.thick(b, (0, 1)), ["frustum", "tip"])
        self.assertIn("pointed_dripstone", b.get(0, 0, 0))
        self.assertIn("vertical_direction=up", b.get(0, 1, 0))

    def test_stops_at_what_is_there(self):
        b = Build("i")
        b.set(0, 6, 0, "stone")
        self.assertEqual(nature.icicles(b, 0, 8, 0, 5), 2)
        self.assertEqual(self.thick(b, (8, 7)), ["frustum", "tip"])


class InThePage(unittest.TestCase):
    def test_list_carries_versions(self):
        names = dict(server.block_ids(TextureChain("bundled")))
        self.assertEqual(names["snow_bricks"], "26.4")
        self.assertIsNone(names["stone"])
        self.assertIn("red_wool_stairs", names)

    def test_the_need_follows_the_edits(self):
        s = Session(of("stone", "oak_planks"), chain=TextureChain("bundled"))
        self.assertEqual(s.state()["needs"], [None, []])
        s.edit({(0, 1, 0): "snow_bricks"}, "user")
        self.assertEqual(s.events[-1]["needs"], ["26.4", ["snow_bricks"]])
        self.assertEqual(s.report()["needs"][0], "26.4")
        s.undo("user")
        self.assertEqual(s.events[-1]["needs"], [None, []])

    def test_placed_by_hand(self):
        self.assertIn("vertical_direction=down", place.oriented("icicle", "down", (.5, 0, .5), "north"))
        self.assertIn("vertical_direction=up", place.oriented("icicle", "up", (.5, 1, .5), "north"))
        self.assertIn("facing=east", place.oriented("ice_crystal", "east", (1, .5, .5), "north"))


if __name__ == "__main__":
    unittest.main()
