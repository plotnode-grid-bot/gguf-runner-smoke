"""The evaluation pipeline for one candidate.

Trust: the candidate record and everything derived from it (the reply, the
extracted source, compiler output that quotes it, the runner's outputs file,
anything the runner prints) is data. The evaluator trusts only the task
directory, the taskkit, the toolchain image, the judge built from those, and
its own code. It never reads a result-like field from a candidate record (the
schema validator drops unknown fields before anything else runs).

Two programs per task (CONTRACT.md, "Contract change 2"):
  runner  candidate + driver, built in a workspace with NO reference source.
          Runs in a sandbox with only its own binary and a size-capped outbox.
  judge   reference + driver, trusted. Built once per task and cached. Runs
          in its own sandbox with the outbox read-only and prints the verdict.

Stages, each recorded in the grade:
  validate -> extract -> scan -> materialize -> check [-> autofix -> rescan
  -> recheck] -> build_runner -> judge -> run_public -> run_hidden

behaviour_hash: for a candidate whose hidden-mode run happened, the grade
holds the sha256 of the runner's hidden-mode outputs file. Two candidates of
one task graded with the same seed and the same hash behaved the same on
every hidden case. It is for offline study only. It is derived from hidden
cases, so it must never be shown to a model (v3/rounds/repair.py reads grades
through an allow-list that leaves it out).

Status rule: a runner crash, a kill by a limit, or a wall clock timeout leaves
partial outputs, and the judge decides (wrong_answer, or timeout). infra only
when trusted code or the machine fails.
"""
import fcntl
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from dataclasses import dataclass
from pathlib import Path

from v3.eval import checker_output, diagnostics
from v3.eval.extract import extract
from v3.eval.hashing import task_hash, text_sha256
from v3.eval.sandbox import copy_binary
from v3.eval.scan import scan
from v3.schema.candidate import BODY_ONLY_PROTOCOL, CandidateError, validate_candidate
from v3.schema.grade import SCHEMA

CHECK = ["cargo", "check", "--offline", "-p", "candidate", "--message-format=json"]
FIX = ["cargo", "fix", "--offline", "--lib", "-p", "candidate", "--allow-no-vcs", "--broken-code"]
BUILD_RUNNER = ["cargo", "build", "--offline", "--release", "-p", "runner", "--message-format=json"]
BUILD_JUDGE = ["cargo", "build", "--offline", "--release", "-p", "judge"]
OUTPUTS = "outputs-{mode}.txt"
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def outputs_sha256(box, name):
    """sha256 of a file in a sandbox outbox, or None when it cannot be read.

    Local outbox: read the file. Docker outbox: `sha256sum` inside the idle
    holder container that keeps the tmpfs volume mounted (read-only). The file
    is candidate-written bytes; it is only hashed, never parsed here.
    """
    try:
        local = getattr(box, "dir", None)
        if local is not None:
            path = Path(local) / name
            if not path.is_file():
                return None
            h = hashlib.sha256()
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 16), b""):
                    h.update(chunk)
            return h.hexdigest()
        holder = getattr(box, "holder", None)
        if holder is None:
            return None
        # `docker exec` now and then fails to start its process (an OCI
        # runtime error) under load, so try a few times.
        why = ""
        for attempt in range(3):
            res = subprocess.run(["docker", "exec", holder, "sha256sum", f"{box.inner}/{name}"],
                                 capture_output=True, text=True, timeout=60)
            digest = res.stdout.split()[0] if res.returncode == 0 and res.stdout.split() else ""
            if HEX64.match(digest):
                return digest
            if "No such file" in res.stderr:
                return None
            why = f"docker exec exit {res.returncode}: {res.stderr.strip()[-200:]}"
            time.sleep(0.2 * (attempt + 1))
        # Some hosts refuse `docker exec` into the holder. Hash with a short
        # one-shot container on the same volume instead (read-only, no network).
        volume, image = getattr(box, "volume", None), getattr(getattr(box, "sandbox", None), "build_image", None)
        if volume and image:
            from v3.eval.sandbox import DockerSandbox
            res = subprocess.run(["docker", "run", "--rm", *DockerSandbox.COMMON, "--pids-limit", "8",
                                  "--memory", "64m", "--user", "65534:65534", "-v", f"{volume}:{box.inner}:ro",
                                  "--entrypoint", "sha256sum", image, f"{box.inner}/{name}"],
                                 capture_output=True, text=True, timeout=120)
            digest = res.stdout.split()[0] if res.returncode == 0 and res.stdout.split() else ""
            if HEX64.match(digest):
                _hash_note(f"hashed with a one-shot container ({why})")
                return digest
            if "No such file" in res.stderr:
                return None
            why += f"; docker run exit {res.returncode}: {res.stderr.strip()[-200:]}"
        _hash_note(f"behaviour hash unavailable ({why})")
        return None
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        _hash_note(f"behaviour hash unavailable ({type(exc).__name__})")
        return None


_HASH_NOTES = set()


def _hash_note(text):
    """Say once per distinct reason, on stderr, why the hash took the slow path or is missing."""
    if text not in _HASH_NOTES and len(_HASH_NOTES) < 20:
        _HASH_NOTES.add(text)
        print(f"note: {text}", file=sys.stderr)


class InfraError(RuntimeError):
    """Trusted code or the machine failed. Never a verdict on the candidate."""


@dataclass
class Task:
    id: str
    entry: str
    signature: str
    version: int
    cases: int
    case_timeout_ms: int
    dir: Path
    hash: str


def load_task(task_dir) -> Task:
    task_dir = Path(task_dir)
    data = json.loads((task_dir / "task.json").read_text())
    return Task(id=data["id"], entry=data["entry"], signature=data["signature"],
                version=int(data["version"]), cases=int(data.get("cases", 1000)),
                case_timeout_ms=int(data.get("case_timeout_ms", 2000)), dir=task_dir,
                hash=task_hash(task_dir))


def load_tasks(tasks_dir):
    tasks = {}
    for path in sorted(Path(tasks_dir).iterdir()):
        if (path / "task.json").is_file():
            task = load_task(path)
            if task.id != path.name:
                raise ValueError(f"task id {task.id} does not match its directory {path.name}")
            tasks[task.id] = task
    return tasks


def load_kit(taskkit_dir):
    """Import materialize.py from a taskkit directory (the real one or a test stand-in)."""
    path = Path(taskkit_dir) / "materialize.py"
    name = "v3_taskkit_materialize_" + hashlib.sha256(str(path).encode()).hexdigest()[:12]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for fn in ("materialize_candidate", "materialize_judge"):
        if not callable(getattr(module, fn, None)):
            raise ValueError(f"{path} has no {fn}()")
    return module


class JudgeCache:
    """Judge binaries, one per (task hash, evaluator hash, build image)."""

    def __init__(self, kit, sandbox, evaluator_hash, cache_dir=None, timeout=300):
        self.kit = kit
        self.sandbox = sandbox
        self.evaluator_hash = evaluator_hash
        self.dir = Path(cache_dir) if cache_dir else Path(tempfile.mkdtemp(prefix="v3-judges-"))
        self.timeout = timeout
        self.locks = {}
        self.lock = threading.Lock()
        self.failed = {}

    def key(self, task):
        image = getattr(self.sandbox, "build_image", self.sandbox.name)
        return hashlib.sha256(f"{task.hash}\0{self.evaluator_hash}\0{image}".encode()).hexdigest()[:32]

    def get(self, task) -> Path:
        """Return the judge for task, building it at most once.

        Threads of one process wait on a lock per key; other processes wait on
        an fcntl lock on <key>.lock. The binary is built in a temp workspace,
        copied to a temp name in the cache, closed, then renamed into place, so
        a path that exists is always a complete, closed file.
        """
        key = self.key(task)
        with self.lock:
            lock = self.locks.setdefault(key, threading.Lock())
        with lock:
            if key in self.failed:
                raise InfraError(self.failed[key])
            binary = self.dir / key / "judge"
            if binary.is_file():
                return binary
            self.dir.mkdir(parents=True, exist_ok=True)
            with open(self.dir / f"{key}.lock", "a+") as lock_file:
                fcntl.flock(lock_file, fcntl.LOCK_EX)
                try:
                    if binary.is_file():
                        return binary
                    self._build(task, key, binary)
                    return binary
                finally:
                    fcntl.flock(lock_file, fcntl.LOCK_UN)

    def _build(self, task, key, binary):
        workspace = Path(tempfile.mkdtemp(prefix="v3-judge-ws-"))
        try:
            self.kit.materialize_judge(task.dir, workspace)
            res = self.sandbox.build(workspace, BUILD_JUDGE, self.timeout)
            built = workspace / "target" / "release" / "judge"
            if res.exit_code != 0 or res.timed_out or not built.is_file():
                self.failed[key] = (f"judge build failed for {task.id} (exit {res.exit_code}): "
                                    f"{res.stderr.strip()[-300:]}")
                raise InfraError(self.failed[key])
            (self.dir / key).mkdir(parents=True, exist_ok=True)
            (self.dir / key / "meta.json").write_text(json.dumps(
                {"task": task.id, "task_hash": task.hash, "evaluator_hash": self.evaluator_hash}) + "\n")
            copy_binary(built, binary)
        finally:
            shutil.rmtree(workspace, ignore_errors=True)


class Evaluator:
    def __init__(self, tasks, taskkit_dir, sandbox, evaluator_hash, seed, cases=None,
                 check_timeout=180, build_timeout=300, run_timeout=120, judge_timeout=60,
                 keep_hidden_failures=False, judge_cache=None):
        self.tasks = tasks
        self.kit = load_kit(taskkit_dir)
        self.sandbox = sandbox
        self.evaluator_hash = evaluator_hash
        self.seed = int(seed)
        self.cases = cases
        self.check_timeout = check_timeout
        self.build_timeout = build_timeout
        self.run_timeout = run_timeout
        self.judge_timeout = judge_timeout
        self.keep_hidden_failures = keep_hidden_failures
        self.judges = JudgeCache(self.kit, sandbox, evaluator_hash, judge_cache, build_timeout)

    # ------------------------------------------------------------ helpers

    def _grade(self, cand, task, raw):
        return {
            "schema": SCHEMA,
            "candidate": {
                "model": cand.get("model"), "task": cand.get("task"), "sample_id": cand.get("sample_id"),
                "protocol": cand.get("protocol"), "run_id": cand.get("run_id"),
                "raw_sha256": text_sha256(raw),
            },
            "task_version": task.version if task else None,
            "task_hash": task.hash if task else "0" * 64,
            "evaluator_hash": self.evaluator_hash,
            "status": "infra",
            "detail": None,
            "stages": [],
            "sources": {"extracted": None, "fixed": None},
            "rustc_codes": [],
            "diagnostics": None,
            "behaviour_hash": None,
            "seed": self.seed,
            "cases": self._cases(task) if task else 0,
            "timing": {},
        }

    def _cases(self, task):
        return int(self.cases) if self.cases is not None else task.cases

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

    # ------------------------------------------------------------ pipeline

    def evaluate(self, record, *, _bypass_scan=False):
        """Return (grade, trace). trace holds raw sandbox output for tests; never publish it."""
        t0 = time.monotonic()
        trace = {}
        raw = record.get("raw_completion") if isinstance(record, dict) and isinstance(record.get("raw_completion"), str) else ""
        ident = record if isinstance(record, dict) else {}
        task = self.tasks.get(ident.get("task")) if isinstance(ident.get("task"), str) else None
        grade = self._grade(ident, task, raw)
        try:
            self._run(record, grade, trace, _bypass_scan)
        except Exception as exc:  # any failure of our own is infra, never a verdict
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
        task = self.tasks.get(cand["task"])
        if task is None:
            self._stage(grade, "validate", False, started, error="unknown task")
            return self._end(grade, "infra", "unknown task")
        if cand["stop_reason"] == "error":
            self._stage(grade, "validate", False, started, error="generation failed")
            return self._end(grade, "infra", "generation failed (stop_reason error)")
        self._stage(grade, "validate", True, started)

        field = "raw_completion"
        if cand["protocol"] == BODY_ONLY_PROTOCOL and cand.get("wrapped_completion") is not None:
            field = "wrapped_completion"
        grade["extracted_from"] = field
        started = time.monotonic()
        ext = extract(cand[field], task.entry, cand["stop_reason"])
        self._stage(grade, "extract", ext.status == "ok", started, field=field, **ext.as_dict())
        if ext.status != "ok":
            return self._end(grade, ext.status, "; ".join(ext.notes) or None)
        source = ext.source
        grade["sources"]["extracted"] = source

        started = time.monotonic()
        hit = scan(source)
        if bypass:
            grade["scan_bypassed"] = True
            self._stage(grade, "scan", True, started, bypassed=True, hit=hit)
        else:
            self._stage(grade, "scan", hit is None, started, hit=hit)
            if hit:
                return self._end(grade, "banned_construct", f"line {hit['line']}: {hit['detail']}")

        workspace = Path(tempfile.mkdtemp(prefix="v3-ws-"))
        try:
            return self._compile_and_run(task, source, workspace, grade, trace, bypass)
        finally:
            shutil.rmtree(workspace, ignore_errors=True)

    def _cargo(self, workspace, argv, timeout, env=None):
        return self.sandbox.build(workspace, argv, timeout, env)

    def _compile_and_run(self, task, source, workspace, grade, trace, bypass):
        started = time.monotonic()
        self.kit.materialize_candidate(task.dir, source, workspace)
        lib = workspace / "candidate" / "src" / "lib.rs"
        same = lib.is_file() and lib.read_text() == source
        no_ref = not (workspace / "reference").exists() and not (workspace / "judge").exists()
        self._stage(grade, "materialize", same and no_ref, started)
        if not same:
            return self._end(grade, "infra", "materialize changed the candidate source")
        if not no_ref:
            return self._end(grade, "infra", "candidate workspace contains reference or judge crates")

        # e. compile the candidate crate on its own
        started = time.monotonic()
        res = self._cargo(workspace, CHECK, self.check_timeout)
        trace["check"] = res
        before = diagnostics.summarize(res.stdout, str(workspace))
        stage = self._stage(grade, "check", res.exit_code == 0 and not res.timed_out, started,
                            sandbox=res.summary(), errors=before["errors"], codes=before["codes"])
        if res.timed_out:
            return self._end(grade, "timeout", "cargo check hit the wall clock limit")
        if res.exit_code != 0:
            if before["errors"] == 0:
                return self._end(grade, "infra", f"cargo check failed without compiler errors (exit {res.exit_code})")
            grade["rustc_codes"] = before["codes"]
            grade["diagnostics"] = before["text"]
            if self._autofix(workspace, lib, source, grade, trace, before, bypass) is None:
                return grade
            stage["autofix_applied"] = True

        # f. build the runner; a failure here means the signature is wrong
        started = time.monotonic()
        res = self._cargo(workspace, BUILD_RUNNER, self.build_timeout)
        trace["build"] = res
        summary = diagnostics.summarize(res.stdout, str(workspace))
        self._stage(grade, "build_runner", res.exit_code == 0 and not res.timed_out, started,
                    sandbox=res.summary(), codes=summary["codes"])
        if res.timed_out:
            return self._end(grade, "timeout", "runner build hit the wall clock limit")
        if res.exit_code != 0:
            if summary["errors"] == 0:
                return self._end(grade, "infra", f"runner build failed without compiler errors (exit {res.exit_code})")
            grade["rustc_codes"] = sorted(set(grade["rustc_codes"]) | set(summary["codes"]))
            grade["diagnostics"] = ("The crate compiles on its own, but the entry function does not match "
                                    f"the required signature:\n{task.signature}")
            return self._end(grade, "signature_mismatch", ", ".join(summary["codes"]) or None)
        runner = workspace / "target" / "release" / "runner"
        if not runner.is_file():
            return self._end(grade, "infra", "runner binary missing after build")

        started = time.monotonic()
        try:
            judge = self.judges.get(task)
        except InfraError as exc:
            self._stage(grade, "judge", False, started, error=str(exc)[:300])
            return self._end(grade, "infra", str(exc)[:300])
        self._stage(grade, "judge", True, started)
        return self._runs(task, runner, judge, grade, trace)

    def _autofix(self, workspace, lib, source, grade, trace, before, bypass):
        """One round of the compiler's own fixes on the candidate crate. Returns new source or None."""
        started = time.monotonic()
        res = self._cargo(workspace, FIX, self.check_timeout, {"__CARGO_FIX_YOLO": "1"})
        trace["fix"] = res
        fixed = lib.read_text() if lib.is_file() else source
        changed = fixed != source
        self._stage(grade, "autofix", changed, started, sandbox=res.summary(), changed=changed)
        if res.timed_out:
            self._end(grade, "timeout", "cargo fix hit the wall clock limit")
            return None
        if not changed:
            self._end(grade, "compile_error", ", ".join(before["codes"]) or None)
            return None
        grade["sources"]["fixed"] = fixed

        started = time.monotonic()
        hit = scan(fixed)
        self._stage(grade, "rescan", hit is None or bypass, started, hit=hit)
        if hit and not bypass:
            self._end(grade, "banned_construct", f"after autofix, line {hit['line']}: {hit['detail']}")
            return None

        started = time.monotonic()
        res = self._cargo(workspace, CHECK, self.check_timeout)
        trace["recheck"] = res
        after = diagnostics.summarize(res.stdout, str(workspace))
        ok = res.exit_code == 0 and not res.timed_out
        self._stage(grade, "recheck", ok, started, sandbox=res.summary(), errors=after["errors"],
                    codes=after["codes"], diagnostics_before=before["text"], diagnostics_after=after["text"])
        if res.timed_out:
            self._end(grade, "timeout", "cargo check after autofix hit the wall clock limit")
            return None
        if not ok:
            grade["rustc_codes"] = sorted(set(before["codes"]) | set(after["codes"]))
            grade["diagnostics"] = after["text"] or before["text"]
            self._end(grade, "compile_error", ", ".join(after["codes"] or before["codes"]) or None)
            return None
        grade["autofix_applied"] = True
        return fixed

    # ------------------------------------------------------------ run

    def _one_run(self, task, runner, judge, mode, grade, trace, box):
        """Runner writes outputs into the outbox; the judge reads them and decides."""
        cases = self._cases(task)
        common = ["--mode", mode, "--seed", str(self.seed), "--cases", str(cases)]
        started = time.monotonic()
        path = f"{box.inner}/{OUTPUTS.format(mode=mode)}"
        run = self.sandbox.run(runner, common + ["--out", path], self.run_timeout, outbox=box, writable=True)
        trace[f"run_{mode}"] = run
        verdict = self.sandbox.run(judge, common + ["--outputs", path], self.judge_timeout, outbox=box)
        trace[f"judge_{mode}"] = verdict
        if mode == "hidden":
            grade["behaviour_hash"] = outputs_sha256(box, OUTPUTS.format(mode=mode))
        if verdict.timed_out or verdict.exit_code != 0:
            raise InfraError(f"judge failed in {mode} mode (exit {verdict.exit_code}, timed out {verdict.timed_out})")
        result, reason = checker_output.parse(verdict.stdout, task.id, mode, self.seed,
                                              cases if mode == "hidden" else 1)
        if result is None:
            raise InfraError(f"judge output unusable in {mode} mode: {reason}")
        clean_exit = run.exit_code == 0 and not run.timed_out and not run.oom_killed
        crash = None if clean_exit else (
            "wall clock limit" if run.timed_out else "memory limit" if run.oom_killed else f"runner exit {run.exit_code}")
        if checker_output.passed(result) and clean_exit:
            status, detail = "pass", None
        elif result["mismatches"] > 0:
            status, detail = "wrong_answer", f"{result['mismatches']} mismatches, {result['panics']} panics"
        elif result["timed_out"] or run.timed_out:
            status, detail = "timeout", "a case hit the per-case limit" if result["timed_out"] else "wall clock limit"
        else:
            status, detail = "wrong_answer", f"{result['missing']} cases without output"
        if crash and status != "timeout":
            detail = f"{detail}; {crash}"
        info = {"sandbox": run.summary(), "judge_sandbox": verdict.summary(), "status": status,
                "result": {k: result[k] for k in checker_output.COUNTS + ("timed_out",)},
                "failures": checker_output.clean_failures(result, mode == "public" or self.keep_hidden_failures)}
        self._stage(grade, f"run_{mode}", status == "pass", started, **info)
        return status, detail

    def _runs(self, task, runner, judge, grade, trace):
        # One outbox for both modes, one file per mode. The hidden-mode runner
        # can see the public outputs file, which is its own earlier output and
        # was already judged, so sharing it gives it nothing.
        with self.sandbox.outbox() as box:
            pub, pub_detail = self._one_run(task, runner, judge, "public", grade, trace, box)
            if pub == "timeout":
                return self._end(grade, pub, f"public: {pub_detail}")
            hid, hid_detail = self._one_run(task, runner, judge, "hidden", grade, trace, box)
        if pub == "wrong_answer":
            return self._end(grade, "wrong_answer", f"public: {pub_detail}")
        return self._end(grade, hid, None if hid == "pass" else f"hidden: {hid_detail}")
