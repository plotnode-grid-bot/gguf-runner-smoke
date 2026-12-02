"""Helpers that set up the fake llama-server and a small task set for tests."""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAKE = HERE / "fake_llama_server.py"


def make_bin(root):
    """A llama-bin dir whose llama-server runs the fake. Returns the dir."""
    bindir = Path(root) / "llama-bin"
    bindir.mkdir(parents=True, exist_ok=True)
    exe = bindir / "llama-server"
    exe.write_text(f"#!/bin/sh\nexec {sys.executable} {FAKE} \"$@\"\n")
    exe.chmod(0o755)
    return bindir


def make_model(root):
    path = Path(root) / "model.gguf"
    path.write_bytes(b"GGUF fake")
    return path


def make_tasks(root, names):
    tdir = Path(root) / "tasks"
    for name in names:
        d = tdir / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "task.json").write_text(json.dumps({
            "id": name, "entry": name, "signature": f"pub fn {name}(x: u32) -> u32",
            "family": "test", "version": 1, "cases": 10, "case_timeout_ms": 100}))
        (d / "prompt.md").write_text(f"Write {name}.\n\nReturn x.\n")
    return tdir


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class RunningFake:
    """Start the fake directly (no server.py), for tests that read /fake/stats."""

    def __init__(self, root, slots=4, env=None):
        self.port = free_port()
        model = make_model(root)
        self.proc = subprocess.Popen(
            [sys.executable, str(FAKE), "-m", str(model), "--host", "127.0.0.1", "--port", str(self.port),
             "-np", str(slots), "-c", str(slots * 4096)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, **(env or {})),
            start_new_session=True)
        self.url = f"http://127.0.0.1:{self.port}"
        for _ in range(200):
            try:
                with urllib.request.urlopen(self.url + "/health", timeout=1) as r:
                    if json.loads(r.read()).get("status") == "ok":
                        return
            except OSError:
                time.sleep(0.05)
        self.stop()
        raise RuntimeError("fake server did not start")

    def stats(self):
        with urllib.request.urlopen(self.url + "/fake/stats", timeout=5) as r:
            return json.loads(r.read())

    def stop(self):
        self.proc.kill()
        self.proc.wait(timeout=10)
