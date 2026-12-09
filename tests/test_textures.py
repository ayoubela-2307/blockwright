import os
import tempfile
import unittest
import zipfile

import _paths  # noqa: F401
from mcbuild.render.png import write_png
from mcbuild.render.textures import TextureChain


def solid(size_w, size_h, rgba):
    return bytes(rgba) * (size_w * size_h)


def make_pack(root, files):
    """files: {texture name: (w, h, rgba bytes)} -> folder resource pack."""
    for name, (w, h, data) in files.items():
        path = os.path.join(root, "assets", "minecraft", "textures", *name.split("/")) + ".png"
        write_png(path, w, h, data)


class TextureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.default = os.path.join(self.tmp.name, "default")
        make_pack(self.default, {"block/stone": (16, 16, solid(16, 16, (120, 120, 120, 255)))})

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_pack(self):
        chain = TextureChain(default_dir=self.default)
        self.assertEqual(chain.get("block/stone").average()[:3], (120, 120, 120))

    def test_user_pack_overrides_default(self):
        user = os.path.join(self.tmp.name, "user")
        make_pack(user, {"block/stone": (16, 16, solid(16, 16, (255, 0, 0, 255)))})
        chain = TextureChain(user, default_dir=self.default)
        self.assertEqual(chain.get("block/stone").average()[:3], (255, 0, 0))

    def test_zip_pack(self):
        user = os.path.join(self.tmp.name, "user")
        make_pack(user, {"block/stone": (16, 16, solid(16, 16, (0, 0, 255, 255)))})
        zpath = os.path.join(self.tmp.name, "pack.zip")
        with zipfile.ZipFile(zpath, "w") as z:
            for folder, _, names in os.walk(user):
                for n in names:
                    full = os.path.join(folder, n)
                    z.write(full, os.path.relpath(full, user).replace(os.sep, "/"))
        chain = TextureChain(zpath, default_dir=self.default)
        self.assertEqual(chain.get("block/stone").average()[:3], (0, 0, 255))

    def test_hd_and_animated_textures(self):
        user = os.path.join(self.tmp.name, "user")
        make_pack(user, {
            "block/dirt": (32, 32, solid(32, 32, (100, 50, 0, 255))),
            "block/water_still": (16, 64, solid(16, 16, (0, 0, 200, 255)) + solid(16, 48, (9, 9, 9, 255))),
        })
        chain = TextureChain(user, default_dir=self.default)
        self.assertEqual(chain.get("block/dirt").size, 32)
        water = chain.get("block/water_still")
        self.assertEqual(water.size, 16)
        self.assertEqual(water.average()[:3], (0, 0, 200))

    def test_sample(self):
        user = os.path.join(self.tmp.name, "user")
        data = solid(8, 16, (255, 0, 0, 255))
        data = b"".join(bytes((255, 0, 0, 255)) * 8 + bytes((0, 255, 0, 255)) * 8 for _ in range(16))
        make_pack(user, {"block/half": (16, 16, data)})
        tex = TextureChain(user, default_dir=self.default).get("block/half")
        self.assertEqual(tex.sample(0.1, 0.5), (255, 0, 0, 255))
        self.assertEqual(tex.sample(0.9, 0.5), (0, 255, 0, 255))
        self.assertEqual(tex.sample(1.0, 1.0), (0, 255, 0, 255))   # clamped

    def test_average_ignores_transparent(self):
        user = os.path.join(self.tmp.name, "user")
        data = bytes((0, 0, 0, 0)) * 128 + bytes((10, 200, 10, 255)) * 128
        make_pack(user, {"block/leaves": (16, 16, data)})
        avg = TextureChain(user, default_dir=self.default).get("block/leaves").average()
        self.assertEqual(avg[:3], (10, 200, 10))

    def test_missing_texture_returns_none(self):
        self.assertIsNone(TextureChain(default_dir=self.default).get("block/nope"))

    def test_bad_user_pack_path(self):
        with self.assertRaises(ValueError):
            TextureChain(os.path.join(self.tmp.name, "missing.zip"), default_dir=self.default)

    def test_hashed_colour_stable(self):
        chain = TextureChain(default_dir=self.default, fallback_colors={})
        c = chain.color_for_block("create:x")
        self.assertEqual(c, chain.color_for_block("create:x"))
        self.assertEqual(c, (167, 94, 133))

    def test_fallback_colour_table(self):
        chain = TextureChain(default_dir=self.default, fallback_colors={"minecraft:stone": [1, 2, 3]})
        self.assertEqual(chain.color_for_block("minecraft:stone"), (1, 2, 3))



class LegacyNameTests(unittest.TestCase):
    def test_old_texture_names_are_found(self):
        from mcbuild.render.textures import TextureChain
        c = TextureChain()
        self.assertIsNotNone(c.get("block/dirt_path_top"))       # pack ships grass_path_top
        self.assertGreater(len(c.variants("block/dirt_path_top")), 1)

    def test_dirt_path_has_textured_model(self):
        from mcbuild.render.models import model_for
        from mcbuild.render.textures import TextureChain
        self.assertIsNotNone(model_for("minecraft:dirt_path", TextureChain()))

    def test_untinted_leaves(self):
        from mcbuild.render.models import model_for
        from mcbuild.render.textures import TextureChain
        for leaf in ("pale_oak_leaves", "cherry_leaves", "azalea_leaves"):
            m = model_for(f"minecraft:{leaf}[persistent=true]", TextureChain())
            self.assertIsNone(m[0].tint, leaf)


if __name__ == "__main__":
    unittest.main()
