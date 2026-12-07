"""Shared helpers for the tests."""

import copy
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from factory import normalize, report, scene as scenemod, safety  # noqa: E402


def base_scene(**over):
    data = {
        "schema_version": "1.0",
        "meta": {"name": "t", "orientation": "vertical", "duration": 6, "fps": 12,
                 "seed": 1, "loop": True},
        "world": {"sky": {"preset": "day_clear"}, "ground": {"pattern": "grass"}},
        "actors": [{"model": "humanoid_basic", "name": "a", "at": [0, 0, 0], "facing": "north"}],
        "animation": {"all": [{"preset": "idle_breath"}]},
        "camera": {"preset": "push_in"},
    }
    for k, v in over.items():
        data[k] = v
    return data


def build(data):
    """Normalise, build the scene and run the safety pass like the CLI does."""
    rep = report.Report()
    d = normalize.normalize(copy.deepcopy(data), rep)
    sc = scenemod.Scene(d)
    sc.build()
    for _ in range(3):
        if not safety.run(sc, d, rep):
            break
        sc = scenemod.Scene(d)
        sc.build()
    return d, sc, rep


def codes(rep):
    return {i["code"] for i in rep.items}


def write_scene(data, name="scene.json"):
    path = os.path.join(tempfile.mkdtemp(), name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    return path


def read_fixture(name):
    path = os.path.join(ROOT, "tests", "fixtures", name)
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)
