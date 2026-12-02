"""The lab experiments. Each one measures the engine. None grades model code.

Rules every arm follows:
  * a flag is used only if the build's --help lists it;
  * an arm never raises: it records ok, exit_code, error and moves on;
  * an out-of-memory kill is recorded as oom=true, not as an error.
"""
import contextlib
import json
import os
import socket
import sys
import threading
import time
import traceback
import urllib.error

import lab_common as C
import lab_parsers as P

SKIP = {"skipped": "flag not in this build"}

# Flags the lead asked about. Probe records whether each one exists.
FLAGS_OF_INTEREST = {
    "llama-cli": ["--load-mode", "-lm", "--no-mmap", "--mmap", "--mlock", "--cache-ram",
                  "--ctx-checkpoints", "--swa-checkpoints", "-fit", "--fit", "-ctk", "-ctv",
                  "-np", "--flash-attn", "--perf", "--log-file", "--reasoning",
                  "--single-turn", "--simple-io", "--no-display-prompt", "-sysf",
                  "--ctx-size", "--threads-batch", "--no-warmup"],
    "llama-server": ["--load-mode", "--cache-ram", "--ctx-checkpoints", "-fit", "-ctk",
                     "-ctv", "-np", "--cache-prompt", "--no-webui", "--host", "--port",
                     "--reasoning", "--kv-unified", "--cont-batching", "--slots",
                     "--metrics"],
    "llama-bench": ["-t", "-p", "-n", "-r", "-o", "-ngl", "--load-mode", "--no-warmup",
                    "-ctk", "-ctv", "-fa"],
    "llama-batched-bench": ["-npp", "-ntg", "-npl", "-c", "-t", "-ngl", "--output-format",
                            "--kv-unified"],
}

BINARIES = ["llama-cli", "llama-server", "llama-bench", "llama-batched-bench"]


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def rel(cmd):
    """Command list with paths inside the working directory shortened."""
    cwd = os.getcwd()
    out = []
    for c in cmd:
        if isinstance(c, str) and os.path.isabs(c) and c.startswith(cwd + os.sep):
            c = os.path.relpath(c)
        out.append(c)
    return out


# ---------------------------------------------------------------- pure planning

def gate(flags, items):
    """Turn (aliases, values) items into an argv list.

    Returns (argv, missing). An item whose flag is absent is skipped and its
    first alias is listed in `missing`.
    """
    argv, missing = [], []
    for aliases, values in items:
        flag = P.pick_flag(flags, *aliases)
        if flag is None:
            missing.append(aliases[0])
        else:
            argv.append(flag)
            argv.extend(str(v) for v in values)
    return argv, missing


def memory_arm_specs(flags, help_text):
    """The memory arms for one build.

    Each spec: {"name", "items", "ctx"} or {"name", "skipped"} or
    {"name", "same_as"}. `items` are (aliases, values) pairs added to the base.
    """
    specs = [{"name": "default", "items": [], "ctx": 2048}]

    lm = P.pick_flag(flags, "--load-mode", "-lm")
    if lm:
        modes = [m for m in P.parse_help_choices(help_text, lm) if m != "auto"]
        if not modes:
            modes = ["none", "mmap", "mlock"]
        for m in modes:
            specs.append({"name": "load_mode_" + m, "items": [((lm,), [m])], "ctx": 2048})
    else:
        legacy = False
        if "--no-mmap" in flags:
            specs.append({"name": "load_no_mmap", "items": [(("--no-mmap",), [])], "ctx": 2048})
            legacy = True
        if "--mlock" in flags:
            specs.append({"name": "load_mlock", "items": [(("--mlock",), [])], "ctx": 2048})
            legacy = True
        if not legacy:
            specs.append({"name": "load_mode", **SKIP})

    def one(name, aliases, values, ctx=2048):
        if P.pick_flag(flags, *aliases):
            specs.append({"name": name, "items": [(aliases, values)], "ctx": ctx})
        else:
            specs.append({"name": name, **SKIP})

    one("cache_ram_0", ("--cache-ram", "-cram"), [0])
    one("ctx_checkpoints_0", ("--ctx-checkpoints", "--swa-checkpoints", "-ctxcp"), [0])
    specs.append({"name": "ctx_2048", "same_as": "default"})
    specs.append({"name": "ctx_4096", "items": [], "ctx": 4096})
    specs.append({"name": "ctx_8192", "items": [], "ctx": 8192})
    one("fit_off", ("-fit", "--fit"), ["off"])
    if P.pick_flag(flags, "-ctk", "--cache-type-k") and P.pick_flag(flags, "-ctv", "--cache-type-v"):
        specs.append({"name": "kv_q8_0", "ctx": 2048, "items": [
            (("-ctk", "--cache-type-k"), ["q8_0"]), (("-ctv", "--cache-type-v"), ["q8_0"])]})
    else:
        specs.append({"name": "kv_q8_0", **SKIP})
    return specs


def bigmodel_arm_specs(specs):
    """Arms (a) default and (b) load modes only."""
    return [s for s in specs if s["name"] == "default" or s["name"].startswith("load_")]


def compare_runs(runs):
    """Determinism summary. `runs` is {label: completion text}."""
    out = {"sha256": {k: P.sha256_text(v) for k, v in runs.items()},
           "length": {k: len(v) for k, v in runs.items()}}
    pairs = {}

    def pair(a, b):
        if a in runs and b in runs:
            off = P.first_diff_offset(runs[a], runs[b])
            pairs["%s_vs_%s" % (a, b)] = {"identical": off is None, "first_diff_offset": off}

    pair("t4_run1", "t4_run2")
    pair("t1_run1", "t1_run2")
    pair("t4_run1", "t1_run1")
    out["pairs"] = pairs
    return out


# ---------------------------------------------------------------- the lab

class Lab:
    def __init__(self, a):
        self.a = a
        self.out = a.out
        self.bindir = os.path.abspath(a.bin_dir)
        self.model_path = a.model_path
        self.model_id = a.model_id
        self.threads = a.threads or os.cpu_count() or 4
        self.n_predict = a.n_predict
        self.prompt_file = a.prompt_file
        self.system_file = a.system_file
        self.arm_timeout = a.arm_timeout
        self.env = dict(os.environ)
        self.env["LD_LIBRARY_PATH"] = self.bindir + (
            ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
        self.helps = {}
        self.flags = {}
        self.meta = {}

    # -- paths and helps
    def exe(self, name):
        return os.path.join(self.bindir, name)

    def have(self, name):
        p = self.exe(name)
        return os.path.isfile(p) and os.access(p, os.X_OK)

    def rawdir(self, experiment):
        d = os.path.join(self.out, "raw", experiment)
        os.makedirs(d, exist_ok=True)
        return d

    def load_help(self, name):
        if name in self.helps:
            return self.helps[name]
        text = ""
        if self.have(name):
            rc, raw = self._run_help(name)
            text = P.clean_help(raw)
        self.helps[name] = text
        self.flags[name] = P.parse_help_flags(text)
        return text

    def _run_help(self, name):
        import subprocess
        try:
            r = subprocess.run([self.exe(name), "--help"], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, env=self.env, timeout=60,
                               text=True, errors="replace", stdin=subprocess.DEVNULL)
            return r.returncode, r.stdout
        except Exception as e:  # noqa: BLE001
            return 1, "error: %s" % e

    def build_info(self):
        if not self.have("llama-cli"):
            return {}
        try:
            import subprocess
            r = subprocess.run([self.exe("llama-cli"), "--version"], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, env=self.env, timeout=60,
                               text=True, errors="replace", stdin=subprocess.DEVNULL)
            info = P.parse_build(r.stdout)
            info["text"] = " ".join(l for l in r.stdout.splitlines()
                                    if not l.startswith("load_backend:"))[:300]
            return info
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)}

    # -- argv builders
    def cli_cmd(self, extra_items=(), ctx=2048, n=None, threads=None, log_file=None):
        """Build a llama-cli command. Returns (cmd, dropped, missing_extra)."""
        self.load_help("llama-cli")
        fl = self.flags["llama-cli"]
        n = self.n_predict if n is None else n
        threads = self.threads if threads is None else threads
        base = [
            (("-ngl", "--gpu-layers", "--n-gpu-layers"), [0]),
            (("-t", "--threads"), [threads]),
            (("-c", "--ctx-size"), [ctx]),
            (("-n", "--predict", "--n-predict"), [n]),
            (("--temp",), [0]),
            (("--seed", "-s"), [1]),
            (("--perf",), []),
            (("-lv", "--log-verbosity", "--verbosity"), [3]),
            (("--reasoning", "-rea"), ["off"]),
            (("--single-turn", "-st"), []),
            (("--simple-io",), []),
            (("--no-display-prompt",), []),
            (("-sysf", "--system-prompt-file"), [self.system_file]),
        ]
        if log_file:
            base.append((("--log-file",), [log_file]))
        argv, dropped = gate(fl, base)
        extra, missing = gate(fl, list(extra_items))
        cmd = [self.exe("llama-cli"), "-m", self.model_path] + argv + extra
        cmd += ["-f", self.prompt_file]
        return cmd, dropped, missing

    def run_cli_arm(self, experiment, name, extra_items=(), ctx=2048, n=None, threads=None):
        """One generation under the sampler. Returns the arm dict."""
        if not self.have("llama-cli"):
            return {"name": name, "ok": False, "exit_code": None, "error": "llama-cli missing"}
        d = self.rawdir(experiment)
        log = os.path.join(d, name + ".llama.log")
        cmd, dropped, missing = self.cli_cmd(extra_items, ctx, n, threads, log_file=log)
        if missing:
            return {"name": name, **SKIP, "missing": missing}
        res = C.run_sampled(cmd, d, name, env=self.env, timeout=self.arm_timeout)
        arm = {"name": name, "ok": res["ok"], "exit_code": res["exit_code"],
               "signal": res.get("signal"), "oom": res["oom"],
               "timed_out": res["timed_out"], "error": res["error"],
               "wall_s": res.get("wall_s"), "peak_kb": res.get("peak_kb", {}),
               "peak_samples": res.get("samples", 0), "time_v": res.get("time_v", {}),
               "ctx_requested": ctx, "dropped_flags": dropped, "cmd": rel(cmd)}
        stdout = C.read_text(res.get("stdout_path", "")) if res.get("stdout_path") else ""
        stderr = C.read_text(res.get("stderr_path", "")) if res.get("stderr_path") else ""
        logtxt = C.read_text(log)
        arm["n_ctx"] = P.parse_n_ctx(stderr + "\n" + logtxt)
        arm.update(P.parse_cli_perf(stdout, stderr + "\n" + logtxt))
        arm["_stdout"] = stdout  # callers pop this before writing
        return arm

    # -- server
    @contextlib.contextmanager
    def server(self, experiment, tag, extra_items=(), ctx=2048, parallel=1):
        """Start llama-server on 127.0.0.1 and always kill it on exit."""
        self.load_help("llama-server")
        fl = self.flags["llama-server"]
        d = self.rawdir(experiment)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        base = [
            (("--host",), ["127.0.0.1"]),
            (("--port",), [port]),
            (("-ngl", "--gpu-layers", "--n-gpu-layers"), [0]),
            (("-t", "--threads"), [self.threads]),
            (("-c", "--ctx-size"), [ctx]),
            (("-np", "--parallel"), [parallel]),
            (("--no-webui", "--no-ui"), []),
            (("--reasoning", "-rea"), ["off"]),
            (("--perf",), []),
        ]
        argv, dropped = gate(fl, base)
        extra, missing = gate(fl, list(extra_items))
        info = {"port": port, "dropped_flags": dropped, "missing": missing}
        if "--host" in dropped or "--port" in dropped:
            info["error"] = "server flags --host/--port missing: refusing to start"
            yield None, None, info
            return
        cmd = [self.exe("llama-server"), "-m", self.model_path] + argv + extra
        info["cmd"] = rel(cmd)
        sp = None
        try:
            sp = C.SampledProcess(cmd, os.path.join(d, tag + ".stdout.txt"),
                                  os.path.join(d, tag + ".stderr.txt"), env=self.env)
            base_url = "http://127.0.0.1:%d" % port
            ok, secs, err = C.wait_healthy(base_url, sp.proc, timeout=max(self.arm_timeout, 900))
            info.update({"ready": ok, "load_s": round(secs, 2), "error": err})
            info["n_ctx"] = P.parse_n_ctx(C.read_text(os.path.join(d, tag + ".stderr.txt")))
            yield (sp if ok else None), base_url, info
        finally:
            C.stop_process(sp)

    def build_prompt(self, base_url, system_text, user_text):
        """Chat-template the prompt through the server. Falls back to plain text."""
        try:
            r = C.http_json(base_url + "/apply-template", {"messages": [
                {"role": "system", "content": system_text},
                {"role": "user", "content": user_text}]}, timeout=60)
            if isinstance(r.get("prompt"), str) and r["prompt"]:
                return r["prompt"], "apply-template"
        except (urllib.error.URLError, OSError, ValueError):
            pass
        return system_text + "\n\n" + user_text + "\n", "plain-fallback"

    def completion(self, base_url, prompt, n, cache_prompt=True, timeout=1200):
        """POST /completion. Returns (summary dict, wall seconds, error)."""
        t0 = time.monotonic()
        try:
            r = C.http_json(base_url + "/completion", {
                "prompt": prompt, "n_predict": n, "temperature": 0, "seed": 1,
                "cache_prompt": cache_prompt}, timeout=timeout)
            return P.summarize_completion(r), time.monotonic() - t0, None
        except Exception as e:  # noqa: BLE001
            return None, time.monotonic() - t0, "%s: %s" % (type(e).__name__, e)

    # -- model facts
    def gguf_facts(self):
        files = []
        if self.model_path and os.path.exists(self.model_path):
            d = os.path.dirname(self.model_path)
            for part in P.split_parts(os.path.basename(self.model_path)):
                p = os.path.join(d, part)
                if os.path.exists(p):
                    files.append({"name": part, "size_bytes": os.path.getsize(p),
                                  "sha256": C.sha256_file(p)})
        return {"files": files,
                "size_bytes": sum(f["size_bytes"] for f in files) if files else None,
                "sha256": files[0]["sha256"] if files else None}

    def make_meta(self, experiment):
        m = dict(self.meta)
        m["experiment"] = experiment
        m["finished_at"] = now()
        return m


def wrap_arm(fn, *args, **kw):
    """Run one arm. A bug in the harness becomes an error field, not a crash."""
    try:
        return fn(*args, **kw)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "exit_code": None, "oom": False,
                "error": "harness error: %s: %s" % (type(e).__name__, e),
                "traceback": traceback.format_exc()[-1500:]}


def public(arm):
    """Arm dict without private keys."""
    return {k: v for k, v in arm.items() if not k.startswith("_")}


# ---------------------------------------------------------------- experiments

def exp_probe(lab):
    d = lab.rawdir("probe")
    res = {"commands": {}, "ok": True}

    def grab(name, cmd):
        rc, txt = C.sh(cmd)
        with open(os.path.join(d, name + ".txt"), "w", encoding="utf-8") as fh:
            fh.write(txt)
        res["commands"][name] = {"rc": rc, "bytes": len(txt)}
        return txt

    lscpu = grab("lscpu", "lscpu")
    res["lscpu"] = P.parse_lscpu(lscpu)
    res["cpu_flags"] = P.parse_cpu_flags(lscpu)
    res["nproc"] = grab("nproc", "nproc").strip()
    grab("free-m", "free -m")
    grab("df-hT", "df -hT")
    grab("lsblk", "lsblk")
    grab("swapon", "swapon --show")
    grab("meminfo", "cat /proc/meminfo")
    grab("cgroup-memory", "cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory.high 2>&1")
    grab("overcommit", "cat /proc/sys/vm/overcommit_memory")
    grab("os-release", "cat /etc/os-release")
    res["image"] = {k: os.environ.get(k, "") for k in ("ImageOS", "ImageVersion", "RUNNER_OS",
                                                       "RUNNER_ARCH", "RUNNER_NAME")}
    res["rustc"] = grab("rustc", "rustc --version").strip()
    res["docker"] = grab("docker", "docker --version").strip()
    res["python"] = sys.version.split()[0]
    res["has_time_bin"] = os.access(C.TIME_BIN, os.X_OK)
    bins, libs = [], 0
    if os.path.isdir(lab.bindir):
        for n in sorted(os.listdir(lab.bindir)):
            if ".so" in n:
                libs += 1
            else:
                bins.append(n)
    res["llama_tarball"] = {"binaries": bins, "shared_libs": libs}
    res["helps"] = {}
    for b in BINARIES:
        text = lab.load_help(b)
        if text:
            with open(os.path.join(d, "help-%s.txt" % b), "w", encoding="utf-8") as fh:
                fh.write(text)
        fl = lab.flags[b]
        res["helps"][b] = {
            "present": lab.have(b), "help_lines": len(text.splitlines()),
            "flag_count": len(fl),
            "flags_of_interest": {f: (f in fl) for f in FLAGS_OF_INTEREST.get(b, [])},
        }
        with open(os.path.join(d, "flags-%s.json" % b), "w", encoding="utf-8") as fh:
            json.dump(sorted(fl), fh)
    res["load_mode_choices"] = {
        b: P.parse_help_choices(lab.helps.get(b, ""), "--load-mode")
        for b in BINARIES if lab.helps.get(b)}
    return res


def exp_threads(lab):
    res = {"protocol": {"p": 512, "n": 128, "r": 2, "threads": [1, 2, 3, 4]}, "arms": {}}
    if not lab.have("llama-bench"):
        res["error"] = "llama-bench missing"
        return res
    lab.load_help("llama-bench")
    fl = lab.flags["llama-bench"]
    d = lab.rawdir("threads")
    table = {}
    for t in res["protocol"]["threads"]:
        name = "t%d" % t

        def arm(t=t, name=name):
            items = [(("-p", "--n-prompt"), [512]), (("-n", "--n-gen"), [128]),
                     (("-r", "--repetitions"), [2]), (("-o", "--output"), ["json"]),
                     (("-t", "--threads"), [t]), (("-ngl", "--n-gpu-layers"), [0])]
            argv, missing = gate(fl, items)
            if any(m in ("-p", "-n", "-r", "-o", "-t") for m in missing):
                return {"name": name, "threads": t, **SKIP, "missing": missing}
            cmd = [lab.exe("llama-bench"), "-m", lab.model_path] + argv
            r = C.run_sampled(cmd, d, name, env=lab.env, timeout=lab.arm_timeout)
            a = {"name": name, "threads": t, "ok": r["ok"], "exit_code": r["exit_code"],
                 "signal": r.get("signal"), "oom": r["oom"], "timed_out": r["timed_out"],
                 "error": r["error"], "wall_s": r.get("wall_s"),
                 "peak_kb": r.get("peak_kb", {}), "cmd": rel(cmd)}
            if r["ok"]:
                try:
                    rows = P.parse_bench_json(C.read_text(r["stdout_path"]))
                    summ = P.summarize_bench(rows).get(t, {})
                    a.update({"pp_tps": summ.get("pp_tps"), "pp_std": summ.get("pp_std"),
                              "tg_tps": summ.get("tg_tps"), "tg_std": summ.get("tg_std")})
                    a["rows"] = rows
                except ValueError as e:
                    a["ok"] = False
                    a["error"] = "could not parse llama-bench JSON: %s" % e
            return a

        a = wrap_arm(arm)
        res["arms"][name] = a
        table[str(t)] = {"pp_tps": a.get("pp_tps"), "tg_tps": a.get("tg_tps")}
    res["table"] = table
    return res


def read_prompt(lab):
    return C.read_text(lab.prompt_file)


def exp_determinism(lab):
    res = {"protocol": {"n": 256, "runs": {"t4_run1": 4, "t4_run2": 4,
                                           "t1_run1": 1, "t1_run2": 1}}, "arms": {}}
    prompt = read_prompt(lab)
    texts = {}
    for label, threads in (("t4_run1", 4), ("t4_run2", 4), ("t1_run1", 1), ("t1_run2", 1)):
        a = wrap_arm(lab.run_cli_arm, "determinism", label, (), 2048, 256, threads)
        stdout = a.pop("_stdout", "") if isinstance(a, dict) else ""
        if a.get("ok") or stdout:
            text, how = P.extract_completion(stdout, prompt)
            a["completion_extract"] = how
            a["completion_chars"] = len(text)
            a["completion_sha256"] = P.sha256_text(text)
            texts[label] = text
            with open(os.path.join(lab.rawdir("determinism"), label + ".completion.txt"),
                      "w", encoding="utf-8") as fh:
                fh.write(text)
        res["arms"][label] = public(a)
    res["comparison"] = compare_runs(texts)
    res["note"] = ("t4 vs t1 may differ legitimately: float sums run in a different order "
                   "with a different thread count. Same thread count should match.")
    return res


def exp_memory(lab, only=None):
    res = {"protocol": {"n": lab.n_predict, "base_ctx": 2048,
                        "peak_fields": list(P.MEM_FIELDS)}, "arms": {}}
    if not lab.have("llama-cli"):
        res["error"] = "llama-cli missing"
        return res
    lab.load_help("llama-cli")
    specs = memory_arm_specs(lab.flags["llama-cli"], lab.helps["llama-cli"])
    if only:
        specs = only(specs)
    for s in specs:
        name = s["name"]
        if "skipped" in s:
            res["arms"][name] = {"name": name, "skipped": s["skipped"]}
            continue
        if "same_as" in s:
            src = res["arms"].get(s["same_as"])
            res["arms"][name] = {"name": name, "same_as": s["same_as"],
                                 "note": "context 2048 is the default, not run twice",
                                 "result": src}
            continue
        a = wrap_arm(lab.run_cli_arm, "memory", name, s["items"], s["ctx"])
        a.pop("_stdout", None)
        res["arms"][name] = public(a)
    return res


def exp_batched(lab):
    res = {"protocol": {"npp": 512, "ntg": 128, "npl": [1, 2, 4], "ctx": 8192}, "levels": {}}
    if lab.have("llama-batched-bench"):
        res["method"] = "llama-batched-bench"
        lab.load_help("llama-batched-bench")
        fl = lab.flags["llama-batched-bench"]
        d = lab.rawdir("batched")
        for pl in (1, 2, 4):
            name = "pl%d" % pl

            def arm(pl=pl, name=name):
                items = [(("-c", "--ctx-size"), [8192]), (("-npp",), [512]),
                         (("-ntg",), [128]), (("-npl",), [pl]),
                         (("-t", "--threads"), [lab.threads]),
                         (("-ngl", "--gpu-layers", "--n-gpu-layers"), [0]),
                         (("--output-format",), ["jsonl"])]
                argv, missing = gate(fl, items)
                if any(m in ("-npp", "-ntg", "-npl", "-c") for m in missing):
                    return {"name": name, **SKIP, "missing": missing}
                cmd = [lab.exe("llama-batched-bench"), "-m", lab.model_path] + argv
                r = C.run_sampled(cmd, d, name, env=lab.env, timeout=lab.arm_timeout)
                a = {"name": name, "parallel": pl, "ok": r["ok"], "exit_code": r["exit_code"],
                     "signal": r.get("signal"), "oom": r["oom"], "timed_out": r["timed_out"],
                     "error": r["error"], "wall_s": r.get("wall_s"),
                     "peak_kb": r.get("peak_kb", {}), "time_v": r.get("time_v", {}),
                     "cmd": rel(cmd)}
                if r["ok"]:
                    rows = P.parse_batched(C.read_text(r["stdout_path"]))
                    summ = P.summarize_batched(rows).get(str(pl))
                    if summ:
                        a.update(summ)
                    else:
                        a["ok"] = False
                        a["error"] = "no result row in llama-batched-bench output"
                return a

            res["levels"][str(pl)] = wrap_arm(arm)
        return res

    res["method"] = "llama-server -np 4"
    sysf = C.read_text(lab.system_file)
    user = read_prompt(lab)
    try:
        with lab.server("batched", "server", ctx=8192, parallel=4) as (sp, url, info):
            res["server"] = info
            if sp is None:
                res["error"] = info.get("error") or "server did not start"
                return res
            prompt, how = lab.build_prompt(url, sysf, user)
            res["prompt_method"] = how
            lab.completion(url, prompt, 8, cache_prompt=False, timeout=lab.arm_timeout)  # warm-up
            sp.take_window()
            for k in (1, 2, 4):
                results, errs = [None] * k, [None] * k

                def work(i, results=results, errs=errs):
                    results[i], _, errs[i] = lab.completion(
                        url, prompt, 128, cache_prompt=False, timeout=lab.arm_timeout)

                threads = [threading.Thread(target=work, args=(i,)) for i in range(k)]
                t0 = time.monotonic()
                for t in threads:
                    t.start()
                for t in threads:
                    t.join()
                wall = time.monotonic() - t0
                good = [r for r in results if r]
                gen = sum((r.get("predicted_n") or 0) for r in good)
                res["levels"][str(k)] = {
                    "parallel": k, "ok": len(good) == k and all(e is None for e in errs),
                    "error": next((e for e in errs if e), None), "oom": False,
                    "wall_s": round(wall, 3), "generated_tokens": gen,
                    "total_gen_tps": round(gen / wall, 3) if wall > 0 else None,
                    "per_request_gen_tps": [r.get("gen_tps") for r in good],
                    "stop_types": [r.get("stop_type") for r in good],
                    "peak_kb": sp.take_window(),
                }
            res["server_peak_kb"] = sp.peaks
            if sp.proc.poll() is not None:
                res["server_exit_code"] = sp.proc.returncode
                res["oom"] = P.is_oom(sp.proc.returncode, -sp.proc.returncode
                                      if sp.proc.returncode < 0 else None)
    except Exception as e:  # noqa: BLE001
        res["error"] = "harness error: %s: %s" % (type(e).__name__, e)
    return res


def task_prompt_files(root="tasks/rung2/prompts", count=3):
    names = sorted(n for n in os.listdir(root) if n.endswith(".txt")) if os.path.isdir(root) else []
    return [os.path.join(root, n) for n in names[:count]]


def exp_server(lab):
    res = {"protocol": {"n": 128, "order": "A B C A B C", "cache_prompt": True,
                        "system": lab.system_file}, "cold_cli": {}, "server": {}}
    files = lab.a.task_prompts or task_prompt_files()
    if len(files) < 1:
        res["error"] = "no task prompts found"
        return res
    seq = [files[i % len(files)] for i in range(2 * len(files))]
    res["protocol"]["prompts"] = [os.path.basename(f) for f in seq]
    sysf = C.read_text(lab.system_file)

    # cold llama-cli, one process per prompt
    cold, total = [], 0.0
    saved = lab.prompt_file
    try:
        for i, f in enumerate(seq):
            lab.prompt_file = f
            a = wrap_arm(lab.run_cli_arm, "server", "cold%d" % i, (), 2048, 128)
            a.pop("_stdout", None)
            a = public(a)
            a["prompt"] = os.path.basename(f)
            a["prompt_tokens_evaluated"] = a.get("prompt_tokens")
            if a.get("gen_tokens") is not None:
                a["stopped_limit"] = a["gen_tokens"] >= 128
            total += a.get("wall_s") or 0
            cold.append(a)
    finally:
        lab.prompt_file = saved
    res["cold_cli"] = {"requests": cold, "total_wall_s": round(total, 3),
                       "peak_kb": max_peaks([c.get("peak_kb", {}) for c in cold])}

    # one persistent server
    try:
        with lab.server("server", "server", ctx=2048, parallel=1) as (sp, url, info):
            res["server"]["info"] = info
            if sp is None:
                res["server"]["error"] = info.get("error") or "server did not start"
                return res
            reqs, total = [], 0.0
            for f in seq:
                user = C.read_text(f)
                prompt, how = lab.build_prompt(url, sysf, user)
                s, wall, err = lab.completion(url, prompt, 128, cache_prompt=True,
                                              timeout=lab.arm_timeout)
                r = {"prompt": os.path.basename(f), "prompt_method": how,
                     "wall_s": round(wall, 3), "error": err, "ok": err is None}
                if s:
                    r.update(s)
                total += wall
                reqs.append(r)
            res["server"].update({
                "requests": reqs, "total_wall_s": round(total, 3),
                "load_s": info.get("load_s"),
                "total_wall_incl_load_s": round(total + (info.get("load_s") or 0), 3),
                "peak_kb": sp.peaks})
    except Exception as e:  # noqa: BLE001
        res["server"]["error"] = "harness error: %s: %s" % (type(e).__name__, e)
    return res


def max_peaks(list_of_peaks):
    out = {}
    for p in list_of_peaks:
        for k, v in (p or {}).items():
            if v > out.get(k, -1):
                out[k] = v
    return out


def exp_bigmodel(lab):
    res = {"protocol": {"arms": "memory default + load modes, then llama-bench p512 n64 r1"}}
    res["memory"] = exp_memory(lab, only=bigmodel_arm_specs)
    res["bench"] = {}
    if not lab.have("llama-bench"):
        res["bench"] = {"ok": False, "error": "llama-bench missing"}
        return res
    lab.load_help("llama-bench")
    fl = lab.flags["llama-bench"]

    def arm():
        items = [(("-p", "--n-prompt"), [512]), (("-n", "--n-gen"), [64]),
                 (("-r", "--repetitions"), [1]), (("-o", "--output"), ["json"]),
                 (("-t", "--threads"), [lab.threads]), (("-ngl", "--n-gpu-layers"), [0])]
        argv, missing = gate(fl, items)
        if any(m in ("-p", "-n", "-r", "-o") for m in missing):
            return {"name": "bench", **SKIP, "missing": missing}
        cmd = [lab.exe("llama-bench"), "-m", lab.model_path] + argv
        d = lab.rawdir("bigmodel")
        r = C.run_sampled(cmd, d, "bench", env=lab.env, timeout=lab.arm_timeout)
        a = {"name": "bench", "ok": r["ok"], "exit_code": r["exit_code"], "oom": r["oom"],
             "signal": r.get("signal"), "timed_out": r["timed_out"], "error": r["error"],
             "wall_s": r.get("wall_s"), "peak_kb": r.get("peak_kb", {}), "cmd": rel(cmd)}
        if r["ok"]:
            try:
                rows = P.parse_bench_json(C.read_text(r["stdout_path"]))
                summ = P.summarize_bench(rows)
                one = next(iter(summ.values()), {})
                a.update({"pp_tps": one.get("pp_tps"), "tg_tps": one.get("tg_tps"), "rows": rows})
            except ValueError as e:
                a["ok"] = False
                a["error"] = "could not parse llama-bench JSON: %s" % e
        return a

    res["bench"] = wrap_arm(arm)
    arms = [a for a in res["memory"].get("arms", {}).values() if isinstance(a, dict)]
    res["loaded"] = any(a.get("ok") for a in arms) or bool(res["bench"].get("ok"))
    res["any_oom"] = any(a.get("oom") for a in arms) or bool(res["bench"].get("oom"))
    return res


EXPERIMENTS = {
    "probe": exp_probe,
    "threads": exp_threads,
    "determinism": exp_determinism,
    "memory": exp_memory,
    "batched": exp_batched,
    "server": exp_server,
    "bigmodel": exp_bigmodel,
}

ALL_LIGHT = ["probe", "threads", "determinism", "memory"]


def expand(experiment):
    return list(ALL_LIGHT) if experiment == "all-light" else [experiment]
