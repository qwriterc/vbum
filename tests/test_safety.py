import copy
import os
import unittest

from helpers import base_scene, build, codes


class TestGroundAndFloat(unittest.TestCase):
    def test_sunk_actor_is_lifted(self):
        data = base_scene()
        data["actors"] = [{"model": "humanoid_basic", "name": "a", "at": [0, -1.0, 0]}]
        _, sc, rep = build(data)
        self.assertIn("sink", codes(rep))
        self.assertAlmostEqual(sc.actors[0].at[1], 0.0, places=2)

    def test_floating_actor_is_dropped(self):
        data = base_scene()
        data["actors"] = [{"model": "humanoid_basic", "name": "a", "at": [0, 2.0, 0]}]
        _, sc, rep = build(data)
        self.assertIn("float", codes(rep))
        self.assertAlmostEqual(sc.actors[0].at[1], 0.0, places=2)

    def test_floating_prop_is_dropped(self):
        data = base_scene()
        data["world"]["props"] = [{"preset": "rock", "at": [3, 3, -3]}]
        _, sc, rep = build(data)
        self.assertIn("prop_float", codes(rep))
        self.assertAlmostEqual(sc.props[0].at[1], 0.0, places=2)


class TestOverlap(unittest.TestCase):
    def test_two_actors_in_one_spot_are_separated(self):
        data = base_scene(actors=[
            {"model": "humanoid_basic", "name": "a", "at": [0, 0, 0]},
            {"model": "humanoid_basic", "name": "b", "at": [0, 0, 0]},
        ])
        _, sc, rep = build(data)
        self.assertIn("actor_overlap", codes(rep))
        d = abs(sc.actors[0].at[0] - sc.actors[1].at[0]) + abs(sc.actors[0].at[2] - sc.actors[1].at[2])
        self.assertGreater(d, 0.4)

    def test_actor_inside_prop_warns(self):
        data = base_scene(actors=[{"model": "humanoid_basic", "name": "a", "at": [0, 0, 0]}])
        data["world"]["props"] = [{"preset": "house_small", "at": [0, 0, 0]}]
        _, _, rep = build(data)
        self.assertIn("actor_prop", codes(rep))


class TestCamera(unittest.TestCase):
    def test_camera_inside_actor_is_pushed_out(self):
        data = base_scene(camera={"path": [
            {"t": 0, "pos": [0, 1, 0], "target": [0, 1, -1]},
        ]})
        _, sc, rep = build(data)
        from factory import camera as camlib, safety
        path = camlib.build_path(sc, sc.data)
        eye, _, _ = path.sample(0.0)
        lo, hi = safety.union(safety.actor_boxes(sc, sc.actors[0], 0.0))
        inside = all(lo[i] - 0.12 <= eye[i] <= hi[i] + 0.12 for i in range(3))
        self.assertFalse(inside, "camera was left inside the actor")
        self.assertNotIn("camera_inside", codes(rep))

    def test_camera_below_floor_is_refused(self):
        data = base_scene(camera={"path": [
            {"t": 0, "pos": [0, -1, 6], "target": [0, 1, 0]},
        ]})
        _, _, rep = build(data)
        self.assertIn("camera_below", codes(rep))

    def test_camera_path_is_never_shared_between_scenes(self):
        # A cache keyed by id(scene) hands a later Scene the old scene's camera
        # once its address is reused, so the checks inspect the wrong path.
        from factory import safety
        low = base_scene(camera={"path": [
            {"t": 0, "pos": [0, -1, 6], "target": [0, 1, 0]},
        ]})
        _, s1, _ = build(low)
        a = safety._renderer(s1, s1.data)
        _, s2, _ = build(base_scene())
        b = safety._renderer(s2, s2.data)
        self.assertIsNot(a, b)
        eye, _, _ = b.path.sample(0.0)
        self.assertGreaterEqual(eye[1], 0.05, "second scene got the first scene's camera")
        self.assertFalse(hasattr(safety, "_renderer_cache"))


class TestJointsAndKeys(unittest.TestCase):
    def test_joint_limit_is_clamped(self):
        data = base_scene(animation={"a": {"channels": {"leg_l": {"rotation": [
            {"t": 0, "v": [0, 0, 0]}, {"t": 2, "v": [320, 0, 0]}, {"t": 4, "v": [0, 0, 0]}]}}}})
        _, _, rep = build(data)
        self.assertIn("joint_limit", codes(rep))

    def test_single_frame_spin_is_slowed(self):
        data = base_scene(animation={"a": {"channels": {"head": {"rotation": [
            {"t": 0, "v": [0, 0, 0]}, {"t": 0.02, "v": [0, 70, 0]}]}}}})
        _, _, rep = build(data)
        self.assertIn("key_speed", codes(rep))

    def test_loop_is_closed(self):
        data = base_scene(animation={"a": {"channels": {"head": {"rotation": [
            {"t": 0, "v": [0, 0, 0]}, {"t": 3, "v": [0, 40, 0]}, {"t": 6, "v": [0, 25, 0]}]}}}})
        d, _, rep = build(data)
        self.assertIn("loop_closure", codes(rep))
        last = d["animation"]["a"]["channels"]["head"]["rotation"][-1]["v"]
        self.assertEqual(last, [0, 0, 0])


class TestWorldBounds(unittest.TestCase):
    def test_far_actor_widens_the_floor(self):
        data = base_scene(actors=[{"model": "humanoid_basic", "name": "a", "at": [70, 0, 0]}])
        d, _, rep = build(data)
        self.assertIn("ground_bounds", codes(rep))
        self.assertGreater(d["world"]["ground"]["size"], 70)

    def test_huge_scale_is_refused(self):
        data = base_scene(actors=[{"model": "humanoid_basic", "name": "a", "at": [0, 0, 0], "scale": 9}])
        _, _, rep = build(data)
        self.assertIn("scale", codes(rep))


class TestSceneQuality(unittest.TestCase):
    def test_still_stage_warns_no_motion(self):
        _, _, rep = build(base_scene(animation={}))
        self.assertIn("no_motion", codes(rep))

    def test_animated_actor_is_not_reported_as_still(self):
        _, _, rep = build(base_scene())
        self.assertNotIn("no_motion", codes(rep))

    def test_lone_actor_without_props_warns_empty_scene(self):
        _, _, rep = build(base_scene())
        self.assertIn("empty_scene", codes(rep))

    def test_a_prop_fills_the_stage(self):
        data = base_scene()
        data["world"]["props"] = [{"preset": "rock", "at": [3, 0, -3]}]
        _, _, rep = build(data)
        self.assertNotIn("empty_scene", codes(rep))

    def test_strict_refuses_a_still_empty_scene(self):
        meta = {"name": "t", "orientation": "vertical", "duration": 6, "fps": 12,
                "seed": 1, "loop": True, "safety": "strict"}
        _, _, rep = build(base_scene(animation={}, meta=meta))
        self.assertFalse(rep.ok())


class TestShippedExamples(unittest.TestCase):
    def test_examples_raise_no_quality_warning(self):
        import glob
        from helpers import ROOT
        from factory import load, normalize, report, scene as scenemod, safety
        paths = sorted(glob.glob(os.path.join(ROOT, "examples", "*.json")))
        self.assertTrue(paths)
        for path in paths:
            rep = report.Report()
            data, _ = load.read(path)
            data = normalize.normalize(data, rep)
            sc = scenemod.Scene(data)
            sc.build()
            safety.run(sc, data, rep)
            quality = [i["code"] for i in rep.warnings
                       if i["code"] in ("no_motion", "empty_scene")]
            self.assertEqual(quality, [], path)


if __name__ == "__main__":
    unittest.main()
