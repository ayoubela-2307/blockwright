"""Recipes shared by users: prepared without personal details, checked before anyone runs them."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import parse_qs, urlparse

import _paths  # noqa: F401
from mcbuild import recipes

SCRIPT = '''import os, sys
sys.path.insert(0, r"C:/Users/someone/.claude/skills/gablecraft/scripts")
from mcbuild import Build, Material, finish


def build(size=7, seed=0):
    """A little stone hut."""
    b = Build("hut")
    b.fill(0, 0, 0, size, 0, size, "grass_block")
    b.hollow(1, 1, 1, size - 1, 4, size - 1, Material([("cobblestone", 2), ("stone", 1)], seed=seed))
    b.fill(2, 5, 2, size - 2, 5, size - 2, "spruce_planks")
    b.set(size // 2, 2, 1, "oak_door[facing=north,half=lower]")
    b.set(size // 2, 3, 1, "oak_door[facing=north,half=upper]")
    b.set(size // 2, 1, 0, "cobblestone_stairs[facing=south,half=bottom]")
    for x in range(2, size - 1, 2):
        b.set(x, 3, size - 1, "glass_pane")
    b.set(1, 5, 1, "lantern[hanging=false]")
    b.set(0, 1, 0, "oak_log[axis=y]")
    b.set(size, 1, size, "hay_block")
    b.set(size, 1, 0, "composter")
    return b


if __name__ == "__main__":
    finish(build(), "hut")
'''
NOTES = '''A stone hut for a shepherd, with a plank roof. Mail me at someone@example.com.

## Steps

1. Lay the plot, then the walls.

## Variations

- Bigger: `size=11`.

## Common mistakes

- A roof of the wall stone.
'''


class SafetyTests(unittest.TestCase):
    def test_the_recipes_of_the_skill_pass(self):
        folder = os.path.join(_paths.REPO, "references", "recipes")
        for name in ("bridge", "house", "giant-tree"):
            with open(os.path.join(folder, name + ".md"), encoding="utf-8") as f:
                code = recipes.code_of(f.read())
            self.assertEqual(recipes.check(code), [], name)

    def test_what_could_harm_is_refused(self):
        for bad in ("import os", "import subprocess", "from shutil import rmtree", "x = open('a')", "eval('1')",
                    "__import__('os')", "x = ().__class__", "getattr(x, 'y')", "from mcbuild import finish",
                    "from mcbuild.formats import save", "import mcbuild.live", "import urllib.request"):
            with self.subTest(bad=bad):
                self.assertTrue(recipes.check(bad + "\n\ndef build():\n    pass\n"), bad)

    def test_a_build_function_is_needed(self):
        self.assertTrue(recipes.check("from mcbuild import Build\nb = Build('x')\n"))

    def test_a_recipe_that_never_ends_is_stopped(self):
        with self.assertRaises(recipes.RecipeError):
            recipes.run("def build():\n    while True:\n        pass\n", timeout=3)


class ShareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.script = os.path.join(self.tmp, "hut.py")
        self.notes = os.path.join(self.tmp, "notes.md")
        with open(self.script, "w", encoding="utf-8") as f:
            f.write(SCRIPT)
        with open(self.notes, "w", encoding="utf-8") as f:
            f.write(NOTES)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_a_recipe_ready_to_send(self):
        r = recipes.share(self.script, "Shepherd hut", self.notes, author="Sam")
        with open(r["path"], encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text, r["text"])
        for part in ("# Recipe: Shepherd hut", "Shared by Sam", "## Steps", "## Variations", "## Common mistakes", "def build("):
            self.assertIn(part, text)
        self.assertNotIn("sys.path", text)
        self.assertNotIn("finish(", text)
        self.assertNotIn("someone", text)
        self.assertTrue(os.path.isfile(r["picture"]))
        self.assertTrue(r["path"].startswith(os.environ["GABLECRAFT_DIR"]))
        self.assertEqual(recipes.check(recipes.code_of(text)), [])
        q = parse_qs(urlparse(r["url"]).query)
        self.assertEqual(q["title"], ["Recipe: Shepherd hut"])
        self.assertEqual(q["labels"], ["recipe"])
        self.assertIn("Apache", q["body"][0])
        self.assertIn("[ ]", q["body"][0])

    def test_no_name_no_credit(self):
        r = recipes.share(self.script, "Hut", self.notes)
        self.assertIn("Shared by a Gablecraft user", r["text"])

    def test_unsafe_or_incomplete_is_refused(self):
        with open(self.script, "a", encoding="utf-8") as f:
            f.write("\nimport shutil\n")
        with self.assertRaises(recipes.RecipeError):
            recipes.share(self.script, "Hut", self.notes)
        with open(self.notes, "w", encoding="utf-8") as f:
            f.write("Just a hut.\n")
        with self.assertRaises(recipes.RecipeError):
            recipes.share(os.path.join(self.tmp, "missing.py"), "Hut", self.notes)

    def test_the_maintainer_checks_what_arrives(self):
        r = recipes.share(self.script, "Shepherd hut", self.notes, author="Sam")
        got = os.path.join(self.tmp, "got.md")
        shutil.copy(r["path"], got)
        res = recipes.review(got)
        self.assertEqual(res["problems"], [])
        self.assertGreater(res["blocks"], 50)
        self.assertTrue(os.path.isfile(res["picture"]))
        with open(got, "a", encoding="utf-8") as f:
            f.write("\n```python\nimport os\n\ndef build():\n    os.remove('x')\n```\n")
        self.assertTrue(recipes.review(got)["problems"])

    def test_from_the_command_line(self):
        cli = [sys.executable, os.path.join(_paths.SCRIPTS, "mcbuild")]
        out = subprocess.run(cli + ["share", self.script, "--name", "Shepherd hut", "--notes", self.notes],
                             capture_output=True, text=True, timeout=200)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("nothing was sent", out.stdout)
        path = re.search(r"recipe: (.+\.md)", out.stdout).group(1).strip()
        out = subprocess.run(cli + ["check-recipe", path], capture_output=True, text=True, timeout=200)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("no problem found", out.stdout)


class CommunityTests(unittest.TestCase):
    def test_new_starts_from_a_community_recipe(self):
        folder = os.path.join(_paths.REPO, "references", "recipes", "community")
        self.assertTrue(os.path.isfile(os.path.join(folder, "README.md")))
        tmp = tempfile.mkdtemp()
        try:
            src = os.path.join(folder, "zz-test-hut.md")
            r = recipes.share(self._script(tmp), "zz test hut", self._notes(tmp))
            shutil.copy(r["path"], src)
            out = os.path.join(tmp, "mine.py")
            res = subprocess.run([sys.executable, os.path.join(_paths.SCRIPTS, "mcbuild"), "new", "community/zz-test-hut", out],
                                 capture_output=True, text=True, timeout=120)
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(out, encoding="utf-8") as f:
                self.assertIn("def build(", f.read())
        finally:
            if os.path.exists(src):
                os.remove(src)
            shutil.rmtree(tmp, ignore_errors=True)

    def test_new_refuses_a_community_recipe_that_could_harm(self):
        folder = os.path.join(_paths.REPO, "references", "recipes", "community")
        src = os.path.join(folder, "zz-test-bad.md")
        tmp = tempfile.mkdtemp()
        try:
            with open(src, "w", encoding="utf-8") as f:
                f.write("# Recipe: bad\n\n## Steps\n\n```python\nimport os\n\n\ndef build():\n    os.remove('x')\n```\n")
            out = os.path.join(tmp, "bad.py")
            res = subprocess.run([sys.executable, os.path.join(_paths.SCRIPTS, "mcbuild"), "new", "community/zz-test-bad", out],
                                 capture_output=True, text=True, timeout=120)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("import os", res.stderr + res.stdout)
            self.assertFalse(os.path.exists(out))
        finally:
            os.remove(src)
            shutil.rmtree(tmp, ignore_errors=True)

    def _script(self, tmp):
        p = os.path.join(tmp, "hut.py")
        with open(p, "w", encoding="utf-8") as f:
            f.write(SCRIPT)
        return p

    def _notes(self, tmp):
        p = os.path.join(tmp, "notes.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(NOTES)
        return p


if __name__ == "__main__":
    unittest.main()
