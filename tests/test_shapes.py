import unittest

import _paths  # noqa: F401
from mcbuild import Build, Material
from mcbuild import shapes


def cells(b):
    return {p for p, _ in b}


def no_gaps(points):
    pts = sorted(points)
    return pts


class ShapeTests(unittest.TestCase):
    def test_line_endpoints_and_length(self):
        b = Build()
        n = shapes.line(b, (0, 0, 0), (10, 3, -4), "stone")
        c = cells(b)
        self.assertIn((0, 0, 0), c)
        self.assertIn((10, 3, -4), c)
        self.assertEqual(n, 11)
        self.assertEqual(len(c), 11)
        order = sorted(c)                       # x strictly increases by 1 here
        for a, bb in zip(order, order[1:]):
            self.assertTrue(all(abs(i - j) <= 1 for i, j in zip(a, bb)))

    def test_line_radius(self):
        b = Build()
        shapes.line(b, (0, 0, 0), (10, 0, 0), "stone", radius=1.5)
        self.assertIn((5, 1, 1), cells(b))
        self.assertNotIn((5, 3, 0), cells(b))

    def test_cylinder_counts(self):
        b = Build()
        shapes.cylinder(b, 0, 0, 0, 3, 3, "stone")
        layers = [{(x, z) for x, y, z in cells(b) if y == k} for k in range(4)]
        self.assertTrue(all(layer == layers[0] for layer in layers))
        self.assertTrue(all((-x, z) in layers[0] and (x, -z) in layers[0] for x, z in layers[0]))
        h = Build()
        shapes.cylinder(h, 0, 0, 0, 0, 3, "stone", hollow=True)
        self.assertNotIn((0, 0, 0), cells(h))
        self.assertIn((3, 0, 0), cells(h))

    def test_sphere_symmetry_and_hollow(self):
        b = Build()
        shapes.sphere(b, 0, 0, 0, 5, "stone")
        c = cells(b)
        for x, y, z in c:
            self.assertIn((-x, y, z), c)
            self.assertIn((x, -y, z), c)
            self.assertIn((x, y, -z), c)
        h = Build()
        shapes.sphere(h, 0, 0, 0, 5, "stone", hollow=True)
        hc = cells(h)
        self.assertTrue(hc < c)
        for x, y, z in hc:
            nbrs = [(x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)]
            self.assertFalse(all(n in c for n in nbrs))

    def test_sphere_negative_fractional_centre(self):
        b = Build()
        shapes.sphere(b, -10.5, 64, -3.5, 2, "stone")
        c = cells(b)
        self.assertTrue(c)
        for x, y, z in c:                       # mirror across x=-10.5 and z=-3.5
            self.assertIn((-21 - x, y, z), c)
            self.assertIn((x, y, -7 - z), c)
            self.assertIn((x, 128 - y, z), c)

    def test_dome_only_upper(self):
        b = Build()
        shapes.dome(b, 0, 10, 0, 4, "stone")
        self.assertTrue(all(y >= 10 for _, y, _ in cells(b)))
        self.assertIn((0, 14, 0), cells(b))

    def test_ellipsoid_parts(self):
        b = Build()
        shapes.ellipsoid(b, 0, 0, 0, 4, 2, 3, "stone", part="lower")
        self.assertTrue(all(y <= 0 for _, y, _ in cells(b)))
        self.assertIn((4, 0, 0), cells(b))
        self.assertNotIn((5, 0, 0), cells(b))

    def test_cone_tip(self):
        b = Build()
        shapes.cone(b, 0, 0, 0, 6, 3, "stone")
        c = cells(b)
        self.assertEqual({(x, z) for x, y, z in c if y == 5}, {(0, 0)})
        self.assertIn((3, 0, 0), c)
        self.assertNotIn((4, 0, 0), c)

    def test_torus(self):
        b = Build()
        shapes.torus(b, 0, 0, 0, 6, 1.5, "stone")
        c = cells(b)
        self.assertIn((6, 0, 0), c)
        self.assertNotIn((0, 0, 0), c)

    def test_arch_opening(self):
        b = Build()
        shapes.arch(b, 0, 0, 8, 0, 0, 4, 1, "stone")
        c = cells(b)
        self.assertIn((0, 0, 0), c)
        self.assertIn((8, 0, 0), c)
        self.assertNotIn((4, 1, 0), c)
        self.assertIn((4, 4, 0), c)
        d = Build()
        shapes.arch(d, 0, 0, 8, 0, 0, 4, 1, "stone", depth=3)
        self.assertIn((4, 4, 2), cells(d))

    def test_prism_triangle(self):
        b = Build()
        shapes.prism(b, [(0, 0), (8, 0), (0, 8)], 0, 1, "stone")
        c = cells(b)
        self.assertIn((1, 0, 1), c)
        self.assertNotIn((7, 0, 7), c)
        self.assertEqual({y for _, y, _ in c}, {0, 1})

    def test_degenerate_shapes(self):
        b = Build()
        self.assertEqual(shapes.sphere(b, 0, 0, 0, 0, "stone"), 1)
        b = Build()
        self.assertEqual(shapes.line(b, (1, 1, 1), (1, 1, 1), "stone"), 1)
        b = Build()
        shapes.cylinder(b, 0, 0, 5, 5, 2, "stone")
        self.assertEqual({y for _, y, _ in cells(b)}, {5})
        with self.assertRaisesRegex(ValueError, "at least 3 points"):
            shapes.prism(Build(), [(0, 0), (1, 1)], 0, 1, "stone")
        with self.assertRaises(ValueError):
            shapes.sphere(Build(), 0, 0, 0, -1, "stone")

    def test_bezier_passes_endpoints(self):
        b = Build()
        shapes.bezier(b, [(0, 0, 0), (5, 10, 0), (10, 0, 0)], "stone")
        c = cells(b)
        self.assertIn((0, 0, 0), c)
        self.assertIn((10, 0, 0), c)
        self.assertTrue(any(y >= 4 for _, y, _ in c))
        for p in c:                                     # every cell touches another one
            self.assertTrue(any(q != p and all(abs(i - j) <= 1 for i, j in zip(p, q)) for q in c))

    def test_shapes_accept_material(self):
        b = Build()
        shapes.sphere(b, 0, 0, 0, 4, Material(["stone", "cobblestone"]))
        self.assertEqual({s for _, s in b}, {"minecraft:stone", "minecraft:cobblestone"})


if __name__ == "__main__":
    unittest.main()
