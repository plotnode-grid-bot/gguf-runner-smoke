"""Start one llama-server for one model, and always stop it.

Flags are read from `llama-server --help` the same way lab/ does it. A flag
the build does not list is never passed. The server binds to 127.0.0.1 on a
free port, logs to a file, and runs in its own process group, which is killed
on exit (context manager, atexit and SIGTERM).
"""
import atexit
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lab.lab_parsers import parse_build, parse_help_choices, parse_help_flags, parse_n_ctx  # noqa: E402

DEFAULT_SLOTS = 4
DEFAULT_SLOT_CTX = 4096
DEFAULT_THREADS = 4


class ServerError(RuntimeError):
    """The server could not be started or does not answer."""


def run_text(cmd, timeout=60):
    """stdout and stderr of a short command. Never raises."""
    try:
        res = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=timeout, text=True, errors="replace")
        return res.stdout
    except (OSError, subprocess.SubprocessError) as exc:
        return f"error: {exc}"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _pick(flags, *aliases):
    for a in aliases:
        if a in flags:
            return a
    return None


def plan_command(exe, model_path, help_text, port, log_file, slots=DEFAULT_SLOTS,
                 slot_ctx=DEFAULT_SLOT_CTX, threads=DEFAULT_THREADS, reasoning_off=True,
                 reasoning_budget=0, jinja=False, cache_ram_mib=0):
    """Return (argv, info). Raises ServerError when a required flag is missing.

    info has "used" (flag -> value), "dropped" (wanted flags the build lacks)
    and "ctx_total" (the -c value: slots * slot_ctx, so each slot gets at
    least slot_ctx when the KV cache is split per slot).
    """
    flags = parse_help_flags(help_text)
    ctx_total = slots * slot_ctx
    required = [
        (("--model", "-m"), str(model_path)),
        (("--host",), "127.0.0.1"),
        (("--port",), str(port)),
        (("--ctx-size", "-c"), str(ctx_total)),
        (("--parallel", "-np"), str(slots)),
    ]
    wanted = [
        (("--load-mode", "-lm"), "none", "none"),
        (("--threads", "-t"), str(threads), None),
        (("--n-gpu-layers", "--gpu-layers", "-ngl"), "0", None),
        (("--no-webui", "--no-ui"), None, None),
        (("--log-file",), str(log_file), None),
        (("--perf",), None, None),
    ]
    if reasoning_off:
        wanted.append((("--reasoning", "-rea"), "off", "off"))
    if reasoning_budget is not None:
        wanted.append((("--reasoning-budget",), str(reasoning_budget), None))
    if jinja:
        wanted.append((("--jinja",), None, None))
    if cache_ram_mib is not None:
        # The server keeps finished prompts in a RAM cache that grows while it
        # runs (build default 8,192 MiB). On a 16 GB runner that is memory the
        # model needs. 0 turns the cache off; None leaves the build's default.
        wanted.append((("--cache-ram", "-cram"), str(int(cache_ram_mib)), None))
    argv = [str(exe)]
    used, dropped = {}, []
    for aliases, value in required:
        flag = _pick(flags, *aliases)
        if flag is None:
            raise ServerError(f"llama-server has no {aliases[0]} flag; refusing to start")
        argv += [flag, value]
        used[flag] = value
    for aliases, value, choice in wanted:
        flag = _pick(flags, *aliases)
        if flag is None:
            dropped.append(aliases[0])
            continue
        if choice is not None:
            choices = parse_help_choices(help_text, flag)
            if choices and choice not in choices:
                dropped.append(f"{aliases[0]} {choice}")
                continue
        argv += [flag] if value is None else [flag, value]
        used[flag] = value
    return argv, {"used": used, "dropped": dropped, "ctx_total": ctx_total,
                  "slots": slots, "slot_ctx": slot_ctx, "threads": threads}


def http_json(url, payload=None, timeout=60.0, method=None):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


_LIVE = set()
_LIVE_LOCK = threading.Lock()


def _kill_all():
    with _LIVE_LOCK:
        servers = list(_LIVE)
    for srv in servers:
        srv.stop()


atexit.register(_kill_all)


def install_sigterm_handler():
    """Turn SIGTERM into SystemExit so finally blocks and atexit run."""
    if threading.current_thread() is not threading.main_thread():
        return

    def handler(signum, _frame):
        _kill_all()
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, handler)


class LlamaServer:
    """One llama-server process. Use as a context manager."""

    def __init__(self, exe, model_path, log_dir, slots=DEFAULT_SLOTS, slot_ctx=DEFAULT_SLOT_CTX,
                 threads=DEFAULT_THREADS, ready_timeout=900.0, env=None, options=None):
        self.exe = Path(exe)
        self.model_path = Path(model_path)
        self.log_dir = Path(log_dir)
        self.slots, self.slot_ctx, self.threads = slots, slot_ctx, threads
        self.ready_timeout = ready_timeout
        self.env = env
        # reasoning_off, reasoning_budget, jinja: passed to plan_command.
        self.options = dict(options or {})
        self.proc = None
        self.port = None
        self.info = {}
        self.starts = 0
        self._lock = threading.Lock()

    # ------------------------------------------------------------ facts
    @property
    def base_url(self):
        return f"http://127.0.0.1:{self.port}"

    @property
    def log_file(self):
        return self.log_dir / "llama-server.log"

    def facts(self):
        help_text = run_text([str(self.exe), "--help"])
        version_text = run_text([str(self.exe), "--version"])
        self.log_dir.mkdir(parents=True, exist_ok=True)
        (self.log_dir / "llama-server.help.txt").write_text(help_text, encoding="utf-8")
        return help_text, version_text

    # ------------------------------------------------------------ life
    def start(self):
        if not self.exe.is_file() or not os.access(self.exe, os.X_OK):
            raise ServerError(f"{self.exe} is missing or not executable")
        if not self.model_path.is_file():
            raise ServerError(f"model file {self.model_path} is missing")
        help_text, version_text = self.facts()
        last_error = None
        for _ in range(3):
            port = free_port()
            argv, info = plan_command(self.exe, self.model_path, help_text, port, self.log_file,
                                      self.slots, self.slot_ctx, self.threads, **self.options)
            info["version"] = version_text.strip()[:300]
            info["build"] = parse_build(version_text)
            info["cmd"] = argv
            self._spawn(argv, port)
            ok, secs, err = self._wait_healthy()
            info.update({"ready": ok, "load_s": round(secs, 2), "error": err})
            if ok:
                info["n_ctx_log"] = parse_n_ctx(self._log_text())
                info["props"] = self._props_subset()
                info["starts"] = self.starts
                self.info = info
                return self
            last_error = err
            self.stop()
            if "address already in use" not in self._log_text().lower():
                break
        self.info = {"ready": False, "error": last_error}
        raise ServerError(f"llama-server did not become ready: {last_error}; log tail: {self.log_tail()}")

    def _spawn(self, argv, port):
        self.log_dir.mkdir(parents=True, exist_ok=True)
        out = open(self.log_dir / "llama-server.stdout.txt", "ab")
        try:
            self.proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                         env=self.env, start_new_session=True)
        finally:
            out.close()
        self.port = port
        self.starts += 1
        with _LIVE_LOCK:
            _LIVE.add(self)

    def _wait_healthy(self):
        t0 = time.monotonic()
        while time.monotonic() - t0 < self.ready_timeout:
            if self.proc.poll() is not None:
                return False, time.monotonic() - t0, f"server exited with {self.proc.returncode}"
            try:
                if http_json(self.base_url + "/health", timeout=5).get("status") == "ok":
                    return True, time.monotonic() - t0, None
            except (urllib.error.URLError, OSError, ValueError):
                pass
            time.sleep(0.25)
        return False, time.monotonic() - t0, f"not ready after {self.ready_timeout}s"

    def _props_subset(self):
        try:
            props = http_json(self.base_url + "/props", timeout=10)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return {"error": str(exc)[:200]}
        dgs = props.get("default_generation_settings") or {}
        keep = {k: props.get(k) for k in ("total_slots", "build_info", "model_path", "bos_token", "eos_token")
                if k in props}
        if "n_ctx" in dgs:
            keep["n_ctx_slot"] = dgs.get("n_ctx")
        tmpl = props.get("chat_template")
        if isinstance(tmpl, str):
            import hashlib
            keep["chat_template_sha256"] = hashlib.sha256(tmpl.encode("utf-8")).hexdigest()
        return keep

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def restart(self):
        with self._lock:
            if self.alive():
                return self
            self.stop()
            return self.start()

    def stop(self):
        proc = self.proc
        if proc is None:
            return
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    pass
        else:
            # The leader is gone; make sure no child is left in its group.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
        with _LIVE_LOCK:
            _LIVE.discard(self)

    def _log_text(self):
        parts = []
        for name in ("llama-server.log", "llama-server.stdout.txt"):
            p = self.log_dir / name
            if p.is_file():
                parts.append(p.read_text(encoding="utf-8", errors="replace"))
        return "\n".join(parts)

    def log_tail(self, lines=15):
        return " | ".join(self._log_text().strip().splitlines()[-lines:])[-1500:]

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()
        return False
