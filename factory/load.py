"""Read scene.json, check the schema version and reject junk early."""

import json
import os

from . import SCHEMA_VERSION, SUPPORTED_SCHEMA_VERSIONS


class SceneError(Exception):
    """A scene that cannot be used at all."""

    def __init__(self, message, code="load", path=""):
        Exception.__init__(self, message)
        self.code = code
        self.path = path


def read(path):
    if not os.path.exists(path):
        raise SceneError("file not found: %s" % path, "missing_file", path)
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            raw = fh.read()
    except UnicodeDecodeError:
        raise SceneError("%s is not UTF-8 text; save it as UTF-8 JSON" % path, "encoding", path)
    if not raw.strip():
        raise SceneError("%s is empty" % path, "empty", path)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SceneError("invalid JSON at line %d column %d: %s" % (exc.lineno, exc.colno, exc.msg),
                         "bad_json", path)
    if not isinstance(data, dict):
        raise SceneError("the top level of scene.json must be an object, got %s"
                         % type(data).__name__, "shape", path)
    version = data.get("schema_version")
    if version is None:
        raise SceneError('missing "schema_version": the first line must be "schema_version": "%s"'
                         % SCHEMA_VERSION, "schema_version", "schema_version")
    if not isinstance(version, str):
        raise SceneError('"schema_version" must be a string such as "%s"' % SCHEMA_VERSION,
                         "schema_version", "schema_version")
    if version not in SUPPORTED_SCHEMA_VERSIONS:
        raise SceneError('schema_version "%s" is not supported; this factory reads %s'
                         % (version, ", ".join(SUPPORTED_SCHEMA_VERSIONS)),
                         "schema_version", "schema_version")
    return data, raw


def sha256(text):
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
