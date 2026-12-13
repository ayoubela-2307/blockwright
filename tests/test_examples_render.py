import importlib.util
import os
import tempfile
import unittest

from _paths import REPO
from mcbuild.formats import save
from mcbuild.render import render

EXAMPLES = ("medieval_house", "deepslate_tower", "giant_tree")          # small ones, saved in every format
GALLERY = ("deepslate_tower", "medieval_house", "stone_bridge", "japanese_pagoda", "fishing_village",
           "giant_tree", "castle_on_hill", "modern_house", "alpine_chalet",
           "nordic_longhouse", "desert_house", "japanese_house", "forest_cottage",
           "coaching_inn", "windmill_farm", "wizard_cliff", "paris_corner")


def load(name, folder):
    import sys
    path = os.path.join(REPO, folder)
    if path not in sys.path:
        sys.path.insert(0, path)
    spec = importlib.util.spec_from_file_location(name, os.path.join(path, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, "make_" + name)()


class ExampleTests(unittest.TestCase):
    def test_examples_build_save_and_render(self):
        with tempfile.TemporaryDirectory() as d:
            for name in EXAMPLES:
                with self.subTest(example=name):
                    b = load(name, os.path.join("examples", "gallery"))
                    self.assertTrue(list(b))
                    for ext in ("schem", "litematic", "nbt"):
                        if ext == "nbt" and max(b.bounds()[1]) > 48:
                            continue
                        save(b, os.path.join(d, f"{name}.{ext}"))
                    render(b, os.path.join(d, name + ".png"), view="sw", scale=4)
                    ids = {s.partition("[")[0] for _, s in b}
                    self.assertGreaterEqual(len(ids), 8, ids)


    def test_gallery_scripts(self):
        from mcbuild.connect import finalize
        from mcbuild.lint import lint
        with tempfile.TemporaryDirectory() as d:
            for name in GALLERY:
                with self.subTest(gallery=name):
                    b = finalize(load(name, os.path.join("examples", "gallery")))
                    ids = {s.partition("[")[0] for _, s in b}
                    self.assertGreaterEqual(len(ids), 12, name)
                    self.assertEqual([i.message for i in lint(b) if i.kind in ("floating", "unknown_block")], [])
                    render(b, os.path.join(d, name + ".png"), view="sw", scale=2)


if __name__ == "__main__":
    unittest.main()
