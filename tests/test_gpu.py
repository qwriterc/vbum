"""GPU backend parity: the torch rasteriser must match the pure-Python one.

torch is a hard requirement here: the tests compare both backends pixel by
pixel, so a missing torch fails instead of quietly skipping the comparison.
"""

import unittest

import torch

from factory import gpu, raster


class RasterParityTest(unittest.TestCase):
    def target(self, w, h, bg):
        cpu = raster.Target(w, h)
        cpu.clear(bg)
        g = gpu.Target(w, h, dev=torch.device("cpu"))
        g.clear(bg)
        return cpu, g

    def test_clear(self):
        bg = bytes([10, 20, 30]) * (8 * 4)
        cpu, g = self.target(8, 4, bg)
        self.assertEqual(bytes(cpu.rgb), g.pixels())

    def test_flat_triangle_matches(self):
        bg = bytes([10, 20, 30]) * (12 * 10)
        cpu, g = self.target(12, 10, bg)
        tri = (1.2, 1.7, 0.5, 10.3, 2.1, 0.5, 4.4, 8.6, 0.5)
        for tgt, mod in ((cpu, raster), (g, gpu)):
            mod.draw_triangle(tgt, *tri, 0, 0, 0, 0, 0, 0, b"\x00" * 12, 2, 2,
                              0.8, (200, 200, 200), 0.0, flat=(120, 40, 60))
        self.assertEqual(bytes(cpu.rgb), g.pixels())

    def test_textured_triangle_matches(self):
        bg = bytes([0, 0, 0]) * (20 * 18)
        cpu, g = self.target(20, 18, bg)
        tri = (1.2, 1.7, 0.8, 18.3, 2.1, 0.4, 8.4, 16.6, 0.9)
        tex = bytes([(i * 7) % 256 for i in range(4 * 4 * 3)])
        for tgt, mod in ((cpu, raster), (g, gpu)):
            mod.draw_triangle(tgt, *tri, 0.1, 0.9, 0.8, 0.2, 0.5, 0.5, tex, 4, 4,
                              0.9, (10, 20, 30), 0.25)
        self.assertEqual(bytes(cpu.rgb), g.pixels())

    def test_shadow_matches(self):
        bg = bytes([120, 150, 90]) * (20 * 18)
        cpu, g = self.target(20, 18, bg)
        tri = (1.2, 1.7, 0.8, 18.3, 2.1, 0.4, 8.4, 16.6, 0.9)
        tex = bytes([0, 0, 0, 255, 255, 255, 60, 60, 60, 128, 128, 128] * 4)
        for tgt, mod in ((cpu, raster), (g, gpu)):
            mod.draw_triangle_shadow(tgt, *tri, 0.1, 0.9, 0.8, 0.2, 0.5, 0.5, tex, 4, 0.6)
        self.assertEqual(bytes(cpu.rgb), g.pixels())

    def test_full_frame_close_to_cpu(self):
        from tests.helpers import build
        import json
        import os
        from factory import render

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "examples", "01_single_character.json")) as fh:
            data = json.load(fh)
        d, sc, _ = build(data)
        cpu = render.Renderer(sc, d, gpu=False)
        g = render.Renderer(sc, d, gpu=True)
        self.assertTrue(g.gpu)
        a = bytes(cpu.render(2.5).rgb)
        b = bytes(g.render(2.5).rgb)
        self.assertEqual(len(a), len(b))
        mean = sum(abs(x - y) for x, y in zip(a, b)) / float(len(a))
        # only grazing-angle texels at the horizon may differ by a pixel
        self.assertLess(mean, 0.5)


if __name__ == "__main__":
    unittest.main()
