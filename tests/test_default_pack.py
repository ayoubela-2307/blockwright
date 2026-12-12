"""The user's own textures, set once, are used by every render."""
import contextlib
import io
import os
import tempfile
import unittest
import warnings
from unittest import mock

from _paths import SCRIPTS  # noqa: F401
from mcbuild import Build, paint, workflow
from mcbuild.__main__ import main
from mcbuild.render.png import read_png, write_png
from mcbuild.render.textures import TextureChain, default_pack, set_default_pack

RED = (255, 0, 0)


class DefaultPack(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.join(tmp.name, "shared")
        self.pack = os.path.join(tmp.name, "mine")
        folder = os.path.join(self.pack, "assets", "minecraft", "textures", "block")
        os.makedirs(folder)
        write_png(os.path.join(folder, "stone.png"), 16, 16, bytes((255, 0, 0, 255)) * 256)
        env = mock.patch.dict(os.environ, {"BLOCKWRIGHT_DIR": self.home})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("BLOCKWRIGHT_PACK", None)

    def stone(self, *args):
        return TextureChain(*args).get("block/stone").average()[:3]

    def test_bundled_until_the_user_chooses(self):
        self.assertIsNone(default_pack())
        self.assertNotEqual(self.stone(), RED)

    def test_choice_is_remembered_and_can_be_undone(self):
        set_default_pack(self.pack)
        self.assertEqual(self.stone(), RED)
        self.assertNotEqual(self.stone("bundled"), RED)            # one render in the free pack
        self.assertIsNotNone(TextureChain().get("block/oak_planks"))   # missing textures: bundled pack
        set_default_pack(None)
        self.assertNotEqual(self.stone(), RED)

    def test_finish_and_paint_follow_it(self):
        set_default_pack(self.pack)
        b = Build("cube")
        b.fill(0, 0, 0, 2, 2, 2, "stone")
        with contextlib.redirect_stdout(io.StringIO()):
            r = workflow.finish(b, "cube", views=("top",), formats="litematic")
        with open(r["images"][0], "rb") as f:
            _, _, px = read_png(f.read())
        solid = [px[i:i + 3] for i in range(0, len(px), 4) if px[i + 3] > 200]
        self.assertTrue(solid and all(p[0] > 150 and p[1] < 40 for p in solid))
        red = paint.shade("stone")
        self.assertNotEqual(red, paint.shade("stone", pack="bundled"))
        set_default_pack(None)
        self.assertNotEqual(red, paint.shade("stone"))

    def test_environment_variable_wins(self):
        with mock.patch.dict(os.environ, {"BLOCKWRIGHT_PACK": self.pack}):
            self.assertEqual(self.stone(), RED)
        set_default_pack(self.pack)
        with mock.patch.dict(os.environ, {"BLOCKWRIGHT_PACK": "bundled"}):
            self.assertNotEqual(self.stone(), RED)

    def test_wrong_path_is_refused(self):
        with self.assertRaises(ValueError):
            set_default_pack(os.path.join(self.home, "nope.zip"))
        self.assertIsNone(default_pack())

    def test_pack_moved_since_warns_and_still_renders(self):
        set_default_pack(self.pack)
        os.rename(self.pack, self.pack + "_old")
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            self.assertNotEqual(self.stone(), RED)
        self.assertTrue(any("mine" in str(w.message) for w in seen))

    def test_command_line(self):
        def run(*a):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["pack", *a]), 0)
            return out.getvalue()
        self.assertIn("bundled", run())
        self.assertIn("mine", run(self.pack))
        self.assertEqual(self.stone(), RED)
        run("bundled")
        self.assertNotEqual(self.stone(), RED)


if __name__ == "__main__":
    unittest.main()
