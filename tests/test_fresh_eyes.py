"""What Claudes new to the project stumbled on while building the gallery with version 0.8."""
import unittest

import _paths  # noqa: F401
from mcbuild import Build, elements, interiors, lint, nature, plans
from mcbuild.lint import BUGS
from mcbuild.render.raster import floors  # noqa: F401
from mcbuild.study import study
from mcbuild.workflow import auto_scale


def kinds(b):
    return [i.kind for i in lint(b)]


def plot(size=30, name="plot"):
    b = Build(name)
    b.fill(0, 0, 0, size, 3, size, "dirt")
    b.fill(0, 4, 0, size, 4, size, "grass_block")
    return b


class LintNamesTests(unittest.TestCase):
    def test_both_ways_of_calling_lint(self):
        self.assertEqual(lint.BUGS, BUGS)
        self.assertEqual(lint.lint(plot()), lint(plot()))


class DeckTests(unittest.TestCase):
    def test_a_deck_on_the_ground_is_no_roof(self):
        b = plot()
        b.fill(8, 5, 8, 18, 5, 18, "spruce_planks")
        self.assertNotIn("flat_roof", kinds(b))

    def test_a_flat_house_still_has_a_flat_roof(self):
        b = plot()
        b.fill(8, 5, 8, 18, 9, 18, "spruce_planks")
        self.assertIn("flat_roof", kinds(b))


class BlindWindowTests(unittest.TestCase):
    def house(self, recess):
        b = plot()
        b.walls(8, 5, 8, 18, 9, 18, "stone_bricks")
        b.walls(9, 5, 9, 17, 9, 17, "oak_planks")
        elements.window(b, 13, 6, 18, "south", width=2, recess=recess)
        return b

    def test_panes_in_front_of_a_solid_wall(self):
        found = [i for i in lint(self.house(0)) if i.kind == "blind_window"]
        self.assertEqual(len(found), 1)
        self.assertIn("4 panes", found[0].message)

    def test_a_window_that_lets_light_in(self):
        self.assertNotIn("blind_window", kinds(self.house(1)))

    def test_furniture_may_stand_behind_a_window(self):
        b = self.house(1)
        b.fill(13, 6, 16, 14, 7, 16, "bookshelf")
        self.assertNotIn("blind_window", kinds(b))


class CourtyardTests(unittest.TestCase):
    def castle(self, gate):
        b = plot()
        b.walls(6, 5, 6, 24, 10, 24, "stone_bricks")
        b.walls(12, 5, 12, 18, 9, 18, "oak_planks")      # a house in the courtyard
        elements.door(b, 15, 5, 18, "south")
        if gate:
            b.fill(15, 5, 24, 15, 7, 24, "air")
        return b

    def test_a_courtyard_without_a_way_in(self):
        self.assertIn("unreachable", kinds(self.castle(False)))

    def test_a_courtyard_with_its_gate(self):
        self.assertNotIn("unreachable", kinds(self.castle(True)))


class UndergrowthTests(unittest.TestCase):
    def test_nothing_grows_at_the_foot_of_the_steps(self):
        b = plot()
        ground = {(x, z): 4 for x in range(31) for z in range(31)}
        b.fill(10, 5, 10, 20, 5, 10, "oak_stairs[facing=north,half=bottom,shape=straight]")
        nature.undergrowth(b, ground, density=0.9)
        self.assertTrue(all(b.get(x, 5, 11) == "minecraft:air" for x in range(10, 21)))
        self.assertTrue(any(b.get(x, 5, 9) != "minecraft:air" for x in range(10, 21)))


class StoreyTests(unittest.TestCase):
    def test_a_step_per_side(self):
        b = Build("s")
        bays = plans.storey(b, plans.Plan((0, 0, 14, 10)), 1, 5, "oak", "calcite", step={"south": 5})
        self.assertEqual(sum(y.facing == "south" for y in bays), 3)     # the middle is free for the door
        self.assertEqual(sum(y.facing == "north" for y in bays), 4)
        self.assertEqual(b.get(7, 3, 10), "minecraft:air")


class StudyTests(unittest.TestCase):
    def test_garden_trees_are_neither_walls_nor_roof(self):
        from mcbuild import trees
        b = plot()
        b.fill(3, 5, 3, 9, 9, 9, "stone_bricks")
        alone = study(b)
        trees.tree(b, 22, 5, 22, "oak", seed=3)
        both = study(b)
        self.assertEqual(both["walls"], alone["walls"])
        self.assertEqual(both["size"], alone["size"])


class BathroomTests(unittest.TestCase):
    def test_a_bathroom(self):
        b = Build("bath")
        b.fill(0, 0, 0, 7, 0, 6, "smooth_stone")
        b.walls(0, 1, 0, 7, 4, 6, "white_concrete")
        b.fill(0, 5, 0, 7, 5, 6, "smooth_stone")
        elements.door(b, 3, 1, 6, "south")
        self.assertGreater(interiors.furnish(b, 1, 1, 6, 5, 1, "bathroom", wood="birch", accent="light_blue", hearth=None), 5)
        self.assertTrue(any("water_cauldron" in s for s in b.blocks.values()))
        self.assertFalse(any("barrel" in s for s in b.blocks.values()))


class ScaleTests(unittest.TestCase):
    def test_a_big_build_still_gets_a_readable_picture(self):
        self.assertGreaterEqual(auto_scale((107, 88, 115)) * (107 + 115), 880)
        self.assertLessEqual(auto_scale((11, 12, 9)), 16)


class FullBlocksTests(unittest.TestCase):
    def test_small_things_are_not_full_blocks(self):
        from mcbuild.connect import is_full
        for name in ("allium", "oxeye_daisy", "azure_bluet", "red_tulip", "lilac", "peony", "sugar_cane", "leaf_litter", "pink_petals", "lily_pad",
                     "copper_lantern", "waxed_oxidized_copper_lantern", "brewing_stand", "enchanting_table", "grindstone", "stonecutter",
                     "pointed_dripstone", "bamboo", "glow_lichen", "heavy_core", "sea_pickle", "nether_wart", "azalea", "conduit"):
            self.assertFalse(is_full("minecraft:" + name), name)
        for name in ("stone", "bamboo_block", "azalea_leaves", "brown_mushroom_block", "mushroom_stem", "shulker_box", "composter", "bookshelf",
                     "amethyst_block", "nether_wart_block", "flowering_azalea_leaves", "sea_lantern", "dripstone_block"):
            if not name.endswith("leaves"):
                self.assertTrue(is_full("minecraft:" + name), name)

    def test_light_goes_through_flowers(self):
        from mcbuild import light
        b = Build("row")
        b.hollow(0, 0, 0, 8, 2, 2, "stone")
        b.set(1, 1, 1, "lantern[hanging=false]")
        b.set(2, 1, 1, "oxeye_daisy")
        self.assertGreater(light.levels(b).get((4, 1, 1), 0), 10)


class PictureTests(unittest.TestCase):
    def test_flat_and_small_blocks_are_drawn_so(self):
        from mcbuild.render.models import model_for
        from mcbuild.render.textures import TextureChain
        chain = TextureChain(None)
        for state, top in (("lily_pad", 2), ("leaf_litter", 2), ("heavy_core", 8)):
            m = model_for("minecraft:" + state, chain)
            if m:
                self.assertLessEqual(max(box.to[1] for box in m), top, state)


class CoveredTests(unittest.TestCase):
    def test_nothing_grows_in_a_cave(self):
        b = plot()
        ground = {(x, z): 4 for x in range(31) for z in range(31)}
        b.fill(10, 8, 10, 20, 9, 20, "stone")
        nature.undergrowth(b, ground, density=0.9)
        self.assertTrue(all(b.get(x, 5, z) == "minecraft:air" for x in range(12, 19) for z in range(12, 19)))
        self.assertTrue(any(b.get(x, 5, 3) != "minecraft:air" for x in range(31)))

    def test_overgrowth_stays_out_of_rooms_and_off_the_water(self):
        b = Build("t")
        b.fill(-6, 0, -6, 12, 0, 12, "water")
        b.hollow(0, 0, 0, 8, 12, 8, "stone_bricks")
        b.fill(4, 1, 0, 4, 2, 0, "air")                  # an open doorway
        nature.overgrow(b, amount=0.8)
        leaves = [p for p, s in b.blocks.items() if "_leaves" in s]
        self.assertEqual([p for p in leaves if b.get(p[0], p[1] - 1, p[2]) == "minecraft:water"], [])
        self.assertEqual([p for p in leaves if 0 < p[0] < 8 and 0 < p[2] < 8 and p[1] < 12], [])


class SmallThingsTests(unittest.TestCase):
    def test_a_bench_over_a_slope_has_legs(self):
        from mcbuild import props
        b = Build("bench")
        b.fill(0, 0, 0, 1, 0, 2, "grass_block")
        b.fill(2, -1, 0, 4, -1, 2, "grass_block")
        props.bench(b, 1, 1, 1, length=3)
        self.assertIn("fence", b.get(2, 0, 1))

    def test_a_list_is_a_palette_everywhere(self):
        b = plot()
        self.assertGreater(nature.rock(b, 10, 5, 10, 2, palette=["stone", "andesite"]), 0)


class ClosedRoofTests(unittest.TestCase):
    def test_no_slit_under_any_roof(self):
        from mcbuild import roofs
        for pitch in roofs.PITCHES:
            for depth in (7, 8, 11, 12):
                for ridge in ("x", "z"):
                    b = Build("r")
                    w, d = (12, depth) if ridge == "x" else (depth, 12)
                    b.walls(0, 0, 0, w, 4, d, "calcite")
                    roofs.pitched(b, 0, 0, w, d, 5, "dark_oak", ridge=ridge, pitch=pitch, gable_fill="calcite")
                    open_ = []
                    for x in range(w + 1):
                        for z in range(d + 1):
                            if x not in (0, w) and z not in (0, d):
                                continue
                            y = 5
                            while b.get(x, y, z) == "minecraft:calcite":
                                y += 1
                            if b.get(x, y, z) == "minecraft:air" or "type=top" in b.get(x, y, z):
                                open_.append((x, y, z))
                    self.assertEqual(open_, [], (pitch, depth, ridge))


class PlotEdgeTests(unittest.TestCase):
    def test_the_cut_side_of_the_ground_is_no_wall(self):
        b = Build("sand")
        b.fill(0, 0, 0, 30, 5, 30, "sandstone")
        self.assertNotIn("flat_wall", kinds(b))

    def test_a_bare_wall_still_is(self):
        b = Build("box")
        b.hollow(0, 0, 0, 12, 6, 12, "sandstone")
        self.assertIn("flat_wall", kinds(b))


class CrossingRoofsTests(unittest.TestCase):
    def test_the_wall_meets_the_roof_all_around(self):
        wings = [(-1, 12, 35, 23, "x"), (-1, -1, 9, 23, "z"), (25, 3, 35, 18, "z")]
        for pitch in ("classic", "low", "swept", "steep"):
            b = Build("r")
            plans.roof(b, wings, 12, "spruce", pitch=pitch, gable_fill="calcite")
            self.assertEqual([z for z in range(-1, 24) if b.get(-1, 12, z) == "minecraft:air"], [], pitch)


class LastDarkCornerTests(unittest.TestCase):
    def test_a_passage_too_low_for_a_lamp(self):
        from mcbuild import light
        b = Build("tunnel")
        b.hollow(0, 0, 0, 14, 3, 2, "stone")
        light.brighten(b)
        self.assertEqual(light.dark(b), [])


class DoorStepTests(unittest.TestCase):
    def test_a_flower_is_not_a_step(self):
        b = plot()
        b.fill(10, 5, 10, 16, 5, 16, "stone")
        b.walls(10, 6, 10, 16, 9, 16, "oak_planks")
        elements.door(b, 13, 6, 16, "south")
        b.set(13, 5, 17, "cornflower")
        self.assertIn("door_step", kinds(b))


class BrokenStateTests(unittest.TestCase):
    def test_every_room_is_furnished_with_whole_states(self):
        from mcbuild import interiors
        for room in interiors.ROOMS:
            for seed in range(4):
                b = Build(room)
                b.hollow(0, 0, 0, 10, 5, 10, "oak_planks")
                interiors.furnish(b, 1, 1, 9, 9, 1, room, seed=seed)
                self.assertEqual([s for _, s in b if "{" in s], [], room)

    def test_the_lint_sees_a_broken_state(self):
        b = Build("b")
        b.set(0, 0, 0, "barrel[facing={in}]")
        self.assertIn("unknown_block", kinds(b))


class PlayedInGameTests(unittest.TestCase):
    """What a player found by walking through the gallery."""
    CORNERS = [(0, 0), (-12, 0), (-12, -6), (-18, -6), (-18, -14)]

    def test_no_gap_beside_a_door(self):
        b = plot()
        b.fill(10, 6, 10, 14, 9, 10, "glass_pane")
        elements.door(b, 12, 6, 10, "south")
        self.assertNotIn("door_gap", kinds(b))
        self.assertEqual(b.get(11, 6, 10), "minecraft:glass")
        b.set(13, 6, 10, "gray_stained_glass_pane")
        self.assertIn("door_gap", kinds(b))
        self.assertEqual(elements.flush_doors(b), 1)
        self.assertEqual(b.get(13, 6, 10), "minecraft:gray_stained_glass")

    def test_the_whole_window_of_a_door_is_in_blocks(self):
        b = plot()
        b.fill(8, 6, 10, 18, 9, 10, "glass_pane")
        b.fill(16, 6, 10, 16, 9, 10, "stone")                   # a post: the window beyond it is another one
        elements.door(b, 12, 6, 10, "south")
        self.assertEqual([p for p, s in b if "glass_pane" in s and p[0] < 16], [])
        self.assertIn("glass_pane", b.get(17, 7, 10))
        b.set(8, 9, 10, "glass_pane")                           # far from the door, in the same window
        self.assertIn("door_gap", kinds(b))

    def test_a_flight_is_climbed_without_a_jump(self):
        for side in ("left", "right"):
            plan = elements.flight(self.CORNERS, 30, 8, side=side)
            low, high = {}, {}                                  # surface where one arrives, and where one leaves upwards
            for c, (y, up) in plan.items():
                high[c], low[c] = y + 1, y + (0.5 if up else 1)
            self.assertEqual(sum(1 for c, (y, up) in plan.items() if up) // 2, 22)
            for (x, z), (y, up) in plan.items():
                if up:
                    dx, dz = elements.DIRS[up]
                    ahead, behind = (x + dx, z + dz), (x - dx, z - dz)
                    self.assertLessEqual(abs(low.get(ahead, high[(x, z)]) - high[(x, z)]), 0.5)
                    if behind in plan:
                        self.assertEqual(low[(x, z)] - high[behind], 0.5)
            b = Build("f")
            b.fill(-24, 0, -20, 6, 2, 6, "stone")
            elements.lay_flight(b, plan, "spruce", under="stone")
            self.assertFalse({"bad_steps", "zigzag_steps"} & set(kinds(b)))

    def test_a_flight_too_short_is_refused(self):
        with self.assertRaises(ValueError):
            elements.flight([(0, 0), (5, 0)], 30, 0)

    def test_the_lint_sees_a_landing_one_block_too_high(self):
        b = Build("s")
        for i in range(4):
            b.fill(i, 0, 0, i, i, 1, "stone")
            b.fill(i, i, 0, i, i, 1, "oak_stairs[facing=east,half=bottom]")
        self.assertNotIn("bad_steps", kinds(b))
        b.fill(-1, 0, 0, -1, 0, 1, "stone")
        self.assertIn("bad_steps", kinds(b))

    def test_a_cascade_stays_between_its_banks(self):
        from mcbuild import nature
        b = Build("c")
        ground = nature.terrain(b, 0, 0, 24, 30, -3, 0, heightmap=lambda x, z: 24 if z < 8 else 12 if z < 16 else 2)
        wet = nature.cascade(b, ground, [(12, 2), (12, 24)], seed=2)
        self.assertTrue(wet)
        for x, y, z in [p for p, s in b.blocks.items() if s == "minecraft:water"]:
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, z + dz) in ground:
                    self.assertNotEqual(b.get(x + dx, y, z + dz), "minecraft:air", (x, y, z))


if __name__ == "__main__":
    unittest.main()
