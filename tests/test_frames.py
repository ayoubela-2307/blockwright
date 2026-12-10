"""Lessons from a user's in-game review: closed timber frames, doors with steps and
frames, no big log walls (log_infill) and no doors a block above the ground (door_step)."""
import unittest

import _paths  # noqa: F401
from mcbuild import Build, elements
from mcbuild.lint import lint


def kinds(b):
    return [i.kind for i in lint(b)]


class TimberFrameTests(unittest.TestCase):
    def setUp(self):
        self.b = Build()
        self.b.fill(-2, -1, -2, 14, -1, 10, "grass_block")
        elements.timber_frame(self.b, 0, 0, 12, 8, 0, 5, "spruce", "white_terracotta", step=4)

    def test_posts_run_the_full_height(self):
        for y in range(0, 6):
            self.assertEqual(self.b.get(4, y, 0), "minecraft:spruce_log[axis=y]", y)
            self.assertEqual(self.b.get(0, y, 0), "minecraft:spruce_log[axis=y]", y)
            self.assertEqual(self.b.get(12, y, 8), "minecraft:spruce_log[axis=y]", y)

    def test_beams_close_the_panels(self):
        self.assertEqual(self.b.get(1, 0, 0), "minecraft:spruce_log[axis=x]")
        self.assertEqual(self.b.get(1, 5, 0), "minecraft:spruce_log[axis=x]")
        self.assertEqual(self.b.get(0, 5, 1), "minecraft:spruce_log[axis=z]")

    def test_panels_are_infill(self):
        self.assertEqual(self.b.get(2, 2, 0), "minecraft:white_terracotta")
        self.assertEqual(self.b.get(6, 1, 4), "minecraft:air")    # inside stays empty

    def test_no_sliver_bay_at_the_end(self):
        b = Build()
        elements.timber_frame(b, 0, 0, 13, 0, 0, 3, "spruce", "white_terracotta", step=4)
        # posts at 0, 4, 8 and the corner 13: no post at 12 next to the corner
        self.assertEqual(b.get(12, 2, 0), "minecraft:white_terracotta")

    def test_a_timber_frame_wall_is_not_log_infill(self):
        self.assertNotIn("log_infill", kinds(self.b))


class DoorTests(unittest.TestCase):
    def test_step_and_frame(self):
        b = Build()
        b.fill(0, 0, 0, 10, 0, 4, "grass_block")
        b.fill(0, 1, 2, 10, 1, 4, "oak_planks")       # floor one above the ground
        b.fill(0, 2, 2, 10, 5, 2, "white_terracotta")
        elements.door(b, 5, 2, 2, "north", wood="spruce", step="spruce", frame="spruce")
        self.assertEqual(b.get(5, 1, 1), "minecraft:spruce_stairs[facing=south,half=bottom]")
        for y in (2, 3, 4):
            self.assertEqual(b.get(4, y, 2), "minecraft:spruce_log[axis=y]")
            self.assertEqual(b.get(6, y, 2), "minecraft:spruce_log[axis=y]")
        self.assertEqual(b.get(5, 4, 2), "minecraft:spruce_log[axis=x]")
        self.assertNotIn("door_step", kinds(b))

    def test_no_step_on_level_ground(self):
        b = Build()
        b.fill(0, 0, 0, 10, 0, 4, "grass_block")
        b.fill(0, 1, 2, 10, 4, 2, "white_terracotta")
        elements.door(b, 5, 1, 2, "north", wood="oak", step="oak")
        self.assertEqual(b.get(5, 0, 1), "minecraft:grass_block")

    def test_lint_finds_a_door_a_block_above_the_ground(self):
        b = Build()
        b.fill(0, 0, 0, 10, 0, 4, "grass_block")
        b.fill(0, 1, 2, 10, 1, 2, "oak_planks")
        b.fill(0, 2, 2, 10, 5, 2, "white_terracotta")
        elements.door(b, 5, 2, 2, "north", wood="oak")
        self.assertIn("door_step", kinds(b))

    def test_lint_finds_a_blocked_door(self):
        b = Build()
        b.fill(0, 0, 0, 10, 0, 4, "grass_block")
        b.fill(0, 1, 2, 10, 4, 2, "white_terracotta")
        elements.door(b, 5, 1, 2, "north", wood="oak")
        b.set(5, 2, 1, "stone_bricks")                   # head height in front of the door
        self.assertIn("door_blocked", kinds(b))


class LogInfillTests(unittest.TestCase):
    def test_log_cabin_panels_are_flagged(self):
        b = Build()
        b.fill(0, -1, -1, 12, -1, 1, "grass_block")
        b.fill(0, 0, 0, 12, 4, 0, "spruce_log[axis=x]")
        for x in (0, 6, 12):
            b.fill(x, 0, 0, x, 4, 0, "stripped_spruce_log[axis=y]")
        self.assertIn("log_infill", kinds(b))


if __name__ == "__main__":
    unittest.main()
