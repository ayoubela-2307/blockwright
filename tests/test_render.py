import os
import random
import tempfile
import time
import unittest

import _paths  # noqa: F401
from mcbuild import Build
from mcbuild.render import render, render_set
from mcbuild.render.png import read_png, write_png


def make_pack(root, colours):
    for name, rgba in colours.items():
        path = os.path.join(root, "assets", "minecraft", "textures", "block", name + ".png")
        write_png(path, 16, 16, bytes(rgba) * 256)


def pixels(path):
    with open(path, "rb") as f:
        w, h, px = read_png(f.read())
    return w, h, px


def pixel(path, x, y):
    w, h, px = pixels(path)
    i = (y * w + x) * 4
    return tuple(px[i:i + 4])


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pack = os.path.join(self.tmp.name, "pack")
        make_pack(self.pack, {"stone": (200, 200, 200, 255), "red_wool": (220, 0, 0, 255),
                              "blue_wool": (0, 0, 220, 255), "gold_block": (250, 200, 0, 255)})

    def tearDown(self):
        self.tmp.cleanup()

    def out(self, name):
        return os.path.join(self.tmp.name, name + ".png")

    def test_single_block_top_pixel(self):
        b = Build()
        b.set(0, 0, 0, "red_wool")
        p = render(b, self.out("top"), view="top", scale=16, pack=self.pack)
        r, g, bl, a = pixel(p, 8, 8)
        self.assertEqual(a, 255)
        self.assertLess(abs(r - 220) + g + bl, 30)

    def test_shading_order(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        p = render(b, self.out("iso"), view="sw", scale=32, pack=self.pack)
        w, h, px = pixels(p)
        greys = {px[i] for i in range(0, len(px), 4) if px[i + 3] == 255}
        self.assertEqual(greys, {200, 160, 120})            # up, south, west
        top_row = next(y for y in range(h) if any(px[(y * w + x) * 4 + 3] for x in range(w)))
        row = [px[(top_row * w + x) * 4] for x in range(w) if px[(top_row * w + x) * 4 + 3]]
        self.assertEqual(set(row), {200})                   # the top of the image is the up face

    def test_occlusion(self):
        b = Build()
        b.set(0, 0, 0, "blue_wool")
        b.set(0, 0, 1, "red_wool")                          # south = in front for view "south"
        p = render(b, self.out("south"), view="south", scale=16, pack=self.pack)
        self.assertGreater(pixel(p, 8, 8)[0], 100)

    def test_views_rotate_camera(self):
        b = Build()
        b.set(0, 0, 0, "blue_wool")
        b.set(0, 0, 1, "red_wool")
        p = render(b, self.out("north"), view="north", scale=16, pack=self.pack)
        self.assertGreater(pixel(p, 8, 8)[2], 100)          # from the north, blue is in front

    def test_cut(self):
        b = Build()
        b.hollow(0, 0, 0, 2, 2, 2, "stone")
        b.set(1, 1, 1, "gold_block")
        uncut = render(b, self.out("uncut"), view="top", scale=8, pack=self.pack)
        self.assertEqual(pixel(uncut, 12, 12)[:3], (200, 200, 200))
        cut = render(b, self.out("cut"), view="top", scale=8, pack=self.pack, cut=("y", 1))
        self.assertEqual(pixel(cut, 12, 12)[:3], (250, 200, 0))

    def test_output_is_png(self):
        b = Build()
        b.fill(0, 0, 0, 3, 0, 1, "stone")
        p = render(b, self.out("png"), view="top", scale=8, pack=self.pack)
        with open(p, "rb") as f:
            self.assertTrue(f.read(4) == b"\x89PNG")
        w, h, _ = pixels(p)
        self.assertEqual((w, h), (32, 16))

    def test_unknown_block_renders_flat(self):
        b = Build()
        b.set(0, 0, 0, "create:andesite_casing")
        p = render(b, self.out("mod"), view="top", scale=8, pack=self.pack)
        self.assertEqual(pixel(p, 4, 4)[3], 255)

    def test_render_set_names(self):
        b = Build("tower")
        b.set(0, 0, 0, "stone")
        paths = render_set(b, self.tmp.name, pack=self.pack)
        self.assertEqual([os.path.basename(p) for p in paths], ["tower_sw.png", "tower_ne.png"])

    def test_bad_view(self):
        b = Build()
        b.set(0, 0, 0, "stone")
        with self.assertRaises(ValueError):
            render(b, self.out("x"), view="diagonal")

    def test_empty_build_raises(self):
        with self.assertRaisesRegex(ValueError, "build is empty"):
            render(Build(), self.out("e"))

    @unittest.skipUnless(os.environ.get("MCBUILD_PERF"), "set MCBUILD_PERF=1 to run")
    def test_render_budget(self):
        rnd = random.Random(1)
        kinds = ["stone", "oak_planks", "cobblestone", "stone_bricks", "spruce_log[axis=y]",
                 "oak_leaves", "glass", "bricks", "deepslate_tiles", "oak_stairs[facing=north]",
                 "spruce_slab[type=bottom]", "dirt", "grass_block", "sand", "white_wool",
                 "andesite", "mossy_cobblestone", "dark_oak_planks", "glass_pane", "oak_fence"]
        b = Build("perf")
        for x in range(50):
            for y in range(40):
                for z in range(50):
                    if rnd.random() < 0.3:
                        b.set(x, y, z, rnd.choice(kinds))
        start = time.time()
        render_set(b, self.tmp.name)
        elapsed = time.time() - start
        print(f"\nrender_set 50x40x50: {elapsed:.1f}s")
        self.assertLess(elapsed, 30)


if __name__ == "__main__":
    unittest.main()
