"""Issue collection, the safety score and report.txt."""

import os


class Report:
    def __init__(self):
        self.items = []
        self.checks_run = 0

    def add(self, level, code, path, en, ar):
        self.items.append({"level": level, "code": code, "path": path, "en": en, "ar": ar})

    def error(self, code, path, en, ar):
        self.add("error", code, path, en, ar)

    def warn(self, code, path, en, ar):
        self.add("warn", code, path, en, ar)

    def fix(self, code, path, en, ar):
        self.add("fix", code, path, en, ar)

    @property
    def errors(self):
        return [i for i in self.items if i["level"] == "error"]

    @property
    def warnings(self):
        return [i for i in self.items if i["level"] == "warn"]

    @property
    def fixes(self):
        return [i for i in self.items if i["level"] == "fix"]

    def ok(self):
        return not self.errors

    def score(self):
        s = 100
        s -= 22 * len(self.errors)
        s -= 4 * min(len(self.warnings), 8)
        s -= 1 * min(len(self.fixes), 10)
        return max(0, min(100, s))

    def render(self, title="report"):
        lines = [title, "=" * len(title), ""]
        if not self.items:
            lines.append("No issues.")
        for it in self.items:
            tag = {"error": "ERROR", "warn": "WARN ", "fix": "FIX  "}[it["level"]]
            lines.append("%s %-18s %-28s %s" % (tag, it["code"], it["path"], it["en"]))
            lines.append(" " * 6 + it["ar"])
        lines.append("")
        lines.append("checks: %d   errors: %d   warnings: %d   auto-fixes: %d   safety: %d/100"
                     % (self.checks_run, len(self.errors), len(self.warnings), len(self.fixes), self.score()))
        return "\n".join(lines) + "\n"

    def write(self, path, title="report"):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.render(title))
        return path
