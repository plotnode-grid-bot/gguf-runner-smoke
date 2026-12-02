"""Process, machine and HTTP helpers for the lab. Standard library only."""
import hashlib
import json
import os
import shutil
import signal as _signal
import subprocess
import threading
import time
import urllib.error
import urllib.request

import lab_parsers as P

TIME_BIN = os.environ.get("LAB_TIME_BIN", "/usr/bin/time")


def read_text(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return default


def write_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=False)
        fh.write("\n")


def sh(cmd, timeout=60):
    """Run a short command, return (rc, combined text). Never raises."""
    try:
        r = subprocess.run(cmd, shell=isinstance(cmd, str), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=timeout,
                           text=True, errors="replace", stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout
    except FileNotFoundError as e:
        return 127, "not found: %s" % e
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    except Exception as e:  # noqa: BLE001 - a probe must not crash the lab
        return 1, "error: %s" % e


def sha256_file(path, block=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(block)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- processes

def process_tree(root_pid):
    """root_pid plus all descendants, from /proc/*/stat."""
    parents = {}
    try:
        names = os.listdir("/proc")
    except OSError:
        return [root_pid]
    for n in names:
        if not n.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % n, "rb") as fh:
                data = fh.read().decode("utf-8", "replace")
            after = data[data.rfind(")") + 2:].split()
            parents[int(n)] = int(after[1])
        except (OSError, ValueError, IndexError):
            continue
    found = [root_pid]
    todo = [root_pid]
    while todo:
        cur = todo.pop()
        for pid, ppid in parents.items():
            if ppid == cur and pid not in found:
                found.append(pid)
                todo.append(pid)
    return found


def sample_tree(root_pid):
    """Per-field maximum over the process tree, in kB."""
    best = {}
    for pid in process_tree(root_pid):
        fields = P.parse_proc_status(read_text("/proc/%d/status" % pid))
        for k, v in fields.items():
            if v > best.get(k, -1):
                best[k] = v
    return best


class SampledProcess:
    """Starts a process and samples its memory every `interval` seconds.

    stdout and stderr go to files, so a chatty process cannot block.
    `peaks` is the whole-life maximum. `take_window()` returns the maximum
    since the last call and clears that window.
    """

    def __init__(self, cmd, stdout_path, stderr_path, env=None, cwd=None,
                 interval=0.25, use_time=False, time_path=None):
        self.interval = interval
        self.cmd = list(cmd)
        self.time_path = time_path
        if use_time and time_path and os.access(TIME_BIN, os.X_OK):
            self.cmd = [TIME_BIN, "-v", "-o", time_path] + self.cmd
        self.total = P.PeakTracker()
        self.window = P.PeakTracker()
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._out = open(stdout_path, "wb")
        self._err = open(stderr_path, "wb")
        self.t0 = time.monotonic()
        try:
            self.proc = subprocess.Popen(
                self.cmd, stdin=subprocess.DEVNULL, stdout=self._out, stderr=self._err,
                env=env, cwd=cwd, start_new_session=True)
        except Exception:
            self._out.close()
            self._err.close()
            raise
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self):
        while True:
            if self.proc.poll() is None:
                fields = sample_tree(self.proc.pid)
                with self._lock:
                    self.total.update(fields)
                    self.window.update(fields)
            if self._stop.wait(self.interval) or self.proc.poll() is not None:
                break

    @property
    def peaks(self):
        with self._lock:
            return self.total.snapshot()

    def take_window(self):
        with self._lock:
            snap = self.window.snapshot()
            self.window.reset()
        return snap

    def wait(self, timeout=None):
        """Returns (returncode, timed_out)."""
        try:
            rc = self.proc.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            self.kill()
            rc = self.proc.wait()
            timed_out = True
        self.close()
        return rc, timed_out

    def kill(self):
        try:
            os.killpg(self.proc.pid, _signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass

    def close(self):
        self._stop.set()
        self._thread.join(timeout=2)
        for fh in (self._out, self._err):
            try:
                fh.close()
            except OSError:
                pass
        self.wall_s = time.monotonic() - self.t0


def run_sampled(cmd, out_dir, tag, env=None, timeout=900, interval=0.25, cwd=None):
    """Run one command to the end under the sampler. Returns a result dict.

    Never raises. ok is True only for exit code 0. An out-of-memory kill sets
    oom and leaves error empty: it is a result.
    """
    os.makedirs(out_dir, exist_ok=True)
    so = os.path.join(out_dir, tag + ".stdout.txt")
    se = os.path.join(out_dir, tag + ".stderr.txt")
    tp = os.path.join(out_dir, tag + ".time.txt")
    res = {"cmd": cmd, "ok": False, "exit_code": None, "signal": None,
           "oom": False, "timed_out": False, "error": None}
    try:
        sp = SampledProcess(cmd, so, se, env=env, cwd=cwd, interval=interval,
                            use_time=True, time_path=tp)
    except Exception as e:  # noqa: BLE001
        res["error"] = "could not start: %s" % e
        return res
    try:
        rc, timed_out = sp.wait(timeout=timeout)
    except Exception as e:  # noqa: BLE001
        sp.kill()
        res["error"] = "wait failed: %s" % e
        return res
    time_info = P.parse_time_v(read_text(tp)) if os.path.exists(tp) else {}
    sig = -rc if rc is not None and rc < 0 else time_info.get("signal")
    res.update({
        "exit_code": rc, "signal": sig, "timed_out": timed_out,
        "wall_s": round(sp.wall_s, 3),
        "peak_kb": sp.peaks, "samples": sp.total.samples,
        "time_v": time_info,
        "stdout_path": so, "stderr_path": se,
    })
    res["oom"] = (not timed_out) and P.is_oom(rc, sig, time_info)
    res["ok"] = (rc == 0) and not timed_out
    if timed_out:
        res["error"] = "timeout after %ss" % timeout
    elif not res["ok"] and not res["oom"]:
        tail = read_text(se).strip().splitlines()[-1:] or [""]
        res["error"] = "exit code %s: %s" % (rc, tail[0][:300])
    return res


def stop_process(sp):
    """Always-safe shutdown for a server."""
    if sp is None:
        return
    try:
        os.killpg(sp.proc.pid, _signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        sp.proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        sp.kill()
        try:
            sp.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
    sp.close()


# ---------------------------------------------------------------- http

def http_json(url, payload=None, timeout=900):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def wait_healthy(base_url, proc, timeout=900):
    """Poll /health until ok. Returns (ok, seconds, error)."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if proc.poll() is not None:
            return False, time.monotonic() - t0, "server exited with %s" % proc.returncode
        try:
            r = http_json(base_url + "/health", timeout=5)
            if r.get("status") == "ok":
                return True, time.monotonic() - t0, None
        except (urllib.error.URLError, OSError, ValueError):
            pass
        time.sleep(0.5)
    return False, time.monotonic() - t0, "server not ready after %ss" % timeout


# ---------------------------------------------------------------- machine

def machine_info():
    lscpu = sh("lscpu")[1]
    cpuinfo = read_text("/proc/cpuinfo")
    cpu_model = ""
    for line in cpuinfo.splitlines():
        if line.lower().startswith(("model name", "hardware", "cpu model")):
            cpu_model = line.split(":", 1)[1].strip()
            break
    layout = P.parse_lscpu(lscpu)
    if not cpu_model:
        cpu_model = layout.get("model_name", "")
    mem = P.parse_meminfo(read_text("/proc/meminfo"))
    return {
        "arch": os.uname().machine,
        "cpu_model": cpu_model,
        "nproc": os.cpu_count(),
        "lscpu": layout,
        "mem_total_kib": mem.get("MemTotal"),
        "swap_total_kib": mem.get("SwapTotal"),
        "image_os": os.environ.get("ImageOS", ""),
        "image_version": os.environ.get("ImageVersion", ""),
        "runner_label": os.environ.get("LAB_RUNNER_LABEL", ""),
    }


def disk_free_gb(path="."):
    u = shutil.disk_usage(path)
    return round(u.free / 1e9, 1)
