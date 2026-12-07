import copy
import json
import os
import unittest

from helpers import ROOT, base_scene

from factory import docs, load, normalize, report, schema, validate


class TestDocsAreGenerated(unittest.TestCase):
    def test_guide_on_disk_matches_the_schema(self):
        with open(os.path.join(ROOT, "SCENE_GUIDE.md"), encoding="utf-8") as fh:
            on_disk = fh.read()
        self.assertEqual(on_disk, schema.docs_markdown(),
                         "SCENE_GUIDE.md is stale: run `python -c \"from factory import docs; docs.write_all()\"`")

    def test_writer_prompt_lists_the_whole_library(self):
        prompt = docs.writer_prompt()
        from factory import presets
        for group, names in presets.catalogue().items():
            for name in names:
                self.assertIn(name, prompt, "%s preset %r is missing from the writer prompt" % (group, name))

    def test_operator_prompt_forbids_editing(self):
        text = docs.operator_prompt()
        self.assertIn("may not edit", text)
        self.assertIn("python -m factory check", text)


class TestNormalize(unittest.TestCase):
    def test_defaults_are_filled(self):
        rep = report.Report()
        d = normalize.normalize({"schema_version": "1.0", "actors": [{"model": "mage"}]}, rep)
        self.assertEqual(d["meta"]["orientation"], "vertical")
        self.assertEqual(d["meta"]["fps"], 24)
        self.assertTrue(d["meta"]["loop"])
        self.assertEqual(len(d["shots"]), 5)

    def test_unknown_orientation_is_fixed(self):
        rep = report.Report()
        d = normalize.normalize({"schema_version": "1.0", "meta": {"orientation": "square"},
                                 "actors": [{"model": "mage"}]}, rep)
        self.assertEqual(d["meta"]["orientation"], "vertical")
        self.assertIn("meta.orientation", {i["code"] for i in rep.items})

    def test_duration_is_clamped(self):
        rep = report.Report()
        d = normalize.normalize({"schema_version": "1.0", "meta": {"duration": 900},
                                 "actors": [{"model": "mage"}]}, rep)
        self.assertEqual(d["meta"]["duration"], 120)

    def test_motion_string_becomes_an_object(self):
        rep = report.Report()
        d = normalize.normalize({"schema_version": "1.0", "actors": [{"model": "mage"}],
                                 "animation": {"all": ["walk_cycle"]}}, rep)
        self.assertEqual(d["animation"]["all"][0]["preset"], "walk_cycle")

    def test_camera_path_is_sorted(self):
        rep = report.Report()
        d = normalize.normalize({"schema_version": "1.0", "actors": [{"model": "mage"}],
                                 "camera": {"path": [
                                     {"t": 4, "pos": [0, 2, 6]},
                                     {"t": 0, "pos": [0, 2, 8]}]}}, rep)
        self.assertEqual([k["t"] for k in d["camera"]["path"]], [0, 4])


class TestValidate(unittest.TestCase):
    def _run(self, data):
        rep = report.Report()
        d = normalize.normalize(copy.deepcopy(data), rep)
        validate.validate(d, data, rep, ROOT)
        return rep

    def test_unknown_key_is_refused_with_a_suggestion(self):
        data = base_scene()
        data["meta"]["duraton"] = 8
        rep = self._run(data)
        codes = {(i["code"], i["path"]) for i in rep.items}
        self.assertIn(("unknown_key", "meta.duraton"), codes)
        self.assertIn("duration", rep.render())

    def test_missing_actors_is_refused(self):
        data = base_scene()
        data["actors"] = []
        rep = self._run(data)
        self.assertIn("actors", {i["code"] for i in rep.items})

    def test_unknown_model_suggests_the_closest_name(self):
        data = base_scene(actors=[{"model": "mag", "name": "a"}])
        rep = self._run(data)
        self.assertIn("mage", rep.render())

    def test_non_ascii_text_is_refused(self):
        data = base_scene(text={"title": "مرحبا"})
        rep = self._run(data)
        self.assertIn("text_charset", {i["code"] for i in rep.items})

    def test_bad_colour_is_refused(self):
        data = base_scene()
        data["world"]["ground"]["color"] = "green"
        rep = self._run(data)
        self.assertIn("color", {i["code"] for i in rep.items})

    def test_palette_names_are_colours(self):
        # SCENE_GUIDE.md: palette names may be used "anywhere a colour is accepted".
        data = base_scene(palette={"grass": "#224422"})
        data["world"]["ground"]["color"] = "grass"
        self.assertTrue(self._run(data).ok())
        data["world"]["ground"]["color"] = "$grass"
        self.assertTrue(self._run(data).ok())

    def test_unknown_palette_name_is_refused(self):
        data = base_scene(palette={"grass": "#224422"})
        data["world"]["ground"]["color"] = "moss"
        rep = self._run(data)
        self.assertIn(("color", "world.ground.color"),
                      {(i["code"], i["path"]) for i in rep.items})
        self.assertIn("grass", rep.render())

    def test_very_short_duration_is_refused(self):
        data = base_scene()
        data["meta"]["duration"] = 2
        rep = self._run(data)
        self.assertFalse(rep.ok())

    def test_out_of_range_number_is_clamped_not_refused(self):
        data = base_scene()
        data["meta"]["fps"] = 400
        rep = report.Report()
        d = normalize.normalize(copy.deepcopy(data), rep)
        validate.validate(d, data, rep, ROOT)
        self.assertTrue(rep.ok())
        self.assertIn("clamp", {i["code"] for i in rep.items})
        self.assertEqual(d["meta"]["fps"], 60)


class TestLoad(unittest.TestCase):
    def test_missing_version_is_refused(self):
        import tempfile
        path = os.path.join(tempfile.mkdtemp(), "s.json")
        with open(path, "w") as fh:
            json.dump({"meta": {}, "actors": []}, fh)
        with self.assertRaises(load.SceneError):
            load.read(path)

    def test_broken_json_names_the_line(self):
        import tempfile
        path = os.path.join(tempfile.mkdtemp(), "s.json")
        with open(path, "w") as fh:
            fh.write('{"schema_version": "1.0",}')
        with self.assertRaises(load.SceneError) as ctx:
            load.read(path)
        self.assertIn("line", str(ctx.exception))

    def test_future_version_is_refused(self):
        import tempfile
        path = os.path.join(tempfile.mkdtemp(), "s.json")
        with open(path, "w") as fh:
            json.dump({"schema_version": "2.0"}, fh)
        with self.assertRaises(load.SceneError):
            load.read(path)


if __name__ == "__main__":
    unittest.main()
