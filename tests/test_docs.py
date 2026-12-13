"""The docs cannot drift from the code: snippets run, signatures match, links resolve."""
import contextlib
import glob
import importlib
import inspect
import io
import os
import re
import sys
import tempfile
import unittest

from _paths import REPO, SCRIPTS

REFS = os.path.join(REPO, "references")
CALL_LINE = re.compile(r"^`((?:[A-Za-z_]+\.)+)([A-Za-z_]\w*)\(([^`]*)\)`")
TOOLKIT = ["shapes", "roofs", "elements", "nature", "compose", "paint", "interiors", "study", "props", "trees", "plans", "light", "physics", "stock", "likeness"]
EXTRA = [("families", "family"), ("workflow", "finish"), ("lint", "lint"), ("render", "render"),
         ("render", "render_set"), ("formats", "save"), ("formats", "load"), ("formats", "save_all"),
         ("connect", "finalize"), ("live", "connect"), ("live", "open_file"), ("render", "sheet"),
         ("settings", "get"), ("settings", "update"), ("settings", "find_game"), ("settings", "deliver"), ("versions", "needs"),
         ("versions", "block_version")]


def doc_files(include_readme=False):
    files = sorted(glob.glob(os.path.join(REFS, "**", "*.md"), recursive=True))
    skill = os.path.join(REPO, "SKILL.md")
    if os.path.isfile(skill):
        files.insert(0, skill)
    readme = os.path.join(REPO, "README.md")
    if include_readme and os.path.isfile(readme):
        files.append(readme)
    return files


def python_blocks(path):
    """(line, code) for each ```python block."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    out, code, start = [], None, 0
    for i, line in enumerate(lines, 1):
        if code is None and line.strip() == "```python":
            code, start = [], i + 1
        elif code is not None and line.strip() == "```":
            out.append((start, "\n".join(code)))
            code = None
        elif code is not None:
            code.append(line)
    return out


def run_snippet(code):
    with tempfile.TemporaryDirectory() as d:
        old = os.getcwd()
        os.chdir(d)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(code, "<snippet>", "exec"), {"__name__": "__snippet__"})
        finally:
            os.chdir(old)


def api_lines():
    with open(os.path.join(REFS, "api.md"), encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            m = CALL_LINE.match(line.strip())
            if m:
                yield n, m.group(1).rstrip("."), m.group(2), m.group(3)


def param_names(text):
    names, depth, cur = [], 0, ""
    for ch in text + ",":
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            name = cur.split("=")[0].strip().lstrip("*")
            if name:
                names.append(name)
            cur = ""
        else:
            cur += ch
    return names


def resolve(owner, name):
    if owner == "Build":
        from mcbuild import Build
        return getattr(Build, name)
    if owner == "Material":
        from mcbuild import Material
        return Material if name == "Material" else getattr(Material, name)
    return getattr(importlib.import_module("mcbuild." + owner), name)


class DocsTests(unittest.TestCase):
    def test_python_snippets_run(self):
        for path in doc_files():
            for line, code in python_blocks(path):
                if code.lstrip().startswith("# no-run"):
                    continue
                with self.subTest(file=os.path.relpath(path, REPO), line=line):
                    run_snippet(code)

    def test_api_sheet_matches_code(self):
        found = 0
        for n, owner, name, params in api_lines():
            found += 1
            with self.subTest(line=n, call=f"{owner}.{name}"):
                fn = resolve(owner, name)
                target = fn.__init__ if inspect.isclass(fn) else fn
                real = [p for p in inspect.signature(target).parameters if p != "self"]
                self.assertEqual(param_names(params), real)
        self.assertGreater(found, 40)

    def test_api_sheet_covers_toolkit(self):
        listed = {(o, n) for _, o, n, _ in api_lines()}
        wanted = set(EXTRA)
        for modname in TOOLKIT:
            mod = importlib.import_module("mcbuild." + modname)
            for name, obj in vars(mod).items():
                if inspect.isfunction(obj) and obj.__module__ == mod.__name__ and not name.startswith("_"):
                    wanted.add((modname, name))
        self.assertEqual(sorted(wanted - listed), [])

    def test_relative_links_resolve(self):
        link = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
        for path in doc_files(include_readme=True):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            for target in link.findall(text):
                if "://" in target or target.startswith("mailto:"):
                    continue
                with self.subTest(file=os.path.relpath(path, REPO), link=target):
                    self.assertTrue(os.path.exists(os.path.join(os.path.dirname(path), target)))

    def test_block_state_examples_valid(self):
        from mcbuild.blockstate import normalize
        from mcbuild.render.models import model_for
        from mcbuild.render.textures import TextureChain
        chain = TextureChain()
        with open(os.path.join(REFS, "block-states.md"), encoding="utf-8") as f:
            states = re.findall(r"`(minecraft:[a-z_]+\[[^`\]]*\])`", f.read())
        self.assertGreater(len(states), 15)
        for s in states:
            with self.subTest(state=s):
                self.assertIsNotNone(model_for(normalize(s), chain))


    def test_checklist_matches_lint(self):
        with open(os.path.join(REFS, "critique-checklist.md"), encoding="utf-8") as f:
            text = f.read()
        for kind in ("flat_wall", "flat_roof", "floating", "unknown_block"):
            self.assertIn(kind, text)
        items = re.findall(r"^\d+\. ", text, flags=re.M)
        self.assertTrue(8 <= len(items) <= 15, len(items))

    def test_principles_sections(self):
        with open(os.path.join(REFS, "principles.md"), encoding="utf-8") as f:
            text = f.read()
        for title in ("Depth", "Texture", "Proportions", "Silhouette", "Detail", "Contrast", "Terrain"):
            self.assertRegex(text, r"(?m)^## .*" + title)


    def test_styles_complete(self):
        from mcbuild.material import resolve
        for style in ("medieval", "fantasy", "japanese", "modern", "alpine", "nordic", "desert", "frozen"):
            path = os.path.join(REFS, "styles", style + ".md")
            with self.subTest(style=style):
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                for section in ("## Palette", "## Shapes and roofs", "## Proportions",
                                "## Signature details", "## Avoid"):
                    self.assertIn(section, text)
                blocks = [c for _, c in python_blocks(path) if "def palette():" in c]
                self.assertEqual(len(blocks), 1)
                ns = {}
                exec(blocks[0], ns)
                pal = ns["palette"]()
                self.assertEqual(set(pal) >= {"wall", "frame", "roof", "foundation", "accent"}, True, sorted(pal))
                from mcbuild import Build
                from mcbuild.families import family
                from mcbuild.lint import lint
                b = Build()
                for i, (key, spec) in enumerate(sorted(pal.items())):
                    if key.endswith("_family"):
                        family(spec)                     # a real family name
                        continue
                    fn = resolve(spec)
                    for j in range(6):
                        b.set(i, 0, j, fn(i, 0, j))
                self.assertEqual([x.message for x in lint(b) if x.kind == "unknown_block"], [])


    def test_recipes_build(self):
        from mcbuild.connect import finalize
        from mcbuild.lint import lint
        for recipe in ("house", "tower", "castle", "bridge", "giant-tree"):
            path = os.path.join(REFS, "recipes", recipe + ".md")
            with self.subTest(recipe=recipe):
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                for section in ("## Steps", "## Variations", "## Common mistakes"):
                    self.assertIn(section, text)
                blocks = [c for _, c in python_blocks(path) if "def build(" in c]
                self.assertEqual(len(blocks), 1)
                ns = {}
                exec(blocks[0], ns)
                b = finalize(ns["build"]())
                ids = {s.partition("[")[0] for _, s in b}
                self.assertGreaterEqual(len(ids), 10)
                bad = [i.message for i in lint(b) if i.kind in ("floating", "unknown_block")]
                self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
