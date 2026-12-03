import json
import tempfile
import unittest
from pathlib import Path

import build_catalog as bc


def make_task(root: Path, tid: str, body: str = "x", **meta):
    d = root / tid
    (d / "wrong").mkdir(parents=True)
    fields = {"id": tid, "family": "text", "subfamily": "text-parsing", "version": 1}
    fields.update(meta)
    (d / "task.json").write_text(json.dumps(fields))
    (d / "reference.rs").write_text(body)
    (d / "wrong" / "a.rs").write_text("// a\n")


class CatalogTests(unittest.TestCase):
    def test_stable_and_sensitive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_task(root, "b_task")
            make_task(root, "a_task")
            c1 = bc.build(root)
            self.assertEqual([t["id"] for t in c1["tasks"]], ["a_task", "b_task"])
            self.assertEqual(c1, bc.build(root))
            (root / "a_task" / "wrong" / "a.rs").write_text("// changed\n")
            c2 = bc.build(root)
            self.assertNotEqual(c1["tasks"][0]["task_hash"], c2["tasks"][0]["task_hash"])
            self.assertEqual(c1["tasks"][1]["task_hash"], c2["tasks"][1]["task_hash"])
            self.assertNotEqual(c1["suite_hash"], c2["suite_hash"])

    def test_path_is_part_of_the_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "x").mkdir()
            (root / "x" / "a").write_text("1")
            h1 = bc.hash_files(root, ["x/a"])
            (root / "x" / "b").write_text("1")
            self.assertNotEqual(h1, bc.hash_files(root, ["x/b"]))

    def test_id_must_match_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_task(root, "t")
            (root / "t" / "task.json").write_text(json.dumps({"id": "other", "family": "text", "subfamily": "s", "version": 1}))
            with self.assertRaises(ValueError):
                bc.build(root)

    def test_family_must_be_one_of_three(self):
        for bad in ("text-parsing", "", None):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                make_task(root, "t", family=bad)
                with self.assertRaises(ValueError):
                    bc.build(root)

    def test_subfamily_required_and_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_task(root, "t", subfamily="")
            with self.assertRaises(ValueError):
                bc.build(root)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_task(root, "t", family="numeric", subfamily="bits")
            entry = bc.build(root)["tasks"][0]
            self.assertEqual((entry["family"], entry["subfamily"]), ("numeric", "bits"))

    def test_check_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_task(root, "t")
            out = root / "catalog.json"
            self.assertEqual(bc.main(["--tasks-dir", tmp, "--check"]), 1)
            self.assertEqual(bc.main(["--tasks-dir", tmp]), 0)
            self.assertEqual(bc.main(["--tasks-dir", tmp, "--check"]), 0)
            self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()
