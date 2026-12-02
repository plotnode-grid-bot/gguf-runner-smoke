"""Where untrusted code is compiled and run.

One interface, two backends:

DockerSandbox (CI). Every command runs in a fresh container with no network,
a read-only root, all capabilities dropped, no-new-privileges, a non-root
user, and limits on pids, memory (no swap) and CPU. The wall clock limit is
enforced from outside with `docker kill`. Containers are named and tracked,
and removed in every path, so nothing is left running.
  - build stage: toolchain image pinned by digest. The workspace is a fresh
    temp dir bind-mounted at /work. That dir holds the reference source, which
    is why the source scan must block compile-time reads (see scan.py).
  - run stage: a fresh container from a minimal pinned image with glibc. It
    receives ONLY a copy of the built checker binary, read-only. No source,
    no reference text, no repo, no environment from the host.

LocalSandbox (unit tests and local development ONLY, NOT A SECURITY
BOUNDARY). Plain subprocess in the workspace, own process group, killpg on
timeout, rlimits where available. Hostile code run here can read your files.

Both return SandboxResult. stdout is capped at 1 MB and stderr at 256 kB;
when capped, the head and the tail are kept, so a checker's last line survives
a candidate that prints a lot.
"""
import atexit
import os
import resource
import secrets
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path

STDOUT_CAP = 1_000_000
STDERR_CAP = 256_000

# Pinned images. Digests are the multi-arch index digests published on Docker
# Hub and gcr.io, resolved on 2026-12-02. Override with V3_BUILD_IMAGE and
# V3_RUN_IMAGE (for example to pull through a mirror with the same digest).
BUILD_IMAGE = "docker.io/library/rust:1.97-slim@sha256:8e8cf8f7fd54a2d23d5a743b3a03f56e26b6c774276c33fa0595111704ebb15c"
RUN_IMAGE = "gcr.io/distroless/cc-debian13:nonroot@sha256:29ee70762214fe8190cea04ef1c0a84a8365879e047ce8f911ae5a5ab2355fa2"


@dataclass
class SandboxResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool
    oom_killed: bool
    wall_ms: int

    def summary(self):
        """Fields safe to store in a grade record (no raw output)."""
        data = asdict(self)
        data.pop("stdout")
        data.pop("stderr")
        return data


class _Capped:
    """Read a pipe to the end, keeping at most cap bytes: the head and the tail."""

    def __init__(self, pipe, cap):
        self.head = bytearray()
        self.tail = bytearray()
        self.dropped = 0
        self.cap = cap
        self.thread = threading.Thread(target=self._pump, args=(pipe,), daemon=True)
        self.thread.start()

    def _pump(self, pipe):
        head_cap = self.cap // 4
        tail_cap = self.cap - head_cap
        while True:
            chunk = pipe.read(65536)
            if not chunk:
                break
            room = head_cap - len(self.head)
            if room > 0:
                self.head += chunk[:room]
                chunk = chunk[room:]
            self.tail += chunk
            if len(self.tail) > tail_cap:
                cut = len(self.tail) - tail_cap
                self.dropped += cut
                del self.tail[:cut]
        pipe.close()

    def text(self, timeout=5.0) -> str:
        self.thread.join(timeout)
        mid = f"\n[... {self.dropped} bytes dropped ...]\n".encode() if self.dropped else b""
        return bytes(self.head + mid + self.tail).decode("utf-8", "replace")


def _wait(proc, timeout_s, on_timeout):
    start = time.monotonic()
    out = _Capped(proc.stdout, STDOUT_CAP)
    err = _Capped(proc.stderr, STDERR_CAP)
    timed_out = False
    try:
        proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        on_timeout()
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    wall_ms = int((time.monotonic() - start) * 1000)
    return out.text(), err.text(), timed_out, wall_ms


def _exit_code(returncode: int) -> int:
    return 128 - returncode if returncode < 0 else returncode


class Sandbox:
    name = "base"

    def build(self, workspace: Path, argv, timeout_s: float, env=None) -> SandboxResult:
        raise NotImplementedError

    def run(self, binary: Path, args, timeout_s: float) -> SandboxResult:
        raise NotImplementedError

    def describe(self) -> dict:
        return {"sandbox": self.name}


# ---------------------------------------------------------------- local

class LocalSandbox(Sandbox):
    """UNSAFE. For unit tests and local development only. Not a security boundary."""

    name = "local"

    def __init__(self, run_memory_bytes=1 << 30, run_nproc=256):
        self.run_memory_bytes = run_memory_bytes
        self.run_nproc = run_nproc

    def _env(self, workspace, extra):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(workspace),
               "CARGO_TERM_COLOR": "never", "CARGO_TARGET_DIR": str(Path(workspace) / "target"),
               "CARGO_NET_OFFLINE": "true"}
        home = Path(os.environ.get("HOME", "/root"))
        env["RUSTUP_HOME"] = os.environ.get("RUSTUP_HOME", str(home / ".rustup"))
        env["CARGO_HOME"] = os.environ.get("CARGO_HOME", str(home / ".cargo"))
        if os.environ.get("RUSTUP_TOOLCHAIN"):
            env["RUSTUP_TOOLCHAIN"] = os.environ["RUSTUP_TOOLCHAIN"]
        env.update(extra or {})
        return env

    def _spawn(self, argv, cwd, env, limits):
        def preexec():
            for which, value in limits:
                try:
                    resource.setrlimit(which, (value, value))
                except (ValueError, OSError):
                    pass

        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True, preexec_fn=preexec)

        def kill():
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

        return proc, kill

    def build(self, workspace, argv, timeout_s, env=None):
        limits = [(resource.RLIMIT_CPU, int(timeout_s) + 5)]
        proc, kill = self._spawn(argv, workspace, self._env(workspace, env), limits)
        try:
            out, err, timed_out, wall = _wait(proc, timeout_s, kill)
        finally:
            kill()
        return SandboxResult(_exit_code(proc.returncode), out, err, timed_out, False, wall)

    def run(self, binary, args, timeout_s):
        box = Path(tempfile.mkdtemp(prefix="v3-run-"))
        try:
            exe = box / "checker"
            shutil.copy2(binary, exe)
            limits = [(resource.RLIMIT_CPU, int(timeout_s) + 5), (resource.RLIMIT_AS, self.run_memory_bytes)]
            if hasattr(resource, "RLIMIT_NPROC") and os.getuid() != 0:
                limits.append((resource.RLIMIT_NPROC, self.run_nproc))
            env = {"PATH": "/usr/bin:/bin"}
            proc, kill = self._spawn([str(exe)] + list(args), box, env, limits)
            try:
                out, err, timed_out, wall = _wait(proc, timeout_s, kill)
            finally:
                kill()
            code = _exit_code(proc.returncode)
            oom = code in (128 + signal.SIGABRT, 128 + signal.SIGKILL) and "memory allocation of" in err
            return SandboxResult(code, out, err, timed_out, oom, wall)
        finally:
            shutil.rmtree(box, ignore_errors=True)

    def describe(self):
        return {"sandbox": self.name, "warning": "local sandbox is not a security boundary"}


# ---------------------------------------------------------------- docker

_LIVE = set()
_LIVE_LOCK = threading.Lock()


def _docker(*args, timeout=60):
    return subprocess.run(["docker", *args], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=timeout)


def _remove_all_live():
    with _LIVE_LOCK:
        names = list(_LIVE)
        _LIVE.clear()
    for name in names:
        try:
            _docker("rm", "-f", name, timeout=30)
        except Exception:
            pass


atexit.register(_remove_all_live)


class DockerSandbox(Sandbox):
    name = "docker"

    COMMON = ["--network", "none", "--read-only", "--cap-drop", "ALL",
              "--security-opt", "no-new-privileges", "--ipc", "none", "--init=false",
              "--log-driver", "none"]

    def __init__(self, build_image=None, run_image=None, allow_unpinned=False,
                 build_memory="2g", build_pids=256, build_cpus="2",
                 run_memory="512m", run_pids=64, run_cpus="1"):
        self.build_image = build_image or os.environ.get("V3_BUILD_IMAGE") or BUILD_IMAGE
        self.run_image = run_image or os.environ.get("V3_RUN_IMAGE") or RUN_IMAGE
        for image in (self.build_image, self.run_image):
            if "@sha256:" not in image and not allow_unpinned:
                raise ValueError(f"image is not pinned by digest: {image}")
        self.build_limits = ["--memory", build_memory, "--memory-swap", build_memory,
                             "--pids-limit", str(build_pids), "--cpus", build_cpus]
        self.run_limits = ["--memory", run_memory, "--memory-swap", run_memory,
                           "--pids-limit", str(run_pids), "--cpus", run_cpus]

    @staticmethod
    def _user():
        uid = os.getuid()
        return ("65534:65534", True) if uid == 0 else (f"{uid}:{os.getgid()}", False)

    def ensure_images(self):
        for image in (self.build_image, self.run_image):
            if _docker("image", "inspect", image).returncode != 0:
                pulled = _docker("pull", image, timeout=900)
                if pulled.returncode != 0:
                    raise RuntimeError(f"cannot pull {image}: {pulled.stderr.strip()[-300:]}")

    def _container(self, run_args, timeout_s):
        name = "v3eval-" + secrets.token_hex(8)
        with _LIVE_LOCK:
            _LIVE.add(name)
        try:
            proc = subprocess.Popen(["docker", "run", "--name", name] + run_args, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)

            def kill():
                try:
                    _docker("kill", name, timeout=30)
                except Exception:
                    pass

            out, err, timed_out, wall = _wait(proc, timeout_s, kill)
            oom = False
            code = _exit_code(proc.returncode)
            state = _docker("inspect", "-f", "{{.State.OOMKilled}} {{.State.ExitCode}}", name)
            if state.returncode == 0:
                parts = state.stdout.split()
                oom = parts[0] == "true"
                code = int(parts[1])
            return SandboxResult(code, out, err, timed_out, oom, wall)
        finally:
            try:
                _docker("rm", "-f", name, timeout=60)
            finally:
                with _LIVE_LOCK:
                    _LIVE.discard(name)

    def build(self, workspace, argv, timeout_s, env=None):
        workspace = Path(workspace).resolve()
        user, open_up = self._user()
        if open_up:
            for path in [workspace, *workspace.rglob("*")]:
                path.chmod(0o777 if path.is_dir() else 0o666)
        env = dict(env or {})
        env.update({"CARGO_HOME": "/tmp/cargo-home", "CARGO_TARGET_DIR": "/work/target",
                    "CARGO_TERM_COLOR": "never", "CARGO_NET_OFFLINE": "true", "HOME": "/tmp"})
        args = self.COMMON + self.build_limits + [
            "--user", user, "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=512m,mode=1777",
            "-v", f"{workspace}:/work:rw", "-w", "/work"]
        for key, value in sorted(env.items()):
            args += ["-e", f"{key}={value}"]
        return self._container(args + [self.build_image] + list(argv), timeout_s)

    def run(self, binary, args, timeout_s):
        box = Path(tempfile.mkdtemp(prefix="v3-run-"))
        try:
            exe = box / "checker"
            shutil.copyfile(binary, exe)
            exe.chmod(0o555)
            box.chmod(0o555)
            run_args = self.COMMON + self.run_limits + [
                "--user", "65534:65534", "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=16m",
                "-v", f"{box}:/sandbox:ro", "-w", "/tmp", "--entrypoint", "/sandbox/checker",
                self.run_image] + list(args)
            return self._container(run_args, timeout_s)
        finally:
            box.chmod(0o755)
            shutil.rmtree(box, ignore_errors=True)

    def describe(self):
        info = {"sandbox": self.name, "build_image": self.build_image, "run_image": self.run_image}
        for key, image in (("build_image_id", self.build_image), ("run_image_id", self.run_image)):
            got = _docker("image", "inspect", "-f", "{{.Id}}", image)
            info[key] = got.stdout.strip() if got.returncode == 0 else None
        return info


def make_sandbox(kind: str) -> Sandbox:
    if kind == "docker":
        return DockerSandbox()
    if kind == "local":
        return LocalSandbox()
    raise ValueError(f"unknown sandbox {kind}")
