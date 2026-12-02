#!/usr/bin/env python3
"""Mechanical acceptance check for one proposed test against one task record.

usage: accept.py --task task.json --test test.rs --workdir COPY_OF_PROJECT
                 [--reps 5] [--timeout 300] [--run-prefix "bwrap ..."] [--preflight]

The workdir must be a private copy of the project (it is edited in place
and restored afterwards). Output: one JSON verdict on stdout. Exit code 0
if accepted, 1 if rejected, 3 if not checkable, 2 on internal error.

Checks (a to g, as in the design):
  a  source scan hook (stub; another worker owns the real scanner)
  f  cheap static check: one #[test] fn, no file/net/process/time/random use
  b  insert the test and compile it
  c  passes on the real code `reps` times in a row
  d  with the mutant diff applied, the new test FAILS (as a test failure,
     not a compile error, not a timeout)
  e  the whole existing suite of the crate still passes with the test added
  g  the test goes through the mutated function: a probe line printed at the
     entry of the function shows up in the output of the failing run
     (reach method "probe")

Mutants inside a `const fn`: printing is not allowed there (E0015), so the
probe cannot go into the exact mutant. Then d runs on the exact mutant (no
probe) and g runs on a second build where the `const` keyword of that one fn
is removed and the probe is added (reach method "const_fn_demoted_probe").
If that second build does not compile, the fn is needed in a const context
(another const fn, a const or static item) and no runtime proof exists: the
verdict is status "not_checkable", never accepted, and not a verdict on the
test. See v3/realwork/README.md.

Verdict fields: accepted (bool), status ("accepted", "rejected" or
"not_checkable"), stage, reach ("probe", "const_fn_demoted_probe" or null),
reasons, checks, seconds. Exit code: 0 accepted, 1 rejected, 3 not_checkable,
2 internal error.
Standard library only.
"""
import argparse
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rustscan as rs  # noqa: E402

PROBE = "__MK_PROBE_HIT__"

# (f) names that give a test access to files, network, processes, time,
# randomness, the environment or the compiler's file reading.
FORBIDDEN = [
    (r"\b(std|core|alloc)\s*::\s*(?!(collections|fmt|convert|iter|str|string|vec|cmp|ops|char|num|option|result|borrow|boxed|slice|array|mem|marker|default|clone|ptr)\b)", "std path outside the pure allowlist"),
    (r"\buse\s+(std|core|alloc)\s+as\b", "alias of std"),
    (r"(?<![A-Za-z0-9_])(fs|net|process|env)\s*::", "fs/net/process/env path"),
    (r"\b(File|OpenOptions|TcpStream|TcpListener|UdpSocket|Command|Stdio|SystemTime|Instant|UNIX_EPOCH|RandomState|DefaultHasher)\b", "forbidden type"),
    (r"\b(include_str|include_bytes|include|env|option_env|file|line|column|module_path)\s*!", "forbidden macro"),
    (r"\b(rand|getrandom|tempfile|libc|nix|reqwest|ureq)\b", "randomness or system crate"),
    (r"\b(unsafe|extern|asm)\b", "unsafe or extern"),
    (r"\b(sleep|spawn|exit|abort|set_hook|take_hook|catch_unwind)\b", "thread, exit or panic hook"),
    (r"\b(read_to_string|read_dir|metadata|canonicalize|current_dir|var|vars|args)\s*\(", "reads the machine"),
    (r"\b(println|print|eprintln|eprint|dbg)\s*!", "prints (the probe marker must stay trustworthy)"),
    (r"\b" + PROBE + r"\b", "probe marker"),
    (r"\bmod\b", "nested module"),
]


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def source_scan_hook(test_src, task):
    """Placeholder. The real source scanner is owned by another worker.
    Return a list of problem strings; empty list means the scan passed."""
    return []


# ------------------------------------------------------------- static check

def static_check(test_src, task=None, max_lines=120):
    """Return (name, problems). name is the test fn name or None."""
    problems = []
    if test_src.count("\n") + 1 > max_lines:
        problems.append(f"more than {max_lines} lines")
    m = rs.mask(test_src)
    for pat, why in FORBIDDEN:
        mm = re.search(pat, m)
        if mm:
            problems.append(f"{why}: {mm.group(0).strip()}")
    items = rs.parse_items(test_src, m)
    fns = [i for i in items if i["kind"] == "fn"]
    others = [i for i in items if i["kind"] not in ("fn", "use")]
    if others:
        problems.append("only `use` lines and one test fn are allowed, found: " + ", ".join(sorted({i["kind"] for i in others})))
    if len(fns) != 1:
        problems.append(f"need exactly one fn, found {len(fns)}")
        return None, problems
    fn = fns[0]
    attrs = [re.sub(r"\s+", "", a) for a in fn["attrs"]]
    if attrs != ["#[test]"]:
        problems.append(f"fn must carry exactly #[test], found {attrs}")
    if not re.match(r"fn\s+\w+\s*\(\s*\)\s*(->.*)?$", fn["header"].strip(), re.S) or fn["pub"]:
        problems.append("test fn must be a plain `fn name()`")
    for u in (i for i in items if i["kind"] == "use"):
        if "*" in u["header"] and "super::*" not in u["header"].replace(" ", ""):
            problems.append("glob import other than super::*")
    return fn["name"], problems


# ------------------------------------------------------------- source edits

def apply_diff(text, diff):
    """Apply a cargo-mutants style unified diff by content, not line number."""
    lines = text.split("\n")
    hunks = []
    cur = None
    for ln in diff.split("\n"):
        if ln.startswith("@@"):
            mm = re.match(r"@@ -(\d+)", ln)
            cur = {"start": int(mm.group(1)), "old": [], "new": []}
            hunks.append(cur)
        elif cur is not None and ln[:1] in (" ", "-", "+"):
            if ln[0] in " -":
                cur["old"].append(ln[1:])
            if ln[0] in " +":
                cur["new"].append(ln[1:])
    if not hunks:
        raise ValueError("diff has no hunks")
    for h in reversed(hunks):
        old, hits = h["old"], []
        for i in range(len(lines) - len(old) + 1):
            if lines[i:i + len(old)] == old:
                hits.append(i)
        if not hits:
            raise ValueError("mutant diff does not match the source (stale record?)")
        i = min(hits, key=lambda x: abs(x + 1 - h["start"]))
        lines[i:i + len(old)] = h["new"]
    return "\n".join(lines)


def locate_fn(text, line_in_file):
    """The innermost fn item that contains `line_in_file` (1-based), or None.
    This is the function that holds the mutant."""
    best = None
    for owner, it, in_test in rs.walk_functions(text):
        a, b = rs.line_of(text, it["start"]), rs.line_of(text, it["end"] - 1)
        if a <= line_in_file <= b and it["body"] and (best is None or it["start"] > best["start"]):
            best = it
    return best


def fn_is_const(item):
    return rs.const_fn_span(item["header"]) is not None


def insert_probe(text, line_in_file, name, demote_const=False):
    """Insert a probe print as the first statement of the fn that contains
    `line_in_file` (1-based). Returns new text.

    demote_const: first blank out the `const` keyword of that fn (same length,
    so no offset or line moves). Needed because printing is illegal in a
    const fn. The result only compiles if nothing uses the fn in a const
    context."""
    best = locate_fn(text, line_in_file)
    if best is None:
        raise ValueError("cannot find the function to probe")
    if demote_const:
        span = rs.const_fn_span(best["header"])
        if span:
            a = best["header_at"] + span[0]
            b = best["header_at"] + span[1]
            text = text[:a] + " " * (b - a) + text[b:]
    at = best["body"][0]
    return text[:at] + f'\n::std::eprintln!("{PROBE}");' + text[at:]


def insert_test(text, placement, test_src):
    """Return new text of the host file for an inline placement."""
    test_src = test_src.strip("\n")
    ind = "    "
    body = "\n".join((ind + l if l.strip() else l) for l in test_src.split("\n"))
    if placement.get("existing_module"):
        m = rs.mask(text)
        for it in rs.parse_items(text, m):
            if it["kind"] == "mod" and it["name"] == placement["module"] and it["body"]:
                at = it["body"][1]
                return text[:at].rstrip() + "\n\n" + body + "\n" + text[at:]
        raise ValueError("test module not found in file (stale record?)")
    uses = [l for l in test_src.split("\n") if l.strip().startswith("use ")]
    body_wo_use = "\n".join((ind + l if l.strip() else l) for l in test_src.split("\n") if not l.strip().startswith("use "))
    return (text.rstrip("\n") + f"\n\n#[cfg(test)]\nmod {placement['module']} {{\n{ind}use super::*;\n" +
            "".join(ind + u + "\n" for u in uses if u.replace(" ", "") != "usesuper::*;") + body_wo_use + "\n}\n")


def use_leaves(use_text):
    """Names a `use` item brings into scope (rough: good enough to avoid
    importing the same name twice)."""
    names = set()
    for m in re.finditer(r"(\w+)\s*(?:as\s+(\w+))?\s*[,};]", use_text):
        n = m.group(2) or m.group(1)
        if n not in ("self", "super", "crate"):
            names.add(n)
    if "*" in use_text:
        names.add("*" + use_text)
    return names


def tests_file_text(task, test_src):
    """Context imports first, minus any the model imports itself."""
    own = [l for l in test_src.split("\n") if l.strip().startswith("use ")]
    rest = "\n".join(l for l in test_src.split("\n") if not l.strip().startswith("use "))
    taken = set()
    for u in own:
        taken |= use_leaves(u)
    out = [u for u in task["context"].get("use_lines", []) if not (use_leaves(u) & taken)]
    out += own
    return "\n".join(out) + "\n\n" + rest.strip("\n") + "\n"


# ------------------------------------------------------------- running cargo

def run(cmd, cwd, env, timeout, prefix=None):
    full = (shlex.split(prefix) if prefix else []) + cmd
    t0 = time.time()
    p = subprocess.Popen(full, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        status = "exit"
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
        status = "timeout"
    return {"code": p.returncode, "out": out or "", "status": status, "secs": time.time() - t0}


def test_cmd(task, name_filter, extra=()):
    tgt = task["context"]["target"]
    cmd = ["cargo", "test", "--offline", "-j", "4", "-p", task["package"]]
    if tgt["kind"] == "lib":
        cmd += ["--lib"]
    elif tgt["kind"] == "bin":
        cmd += ["--bin", tgt["name"] or task["package"]]
    elif tgt["kind"] == "test":
        cmd += ["--test", tgt["name"]]
    cmd += [name_filter, "--", "--nocapture", *extra]
    return cmd


def classify_run(res, name):
    """Return one of: build_error, timeout, pass, fail, not_run."""
    out = res["out"]
    if res["status"] == "timeout":
        return "timeout"
    if re.search(r"error(\[E\d+\])?: could not compile|^error(\[E\d+\])?:", out, re.M) and not re.search(r"^test .* \.\.\. (ok|FAILED)", out, re.M):
        return "build_error"
    mine = [l for l in out.split("\n") if re.match(r"^test (\S+::)?" + re.escape(name) + r" \.\.\. ", l)]
    if len(mine) != 1:
        return "not_run" if not mine else "ambiguous"
    return "pass" if mine[0].endswith("ok") else "fail"


# ------------------------------------------------------------- main check

def accept(task, test_src, workdir, reps=5, timeout=300, run_prefix=None, scan_hook=None, target_dir=None):
    scan_hook = scan_hook or source_scan_hook
    v = {"accepted": False, "status": "rejected", "stage": None, "reach": None,
         "reasons": [], "checks": {}, "seconds": {}}
    t_start = time.time()

    def fail(stage, why):
        v["stage"] = stage
        v["reasons"].append(why)
        v["seconds"]["total"] = round(time.time() - t_start, 2)
        return v

    # a
    probs = scan_hook(test_src, task)
    v["checks"]["a_scan_hook"] = not probs
    if probs:
        return fail("a_scan_hook", "; ".join(probs))
    # f
    name, probs = static_check(test_src, task)
    v["checks"]["f_static"] = not probs
    if probs:
        return fail("f_static", "; ".join(probs))
    env = dict(os.environ, CARGO_NET_OFFLINE="true", CARGO_BUILD_JOBS="4", RUST_BACKTRACE="0", CARGO_TERM_COLOR="never")
    if target_dir:
        env["CARGO_TARGET_DIR"] = target_dir

    pl = task["context"]["placement"]
    host = os.path.join(workdir, pl["file"])
    host_orig = _read(host) if os.path.exists(host) else None
    if pl["kind"] == "inline":
        if host_orig is None:
            return fail("setup", "host file missing")
        if host_orig.find(task["function_source"].split("\n")[0]) < 0:
            return fail("setup", "task record is stale: function not found")
        if re.search(r"\bfn\s+" + re.escape(name) + r"\b", host_orig):
            return fail("f_static", f"test name {name} already exists in the file")
    created = []
    try:
        # b: build with the test in place on the real code
        if pl["kind"] == "inline":
            real_text = insert_test(host_orig, pl, test_src)
            _write(host, real_text)
        else:
            os.makedirs(os.path.dirname(host), exist_ok=True)
            _write(host, tests_file_text(task, test_src))
            created.append(host)
        r = run(test_cmd(task, name), workdir, env, timeout, run_prefix)
        v["seconds"]["build_and_first_run"] = round(r["secs"], 2)
        c = classify_run(r, name)
        v["checks"]["b_compiles"] = c not in ("build_error",)
        if c == "build_error":
            return fail("b_compiles", _tail(r["out"], "error"))
        if c in ("not_run", "ambiguous"):
            return fail("b_compiles", f"the test did not run exactly once ({c})")
        if c != "pass":
            v["checks"]["c_passes_real"] = False
            return fail("c_passes_real", f"first run on real code: {c}\n" + _tail(r["out"]))
        # c: more repetitions
        t0 = time.time()
        for i in range(2, reps + 1):
            r = run(test_cmd(task, name), workdir, env, timeout, run_prefix)
            if classify_run(r, name) != "pass":
                v["checks"]["c_passes_real"] = False
                return fail("c_passes_real", f"run {i} of {reps} on real code did not pass (flaky?)\n" + _tail(r["out"]))
        v["checks"]["c_passes_real"] = True
        v["seconds"]["reps"] = round(time.time() - t0, 2)
        # e: whole suite of the crate
        t0 = time.time()
        r = run(["cargo", "test", "--offline", "-j", "4", "-p", task["package"]], workdir, env, timeout, run_prefix)
        v["seconds"]["suite"] = round(time.time() - t0, 2)
        ok = r["status"] == "exit" and r["code"] == 0
        v["checks"]["e_suite_passes"] = ok
        if not ok:
            return fail("e_suite_passes", "existing suite fails with the new test added\n" + _tail(r["out"]))
        # d + g: the mutant, and a probe at the entry of the mutated function
        if pl["kind"] == "inline":
            msrc = host_orig
        else:
            mfile = os.path.join(workdir, task["file"])
            msrc = _read(mfile)
        mbase = apply_diff(msrc, task["mutant_diff"])
        holder = locate_fn(mbase, task["line"])
        if holder is None:
            raise ValueError("cannot find the function to probe")
        const_holder = fn_is_const(holder)

        def run_mutant(probe, demote):
            """Build and run the test on the mutant; the workdir is restored."""
            mtext = insert_probe(mbase, task["line"], name, demote_const=demote) if probe else mbase
            t0 = time.time()
            if pl["kind"] == "inline":
                _write(host, insert_test(mtext, pl, test_src))
                restore = (host, None)
            else:
                _write(mfile, mtext)
                restore = (mfile, msrc)
            try:
                res = run(test_cmd(task, name), workdir, env, timeout, run_prefix)
            finally:
                if restore[1] is not None:
                    _write(restore[0], restore[1])
                else:
                    _write(host, host_orig)
            return res, classify_run(res, name), round(time.time() - t0, 2)

        # Probe in the exact mutant, except in a const fn (E0015): there the
        # exact mutant runs without a probe and g is proven by a second build.
        r, c, secs = run_mutant(probe=not const_holder, demote=False)
        v["seconds"]["mutant_build_and_run"] = secs
        v["checks"]["d_fails_on_mutant"] = c == "fail"
        if c != "fail":
            return fail("d_fails_on_mutant", {"pass": "the test also passes on the mutant (does not kill it)",
                                              "build_error": "the mutant did not compile with the test (not a kill)",
                                              "timeout": "timeout on the mutant (not counted as a kill)"}.get(c, c))
        if not const_holder:
            hit = PROBE in r["out"]
            v["checks"]["g_goes_through_function"] = hit
            if not hit:
                return fail("g_goes_through_function", "the test failed on the mutant without ever entering the mutated function")
            v["reach"] = "probe"
        else:
            # Same mutant, but `const` removed from this one fn and the probe
            # added. If it compiles, no const context uses the fn, so `const`
            # changes nothing at run time and the probe shows the real reach.
            r, c, secs = run_mutant(probe=True, demote=True)
            v["seconds"]["probe_build_and_run"] = secs
            if c == "build_error":
                v["status"] = "not_checkable"
                v["stage"] = "g_reach_unprovable"
                v["checks"]["g_goes_through_function"] = None
                v["reasons"].append(
                    "the mutant is in a const fn that other const code needs, so the probe build does not compile "
                    "and reach cannot be proven. This is not a verdict on the test.\n" + _tail(r["out"], "error"))
                v["seconds"]["total"] = round(time.time() - t_start, 2)
                return v
            hit = c == "fail" and PROBE in r["out"]
            v["checks"]["g_goes_through_function"] = hit
            if not hit:
                why = ("the test failed on the mutant (const fn) without ever entering the mutated function"
                       if c == "fail" else f"the test did not fail in the probe build of the const fn mutant ({c})")
                return fail("g_goes_through_function", why)
            v["reach"] = "const_fn_demoted_probe"
        v["accepted"] = True
        v["status"] = "accepted"
        v["stage"] = "accepted"
        v["seconds"]["total"] = round(time.time() - t_start, 2)
        return v
    finally:
        if host_orig is not None and pl["kind"] == "inline":
            _write(host, host_orig)
        for p in created:
            if os.path.exists(p):
                os.remove(p)


def reach_preflight(task, workdir, timeout=300, run_prefix=None, target_dir=None):
    """Can reach (check g) be proven for this mutant at all? Needs no test.

    Returns {"const_fn": bool, "reach": "probe" | "const_fn_demoted_probe" |
    "unprovable"}. "unprovable" means: a mutant in a const fn that other const
    code needs. Every verdict on it would be status "not_checkable", so leave
    the mutant out of a run. The workdir is restored."""
    src = os.path.join(workdir, task["file"])
    orig = _read(src)
    mbase = apply_diff(orig, task["mutant_diff"])
    holder = locate_fn(mbase, task["line"])
    if holder is None:
        raise ValueError("cannot find the function to probe")
    if not fn_is_const(holder):
        return {"const_fn": False, "reach": "probe"}
    env = dict(os.environ, CARGO_NET_OFFLINE="true", CARGO_BUILD_JOBS="4", RUST_BACKTRACE="0", CARGO_TERM_COLOR="never")
    if target_dir:
        env["CARGO_TARGET_DIR"] = target_dir
    try:
        _write(src, insert_probe(mbase, task["line"], "preflight", demote_const=True))
        r = run(["cargo", "check", "--offline", "-j", "4", "-p", task["package"], "--all-targets"],
                workdir, env, timeout, run_prefix)
    finally:
        _write(src, orig)
    ok = r["status"] == "exit" and r["code"] == 0
    return {"const_fn": True, "reach": "const_fn_demoted_probe" if ok else "unprovable"}


def _tail(out, key=None, n=12):
    ls = out.strip().split("\n")
    if key:
        sel = [l for l in ls if key in l]
        if sel:
            ls = sel
    return "\n".join(ls[-n:])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True, help="task record JSON file (one record, or JSONL with --index)")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--test", default=None)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--run-prefix", default=None)
    ap.add_argument("--target-dir", default=None)
    ap.add_argument("--preflight", action="store_true",
                    help="no test needed (--test is ignored): print how reach can be proven for this mutant")
    a = ap.parse_args(argv)
    txt = _read(a.task)
    try:
        task = json.loads(txt)
    except json.JSONDecodeError:
        task = [json.loads(l) for l in txt.split("\n") if l.strip()][a.index]
    if a.preflight:
        print(json.dumps(reach_preflight(task, a.workdir, a.timeout, a.run_prefix, a.target_dir), indent=1))
        return 0
    if not a.test:
        ap.error("--test is required unless --preflight is given")
    v = accept(task, _read(a.test), a.workdir, a.reps, a.timeout, a.run_prefix, target_dir=a.target_dir)
    print(json.dumps(v, indent=1))
    return 0 if v["accepted"] else (3 if v["status"] == "not_checkable" else 1)


if __name__ == "__main__":
    sys.exit(main())
