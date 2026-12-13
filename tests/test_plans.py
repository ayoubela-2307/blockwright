"""Free plans, joined roofs, and the checks that fresh builders showed were missing."""
import os
import re
import tempfile
import unittest

from _paths import REPO
from mcbuild import Build, Material, elements, interiors, lint, nature, paint, plans, roofs
from mcbuild.lint import BUGS
from mcbuild.noise import hash01

AIR = "minecraft:air"
L = ((0, 0, 14, 8), (8, 0, 14, 17))


def kinds(b):
    return [i.kind for i in lint(b)]


def recipe(name):
    with open(os.path.join(REPO, "references", "recipes", name + ".md"), encoding="utf-8") as f:
        ns = {}
        exec(next(c for c in re.findall(r"```python\n(.*?)```", f.read(), re.S) if "def build(" in c), ns)
    return ns["build"]


class Plans(unittest.TestCase):
    def test_layers_of_a_plan(self):
        p = plans.Plan(*L)
        self.assertEqual(p.ring | p.inner | p.room, p.cells)
        self.assertFalse(p.ring & p.inner or p.inner & p.room)
        self.assertIn((8, 8), p.ring)                                  # the corner between the wings
        self.assertIn((10, 8), p.room)                                 # no wall where they meet
        with self.assertRaises(ValueError):
            plans.Plan((0, 0, 3, 9))

    def test_jetty_moves_only_outer_sides(self):
        p = plans.Plan(*L)
        g = p.grown(north=1, south=1, east=1)
        self.assertIn((4, -1), g)
        self.assertIn((15, 5), g)
        self.assertIn((10, 18), g)
        self.assertNotIn((-1, 4), g)

    def test_storey_is_closed_and_framed(self):
        for step in (3, 4, 5):
            b, p = Build(), plans.Plan(*L)
            bays = plans.storey(b, p, 1, 5, "oak", "calcite", step=step)
            self.assertGreater(len(bays), 8)
            for x, z in p.inner:
                self.assertEqual(b.get(x, 3, z), "minecraft:calcite")
            for x, z in p.ring:
                self.assertIn("oak_log", b.get(x, 5, z))
            self.assertEqual(b.get(0, 3, 0), "minecraft:oak_log[axis=y]")
            self.assertEqual(b.get(8, 3, 8), "minecraft:oak_log[axis=y]")
            for bay in bays:                                           # every window sits in a wall, facing out
                self.assertEqual(b.get(bay.middle[0], 3, bay.middle[1]), "minecraft:calcite", bay)
                self.assertEqual(b.get(*[bay.outside[0], 3, bay.outside[1]]), AIR, bay)

    def test_windows_and_doors_in_both_walls(self):
        for frame in ("oak", None):
            b, p = Build(), plans.Plan(*L)
            plans.base(b, p, 0, 1, "stone")
            bays = plans.storey(b, p, 2, 6, frame, "stone_bricks")
            wide = [x for x in bays if x.facing == "north" and x.width >= 2]
            gx, gz = plans.door(b, wide[0])
            for bay in bays:
                if bay != wide[0]:
                    plans.window(b, bay, 3)
            self.assertIn("glass_pane", " ".join(b.blocks.values()))
            for x in range(-4, 19):
                b.set(x, 0, -5, "grass_block")
            b.fill(-4, 0, -5, 18, 0, -1, "grass_block")
            self.assertEqual([k for k in kinds(b) if "door" in k or k == "unreachable"], [], frame)
            self.assertLess(gz, 0)

    def test_roofs_meet_without_holes(self):
        for pitch in roofs.PITCHES:
            b = Build()
            top = plans.roof(b, [(0, 0, 14, 8, "x"), (8, 0, 14, 17, "z")], 10, "spruce", pitch=pitch, gable_fill="calcite")
            self.assertEqual(top, b.bounds()[0][1] + b.bounds()[1][1] - 1)
            covered = {(x, z) for x, _, z in b.blocks}
            self.assertTrue(plans.Plan(*L).cells <= covered, pitch)
            under = {}
            for x, y, z in b.blocks:
                under.setdefault((x, z), []).append(y)
            for x in range(9, 14):                                     # under the main ridge, the way is free
                self.assertGreater(min(under[(x, 4)]), 10, (pitch, x))

    def test_recipe_variants_are_sound(self):
        build = recipe("wings")
        for kw in ({}, {"storeys": 3, "seed": 4, "pitch": "classic"}, {"tower": False, "storeys": 1}, {"pitch": "low"},
                   {"main": (0, 0, 24, 10), "wing": (14, 0, 24, 22), "seed": 9}):
            with self.subTest(kw):
                self.assertEqual([i.message for i in lint(build(**kw)) if i.kind in BUGS], [])


class Reported(unittest.TestCase):
    """What Claudes who only had the skill stumbled on."""

    def test_dormer_ignores_explicit_air(self):
        def house(air):
            b = Build()
            b.walls(0, 0, 0, 12, 4, 12, "stone")
            if air:
                b.fill(0, 5, 0, 12, 20, 12, "air")
            roofs.gable(b, 0, 0, 12, 12, 5, "spruce", ridge="x")
            roofs.dormer(b, 6, 6, 1, "north", "spruce", "calcite")
            return {p: s for p, s in b}
        self.assertEqual(house(False), house(True))
        b = Build()
        roofs.pitched(b, 0, 0, 12, 6, 5, "spruce", pitch="low")
        with self.assertRaises(ValueError):                            # too low for one
            roofs.dormer(b, 6, 6, 1, "north", "spruce", "calcite")

    def test_unreachable_room(self):
        b = Build()
        b.fill(-6, 0, -6, 12, 0, 12, "grass_block")
        b.walls(0, 1, 0, 8, 8, 8, "stone")
        b.fill(1, 5, 1, 7, 5, 7, "oak_planks")
        b.walls(1, 6, 4, 7, 8, 4, "oak_planks")
        elements.door(b, 4, 1, 0, "north")
        elements.door(b, 6, 6, 4, "north")                             # clear of the railing
        self.assertIn("unreachable", kinds(b))
        interiors.staircase(b, 2, 1, 2, "east", 5)
        self.assertNotIn("unreachable", kinds(b))

    def test_spiral_serves_every_storey(self):
        b = Build()
        b.fill(-8, 0, -8, 8, 0, 8, "grass_block")
        from mcbuild import shapes
        shapes.cylinder(b, 0, 0, 1, 16, 3.3, "stone", hollow=True)
        elements.spiral_stairs(b, 0, 0, 1, 11, 2, "spruce", arrive="north", landings=(6,))
        for y in (1, 7, 12):
            elements.door(b, 0, y, -3, "north")
            b.set(0, y - 1, -3, "stone")
        self.assertNotIn("unreachable", kinds(b))
        with self.assertRaises(ValueError):
            elements.spiral_stairs(b, 0, 0, 1, 11, 2, "spruce", landings=(6,))

    def test_things_the_game_would_drop(self):
        b = Build()
        b.fill(0, 0, 0, 4, 0, 4, "stone")
        b.set(1, 1, 1, "lantern[hanging=false]")
        self.assertNotIn("would_drop", kinds(b))
        b.set(3, 2, 3, "lantern[hanging=true]")
        b.set(2, 2, 2, "gravel")
        self.assertEqual(kinds(b).count("would_drop"), 2)

    def test_vines_stay_outside(self):
        b = Build()
        b.hollow(0, 0, 0, 10, 8, 10, "stone_bricks")
        nature.overgrow(b, amount=0.9, seed=2)
        vines = [p for p, s in b if "vine" in s or "leaves" in s]
        self.assertTrue(vines)
        self.assertTrue(all(not (0 < x < 10 and 0 < z < 10 and 0 < y < 8) for x, y, z in vines))

    def test_mixes_come_in_patches(self):
        def lone(grain):
            m = Material([("stone", 2), ("andesite", 1)], seed=1, grain=grain)
            return sum(all(m(x, y, 0) != m(x + i, y + j, 0) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                       for x in range(40) for y in range(40))
        self.assertLess(lone(0.25) * 2, lone(1.0))

    def test_boxes_both_ways(self):
        for box in (((0, 0, 0), (3, 3, 0)), (0, 0, 0, 3, 3, 0)):
            b = Build()
            b.fill(0, 0, 0, 3, 3, 3, "white_wool")
            self.assertEqual(paint.weather(b, "white_wool", ["calcite", "stone"], box=box), 16)

    def test_tavern_has_a_bar(self):
        b = Build()
        b.fill(-3, 0, -5, 17, 0, 14, "grass_block")
        b.fill(0, 0, 0, 14, 0, 11, "oak_planks")
        b.walls(0, 1, 0, 14, 4, 11, "stone")
        b.fill(1, 5, 1, 13, 5, 10, "oak_planks")
        elements.door(b, 7, 1, 0, "north")
        interiors.furnish(b, 1, 1, 13, 10, 1, "tavern", seed=2)
        barrels = [p for p, s in b if "barrel" in s]
        tops = [p for p, s in b if "_slab[type=top" in s]
        self.assertGreaterEqual(len(barrels), 6)
        self.assertGreaterEqual(len(tops), 4)
        self.assertNotIn("unreachable", kinds(b))

    def test_cut_by_coordinate_floors_and_close_up(self):
        from mcbuild.render import crop, floors, render
        from mcbuild.render.raster import _cut
        b = Build()
        b.fill(0, 10, 0, 4, 16, 4, "stone")
        self.assertEqual(_cut(b, "y=12").bounds()[1][1], 3)
        self.assertEqual(_cut(b, "z=1", "north").bounds()[1][2], 4)
        self.assertEqual(_cut(b, "z=1", "south").bounds()[1][2], 2)
        self.assertEqual(crop(b, (1, 1, 2, 3)).bounds()[1], (2, 7, 3))
        with tempfile.TemporaryDirectory() as d:
            render(b, os.path.join(d, "a.png"), cut="y=12")
            self.assertTrue(os.path.getsize(floors(b, os.path.join(d, "f.png"), [10, 13])))
            with self.assertRaises(ValueError):
                floors(b, os.path.join(d, "f.png"), [99])

    def test_commands(self):
        import contextlib
        import io
        from mcbuild.__main__ import main
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(main(["doc", "roofs.dormer", "plans"]), 0)
            self.assertEqual(main(["doc", "roofs.nope"]), 2)
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "mill.py")
                self.assertEqual(main(["new", "wings", path]), 0)
                self.assertEqual(main(["new", "wings", path]), 2)      # never over an existing file
                self.assertEqual(main(["new", "nope", path + "x"]), 2)
                with open(path, encoding="utf-8") as f:
                    compile(f.read(), path, "exec")
        self.assertIn("roofs.dormer(", out.getvalue())
        self.assertIn("plans.storey(", out.getvalue())

    def test_no_copy_into_the_game_when_told(self):
        from unittest import mock
        from mcbuild import settings
        with mock.patch.object(settings, "_read", return_value={"game_folder": "somewhere"}):
            with mock.patch.dict(os.environ, {"GABLECRAFT_GAME": "none"}):
                self.assertIsNone(settings.get("game_folder"))
            with mock.patch.dict(os.environ, {"GABLECRAFT_GAME": ""}):
                self.assertEqual(settings.get("game_folder"), "somewhere")

    def test_renamed_blocks_count_for_the_version(self):
        from mcbuild.versions import needs
        self.assertEqual(needs(["minecraft:iron_chain"], "26.3")[0], "1.21.9")
        self.assertEqual(needs(["minecraft:iron_chain"], "1.21.4")[0], None)      # written as chain there
        self.assertEqual(hash01(1, 2, 3, 4), hash01(1, 2, 3, 4))


if __name__ == "__main__":
    unittest.main()
