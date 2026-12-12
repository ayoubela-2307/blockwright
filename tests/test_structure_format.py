"""Minecraft 26.3 renamed the palette keys of structure files (Name -> id, Properties -> properties)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from mcbuild import Build  # noqa: E402
from mcbuild.formats import load, save  # noqa: E402
from mcbuild.nbt import read_nbt  # noqa: E402

LOG = "minecraft:oak_log[axis=x]"


def saved(ext, version):
    b = Build("t")
    b.set(0, 0, 0, LOG)
    b.set(1, 0, 0, "minecraft:stone")
    path = os.path.join(tempfile.mkdtemp(), "t" + ext)
    save(b, path, version=version)
    return path


class StructureKeys(unittest.TestCase):
    def keys(self, version):
        return {str(k) for e in read_nbt(saved(".nbt", version))[1]["palette"] for k in e}

    def test_new_keys_from_26_3(self):
        self.assertEqual(self.keys("26.3"), {"id", "properties"})
        self.assertEqual(self.keys("26.4"), {"id", "properties"})

    def test_old_keys_before(self):
        self.assertEqual(self.keys("26.2"), {"Name", "Properties"})

    def test_both_load(self):
        for v in ("1.21.1", "26.2", "26.3"):
            self.assertIn(LOG, load(saved(".nbt", v)).blocks.values(), v)

    def test_litematica_keeps_the_old_keys(self):
        region = next(iter(read_nbt(saved(".litematic", "26.3"))[1]["Regions"].values()))
        self.assertEqual({str(k) for e in region["BlockStatePalette"] for k in e}, {"Name", "Properties"})


if __name__ == "__main__":
    unittest.main()
