"""What the skill remembers about the user, finding their game, and the tools to study builds."""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from _paths import REPO  # noqa: F401
from mcbuild import Build, finish, settings, study
from mcbuild.__main__ import main
from mcbuild.formats import load
from mcbuild.nbt import read_nbt
from mcbuild.render import sheet
from mcbuild.render.png import read_png


def touch(*parts, data=b"x"):
    path = os.path.join(*parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


def hut(block="stone"):
    b = Build("hut")
    b.fill(0, 0, 0, 2, 2, 2, block)
    return b


class Base(unittest.TestCase):
    def setUp(self):
        game = mock.patch.dict(os.environ, {"BLOCKWRIGHT_GAME": ""})
        game.start()
        self.addCleanup(game.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home, self.game = os.path.join(tmp.name, "home"), os.path.join(tmp.name, "game")
        os.makedirs(self.game)
        self.tmp = tmp.name
        env = mock.patch.dict(os.environ, {"BLOCKWRIGHT_DIR": self.home})
        env.start()
        self.addCleanup(env.stop)

    def finish(self, *a, **kw):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            r = finish(*a, views=("top",), scale=2, **kw)
        return r, out.getvalue()


class Remembered(Base):
    def test_nothing_set(self):
        self.assertIsNone(settings.get("formats"))
        r, _ = self.finish(hut(), "hut")
        self.assertEqual(len(r["files"]), 3)
        self.assertEqual(r["copies"], [])

    def test_formats_version_and_game_folder(self):
        settings.update(formats=["litematic"], version="26.3", game_folder=self.game)
        r, text = self.finish(hut(), "hut")
        self.assertEqual([os.path.basename(f) for f in r["files"]], ["hut.litematic"])
        self.assertEqual(int(read_nbt(r["files"][0])[1]["MinecraftDataVersion"]), 5023)
        self.assertEqual(r["copies"], [os.path.join(self.game, "hut.litematic")])
        self.assertIn("copied", text)
        r, _ = self.finish(hut(), "hut", formats="nbt", version="1.21.1")          # a call still decides
        self.assertEqual([os.path.basename(f) for f in r["files"]], ["hut.nbt"])
        self.assertEqual(r["copies"], [])

    def test_a_path_is_not_copied_into_the_game(self):
        settings.update(game_folder=self.game)
        self.finish(hut(), os.path.join(self.tmp, "out", "hut"))
        self.assertEqual(os.listdir(self.game), [])

    def test_bad_values_are_refused(self):
        for bad in ({"formats": ["obj"]}, {"version": "9.9"}, {"game_folder": os.path.join(self.tmp, "no")}, {"colour": 1}):
            with self.assertRaises(ValueError):
                settings.update(**bad)

    def test_forgetting(self):
        settings.update(version="26.3")
        settings.update(version=None)
        self.assertIsNone(settings.get("version"))


class Delivering(Base):
    def test_our_copy_is_replaced_a_foreign_file_never(self):
        theirs = touch(self.game, "hut.litematic", data=b"theirs")
        settings.update(game_folder=self.game, formats=["litematic"])
        first, _ = self.finish(hut(), "hut")
        second, _ = self.finish(hut("gold_block"), "hut")
        with open(theirs, "rb") as f:
            self.assertEqual(f.read(), b"theirs")
        self.assertEqual(first["copies"], second["copies"])
        self.assertEqual(sorted(os.listdir(self.game)), ["hut (2).litematic", "hut.litematic"])
        self.assertIn("minecraft:gold_block", load(second["copies"][0]).blocks.values())

    def test_a_copy_the_user_changed_becomes_theirs(self):
        settings.update(game_folder=self.game, formats=["litematic"])
        r, _ = self.finish(hut(), "hut")
        touch(r["copies"][0], data=b"edited in game")
        again, _ = self.finish(hut(), "hut")
        self.assertNotEqual(again["copies"], r["copies"])


class Launchers(Base):
    def test_finds_the_game_files(self):
        root = os.path.join(self.tmp, "user")
        places = {"APPDATA": os.path.join(root, "roaming"), "HOME": root, "USERPROFILE": root, "BLOCKWRIGHT_GAME": ""}
        old = touch(places["APPDATA"], ".minecraft", "versions", "1.20.4", "1.20.4.jar")
        prism = os.path.join(places["APPDATA"], "PrismLauncher")
        new = touch(prism, "libraries", "com", "mojang", "minecraft", "26.3", "minecraft-26.3-client.jar")
        touch(prism, "instances", "Test", "minecraft", "schematics", "a.litematic")
        touch(places["APPDATA"], "ModrinthApp", "profiles", "Mine", "schematics", "b.litematic")
        with mock.patch.dict(os.environ, places), mock.patch("mcbuild.settings.PLATFORM", "win32"):
            found = settings.find_game()
        self.assertEqual([j["path"] for j in found["jars"]], [new, old])          # newest first
        self.assertEqual(found["jars"][0]["version"], "26.3")
        self.assertEqual(len(found["schematics"]), 2)

    def test_setup_command(self):
        def run(*a):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["setup", *a]), 0)
            return out.getvalue()
        with mock.patch("mcbuild.settings.find_game", lambda: {"jars": [{"version": "26.3", "path": "J.jar"}], "schematics": ["S"]}):
            text = run()
            self.assertIn("J.jar", text)
            text = run("--formats", "litematic", "--version", "26.3", "--game-folder", self.game)
        self.assertIn(self.game, text)
        self.assertEqual(settings.get("formats"), ["litematic"])


class Studying(Base):
    def test_contact_sheet(self):
        path = os.path.join(self.tmp, "sheet.png")
        sheet([hut(), hut("gold_block"), hut("oak_planks")], path, columns=2, cell=60)
        with open(path, "rb") as f:
            w, h, px = read_png(f.read())
        self.assertEqual((w, h), (120, 120))
        self.assertGreater(len({bytes(px[i:i + 4]) for i in range(0, len(px), 4)}), 10)

    def test_section_text(self):
        b = hut()
        b.set(1, 3, 1, "oak_stairs[facing=south,half=bottom]")
        b.set(1, 4, 1, "spruce_slab[type=bottom]")
        text = study.section(b, "x", 1)
        lines = text.split("\n")
        self.assertEqual(len(lines), 5)                              # one line per layer, the top first
        self.assertTrue(lines[0].lstrip().startswith("4"))
        self.assertIn("oak/s", lines[1])
        self.assertIn("stone", lines[-1])
        with self.assertRaises(ValueError):
            study.section(b, "y", 1)


class AllEnglish(unittest.TestCase):
    def test_no_french_left(self):
        import re
        import subprocess
        files = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True).stdout.split("\n")
        if not any(files):
            self.skipTest("not a git checkout")
        accents = re.compile("[" + "".join(map(chr, (0xE0, 0xE2, 0xE7, 0xE8, 0xE9, 0xEA, 0xEB, 0xEE, 0xEF, 0xF4, 0x153, 0xF9, 0xFB,
                                                     0xAB, 0xBB))) + "]")
        for name in files:
            if name.endswith((".md", ".py", ".js", ".html", ".css", ".txt")) and os.path.isfile(os.path.join(REPO, name)):
                with open(os.path.join(REPO, name), encoding="utf-8") as f:
                    for n, line in enumerate(f, 1):
                        self.assertIsNone(accents.search(line.replace("B" + chr(0xE9) + "zier", "")), f"{name}:{n}: {line.strip()[:80]}")


if __name__ == "__main__":
    unittest.main()
