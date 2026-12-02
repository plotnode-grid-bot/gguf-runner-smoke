#!/usr/bin/env python3
"""Admission test for v3 tasks.

A task is admitted only when all of these hold:

  * task.json, prompt.md, reference.rs, driver.rs and at least 6 wrong/*.rs exist;
  * the reference agrees with itself in public mode and in hidden mode for
    seeds 1..5 at the task's case count, with no panics and no timeout, and
    two runs with the same seed give byte-identical --dump-outputs;
  * the do-nothing stub fails hidden mode;
  * every wrong version starts with a // comment, compiles, and fails hidden
    mode on every seed 1..5;
  * at least one wrong version passes public mode;
  * prompt.md has no signature line and quotes no edge-case input;
  * reference.rs (and every wrong version) avoids unsafe code, file, env,
    process, network and thread access, and include-style macros.

Usage:
    admit.py [TASK_ID ...] [--tasks-dir DIR] [--jobs N] [--work DIR]
             [--report PATH] [--seeds 1,2,3,4,5]

Exit status is 0 only when every selected task is admitted.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import materialize as mz  # noqa: E402

MARKER = "CHECKER_RESULT "
MIN_WRONG = 6
# Warn when a wrong version fails fewer than this many random cases per 2000
# and no edge case catches it.
THIN_RANDOM_PER_2000 = 5
SLOW_HIDDEN_SEC = 2.0

# Words that must not appear as code (outside comments and literals) in a
# reference or a wrong version.
FORBIDDEN_WORDS = {
    "unsafe": "unsafe code",
    "extern": "extern items",
    "fs": "file access (std::fs)",
    "env": "environment access (std::env)",
    "process": "process control (std::process)",
    "net": "network access (std::net)",
    "thread": "threads (std::thread)",
    "include": "include!",
    "include_str": "include_str!",
    "include_bytes": "include_bytes!",
    "option_env": "option_env!",
    "asm": "inline assembly",
    "global_asm": "inline assembly",
}

# Attributes a task file may use. Anything else (path, link_section,
# no_mangle, export_name, ...) is rejected.
ALLOWED_ATTRIBUTES = {"allow", "cfg", "derive", "inline", "must_use", "warn", "deny", "doc", "rustfmt"}


# ------------------------------------------------------------ helpers ----

def strip_comments_and_literals(src: str) -> str:
    """Replace comments, string, char and byte literals with spaces.

    Lifetimes ('a) are kept as code. Raw strings r"..." and r#"..."# are
    handled. The result keeps line structure, which is all the scan needs.
    """
    out = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif src.startswith("/*", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if src.startswith("/*", j):
                    depth, j = depth + 1, j + 2
                elif src.startswith("*/", j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            out.append(" " * (j - i))
            i = j
        elif re.match(r'b?r#*"', src[i:i + 40]) and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == "_")):
            m = re.match(r'(b?r)(#*)"', src[i:])
            close = '"' + m.group(2)
            j = src.find(close, i + len(m.group(0)))
            j = n if j < 0 else j + len(close)
            out.append(" " * (j - i))
            i = j
        elif c == '"' or (c == "b" and src.startswith('b"', i)):
            j = i + (2 if c == "b" else 1)
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            j = min(n, j + 1)
            out.append(" " * (j - i))
            i = j
        elif c == "'" or (c == "b" and src.startswith("b'", i)):
            k = i + (2 if c == "b" else 1)
            m = re.match(r"(\\(x[0-9a-fA-F]{2}|u\{[0-9a-fA-F]+\}|.)|[^\\'])'", src[k:k + 16], re.S)
            if m:
                j = k + len(m.group(0))
                out.append(" " * (j - i))
                i = j
            else:
                out.append(c)  # a lifetime
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def scan_source(src: str) -> list[str]:
    """Problems with a reference or wrong version, as plain sentences."""
    code = strip_comments_and_literals(src)
    problems = []
    seen = set()
    for m in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*", code):
        word = m.group(0)
        if word in FORBIDDEN_WORDS and word not in seen:
            seen.add(word)
            problems.append(f"uses {FORBIDDEN_WORDS[word]} (word {word!r})")
    for m in re.finditer(r"#\s*!?\s*\[\s*([A-Za-z_][A-Za-z0-9_]*)", code):
        if m.group(1) not in ALLOWED_ATTRIBUTES:
            problems.append(f"uses the attribute #[{m.group(1)}]")
    for m in re.finditer(r"\buse\s+(?:::)?\s*([A-Za-z_][A-Za-z0-9_]*)", code):
        if m.group(1) not in ("std", "core", "alloc", "self", "super", "crate"):
            problems.append(f"imports from {m.group(1)!r}, which is not the standard library")
    return problems


def parse_result(stdout: str) -> dict | None:
    """The last CHECKER_RESULT line as a dict, or None."""
    found = None
    for line in stdout.splitlines():
        if line.startswith(MARKER):
            found = line[len(MARKER):]
    if found is None:
        return None
    try:
        return json.loads(found)
    except json.JSONDecodeError:
        return None


def passes(result: dict | None) -> bool:
    return (
        result is not None
        and result.get("cases_run") == result.get("cases_planned")
        and result.get("mismatches") == 0
        and result.get("panics") == 0
        and not result.get("timed_out")
    )


def debug_string_literals(text: str) -> list[str]:
    """Decoded "..." literals from a Rust Debug rendering."""
    out = []
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', text):
        body = m.group(1)
        dec = re.sub(
            r"\\(u\{([0-9a-fA-F]+)\}|n|r|t|0|\\|\"|')",
            lambda k: chr(int(k.group(2), 16)) if k.group(2) else
            {"n": "\n", "r": "\r", "t": "\t", "0": "\0", "\\": "\\", '"': '"', "'": "'"}[k.group(1)],
            body,
        )
        out.append(dec)
    return out


def call_args(show: str) -> str:
    """The text between the outer parentheses of name(args), or show."""
    m = re.fullmatch(r"\s*[A-Za-z_][A-Za-z0-9_]*\((.*)\)\s*", show, re.S)
    return m.group(1) if m else show


def prompt_problems(prompt: str, task: dict, edge_shows: list[str], public_shows: list[str]) -> list[str]:
    problems = []
    entry = task["entry"]
    sig = " ".join(task["signature"].split())
    flat = " ".join(prompt.split())
    if sig in flat:
        problems.append("prompt.md contains the signature")
    if re.search(r"\bfn\s+" + re.escape(entry) + r"\b", prompt) or re.search(r"\bpub\s+fn\b", prompt):
        problems.append("prompt.md contains a signature line (fn ...)")
    pub = set(public_shows)
    # Text that a public example already shows is public by definition.
    public_lits = {lit for show in public_shows for lit in debug_string_literals(show)}
    for show in edge_shows:
        if show in pub:
            problems.append(f"edge case is also a public example: {show}")
            continue
        args = call_args(show)
        if len(args) >= 6 and args in prompt:
            problems.append(f"prompt.md quotes edge case arguments verbatim: {args}")
            continue
        # An input that is one string is a quoted example when the prompt
        # shows it in quotes. Bare numbers in the rules (limits, bounds) are
        # constants a complete prompt must state, so they are allowed.
        lits = debug_string_literals(show)
        if len(lits) == 1 and lits[0] not in public_lits and len(lits[0].strip()) >= 3:
            lit = lits[0]
            if any(q + lit + r in prompt for q, r in (('"', '"'), ("`", "`"))):
                problems.append(f"prompt.md quotes edge case text {lit!r} from {show}")
    return problems


def unescape_line(text: str) -> str:
    """Undo the escaping of an outputs-file or --list-inputs line."""
    out, i = [], 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            out.append({"t": "\t", "n": "\n", "r": "\r", "\\": "\\"}.get(text[i + 1], text[i + 1]))
            i += 2
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def read_dump(path: Path) -> list[tuple[int, str]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        idx, _, out = line.partition("\t")
        rows.append((int(idx), out))
    return rows


def compare_dumps(ref_rows, cand_rows, n_edge: int) -> tuple[int, int]:
    """(edge cases failed, random cases failed) of a candidate dump."""
    want = dict(ref_rows)
    edge = rand = 0
    for idx, out in cand_rows:
        if want.get(idx) != out:
            if idx < n_edge:
                edge += 1
            else:
                rand += 1
    return edge, rand


def top_share(rows, n_edge: int) -> float:
    counts: dict[str, int] = {}
    total = 0
    for idx, out in rows:
        if idx >= n_edge:
            counts[out] = counts.get(out, 0) + 1
            total += 1
    return max(counts.values()) / total if total else 0.0


# ------------------------------------------------------------- runner ----

class TaskRun:
    """Admission of one task: one judge build, one runner build per candidate."""

    def __init__(self, task_dir: Path, work: Path, seeds: list[int]):
        self.task_dir = task_dir
        self.task = mz.load_task(task_dir)
        self.work = work / self.task["id"]
        self.judge_ws = self.work / "judge-ws"
        self.cand_ws = self.work / "cand-ws"
        self.bins = self.work / "bin"
        self.outs = self.work / "out"
        self.seeds = seeds
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.judge: Path | None = None

    def _cargo_build(self, ws: Path, package: str, target: Path) -> tuple[bool, str]:
        env = dict(os.environ)
        env["CARGO_TARGET_DIR"] = str(target)
        env.setdefault("CARGO_TERM_COLOR", "never")
        proc = subprocess.run(
            ["cargo", "build", "--offline", "--release", "--quiet", "-p", package],
            cwd=ws, env=env, capture_output=True, text=True,
        )
        return proc.returncode == 0, proc.stderr[-3000:]

    def build_judge(self) -> tuple[Path | None, str]:
        mz.materialize_judge(self.task_dir, self.judge_ws)
        ok, err = self._cargo_build(self.judge_ws, "judge", self.work / "judge-target")
        if not ok:
            return None, err
        self.bins.mkdir(parents=True, exist_ok=True)
        dest = self.bins / "judge"
        shutil.copy2(self.work / "judge-target" / "release" / "judge", dest)
        return dest, err

    def build_runner(self, name: str, source: str) -> tuple[Path | None, str]:
        """Build the runner for source; return (binary copy, compiler output)."""
        mz.materialize_candidate(self.task_dir, source, self.cand_ws)
        ok, err = self._cargo_build(self.cand_ws, "runner", self.work / "cand-target")
        if not ok:
            return None, err
        self.bins.mkdir(parents=True, exist_ok=True)
        dest = self.bins / f"runner-{name}"
        shutil.copy2(self.work / "cand-target" / "release" / "runner", dest)
        return dest, err

    def check(self, runner: Path, mode: str, seed: int, tag: str) -> tuple[dict | None, Path, float, str]:
        """Run runner then judge. Returns (result, outputs file, seconds, error text)."""
        self.outs.mkdir(parents=True, exist_ok=True)
        out = self.outs / f"{tag}-{mode}-{seed}.tsv"
        n = str(int(self.task["cases"]))
        start = time.monotonic()
        try:
            subprocess.run([str(runner), "--mode", mode, "--seed", str(seed), "--cases", n, "--out", str(out)],
                           capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            pass  # partial outputs, judged as such
        took = time.monotonic() - start
        if not out.exists():
            out.write_text("", encoding="utf-8")
        proc = subprocess.run([str(self.judge), "--mode", mode, "--seed", str(seed), "--cases", n, "--outputs", str(out)],
                              capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            return None, out, took, f"judge exited {proc.returncode}: {proc.stderr[-500:]}"
        return parse_result(proc.stdout), out, took, ""

    def list_inputs(self, mode: str) -> list[str]:
        proc = subprocess.run(
            [str(self.judge), "--mode", mode, "--cases", "0", "--list-inputs"],
            capture_output=True, text=True, check=True,
        )
        shows = []
        for line in proc.stdout.splitlines():
            if line.startswith("INPUT "):
                shows.append(unescape_line(line.split("\t", 1)[1]))
        return shows

    # The admission steps -------------------------------------------------

    def admit(self) -> dict:
        t = self.task
        report: dict = {"id": t["id"], "family": t["family"], "cases": t["cases"]}
        started = time.monotonic()
        for name in ("prompt.md", "reference.rs", "driver.rs"):
            if not (self.task_dir / name).is_file():
                self.errors.append(f"missing {name}")
        wrong_files = sorted((self.task_dir / "wrong").glob("*.rs"))
        if len(wrong_files) < MIN_WRONG:
            self.errors.append(f"only {len(wrong_files)} wrong versions; need at least {MIN_WRONG}")
        if self.errors:
            return self.finish(report, started)

        reference = (self.task_dir / "reference.rs").read_text(encoding="utf-8")
        for p in scan_source(reference):
            self.errors.append(f"reference.rs {p}")
        if not re.search(r"(?m)^\s*" + re.escape(t["signature"].split("(")[0]) + r"\s*\(", reference):
            self.errors.append("reference.rs does not define the entry function as in the signature")

        self.judge, out = self.build_judge()
        if self.judge is None:
            self.errors.append("judge does not build: " + out)
            return self.finish(report, started)

        # 1. Reference against itself, through the runner like any candidate.
        ref_bin, out = self.build_runner("reference", reference)
        if ref_bin is None:
            self.errors.append("reference does not build as a candidate: " + out)
            return self.finish(report, started)
        res, _, _, err = self.check(ref_bin, "public", 0, "ref")
        if not passes(res):
            self.errors.append(f"reference fails public mode: {res or err}")
        elif res["cases_planned"] == 0:
            self.errors.append("public_examples() is empty")
        ref_dumps: dict[int, list] = {}
        n_cases = int(t["cases"])
        n_edge = None
        slowest = 0.0
        shares = []
        for seed in self.seeds:
            r1, d1, took, err = self.check(ref_bin, "hidden", seed, "ref-a")
            slowest = max(slowest, took)
            r2, d2, _, _ = self.check(ref_bin, "hidden", seed, "ref-b")
            if not passes(r1) or not passes(r2):
                self.errors.append(f"reference fails hidden mode, seed {seed}: {r1 or err}")
                continue
            if d1.read_bytes() != d2.read_bytes():
                self.errors.append(f"two runs with seed {seed} gave different outputs")
            n_edge = r1["cases_planned"] - n_cases
            ref_dumps[seed] = read_dump(d1)
            shares.append(top_share(ref_dumps[seed], n_edge))
        report["edge_cases"] = n_edge
        report["reference_hidden_sec"] = round(slowest, 3)
        report["top_output_share"] = round(max(shares), 3) if shares else None
        if slowest > SLOW_HIDDEN_SEC:
            self.warnings.append(f"hidden run of the reference took {slowest:.2f}s")
        if shares and max(shares) > 0.6:
            self.warnings.append(f"one output covers {max(shares):.0%} of random cases; the generator may be too narrow")
        if n_edge is not None and n_edge < 5:
            self.warnings.append(f"only {n_edge} edge cases")
        if len(ref_dumps) != len(self.seeds):
            return self.finish(report, started)

        # 2. Prompt checks.
        prompt = (self.task_dir / "prompt.md").read_text(encoding="utf-8")
        self.errors.extend(prompt_problems(prompt, t, self.list_inputs("hidden"), self.list_inputs("public")))

        # 3. Stub.
        try:
            stub = mz.stub_source(t)
        except ValueError as exc:
            self.errors.append(f"cannot build a stub: {exc}")
            stub = None
        if stub is not None:
            stub_bin, out = self.build_runner("stub", stub)
            if stub_bin is None:
                self.errors.append("stub does not build: " + out)
            else:
                res, _, _, err = self.check(stub_bin, "hidden", self.seeds[0], "stub")
                if res is None:
                    self.errors.append(f"stub run gave no result: {err}")
                elif passes(res):
                    self.errors.append("the do-nothing stub passes hidden mode")
                else:
                    report["stub_mismatch_rate"] = round(res["mismatches"] / max(1, res["cases_run"]), 4)

        # 4. Wrong versions.
        wrongs = []
        any_public_pass = False
        for wf in wrong_files:
            w = self.check_wrong(wf, n_cases, n_edge, ref_dumps)
            wrongs.append(w)
            any_public_pass = any_public_pass or w.get("public_pass", False)
        report["wrong"] = wrongs
        if not any_public_pass:
            self.errors.append("no wrong version passes public mode; the public examples are the whole test")
        rates = [w["min_rate"] for w in wrongs if "min_rate" in w]
        report["weakest_rate"] = min(rates) if rates else None
        return self.finish(report, started)

    def check_wrong(self, wf: Path, n_cases: int, n_edge: int, ref_dumps: dict) -> dict:
        name = wf.stem
        src = wf.read_text(encoding="utf-8")
        w: dict = {"name": name}
        if not src.lstrip().startswith("//"):
            self.errors.append(f"wrong/{wf.name} does not start with a // comment")
        for p in scan_source(src):
            self.errors.append(f"wrong/{wf.name} {p}")
        binary, out = self.build_runner("wrong-" + name, src)
        if binary is None:
            self.errors.append(f"wrong/{wf.name} does not compile: {out}")
            w["compiles"] = False
            return w
        w["compiles"] = True
        res, _, _, _ = self.check(binary, "public", 0, "wrong-" + name)
        w["public_pass"] = passes(res)
        seeds = []
        for seed in self.seeds:
            res, dump, _, err = self.check(binary, "hidden", seed, "wrong-" + name)
            if res is None:
                self.errors.append(f"wrong/{wf.name} seed {seed}: judge gave no result ({err[:200]})")
                continue
            edge, rand = compare_dumps(ref_dumps[seed], read_dump(dump), n_edge)
            caught = not passes(res)
            run = max(1, res["cases_run"])
            seeds.append({
                "seed": seed, "caught": caught, "mismatches": res["mismatches"], "panics": res["panics"],
                "cases_run": res["cases_run"], "missing": res.get("missing", 0), "timed_out": res["timed_out"],
                "edge_failed": edge, "random_failed": rand,
                "rate": round(res["mismatches"] / run, 5),
            })
            if not caught:
                self.errors.append(f"wrong/{wf.name} passes hidden mode with seed {seed}")
        w["seeds"] = seeds
        if seeds:
            w["min_rate"] = min(s["rate"] for s in seeds)
            min_rand = min(s["random_failed"] for s in seeds)
            w["min_random_failed"] = min_rand
            w["edge_failed"] = min(s["edge_failed"] for s in seeds)
            per_2000 = min_rand * 2000 / max(1, n_cases)
            if w["edge_failed"] == 0 and per_2000 < THIN_RANDOM_PER_2000:
                self.warnings.append(
                    f"wrong/{wf.name}: thin margin, no edge case catches it and only {min_rand} random cases fail"
                )
        return w

    def finish(self, report: dict, started: float) -> dict:
        report["seconds"] = round(time.monotonic() - started, 1)
        report["errors"] = self.errors
        report["warnings"] = self.warnings
        report["ok"] = not self.errors
        return report


def admit_task(task_dir: Path, work: Path, seeds: list[int]) -> dict:
    try:
        return TaskRun(task_dir, work, seeds).admit()
    except Exception as exc:  # report, do not hide
        return {"id": task_dir.name, "ok": False, "errors": [f"admission crashed: {exc!r}"], "warnings": []}


def summary_table(reports: list[dict]) -> str:
    rows = [("task", "ok", "wrong", "weakest rate", "edges", "warnings", "sec")]
    for r in reports:
        weakest = r.get("weakest_rate")
        rows.append((
            r["id"], "yes" if r["ok"] else "NO", str(len(r.get("wrong", []))),
            "-" if weakest is None else f"{weakest:.4f}",
            str(r.get("edge_cases", "-")), str(len(r.get("warnings", []))), str(r.get("seconds", "-")),
        ))
    widths = [max(len(row[k]) for row in rows) for k in range(len(rows[0]))]
    return "\n".join("  ".join(c.ljust(widths[k]) for k, c in enumerate(row)) for row in rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tasks", nargs="*", help="task ids (default: all)")
    ap.add_argument("--tasks-dir", default=str(HERE.parent / "tasks"))
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--work", default=os.path.join(tempfile.gettempdir(), "v3-admit-work"),
                    help="build cache; one cargo target dir per task is reused across runs")
    ap.add_argument("--report", help="write the JSON report here")
    ap.add_argument("--seeds", default="1,2,3,4,5")
    a = ap.parse_args(argv)

    tasks_dir = Path(a.tasks_dir)
    ids = a.tasks or sorted(p.name for p in tasks_dir.iterdir() if (p / "task.json").is_file())
    seeds = [int(s) for s in a.seeds.split(",") if s.strip()]
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)

    with cf.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
        reports = list(pool.map(lambda tid: admit_task(tasks_dir / tid, work, seeds), ids))

    ok = all(r["ok"] for r in reports)
    full = {"ok": ok, "seeds": seeds, "tasks": reports}
    if a.report:
        Path(a.report).write_text(json.dumps(full, indent=2) + "\n", encoding="utf-8")
    for r in reports:
        for e in r["errors"]:
            print(f"ERROR {r['id']}: {e}", file=sys.stderr)
        for w in r["warnings"]:
            print(f"warn  {r['id']}: {w}", file=sys.stderr)
    print(summary_table(reports))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
