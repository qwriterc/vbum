import json
import os
import unittest

from helpers import ROOT, base_scene, build, codes

from factory import anim, bbmodel, mathutil as mu, presets, raster, render, scene as scenemod


class TestMath(unittest.TestCase):
    def test_look_at_points_down_negative_z(self):
        view = mu.mat_look_at((0, 0, 5), (0, 0, 0))
        x, y, z = mu.transform_point(view, (0, 0, 0))
        self.assertAlmostEqual(x, 0.0)
        self.assertAlmostEqual(y, 0.0)
        self.assertLess(z, 0.0)

    def test_euler_order_is_z_then_y_then_x(self):
        m = mu.mat_from_euler_zyx(90, 0, 0)
        v = mu.transform_point(m, (0, -1, 0))
        self.assertAlmostEqual(v[2], -1.0, places=5)  # right-handed +rx: a part hanging on -Y swings to -Z
        self.assertAlmostEqual(v[1], 0.0, places=5)

    def test_perspective_maps_centre_to_centre(self):
        mvp = mu.mat_mul(mu.mat_perspective(45, 0.5625, 0.1, 100),
                         mu.mat_look_at((0, 0, 5), (0, 0, 0)))
        p = raster.project(mvp, (0, 0, 0), 720, 1280)
        self.assertAlmostEqual(p[0], 360, places=3)
        self.assertAlmostEqual(p[1], 640, places=3)


class TestPresets(unittest.TestCase):
    def test_every_body_and_prop_builds(self):
        for name in presets.bodies():
            definition = presets.resolve_model(name)
            model = scenemod.build_model(name, definition)
            self.assertGreater(len(model.parts), 0, name)
            self.assertEqual(model.atlas.size >= 64, True)
        for name in presets.props():
            definition = presets.resolve_model(name)
            model = scenemod.build_model(name, definition)
            self.assertGreater(len(model.parts), 0, name)

    def test_every_motion_produces_movement(self):
        for name in presets.motions():
            best = 0.0
            seen = False
            for i in range(8):
                pose = anim.preset_pose(name, {}, 0.25 + i * 0.5, 4.0)
                seen = seen or bool(pose)
                best = max(best, max((abs(v) for e in pose.values()
                                      for chan in e.values() for v in chan), default=0.0))
            self.assertTrue(seen, "motion %r produced an empty pose" % name)
            self.assertGreater(best, 0.01, "motion %r does nothing" % name)

    def test_every_camera_builds_a_path(self):
        from factory import camera
        data, sc, _ = build(base_scene())
        for name in presets.cameras():
            d = dict(data)
            d["camera"] = {"preset": name}
            sc2 = scenemod.Scene(d)
            sc2.build()
            path = camera.build_path(sc2, d)
            self.assertTrue(path.keys, name)
            eye, tgt, fov = path.sample(1.0)
            self.assertGreater(fov, 0)

    def test_every_sky_parses(self):
        from factory.texture import parse_color
        for name, spec in presets.skies().items():
            parse_color(spec["top"])
            parse_color(spec["horizon"])
            parse_color(spec["bottom"])

    def test_preset_json_files_are_valid(self):
        for f in os.listdir(os.path.join(ROOT, "factory", "presets")):
            if f.endswith(".json"):
                with open(os.path.join(ROOT, "factory", "presets", f), encoding="utf-8") as fh:
                    json.load(fh)


class TestRenderer(unittest.TestCase):
    def test_frame_is_deterministic(self):
        data, sc, _ = build(base_scene())
        a = render.Renderer(scenemod.Scene(data), data)
        b = render.Renderer(scenemod.Scene(data), data)
        f1 = bytes(a.render(1.0).rgb)
        f2 = bytes(b.render(1.0).rgb)
        self.assertEqual(f1, f2)

    def test_frame_is_not_blank(self):
        data, sc, _ = build(base_scene())
        tgt = render.Renderer(scenomd := scenemod.Scene(data), data).render(2.0)
        colours = set()
        step = 3 * 37
        for i in range(0, len(tgt.rgb) - 3, step):
            colours.add(bytes(tgt.rgb[i:i + 3]))
        self.assertGreater(len(colours), 8, "frame looks flat")

    def test_png_has_a_signature_and_size(self):
        png = raster.png_bytes(4, 4, bytearray(48))
        self.assertTrue(png.startswith(b"\x89PNG"))
        self.assertIn(b"IHDR", png[:32])

    def test_palette_name_renders_like_its_colour(self):
        hexed = base_scene()
        hexed["world"]["ground"]["color"] = "#224422"
        named = base_scene(palette={"grass": "#224422"})
        named["world"]["ground"]["color"] = "grass"
        d1, _, _ = build(hexed)
        d2, _, _ = build(named)
        f1 = bytes(render.Renderer(scenemod.Scene(d1), d1).render(1.5).rgb)
        f2 = bytes(render.Renderer(scenemod.Scene(d2), d2).render(1.5).rgb)
        self.assertEqual(f1, f2)

    def test_bbmodel_export_is_readable(self):
        data, sc, _ = build(base_scene())
        out = os.path.join(ROOT, "output", "test_export.bbmodel")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        model = sc.models["humanoid_basic"]
        bbmodel.export(model, data, out)
        with open(out, encoding="utf-8") as fh:
            doc = json.load(fh)
        self.assertIn("elements", doc)
        face = doc["elements"][0]["faces"]["north"]
        self.assertEqual(len(face["uv"]), 4)
        os.remove(out)


class TestBeats(unittest.TestCase):
    """A preset with "at" is a beat: it plays only inside its window."""

    def _pose(self, t):
        data, sc, _ = build(base_scene(animation={"all": [
            {"preset": "wave", "at": 3.0, "length": 1.0}]}))
        rd = render.Renderer(sc, data)
        return rd.actor_pose(sc.actors[0], t)

    def test_beat_is_silent_before_it_starts(self):
        self.assertEqual(self._pose(1.0), {})

    def test_beat_moves_the_actor_inside_its_window(self):
        self.assertTrue(self._pose(3.4))

    def test_beat_is_silent_after_it_ends(self):
        self.assertEqual(self._pose(5.0), {})

    def test_beat_past_the_clip_is_refused(self):
        import copy
        from factory import normalize, report as reportmod, validate
        data = base_scene(animation={"all": [
            {"preset": "wave", "at": 5.5, "length": 2.0}]})
        rep = reportmod.Report()
        normalised = normalize.normalize(copy.deepcopy(data), rep)
        validate.validate(normalised, data, rep)
        self.assertIn("motion_time", codes(rep))


if __name__ == "__main__":
    unittest.main()
