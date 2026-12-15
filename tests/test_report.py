"""Bug reports about the skill: written for the user to read and send, never sent by the toolkit."""
import os
import subprocess
import sys
import unittest
from urllib.parse import parse_qs, urlparse

import _paths  # noqa: F401
from mcbuild import report


class ReportTests(unittest.TestCase):
    def make(self, **kw):
        args = dict(title="cascade leaks", what="water spills over the bank", steps="nature.cascade(b, ground, [(0, 0), (0, 9)])")
        args.update(kw)
        return report.report(**args)

    def test_the_version_comes_from_the_changelog(self):
        v = report.skill_version()
        self.assertRegex(v, r"^\d+\.\d+\.\d+$")
        with open(os.path.join(_paths.REPO, "CHANGELOG.md"), encoding="utf-8") as f:
            self.assertIn(f"## {v} ", f.read())

    def test_a_link_to_a_new_issue_filled_in(self):
        r = self.make()
        url = urlparse(r["url"])
        self.assertEqual((url.netloc, url.path), ("github.com", "/ayoubela-2307/gablecraft/issues/new"))
        q = parse_qs(url.query)
        self.assertEqual(q["title"], ["cascade leaks"])
        self.assertEqual(q["labels"], ["bug"])
        self.assertIn("water spills over the bank", q["body"][0])
        self.assertIn(report.skill_version(), q["body"][0])
        self.assertIn("nature.cascade", r["text"])

    def test_a_form_that_needs_no_account(self):
        r = self.make()
        url = urlparse(r["form"])
        self.assertEqual((url.netloc, url.path), ("tally.so", "/r/aOBRx2"))
        text = parse_qs(url.query)["report"][0]
        self.assertTrue(text.startswith("cascade leaks\n"))
        self.assertIn("What happened: water spills over the bank", text)
        self.assertNotIn("**", text)
        self.assertNotIn("```", text)
        self.assertIn("read and sent by its user.", text)
        self.assertIn("door_step", parse_qs(urlparse(self.make(expected="door_step")["form"]).query)["report"][0])
        self.assertLess(len(self.make(steps="x = 1\n" * 3000)["form"]), 7000)

    def test_nothing_personal_goes_in(self):
        home = os.path.expanduser("~")
        r = self.make(what=f"crash reading {home}{os.sep}Gablecraft{os.sep}castle.litematic",
                      steps="contact me at someone@example.com")
        for part in (r["text"], r["url"], r["form"]):
            self.assertNotIn(home, part)
            self.assertNotIn("someone@example.com", part)
        self.assertIn("~", r["text"])

    def test_a_long_report_still_fits_in_a_link(self):
        r = self.make(steps="b.set(0, 0, 0, 'stone')\n" * 2000)
        self.assertLess(len(r["url"]), 7000)
        self.assertGreater(len(r["text"]), 20000)               # the whole text stays in the file

    def test_it_is_saved_in_the_shared_folder(self):
        r = self.make()
        self.assertTrue(r["path"].startswith(os.environ["GABLECRAFT_DIR"]))
        with open(r["path"], encoding="utf-8") as f:
            self.assertEqual(f.read(), r["text"])

    def test_a_title_and_what_happened_are_needed(self):
        with self.assertRaises(ValueError):
            report.report("", "something")
        with self.assertRaises(ValueError):
            report.report("a title", " ")

    def test_from_the_command_line(self):
        out = subprocess.run([sys.executable, os.path.join(_paths.SCRIPTS, "mcbuild"), "report", "lint misses a hole",
                              "--what", "a door with no floor", "--expected", "door_step"],
                             capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("https://github.com/ayoubela-2307/gablecraft/issues/new?", out.stdout)
        self.assertIn("https://tally.so/r/aOBRx2?report=", out.stdout)
        self.assertIn("nothing was sent", out.stdout)


if __name__ == "__main__":
    unittest.main()
