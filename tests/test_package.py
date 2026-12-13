import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

from _paths import REPO

TOOL = os.path.join(REPO, "tools", "package_skill.py")


class PackageTests(unittest.TestCase):
    def test_package_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "skill.zip")
            subprocess.run([sys.executable, TOOL, "--out", out], check=True, capture_output=True)
            self.assertLessEqual(os.path.getsize(out), 5 * 1024 * 1024)
            with zipfile.ZipFile(out) as z:
                names = z.namelist()
            for must in ("gablecraft/SKILL.md", "gablecraft/LICENSE", "gablecraft/NOTICE",
                         "gablecraft/scripts/mcbuild/__init__.py", "gablecraft/references/api.md", "gablecraft/examples/gallery/windmill_farm.py",
                         "gablecraft/textures/default/LICENSE.md", "gablecraft/textures/fallback_colors.json"):
                self.assertIn(must, names)
            for n in names:
                self.assertTrue(n.startswith("gablecraft/"), n)
                parts = n.split("/")
                self.assertFalse(set(parts[1:2]) & {"tests", "docs", "out", "dist", "tools",
                                                    ".superpowers", "sortie", ".git"}, n)
                self.assertNotIn("__pycache__", parts, n)
                self.assertFalse(n.endswith(".pyc"), n)

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = os.path.join(tmp, "a.zip"), os.path.join(tmp, "b.zip")
            for p in (a, b):
                subprocess.run([sys.executable, TOOL, "--out", p], check=True, capture_output=True)
            with open(a, "rb") as fa, open(b, "rb") as fb:
                self.assertEqual(fa.read(), fb.read())


if __name__ == "__main__":
    unittest.main()
