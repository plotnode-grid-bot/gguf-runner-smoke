"""Structure checks for v3-round.yml and v3-set-run.yml.

The YAML parse uses PyYAML when it is installed (skipped otherwise). The text
checks need only the standard library.
"""
import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WF = ROOT / ".github" / "workflows"
ROUND = WF / "v3-round.yml"
SET_RUN = WF / "v3-set-run.yml"
V3_RUN = WF / "v3-run.yml"

try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:  # pragma: no cover - depends on the machine
    HAVE_YAML = False


def load(path):
    import yaml
    doc = yaml.safe_load(path.read_text())
    if True in doc:  # PyYAML reads the key "on" as true
        doc["on"] = doc.pop(True)
    return doc


def pins(text):
    return set(re.findall(r"uses:\s*(actions/[\w-]+@[0-9a-f]+)", text))


class Text(unittest.TestCase):
    def test_actions_pinned_like_v3_run(self):
        allowed = pins(V3_RUN.read_text())
        for path in (ROUND, SET_RUN):
            text = path.read_text()
            for line in re.findall(r"uses:\s*(\S+)", text):
                if line.startswith("./"):
                    continue
                self.assertRegex(line, r"^[\w-]+/[\w-]+@[0-9a-f]{40}$", f"{path.name}: {line}")
            self.assertTrue(pins(text) <= allowed, f"{path.name} pins differ from v3-run.yml")

    def test_no_tabs_and_strict_shell(self):
        for path in (ROUND, SET_RUN):
            text = path.read_text()
            self.assertNotIn("\t", text)
            blocks = re.findall(r"run: \|\n((?:[ ]{10,}.*\n)+)", text)
            self.assertTrue(blocks)
            for b in blocks:
                self.assertEqual(b.strip().splitlines()[0].strip(), "set -euo pipefail", b[:80])

    def test_modules_exist(self):
        for path in (ROUND, SET_RUN):
            for mod in set(re.findall(r"python3 -m (v3(?:\.\w+)+)", path.read_text())):
                spec = importlib.util.find_spec(mod)
                self.assertIsNotNone(spec, mod)


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class Structure(unittest.TestCase):
    def test_round_workflow(self):
        doc = load(ROUND)
        call = doc["on"]["workflow_call"]
        self.assertTrue({"config", "tasks", "run_seed", "round", "shards"} <= set(call["inputs"]))
        self.assertTrue({"unsolved", "unsolved_count"} <= set(call["outputs"]))
        self.assertEqual(doc["permissions"], {})
        jobs = doc["jobs"]
        self.assertEqual(list(jobs), ["prepare", "generate", "evaluate"])
        self.assertEqual(jobs["prepare"]["permissions"], {})
        self.assertEqual(jobs["generate"]["permissions"], {"contents": "read"})
        self.assertEqual(jobs["evaluate"]["permissions"], {})
        for name, job in jobs.items():
            checkout = [s for s in job["steps"] if str(s.get("uses", "")).startswith("actions/checkout@")]
            self.assertEqual(checkout[0]["with"]["persist-credentials"], False, name)
        import yaml
        # The hidden seed reaches the evaluate job only.
        for name, job in jobs.items():
            text = yaml.safe_dump(job)
            self.assertEqual("run_seed" in text, name == "evaluate", name)
        # Generation jobs only ever download the redacted repair artifacts.
        for s in jobs["generate"]["steps"] + jobs["prepare"]["steps"]:
            if str(s.get("uses", "")).startswith("actions/download-artifact@"):
                self.assertEqual(s["with"]["pattern"], "r*-repair")

    def test_step_outputs_are_defined(self):
        for path in (ROUND, SET_RUN):
            doc = load(path)
            for name, job in doc["jobs"].items():
                ids = {s.get("id") for s in job.get("steps", [])}
                import yaml
                text = yaml.safe_dump(job)
                for sid in set(re.findall(r"steps\.(\w+)\.outputs", text)):
                    self.assertIn(sid, ids, f"{path.name} {name}: steps.{sid}")

    def test_set_run_workflow(self):
        doc = load(SET_RUN)
        inputs = doc["on"]["workflow_dispatch"]["inputs"]
        self.assertTrue({"set", "configs", "tasks", "max_rounds", "publish"} <= set(inputs))
        self.assertEqual(inputs["max_rounds"]["options"], [str(i) for i in range(1, 7)])
        self.assertEqual(doc["permissions"], {})
        jobs = doc["jobs"]
        writers = [n for n, j in jobs.items() if (j.get("permissions") or {}).get("contents") == "write"]
        self.assertEqual(writers, ["publish"])
        for i in range(1, 7):
            j = jobs[f"r{i}"]
            self.assertEqual(j["uses"], "./.github/workflows/v3-round.yml")
            self.assertEqual(j["with"]["round"], i)
            self.assertIn(f"n_rounds) >= {i}", j["if"])
            if i > 1:
                self.assertIn(f"needs.r{i - 1}.outputs.unsolved_count != '0'", j["if"])
                self.assertEqual(j["with"]["tasks"], f"${{{{ needs.r{i - 1}.outputs.unsolved }}}}")
            for key in ("c", "b", "q"):
                self.assertIn(f"{key}{i}", jobs["plan"]["outputs"])
        self.assertEqual(jobs["report"]["permissions"], {})
        self.assertIn("seed", jobs["plan"]["outputs"])


if __name__ == "__main__":
    unittest.main()
