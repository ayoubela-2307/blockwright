import importlib.util
import os
import tempfile
import unittest

from _paths import REPO
from mcbuild.formats import save
from mcbuild.render import render

EXAMPLES = ("cottage", "tower", "grove")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, "examples", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, "make_" + name)()


class ExampleTests(unittest.TestCase):
    def test_examples_build_save_and_render(self):
        with tempfile.TemporaryDirectory() as d:
            for name in EXAMPLES:
                with self.subTest(example=name):
                    b = load(name)
                    self.assertTrue(list(b))
                    for ext in ("schem", "litematic", "nbt"):
                        if ext == "nbt" and max(b.bounds()[1]) > 48:
                            continue
                        save(b, os.path.join(d, f"{name}.{ext}"))
                    render(b, os.path.join(d, name + ".png"), view="sw", scale=4)
                    ids = {s.partition("[")[0] for _, s in b}
                    self.assertGreaterEqual(len(ids), 8, ids)


if __name__ == "__main__":
    unittest.main()
