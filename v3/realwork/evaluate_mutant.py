#!/usr/bin/env python3
"""Trusted evaluator for the mutant-killer job.

    # trusted, network: download the target's dependencies (no build, no repo code runs)
    python3 -m v3.realwork.evaluate_mutant vendor --src TARGET --out VENDOR [--extra-ca FILE]
    # no network from here on: build and run only inside Docker sandboxes
    python3 -m v3.realwork.evaluate_mutant run --candidates DIR --src TARGET --vendor VENDOR \
        --work SCRATCH --out OUT [--tasks data/tasks.jsonl] [--ids a,b] [--jobs N]

Trust: the candidate record and everything derived from it (the reply, the
extracted test, compiler output that quotes it, anything a test binary
prints) is data. The evaluator trusts the task records in this repo, the
target checkout at the pinned commit, the pinned toolchain and suite images,
and its own code. Grades come only from here.

Pipeline for one candidate (stage names in the grade):
  validate   candidate record shape (v3/schema/candidate.py)
  extract    the first rust block holding a #[test] fn (mutscan.extract_test)
  scan       benchmark deny-list plus this job's rules (mutscan.scan_test)
  place      write the test where the task record says (inline module or a
             new tests/mk_<id>.rs), in a private copy of the target tree
  build_original   `cargo test --no-run -p PKG` in the build sandbox, offline,
             vendored sources read-only; finds the test binaries
  list       the test binary lists the new test exactly once (`--list`)
  run_original     the new test alone, REPS times, each in a fresh run sandbox
             that holds only the binary (no tree, no network, no env)
  build_mutant     the mutant diff applied (by content) plus a probe at the
             mutated function's entry that prints a random nonce; built into
             a second target dir
  run_mutant the new test alone on the mutant: it must FAIL (libtest exit 101,
             a failed assertion or a panic) and the nonce must show it went
             through the mutated function (reach "probe")
  build_probe, run_probe   only for a mutant in a `const fn` (any form, found
             by rustscan.const_fn_span), where a print is illegal: build_mutant
             and run_mutant use the exact mutant with no probe, then a second
             build blanks that fn's `const` and adds the probe; the test must
             fail there too and print the nonce (reach
             "const_fn_demoted_probe"). If that build does not compile, a const
             context needs the fn: status not_checkable, never accepted. This
             is the method of accept.py (check g).
  suite      every test binary of the crate (from build_original, so the new
             test is in it) plus the repo checks of target.json, in the suite
             sandbox: the tree read-only, git available, no network

Baseline and excluded targets: before any candidate, prepare() runs every test
target of each package, and the repo checks, once on the unmodified tree. A
test target that fails there (for example one whose tests write scratch files
under the read-only tree) cannot tell anything about a mutant, so it is
excluded from every later suite run of that package: never run, never a
regression, never a kill. Each grade lists them in `suite_excluded`, and the
evaluation record lists them under prepare.suite_excluded. A package stays
usable while a passing target covers the mutated file (target_covers). If none
does, the grade is not_checkable. A repo check that fails at baseline is not
excluded: the package is then an infra problem, as before.
Statuses are in v3/schema/mutant_grade.py.
"""
import argparse
import hashlib
import json
import os
import posixpath
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.eval import diagnostics  # noqa: E402
from v3.eval.hashing import ROOT, text_sha256, tree_hash  # noqa: E402
from v3.eval.sandbox import copy_binary, image_candidates  # noqa: E402
from v3.realwork import mutscan as MS  # noqa: E402
from v3.realwork import prompts as PR  # noqa: E402
from v3.schema.candidate import CandidateError, is_id, validate_candidate  # noqa: E402
from v3.schema.mutant_grade import SCHEMA, validate_grade  # noqa: E402
import accept  # noqa: E402  (flat module through v3.realwork: apply_diff, insert_test)
import rustscan as rs  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
INNER_TREE = "/work"
SCRATCH_REL = "target/tmp"   # writable tmpfs inside the read-only tree for suite runs
INNER_MTARGET = "/mtarget"
INNER_VENDOR = "/vendor"
SUITE_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
MAX_RECORD_BYTES = 2_000_000


class InfraError(RuntimeError):
    """Trusted code, the target tree or the machine failed. Never a verdict on the candidate."""


def evaluator_hash():
    h = hashlib.sha256()
    skip = {"__pycache__", "tests", "testdata", "tools", "data", "examples"}
    for label, base in (("eval/", ROOT / "v3" / "eval"), ("schema/", ROOT / "v3" / "schema"),
                        ("realwork/", HERE)):
        h.update(tree_hash(base, label, skip).encode())
    return h.hexdigest()


def record_hash(rec):
    data = json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _git(tree, *args, check=True):
    """Trusted git on the host, on our own copy of the target tree."""
    res = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(tree), *args], capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=120)
    if check and res.returncode != 0:
        raise InfraError(f"git {' '.join(args)} failed: {res.stderr.strip()[-300:]}")
    return res.stdout


def vendor_args(vendor):
    if not vendor:
        return []
    return ["--config", 'source.crates-io.replace-with="vendored-sources"',
            "--config", f'source.vendored-sources.directory="{INNER_VENDOR}"']


# ---------------------------------------------------------------- vendoring (trusted, network)

def vendor(src, out, toolchain, image=None, extra_ca=None, timeout=900):
    """`cargo vendor --locked` in the pinned build image, with network.

    What runs: cargo from the pinned image. It reads Cargo.toml and
    Cargo.lock, downloads each crate and checks its sha256 against
    Cargo.lock. cargo vendor compiles nothing, so no build script, proc macro
    or test of the target or of any dependency runs here. The target tree is
    mounted read-only; only the output dir is writable. A .cargo/config in
    the target (which could set a rustc wrapper or other sources) is refused.
    """
    src, out = Path(src).resolve(), Path(out).resolve()
    for name in (".cargo/config", ".cargo/config.toml"):
        if (src / name).exists():
            raise InfraError(f"the target has {name}; refusing to vendor (it can change what cargo runs)")
    if not (src / "Cargo.lock").is_file():
        raise InfraError("the target has no Cargo.lock")
    out.mkdir(parents=True, exist_ok=True)
    image = image or image_candidates("mutant_build")[0]
    uid = f"{os.getuid()}:{os.getgid()}"
    args = ["docker", "run", "--rm", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--tmpfs", "/tmp:rw,nosuid,nodev,size=2g", "-u", uid,
            "-e", "CARGO_HOME=/tmp/cargo-home", "-e", "HOME=/tmp", "-e", f"RUSTUP_TOOLCHAIN={toolchain}",
            "-v", f"{src}:/src:ro", "-v", f"{out}:{INNER_VENDOR}:rw", "-w", "/src"]
    if extra_ca:
        args += ["-v", f"{Path(extra_ca).resolve()}:/extra-ca.crt:ro", "-e", "CARGO_HTTP_CAINFO=/extra-ca.crt"]
    args += [image, "cargo", "vendor", "--locked", "--versioned-dirs", INNER_VENDOR]
    started = time.monotonic()
    res = subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=timeout)
    if res.returncode != 0:
        raise InfraError(f"cargo vendor failed: {res.stderr.strip()[-600:]}")
    lock = (src / "Cargo.lock").read_bytes()
    info = {"command": "cargo vendor --locked --versioned-dirs", "image": image, "toolchain": toolchain,
            "cargo_lock_sha256": hashlib.sha256(lock).hexdigest(),
            "crates": sorted(p.name for p in out.iterdir() if p.is_dir()),
            "wall_s": round(time.monotonic() - started, 1)}
    (out.parent / (out.name + ".json")).write_text(json.dumps(info, indent=1) + "\n")
    return info


# ---------------------------------------------------------------- slots

class Slot:
    """A private copy of the target tree with two warm target dirs.

    tree/target holds the original builds, mtarget the mutant builds. One
    candidate at a time; every file it changes is restored afterwards.
    """

    def __init__(self, root):
        self.root = Path(root)
        self.tree = self.root / "tree"
        self.mtarget = self.root / "mtarget"
        self.lock = threading.Lock()

    def host_path(self, inner):
        if inner.startswith(INNER_TREE + "/"):
            return self.tree / inner[len(INNER_TREE) + 1:]
        if inner.startswith(INNER_MTARGET + "/"):
            return self.mtarget / inner[len(INNER_MTARGET) + 1:]
        raise InfraError(f"artifact outside the slot: {inner}")


def open_tree(path):
    """When we run as root the sandboxes run as nobody: make the tree theirs to read and write."""
    if os.getuid() == 0:
        subprocess.run(["chmod", "-R", "a+rwX", str(path)], check=True)


def test_artifacts(stdout, crate_dir):
    """Test executables of one package from cargo's JSON output: list of (target kind, name, inner path)."""
    manifest = posixpath.normpath(f"{INNER_TREE}/{crate_dir}/Cargo.toml")
    out = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if obj.get("reason") != "compiler-artifact" or not obj.get("executable"):
            continue
        if not (obj.get("profile") or {}).get("test"):
            continue
        if obj.get("manifest_path") != manifest:
            continue
        tgt = obj.get("target") or {}
        out.append(((tgt.get("kind") or ["?"])[0], tgt.get("name"), obj["executable"]))
    return out


def module_path(rec):
    """Module path of the placed test inside its crate target."""
    pl = rec["context"]["placement"]
    if pl["kind"] != "inline":
        return ""
    rel = posixpath.relpath(rec["file"], rec["crate_dir"])
    if not rel.startswith("src/"):
        raise InfraError(f"inline placement outside src/: {rel}")
    rel = rel[4:-3]
    parts = [p for p in rel.split("/") if p]
    if parts and parts[-1] == "mod":
        parts = parts[:-1]
    if parts in (["lib"], ["main"]):
        parts = []
    return "::".join(parts + [pl["module"]])


def mutated_fn(text, line):
    """The innermost fn that holds `line` (same lookup as accept.locate_fn)."""
    best = accept.locate_fn(text, line)
    if best is None:
        raise InfraError("cannot find the mutated function for the probe")
    return best


def is_const_fn(item):
    """True for any `const fn` form: `pub const fn`, `const unsafe fn`, `pub(crate) const fn`, in an impl too.
    Same test as accept.fn_is_const (rustscan.const_fn_span)."""
    return rs.const_fn_span(item["header"]) is not None


def insert_probe(text, line, nonce, demote_const=False):
    """Print the nonce at the entry of the fn containing `line`, on the same line (line numbers unchanged).

    Printing is illegal in a const fn (E0015). For a const fn, demote_const=True
    first blanks that one fn's `const` keyword (same length, so no offset or
    line moves), as accept.insert_probe does. The result compiles only when no
    const context uses the fn. Without demote_const a const fn is an error here:
    the caller must choose the method."""
    best = mutated_fn(text, line)
    span = rs.const_fn_span(best["header"])
    if span and not demote_const:
        raise InfraError("probe asked for a const fn without demoting it")
    if span:
        a, b = best["header_at"] + span[0], best["header_at"] + span[1]
        text = text[:a] + " " * (b - a) + text[b:]
    at = best["body"][0]
    return text[:at] + f' ::std::eprintln!("{nonce}"); ' + text[at:]


def test_text(rec, source):
    """The test with use lines already in scope removed (a named import twice is a compile error)."""
    uses, body = MS.split_uses(source)
    scope = {MS._norm_use(x) for x in PR.scope_use_lines(rec)}
    keep = [u.strip() for u in uses if MS._norm_use(u) not in scope]
    return keep, body


def tests_file_text(rec, source):
    keep, body = test_text(rec, source)
    taken = set()
    for u in keep:
        taken |= PR.use_names(u)
    head = [u for u in PR.scope_use_lines(rec) if not (PR.use_names(u) & taken)]
    return "\n".join(head + keep) + "\n\n" + body


def inline_text(rec, host_text, source):
    keep, body = test_text(rec, source)
    return accept.insert_test(host_text, rec["context"]["placement"], "\n".join(keep + [body]))


def classify_run(res):
    """pass, fail, timeout or crash, from the sandbox result of one libtest run (exit code only)."""
    if res.timed_out:
        return "timeout"
    if res.oom_killed:
        return "crash"
    if res.exit_code == 0:
        return "pass"
    if res.exit_code == 101:
        return "fail"
    return "crash"


def failed_tests(stdout):
    """Names of failed tests from libtest output. Detail text only: a test can print anything."""
    names = re.findall(r"^test (\S+) \.\.\. FAILED$", stdout, re.M)
    return sorted(set(names))[:20]


def target_covers(kind, rel_file, text):
    """Does a test target of this kind exercise the file? Source text only, no run.

    lib or bin target: the inline tests of the file (a #[test] in it) run in the
    target that compiles it: the lib target for a library file, the bin target
    for src/main.rs and src/bin/*. An integration test target (kind "test")
    drives the package's public API or binary, so it counts for every file of
    the package. Conservative: a file without inline tests is covered only by
    integration targets.
    """
    if kind == "test":
        return True
    if "#[test]" not in text:
        return False
    is_bin = rel_file.endswith("/main.rs") or "/src/bin/" in rel_file or rel_file == "src/main.rs"
    return (kind == "bin") == is_bin


# ---------------------------------------------------------------- evaluator

class MutantEvaluator:
    def __init__(self, records, src, work, sandbox, vendor_dir=None, toolchain="1.97.0", commit=None, jobs=1,
                 reps=5, build_timeout=900, run_timeout=30, suite_timeout=600, repo_checks=(), build_jobs=2):
        self.records = records
        self.src = Path(src).resolve()
        self.work = Path(work).resolve()
        self.sandbox = sandbox
        self.vendor = Path(vendor_dir).resolve() if vendor_dir else None
        self.toolchain = toolchain
        self.commit = commit
        self.jobs = max(1, jobs)
        self.reps = reps
        self.build_timeout = build_timeout
        self.run_timeout = run_timeout
        self.suite_timeout = suite_timeout
        self.repo_checks = list(repo_checks)
        self.build_jobs = build_jobs
        self.ev_hash = evaluator_hash()
        self.slots = []
        self.free = []
        self.free_cond = threading.Condition()
        self.stale = {}
        self.baseline = {}
        self.prep = {}

    # ------------------------------------------------------------ preparation

    def _env(self):
        return {"RUSTUP_TOOLCHAIN": self.toolchain, "CARGO_INCREMENTAL": "1", "RUST_BACKTRACE": "0"}

    def _mounts(self, slot):
        mounts = [(slot.mtarget, INNER_MTARGET, "rw")]
        if self.vendor:
            mounts.append((self.vendor, INNER_VENDOR, "ro"))
        return mounts

    def _cargo_build(self, slot, pkg, target_args=(), mutant=False):
        argv = ["cargo", "test", "--no-run", "--offline", "--locked", "-j", str(self.build_jobs), "-p", pkg,
                "--message-format=json", *vendor_args(self.vendor), *target_args]
        if mutant:
            argv += ["--target-dir", INNER_MTARGET]
        return self.sandbox.build(slot.tree, argv, self.build_timeout, self._env(), self._mounts(slot),
                                  open_up=False)

    def _check_tree(self):
        if not (self.src / ".git").exists():
            raise InfraError("the target checkout has no .git (the privacy-gate self-scan needs it)")
        head = _git(self.src, "rev-parse", "HEAD").strip()
        if self.commit and head != self.commit:
            raise InfraError(f"target checkout is at {head}, expected {self.commit}")
        for name in (".cargo/config", ".cargo/config.toml"):
            if (self.src / name).exists():
                raise InfraError(f"the target has {name}; refusing to build it")
        self.prep["commit"] = head

    def check_records(self, ids):
        """Stale check on the pristine tree: the function and the mutant diff must match by content."""
        for tid in ids:
            rec = self.records[tid]
            try:
                text = (self.src / rec["file"]).read_text(encoding="utf-8")
                first = rec["function_source"].split("\n")[0]
                if first not in text:
                    raise ValueError("function not found")
                accept.apply_diff(text, rec["mutant_diff"])
                if rec["context"]["placement"]["kind"] == "inline":
                    accept.insert_test(text, rec["context"]["placement"], "#[test]\nfn probe_only() {}\n")
            except (OSError, ValueError) as exc:
                self.stale[tid] = f"task record is stale for this target commit: {exc}"
        return self.stale

    def prepare(self, ids):
        """Make the slots, warm both target dirs, run each package's suite once on the pristine tree."""
        t0 = time.monotonic()
        self._check_tree()
        self.check_records(ids)
        pkgs = sorted({self.records[t]["package"] for t in ids if t not in self.stale})
        self.work.mkdir(parents=True, exist_ok=True)
        first = Slot(self.work / "slot0")
        if first.root.exists():
            shutil.rmtree(first.root)
        first.root.mkdir(parents=True)
        subprocess.run(["cp", "-a", str(self.src), str(first.tree)], check=True)
        if (first.tree / "target").exists():
            shutil.rmtree(first.tree / "target")
        first.mtarget.mkdir()
        if self.vendor:
            subprocess.run(["chmod", "-R", "a+rX", str(self.vendor)], check=True)
        open_tree(first.root)
        warm = {}
        built = {}
        for pkg in pkgs:
            started = time.monotonic()
            res = self._cargo_build(first, pkg)
            warm[pkg] = {"wall_ms": int((time.monotonic() - started) * 1000), "exit": res.exit_code}
            if res.exit_code != 0 or res.timed_out:
                raise InfraError(f"warm build of {pkg} failed (exit {res.exit_code}): {res.stderr.strip()[-600:]}")
            crate_dir = next(self.records[t]["crate_dir"] for t in ids if self.records[t]["package"] == pkg)
            built[pkg] = (crate_dir, test_artifacts(res.stdout, crate_dir))
        for check in self.repo_checks:
            self._ensure_check_binary(first, check)
        for pkg, (crate_dir, arts) in built.items():
            self.baseline[pkg] = self._baseline(first, pkg, crate_dir, arts)
        # the mutant target dir starts as a copy of the warm one
        shutil.rmtree(first.mtarget)
        subprocess.run(["cp", "-a", str(first.tree / "target"), str(first.mtarget)], check=True)
        open_tree(first.mtarget)
        self.slots = [first]
        for i in range(1, self.jobs):
            slot = Slot(self.work / f"slot{i}")
            if slot.root.exists():
                shutil.rmtree(slot.root)
            subprocess.run(["cp", "-a", str(first.root), str(slot.root)], check=True)
            self.slots.append(slot)
        self.free = list(self.slots)
        self.prep.update(warm_build=warm, baseline=self.baseline, stale=self.stale, slots=len(self.slots),
                         suite_excluded={p: [e["target"] for e in b["excluded"]] for p, b in self.baseline.items()},
                         prepare_s=round(time.monotonic() - t0, 1))
        return self.prep

    def _ensure_check_binary(self, slot, check):
        res = self._cargo_build(slot, check["package"], ["--test", check["target"]])
        if res.exit_code != 0:
            raise InfraError(f"repo check {check['test']} did not build: {res.stderr.strip()[-300:]}")
        arts = [a for a in test_artifacts(res.stdout, check["crate_dir"]) if a[1] == check["target"]]
        if len(arts) != 1:
            raise InfraError(f"repo check {check['test']}: test binary not found")
        check["inner"] = arts[0][2]

    # ------------------------------------------------------------ suite

    def _suite_env(self, pkg, crate_dir):
        return {"HOME": "/tmp", "PATH": SUITE_PATH, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory",
                "GIT_CONFIG_VALUE_0": "*", "CARGO_MANIFEST_DIR": posixpath.normpath(f"{INNER_TREE}/{crate_dir}"),
                "CARGO_PKG_NAME": pkg, "RUST_BACKTRACE": "0"}

    def _baseline(self, slot, pkg, crate_dir, arts):
        """Every target and every repo check once on the unmodified tree. Failing targets are excluded.

        ok is False only when a repo check fails or no target passes: then no
        candidate for this package can be judged against its suite.
        """
        suite = self._suite(slot, pkg, crate_dir, arts, tests_file=None, with_own_checks=True)
        excluded, check_failed = [], []
        for run in suite["runs"]:
            if run["outcome"] == "pass":
                continue
            if run["target"].startswith("check:"):
                check_failed.append(run["target"])
            else:
                excluded.append({"target": run["target"], "outcome": run["outcome"], "failed": run["failed"][:20],
                                 "reason": "fails on the unmodified code, so it cannot tell anything about a mutant"})
        kept = [r["target"] for r in suite["runs"] if r["outcome"] == "pass" and not r["target"].startswith("check:")]
        return {"ok": not check_failed and bool(kept), "runs": suite["runs"], "excluded": excluded,
                "kept": kept, "failed_checks": check_failed}

    def excluded_for(self, pkg):
        base = self.baseline.get(pkg) or {}
        return list(base.get("excluded") or [])

    def coverage_problem(self, rec):
        """None, or why no passing baseline target exercises the mutated file (only when targets were excluded)."""
        base = self.baseline.get(rec["package"]) or {}
        if not base.get("excluded"):
            return None
        try:
            text = (self.src / rec["file"]).read_text(encoding="utf-8")
        except OSError as exc:
            raise InfraError(f"cannot read {rec['file']}: {exc}")
        for target in base.get("kept") or []:
            kind = target.split(":", 1)[0]
            if target_covers(kind, rec["file"], text):
                return None
        gone = ", ".join(e["target"] for e in base["excluded"])
        return (f"no test target that passes on the unmodified code exercises {rec['file']} "
                f"(excluded at baseline: {gone}; kept: {', '.join(base.get('kept') or []) or 'none'})")

    def _suite(self, slot, pkg, crate_dir, arts, tests_file, exclude=(), with_own_checks=False):
        """Run the package's test binaries (minus excluded targets), then the repo checks.

        A check that lives in one of the package's own targets is not run again
        while that target runs; it is run on its own when the target is
        excluded or when asked (the baseline).
        """
        exclude = set(exclude)
        # cargo's CARGO_TARGET_TMPDIR for integration tests is <tree>/target/tmp.
        # The tree is read-only, so give that one folder a small writable tmpfs.
        (Path(slot.tree) / SCRATCH_REL).mkdir(parents=True, exist_ok=True)
        scratch = (posixpath.normpath(f"{INNER_TREE}/{SCRATCH_REL}"),)
        if tests_file:
            _git(slot.tree, "add", "--intent-to-add", "--", tests_file)
        try:
            runs = []
            for kind, name, inner in arts:
                if f"{kind}:{name}" in exclude:
                    continue
                res = self.sandbox.run_tree([(slot.tree, INNER_TREE)], [inner], self.suite_timeout,
                                            self._suite_env(pkg, crate_dir),
                                            posixpath.normpath(f"{INNER_TREE}/{crate_dir}"), scratch=scratch)
                runs.append({"target": f"{kind}:{name}", "outcome": classify_run(res), "wall_ms": res.wall_ms,
                             "failed": failed_tests(res.stdout) if res.exit_code else []})
            for check in self.repo_checks:
                if "inner" not in check:
                    continue
                own_ran = check["package"] == pkg and f"test:{check['target']}" not in exclude
                if own_ran and not with_own_checks:
                    continue  # the package's own suite already ran it
                res = self.sandbox.run_tree([(slot.tree, INNER_TREE)], [check["inner"], check["test"], "--exact"],
                                            self.suite_timeout, self._suite_env(check["package"], check["crate_dir"]),
                                            posixpath.normpath(f"{INNER_TREE}/{check['crate_dir']}"), scratch=scratch)
                runs.append({"target": f"check:{check['test']}", "outcome": classify_run(res),
                             "wall_ms": res.wall_ms, "failed": failed_tests(res.stdout) if res.exit_code else []})
        finally:
            if tests_file:
                _git(slot.tree, "rm", "--cached", "-q", "--force", "--", tests_file, check=False)
        ok = all(r["outcome"] == "pass" for r in runs) and bool(runs)
        return {"ok": ok, "runs": runs, "excluded": sorted(exclude)}

    # ------------------------------------------------------------ one candidate

    def _grade(self, ident, rec, raw):
        return {
            "schema": SCHEMA,
            "candidate": {"model": ident.get("model"), "task": ident.get("task"), "sample_id": ident.get("sample_id"),
                          "protocol": ident.get("protocol"), "run_id": ident.get("run_id"),
                          "raw_sha256": text_sha256(raw)},
            "task": None if rec is None else {"id": rec["id"], "package": rec["package"], "file": rec["file"],
                                              "line": rec["line"], "function": rec["function_name"],
                                              "mutant": rec["mutant_name"].split(": ", 1)[-1]},
            "task_hash": record_hash(rec) if rec else "0" * 64,
            "target_commit": self.prep.get("commit") or self.commit,
            "evaluator_hash": self.ev_hash,
            "status": "infra", "detail": None, "stages": [],
            "sources": {"extracted": None}, "test_name": None,
            "rustc_codes": [], "diagnostics": None, "suite_failed": [], "suite_excluded": [], "probe": None,
            "reach": None, "timing": {},
        }

    @staticmethod
    def _stage(grade, name, ok, started, **info):
        entry = {"name": name, "ok": bool(ok), "wall_ms": int((time.monotonic() - started) * 1000)}
        entry.update(info)
        grade["stages"].append(entry)
        return entry

    @staticmethod
    def _end(grade, status, detail=None):
        grade["status"] = status
        grade["detail"] = detail
        return grade

    def evaluate(self, record, *, _bypass_scan=False):
        """Return (grade, trace). trace holds raw sandbox output for tests; never publish it."""
        t0 = time.monotonic()
        trace = {}
        ident = record if isinstance(record, dict) else {}
        raw = ident.get("raw_completion") if isinstance(ident.get("raw_completion"), str) else ""
        rec = self.records.get(ident.get("task")) if isinstance(ident.get("task"), str) else None
        grade = self._grade(ident, rec, raw)
        try:
            self._run(record, grade, trace, _bypass_scan)
        except Exception as exc:  # our own failure is infra, never a verdict
            trace["exception"] = traceback.format_exc()
            self._end(grade, "infra", f"evaluator error: {type(exc).__name__}: {str(exc)[:300]}")
        finally:
            grade["timing"]["total_ms"] = int((time.monotonic() - t0) * 1000)
        return grade, trace

    def _run(self, record, grade, trace, bypass):
        started = time.monotonic()
        try:
            cand = validate_candidate(record)
        except CandidateError as exc:
            self._stage(grade, "validate", False, started, error=str(exc))
            return self._end(grade, "infra", f"invalid candidate record: {exc}")
        rec = self.records.get(cand["task"])
        if rec is not None:
            grade["suite_excluded"] = self.excluded_for(rec["package"])
        problem = ("unknown task" if rec is None else
                   "generation failed (stop_reason error)" if cand["stop_reason"] == "error" else
                   self.stale.get(cand["task"]) or self.baseline_problem(rec))
        uncovered = None if problem or rec is None else self.coverage_problem(rec)
        issue = problem or uncovered
        self._stage(grade, "validate", issue is None, started, **({"error": issue} if issue else {}))
        if problem:
            return self._end(grade, "infra", problem)
        if uncovered:
            return self._end(grade, "not_checkable", uncovered)

        started = time.monotonic()
        ext = MS.extract_test(cand["raw_completion"], cand["stop_reason"])
        self._stage(grade, "extract", ext.status == "ok", started, **ext.as_dict())
        if ext.status != "ok":
            return self._end(grade, ext.status, "; ".join(ext.notes) or None)
        source = ext.source
        grade["sources"]["extracted"] = source

        started = time.monotonic()
        hit, name = MS.scan_test(source, rec)
        if bypass:
            grade["scan_bypassed"] = True
            if hit:
                name = _fallback_name(source)
            self._stage(grade, "scan", True, started, bypassed=True, hit=hit)
        else:
            self._stage(grade, "scan", hit is None, started, hit=hit)
            if hit:
                return self._end(grade, "banned_construct", f"line {hit['line']}: {hit['detail']}")
        if not name:
            return self._end(grade, "banned_construct", "no test fn name")
        grade["test_name"] = name
        slot = self._take_slot()
        try:
            return self._in_slot(slot, rec, source, name, grade, trace)
        finally:
            self._give_slot(slot)

    def baseline_problem(self, rec):
        base = self.baseline.get(rec["package"])
        if base is None:
            return "package was not prepared"
        if not base["ok"]:
            if base.get("failed_checks"):
                return ("a repository check fails without any new test (baseline): "
                        + ", ".join(base["failed_checks"]))
            return "no test target of this package passes without any new test (baseline)"
        return None

    def _take_slot(self):
        with self.free_cond:
            while not self.free:
                self.free_cond.wait()
            return self.free.pop()

    def _give_slot(self, slot):
        with self.free_cond:
            self.free.append(slot)
            self.free_cond.notify()

    def _in_slot(self, slot, rec, source, name, grade, trace):
        pl = rec["context"]["placement"]
        mutated_path = slot.tree / rec["file"]
        mutated_orig = mutated_path.read_text(encoding="utf-8")
        tests_rel = pl["file"] if pl["kind"] == "tests_file" else None
        tests_path = slot.tree / tests_rel if tests_rel else None
        if tests_path is not None and tests_path.exists():
            raise InfraError(f"{tests_rel} already exists in the slot")
        nonce = "MKPROBE" + secrets.token_hex(12)
        try:
            # place
            started = time.monotonic()
            if pl["kind"] == "inline":
                if re.search(r"\bfn\s+" + re.escape(name) + r"\b", rs.mask(mutated_orig)):
                    self._stage(grade, "place", False, started, error="name clash")
                    return self._end(grade, "compile_error", f"a fn named {name} already exists in {rec['file']}")
                placed = inline_text(rec, mutated_orig, source)
                mutated_path.write_text(placed, encoding="utf-8")
            else:
                placed = tests_file_text(rec, source)
                tests_path.write_text(placed, encoding="utf-8")
            self._stage(grade, "place", True, started, kind=pl["kind"], file=pl["file"])

            # build original
            started = time.monotonic()
            res = self._cargo_build(slot, rec["package"])
            trace["build_original"] = res
            summary = diagnostics.summarize(res.stdout)
            self._stage(grade, "build_original", res.exit_code == 0 and not res.timed_out, started,
                        sandbox=res.summary(), errors=summary["errors"], codes=summary["codes"])
            if res.timed_out:
                return self._end(grade, "timeout", "the build hit the wall clock limit")
            if res.exit_code != 0:
                if summary["errors"] == 0:
                    raise InfraError(f"build failed without compiler errors (exit {res.exit_code}): "
                                     f"{res.stderr.strip()[-300:]}")
                grade["rustc_codes"] = summary["codes"]
                grade["diagnostics"] = summary["text"]
                return self._end(grade, "compile_error", ", ".join(summary["codes"]) or None)
            arts = test_artifacts(res.stdout, rec["crate_dir"])
            exe = self._pick(arts, rec)

            # list, then the new test alone on the original code
            full = self._full_name(rec, name)
            with RunBox(slot.host_path(exe)) as box:
                started = time.monotonic()
                listed = self.sandbox.run_box(box.dir, box.name, ["--list", "--exact", full], self.run_timeout)
                trace["list"] = listed
                names = [ln[:-len(": test")] for ln in listed.stdout.splitlines() if ln.endswith(": test")]
                ok = listed.exit_code == 0 and names == [full]
                self._stage(grade, "list", ok, started, listed=names[:5])
                if not ok:
                    raise InfraError(f"the placed test {full} is not listed exactly once ({names[:3]})")
                started = time.monotonic()
                outcomes, walls = [], []
                for i in range(self.reps):
                    r = self.sandbox.run_box(box.dir, box.name, [full, "--exact", "--test-threads", "1"],
                                             self.run_timeout)
                    trace[f"run_original_{i}"] = r
                    outcomes.append(classify_run(r))
                    walls.append(r.wall_ms)
                    if outcomes[-1] in ("timeout", "crash") or (i == 0 and outcomes[0] == "fail"):
                        break
                ok = outcomes == ["pass"] * self.reps
                self._stage(grade, "run_original", ok, started, outcomes=outcomes, wall_ms_each=walls)
                if not ok:
                    if "timeout" in outcomes:
                        return self._end(grade, "timeout", "the new test hit the wall clock limit on the original code")
                    if outcomes[0] != "pass":
                        why = "crashed (not a clean test failure)" if outcomes[0] == "crash" else "failed"
                        return self._end(grade, "fails_on_original", f"the new test {why} on the original code")
                    if "crash" in outcomes and "fail" not in outcomes:
                        return self._end(grade, "fails_on_original", "crashed on a repeat run")
                    return self._end(grade, "flaky", f"passed {outcomes.count('pass')} of {len(outcomes)} runs")

            # mutant, then reach. The same two methods as accept.py (check g):
            #   probe: the probe goes into the exact mutant build; the test must
            #     fail there and print the nonce.
            #   const_fn_demoted_probe: the mutant is in a const fn, where printing
            #     is illegal (E0015). The exact mutant is built and run without a
            #     probe and the test must fail. A second build takes the same
            #     mutant, blanks that fn's `const` and adds the probe; the test
            #     must fail there too and print the nonce. If that build does not
            #     compile, a const context needs the fn, reach cannot be proven,
            #     and the grade is not_checkable (never accepted).
            mbase = accept.apply_diff(mutated_orig, rec["mutant_diff"])
            const_holder = is_const_fn(mutated_fn(mbase, rec["line"]))
            tgt = rec["context"]["target"]
            target_args = ["--lib"] if tgt["kind"] == "lib" else ["--test", tgt["name"]] if tgt["kind"] == "test" \
                else ["--bin", tgt["name"] or rec["package"]]

            def build_and_run(mtext, build_stage, run_stage):
                """Build mtext (+ the test) into the mutant target dir and run the new test alone.
                Returns (end grade or None, outcome, probe seen)."""
                started = time.monotonic()
                if pl["kind"] == "inline":
                    mtext = inline_text(rec, mtext, source)
                mutated_path.write_text(mtext, encoding="utf-8")
                try:
                    res = self._cargo_build(slot, rec["package"], target_args, mutant=True)
                finally:
                    # restore the original+test text now: the suite reads the tree
                    mutated_path.write_text(placed if pl["kind"] == "inline" else mutated_orig, encoding="utf-8")
                trace[build_stage] = res
                msum = diagnostics.summarize(res.stdout)
                self._stage(grade, build_stage, res.exit_code == 0 and not res.timed_out, started,
                            sandbox=res.summary(), errors=msum["errors"], codes=msum["codes"])
                if res.timed_out:
                    what = "the mutant build" if build_stage == "build_mutant" else "the probe build"
                    return self._end(grade, "timeout", f"{what} hit the wall clock limit"), None, False
                if res.exit_code != 0:
                    if msum["errors"] == 0:
                        raise InfraError(f"{build_stage} failed without compiler errors (exit {res.exit_code})")
                    grade["rustc_codes"] = msum["codes"]
                    grade["diagnostics"] = msum["text"]
                    if build_stage == "build_probe":
                        return self._end(grade, "not_checkable",
                                         "the mutant is in a const fn that a const context needs, so the probe "
                                         "build does not compile and reach cannot be proven. This is not a verdict "
                                         "on the test."), None, False
                    return self._end(grade, "mutant_build_error",
                                     "the test does not compile against the mutant (not a kill)"), None, False
                mexe = self._pick(test_artifacts(res.stdout, rec["crate_dir"]), rec)
                with RunBox(slot.host_path(mexe)) as box:
                    started = time.monotonic()
                    r = self.sandbox.run_box(box.dir, box.name,
                                             [full, "--exact", "--test-threads", "1", "--nocapture"],
                                             self.run_timeout)
                    trace[run_stage] = r
                    outcome = classify_run(r)
                    hit = nonce in r.stderr or nonce in r.stdout
                    ok = outcome == "fail" and (hit or run_stage == "run_mutant" and const_holder)
                    self._stage(grade, run_stage, ok, started, outcome=outcome, probe_seen=hit,
                                sandbox=r.summary())
                return None, outcome, hit

            def no_kill(outcome, where):
                why = {"pass": f"the test passes on the {where}",
                       "timeout": f"the test hit the wall clock limit on the {where} (not a kill)",
                       "crash": f"the test crashed on the {where} (not a clean failure)",
                       "fail": f"the test failed on the {where} without entering the mutated function"}[outcome]
                return self._end(grade, "does_not_kill", why)

            if not const_holder:
                grade["probe"] = "inserted"
                end, outcome, hit = build_and_run(insert_probe(mbase, rec["line"], nonce), "build_mutant",
                                                  "run_mutant")
                if end is not None:
                    return end
                if not (outcome == "fail" and hit):
                    return no_kill(outcome, "mutant")
                grade["reach"] = "probe"
            else:
                grade["probe"] = "demoted_const_fn"
                end, outcome, _hit = build_and_run(mbase, "build_mutant", "run_mutant")
                if end is not None:
                    return end
                if outcome != "fail":
                    return no_kill(outcome, "mutant")
                end, outcome, hit = build_and_run(insert_probe(mbase, rec["line"], nonce, demote_const=True),
                                                  "build_probe", "run_probe")
                if end is not None:
                    return end
                if not (outcome == "fail" and hit):
                    return no_kill(outcome, "probe build of the const fn mutant")
                grade["reach"] = "const_fn_demoted_probe"

            # suite, with the new test in it, on the original code
            started = time.monotonic()
            suite = self._suite(slot, rec["package"], rec["crate_dir"], arts, tests_rel,
                                exclude=[e["target"] for e in self.excluded_for(rec["package"])])
            grade["suite_failed"] = sorted({n for run in suite["runs"] for n in run["failed"]})[:20]
            self._stage(grade, "suite", suite["ok"], started, runs=suite["runs"], excluded=suite["excluded"])
            if not suite["ok"]:
                bad = [r for r in suite["runs"] if r["outcome"] != "pass"]
                detail = "; ".join(f"{r['target']} {r['outcome']}" for r in bad)
                if grade["suite_failed"]:
                    detail += "; failed: " + ", ".join(grade["suite_failed"][:5])
                if any(r["target"].startswith("check:") or "self_scan" in " ".join(r["failed"]) for r in bad):
                    detail += " (a repository rule, the privacy self-scan, rejects the new test text)"
                return self._end(grade, "suite_regression", detail)
            return self._end(grade, "accepted")
        finally:
            mutated_path.write_text(mutated_orig, encoding="utf-8")
            if tests_path is not None and tests_path.exists():
                tests_path.unlink()

    def _full_name(self, rec, name):
        mod = module_path(rec)
        return f"{mod}::{name}" if mod else name

    @staticmethod
    def _pick(arts, rec):
        tgt = rec["context"]["target"]
        if tgt["kind"] == "lib":
            hits = [a for a in arts if a[0] == "lib"]
        elif tgt["kind"] == "test":
            hits = [a for a in arts if a[0] == "test" and a[1] == tgt["name"]]
        else:
            hits = [a for a in arts if a[0] == "bin" and a[1] == (tgt["name"] or rec["package"])]
        if len(hits) != 1:
            raise InfraError(f"test binary for {tgt} not found in the build output ({len(hits)} matches)")
        return hits[0][2]


def _fallback_name(source):
    for it in MS.top_items(source):
        if it["kind"] == "fn" and it.get("name"):
            return it["name"]
    return None


class RunBox:
    """A private read-only dir holding one copy of a test binary, for several runs."""

    def __init__(self, binary):
        self.binary = Path(binary)
        self.name = re.sub(r"[^A-Za-z0-9_.-]", "_", self.binary.name)
        self.dir = None

    def __enter__(self):
        self.dir = Path(tempfile.mkdtemp(prefix="v3-mk-run-"))
        copy_binary(self.binary, self.dir / self.name, 0o555)
        self.dir.chmod(0o555)
        return self

    def __exit__(self, *exc):
        self.dir.chmod(0o755)
        shutil.rmtree(self.dir, ignore_errors=True)


# ---------------------------------------------------------------- CLI

def load_candidates(cand_dir):
    found, rejected = {}, []
    for path in sorted(Path(cand_dir).rglob("*.json")):
        rel = path.relative_to(cand_dir).as_posix()
        try:
            if path.stat().st_size > MAX_RECORD_BYTES:
                raise ValueError("file too large")
            obj = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            rejected.append({"file": rel, "reason": f"unreadable: {str(exc)[:120]}"})
            continue
        if not isinstance(obj, dict) or not all(is_id(obj.get(k)) for k in ("model", "task", "sample_id")):
            rejected.append({"file": rel, "reason": "missing or bad model, task or sample_id"})
            continue
        found.setdefault((obj["model"], obj["task"], obj["sample_id"]), []).append((rel, obj))
    return found, rejected


def make_docker_sandbox():
    from v3.eval.sandbox import DockerSandbox
    return DockerSandbox(build_images=image_candidates("mutant_build"), tree_images=image_candidates("suite"),
                         build_memory="4g", build_cpus="2", build_pids=512, run_memory="1g", run_pids=64)


def repo_checks_for(target, records):
    checks = []
    for c in target.get("repo_checks") or []:
        crate_dir = next((r["crate_dir"] for r in records.values() if r["package"] == c["package"]), None)
        if crate_dir:
            checks.append(dict(c, crate_dir=crate_dir))
    return checks


def cmd_run(args):
    grades_dir = args.out / "grades"
    if grades_dir.exists():
        raise SystemExit(f"{grades_dir} already exists; use a fresh --out")
    target = json.loads(args.target.read_text())
    records = PR.load_records(args.tasks)
    found, rejected = load_candidates(args.candidates)
    ids = sorted({k[1] for k in found if k[1] in records})
    if args.ids:
        ids = sorted(set(ids) | {i for i in args.ids.split(",") if i in records})
    sandbox = make_docker_sandbox()
    for problem in sandbox.ensure_images():
        print(f"note: image source skipped: {problem}", file=sys.stderr)
    ev = MutantEvaluator(records, args.src, args.work, sandbox, args.vendor, target["toolchain"],
                         args.commit or target["commit"], jobs=args.jobs, reps=args.reps,
                         repo_checks=repo_checks_for(target, records))
    prep = ev.prepare(ids) if ids else {}
    jobs = []
    for key in sorted(found):
        entries = found[key]
        if len(entries) > 1:
            rejected += [{"file": rel, "reason": "duplicate model/task/sample_id"} for rel, _ in entries]
        jobs.append((key, entries[0][1] if len(entries) == 1 else None))

    def work(job):
        key, rec = job
        if rec is None:
            grade, _ = ev.evaluate({"model": key[0], "task": key[1], "sample_id": key[2]})
            grade["detail"] = "duplicate candidate records"
        else:
            grade, _ = ev.evaluate(rec)
        validate_grade(grade)
        path = grades_dir / key[0] / key[1] / f"{key[2]}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(grade, indent=1, sort_keys=True) + "\n")
        return key, grade["status"], grade["timing"]["total_ms"]

    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = sorted(pool.map(work, jobs))
    counts = Counter(s for _, s, _ in results)
    per_model = {}
    for (model, _, _), status, _ in results:
        per_model.setdefault(model, Counter())[status] += 1
    manifest = {
        "schema": "v3-mutant-evaluation-1", "evaluator_hash": ev.ev_hash, "target": target,
        "target_commit": prep.get("commit"), "prepare": prep, "sandbox": sandbox.describe(),
        "task_hashes": {t: record_hash(records[t]) for t in ids}, "grades": len(results),
        "counts": dict(sorted(counts.items())),
        "per_model": {m: dict(sorted(c.items())) for m, c in sorted(per_model.items())},
        "evaluate_s": round(time.monotonic() - t0, 1),
        "candidate_ms": sorted(ms for _, _, ms in results),
        "rejected": sorted(rejected, key=lambda r: (r["file"], r["reason"])),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "evaluation.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"grades": len(results), "counts": manifest["counts"], "rejected": len(rejected)}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("vendor", help="trusted, network: cargo vendor in the pinned image")
    v.add_argument("--src", type=Path, required=True)
    v.add_argument("--out", type=Path, required=True)
    v.add_argument("--target", type=Path, default=DATA / "target.json")
    v.add_argument("--extra-ca", type=Path, default=None, help="CA bundle for a TLS-intercepting proxy")
    r = sub.add_parser("run", help="no network: grade candidates in sandboxes")
    r.add_argument("--candidates", type=Path, required=True)
    r.add_argument("--src", type=Path, required=True, help="target checkout at the pinned commit, with .git")
    r.add_argument("--vendor", type=Path, default=None)
    r.add_argument("--work", type=Path, required=True, help="scratch dir for the slots")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--tasks", type=Path, default=DATA / "tasks.jsonl")
    r.add_argument("--target", type=Path, default=DATA / "target.json")
    r.add_argument("--commit", default=None, help="default: the pinned commit in target.json")
    r.add_argument("--ids", default=None, help="also prepare these task ids")
    r.add_argument("--jobs", type=int, default=1)
    r.add_argument("--reps", type=int, default=5)
    args = ap.parse_args(argv)
    if args.cmd == "vendor":
        target = json.loads(args.target.read_text())
        print(json.dumps(vendor(args.src, args.out, target["toolchain"], extra_ca=args.extra_ca), indent=1))
        return 0
    return cmd_run(args)


if __name__ == "__main__":
    sys.exit(main())
