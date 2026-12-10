import glob
import os
import re
import unittest

from _paths import REPO

SKILL = os.path.join(REPO, "SKILL.md")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def split():
    text = read(SKILL)
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    assert m, "SKILL.md must start with YAML frontmatter"
    meta = {}
    for line in m.group(1).split("\n"):
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    return meta, m.group(2)


class SkillTests(unittest.TestCase):
    def test_frontmatter(self):
        meta, _ = split()
        self.assertRegex(meta.get("name", ""), r"^[a-z0-9-]{1,64}$")
        desc = meta.get("description", "")
        self.assertLessEqual(len(desc), 1024)
        for word in ("Minecraft", ".schem", ".litematic", ".nbt"):
            self.assertIn(word, desc)

    def test_body_size(self):
        _, body = split()
        self.assertLessEqual(len(body.split("\n")), 500)

    def test_both_modes(self):
        _, body = split()
        self.assertIn("## Direct mode", body)
        self.assertIn("## Subagent mode", body)
        low = body.lower()
        self.assertIn("offer both modes", low)
        self.assertIn("recommend", low)
        self.assertIn("the user chooses", low)

    def test_every_reference_linked(self):
        _, body = split()
        for path in glob.glob(os.path.join(REPO, "references", "**", "*.md"), recursive=True):
            rel = os.path.relpath(path, REPO).replace(os.sep, "/")
            self.assertIn(rel, body)

    def test_cli_from_another_folder(self):
        import subprocess, sys, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "mcbuild"), "--help"],
                               cwd=tmp, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_subagent_fallback_and_critic(self):
        _, body = split()
        self.assertIn("without it, say so in one line and use direct mode", body)
        self.assertIn("independent critic subagent", body)

    def test_brief_placeholders(self):
        text = read(os.path.join(REPO, "references", "subagent-brief.md"))
        for ph in ("{skill_dir}", "{zone}", "{origin}", "{size}", "{style}", "{palette}", "{part}"):
            self.assertIn(ph, text)
        self.assertIn("make_part() -> Build", text)


if __name__ == "__main__":
    unittest.main()
