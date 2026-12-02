"""The evaluation pipeline for one candidate.

Trust: the candidate record and everything derived from it (the reply, the
extracted source, compiler output that quotes it, checker stdout) is data.
The evaluator trusts only: the task directory, the taskkit, the toolchain
image, and its own code. It never reads a result-like field from a candidate
record (the schema validator drops unknown fields before anything else runs).

Stages, each recorded in the grade:
  validate -> extract -> scan -> materialize -> check [-> autofix -> rescan
  -> recheck] -> build_checker -> run_public -> run_hidden
"""
import importlib.util
import json
import secrets
import shutil
import tempfile
import time
import traceback
from dataclasses import dataclass
from pathlib import Path

from v3.eval import checker_output, diagnostics
from v3.eval.extract import extract
from v3.eval.hashing import task_hash, text_sha256
from v3.eval.scan import scan
from v3.schema.candidate import CandidateError, validate_candidate
from v3.schema.grade import SCHEMA

CHECK = ["cargo", "check", "--offline", "-p", "candidate", "--message-format=json"]
FIX = ["cargo", "fix", "--offline", "--lib", "-p", "candidate", "--allow-no-vcs", "--broken-code"]
BUILD = ["cargo", "build", "--offline", "--release", "-p", "checker", "--message-format=json"]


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


def load_materialize(taskkit_dir):
    """Import materialize() from a taskkit directory (the real one or a test stand-in)."""
    path = Path(taskkit_dir) / "materialize.py"
    spec = importlib.util.spec_from_file_location(f"v3_taskkit_materialize_{abs(hash(str(path)))}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.materialize


class Evaluator:
    def __init__(self, tasks, taskkit_dir, sandbox, evaluator_hash, seed, cases=None,
                 check_timeout=180, build_timeout=300, run_timeout=120, keep_hidden_failures=False):
        self.tasks = tasks
        self.materialize = load_materialize(taskkit_dir)
        self.sandbox = sandbox
        self.evaluator_hash = evaluator_hash
        self.seed = int(seed)
        self.cases = cases
        self.check_timeout = check_timeout
        self.build_timeout = build_timeout
        self.run_timeout = run_timeout
        self.keep_hidden_failures = keep_hidden_failures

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
            self._end(grade, "infra", f"evaluator error: {type(exc).__name__}: {str(exc)[:200]}")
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
        self._stage(grade, "validate", True, started)

        started = time.monotonic()
        ext = extract(cand["raw_completion"], task.entry, cand["stop_reason"])
        self._stage(grade, "extract", ext.status == "ok", started, **ext.as_dict())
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
            return self._compile_and_run(cand, task, source, workspace, grade, trace, bypass)
        finally:
            shutil.rmtree(workspace, ignore_errors=True)

    def _cargo(self, workspace, argv, timeout, env=None):
        return self.sandbox.build(workspace, argv, timeout, env)

    def _compile_and_run(self, cand, task, source, workspace, grade, trace, bypass):
        started = time.monotonic()
        self.materialize(task.dir, source, workspace)
        lib = workspace / "candidate" / "src" / "lib.rs"
        self._stage(grade, "materialize", lib.is_file() and lib.read_text() == source, started)
        if lib.read_text() != source:
            return self._end(grade, "infra", "materialize changed the candidate source")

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
            fixed = self._autofix(workspace, lib, source, grade, trace, before, bypass)
            if fixed is None:
                return grade
            stage["autofix_applied"] = True

        # f. build the checker; a failure here means the signature is wrong
        started = time.monotonic()
        res = self._cargo(workspace, BUILD, self.build_timeout)
        trace["build"] = res
        summary = diagnostics.summarize(res.stdout, str(workspace))
        self._stage(grade, "build_checker", res.exit_code == 0 and not res.timed_out, started,
                    sandbox=res.summary(), codes=summary["codes"])
        if res.timed_out:
            return self._end(grade, "timeout", "checker build hit the wall clock limit")
        if res.exit_code != 0:
            if summary["errors"] == 0:
                return self._end(grade, "infra", f"checker build failed without compiler errors (exit {res.exit_code})")
            grade["rustc_codes"] = sorted(set(grade["rustc_codes"]) | set(summary["codes"]))
            grade["diagnostics"] = ("The crate compiles on its own, but the entry function does not match "
                                    f"the required signature:\n{task.signature}")
            return self._end(grade, "signature_mismatch", ", ".join(summary["codes"]) or None)
        binary = workspace / "target" / "release" / "checker"
        if not binary.is_file():
            return self._end(grade, "infra", "checker binary missing after build")
        return self._runs(task, binary, grade, trace)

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

    def _one_run(self, task, binary, mode, grade, trace):
        nonce = secrets.token_hex(16)
        cases = self._cases(task)
        args = ["--mode", mode, "--seed", str(self.seed), "--cases", str(cases), "--nonce", nonce]
        started = time.monotonic()
        res = self.sandbox.run(binary, args, self.run_timeout)
        trace[f"run_{mode}"] = res
        result, reason = (None, "wall clock limit") if res.timed_out else (
            checker_output.parse(res.stdout, nonce, task.id, mode, self.seed, cases if mode == "hidden" else 1))
        if result is not None and res.exit_code != 0:
            result, reason = None, f"checker exit {res.exit_code} after printing a result"
        if res.timed_out:
            status, detail = "timeout", "run hit the wall clock limit"
        elif result is None and res.oom_killed:
            status, detail = "wrong_answer", "memory limit"
        elif result is None:
            status, detail = "infra", f"checker output unusable: {reason} (exit {res.exit_code})"
        elif result["timed_out"]:
            status, detail = "timeout", "a case hit the per-case limit"
        elif checker_output.passed(result):
            status, detail = "pass", None
        else:
            status, detail = "wrong_answer", f"{result['mismatches']} mismatches, {result['panics']} panics"
        info = {"sandbox": res.summary(), "status": status}
        if result is not None:
            info["result"] = {k: result[k] for k in ("cases_planned", "cases_run", "mismatches", "panics", "timed_out")}
            info["failures"] = checker_output.clean_failures(result, mode == "public" or self.keep_hidden_failures)
        self._stage(grade, f"run_{mode}", status == "pass", started, **info)
        return status, detail

    def _runs(self, task, binary, grade, trace):
        pub, pub_detail = self._one_run(task, binary, "public", grade, trace)
        if pub in ("timeout", "infra"):
            return self._end(grade, pub, f"public: {pub_detail}")
        hid, hid_detail = self._one_run(task, binary, "hidden", grade, trace)
        if pub == "wrong_answer":
            return self._end(grade, "wrong_answer", f"public: {pub_detail}")
        return self._end(grade, hid, None if hid == "pass" else f"hidden: {hid_detail}")
