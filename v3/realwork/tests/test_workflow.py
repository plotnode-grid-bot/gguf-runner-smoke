"""Trust properties of .github/workflows/v3-mutants.yml.

Uses PyYAML when it is installed (GitHub runners have it); skipped otherwise.
A plain-text check for secrets runs either way.
"""
import re
import unittest
from pathlib import Path

WF = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "v3-mutants.yml"

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


class Workflow(unittest.TestCase):
    def test_no_secrets_anywhere(self):
        text = WF.read_text()
        self.assertNotIn("secrets.", text)
        self.assertNotIn("—", text)

    @unittest.skipIf(yaml is None, "PyYAML not installed")
    def test_permissions_and_checkouts(self):
        wf = yaml.safe_load(WF.read_text())
        self.assertEqual(wf["permissions"], {})
        jobs = wf["jobs"]
        self.assertEqual(list(jobs), ["plan", "generate", "evaluate", "publish"])
        self.assertEqual(jobs["evaluate"]["permissions"], {})
        self.assertEqual(jobs["evaluate"]["runs-on"], "ubuntu-26.04")
        for name in ("plan", "generate"):
            self.assertEqual(jobs[name]["permissions"], {"contents": "read"})
        self.assertEqual(jobs["publish"]["permissions"], {"contents": "write"})
        for name in ("plan", "generate", "evaluate"):
            for step in jobs[name]["steps"]:
                if str(step.get("uses", "")).startswith("actions/checkout"):
                    self.assertIs(step["with"]["persist-credentials"], False, name)
        target = [s for s in jobs["evaluate"]["steps"] if (s.get("with") or {}).get("path") == "target-src"]
        self.assertEqual(len(target), 1)
        # vendoring (network) happens before any candidate artifact is downloaded
        names = [s.get("name") or s.get("uses") for s in jobs["evaluate"]["steps"]]
        vend = next(i for i, n in enumerate(names) if n and n.startswith("Vendor"))
        dl = next(i for i, n in enumerate(names) if n and n.startswith("actions/download-artifact"))
        self.assertLess(vend, dl)
        for step in jobs["generate"]["steps"] + jobs["evaluate"]["steps"]:
            uses = step.get("uses")
            if uses:
                self.assertRegex(uses, r"@[0-9a-f]{40}$", "actions pinned by sha")
        inputs = wf[True]["workflow_dispatch"]["inputs"]
        self.assertEqual(inputs["count"]["default"], "16")
        self.assertEqual(inputs["runner"]["default"], "arm64")
        self.assertIs(inputs["publish"]["default"], False)
        run = " ".join(s.get("run", "") for s in jobs["generate"]["steps"])
        self.assertIn("--task-source mutants:", run)
        self.assertTrue(re.search(r"results/v3-mutants/", " ".join(s.get("run", "") for s in jobs["publish"]["steps"])))


if __name__ == "__main__":
    unittest.main()
