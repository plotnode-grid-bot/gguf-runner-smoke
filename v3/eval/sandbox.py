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
    receives ONLY a copy of one built binary, read-only, plus an "outbox":
    a size-capped tmpfs volume at /out. The runner writes its outputs file
    there (read-write); the judge then reads it (read-only) in a second
    container. No source, no repo, no environment from the host. A small
    holder container keeps the tmpfs volume alive between the two steps.

LocalSandbox (unit tests and local development ONLY, NOT A SECURITY
BOUNDARY). Plain subprocess in the workspace, own process group, killpg on
timeout, rlimits where available. Hostile code run here can read your files.

Both return SandboxResult. stdout is capped at 1 MB and stderr at 256 kB;
when capped, the head and the tail are kept, so the last line of a long output survives
a candidate that prints a lot.
"""
import atexit
import json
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

OUTBOX_CAP = 8 << 20

# Exec of a file fails with ETXTBSY ("Text file busy") while any process holds
# it open for writing. In a threaded evaluator a fork can copy such a write
# descriptor into a child for a moment. So every fork and every write of a
# binary we will execute happens under this one lock: no child can ever hold
# a write descriptor to a binary.
FORK_LOCK = threading.Lock()


def spawn(argv, **kw):
    """subprocess.Popen under FORK_LOCK. Popen returns after the child has exec'd."""
    with FORK_LOCK:
        return subprocess.Popen(argv, **kw)


def copy_binary(src, dst, mode=0o755):
    """Copy an executable so that it is complete and closed before anyone can run it."""
    with FORK_LOCK:
        tmp = Path(str(dst) + ".part")
        shutil.copyfile(src, tmp)
        tmp.chmod(mode)
        os.replace(tmp, dst)
IMAGES_FILE = Path(__file__).resolve().parent / "images.json"


def image_candidates(kind: str):
    """Image refs to try, in order. V3_BUILD_IMAGE / V3_RUN_IMAGE override all."""
    env = os.environ.get(f"V3_{kind.upper()}_IMAGE")
    if env:
        return [env]
    spec = json.loads(IMAGES_FILE.read_text())[kind]
    return [f"{src}@{spec['digest']}" for src in spec["sources"]]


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
    """build() compiles in a workspace; run() executes one binary with an optional outbox."""

    name = "base"

    def build(self, workspace: Path, argv, timeout_s: float, env=None) -> SandboxResult:
        raise NotImplementedError

    def outbox(self, cap_bytes: int = OUTBOX_CAP):
        """A context manager giving a size-capped scratch dir shared by two runs."""
        raise NotImplementedError

    def run(self, binary: Path, args, timeout_s: float, outbox=None, writable=False) -> SandboxResult:
        raise NotImplementedError

    def describe(self) -> dict:
        return {"sandbox": self.name}


# ---------------------------------------------------------------- local

class _LocalOutbox:
    def __init__(self, cap):
        self.cap = cap
        self.dir = Path(tempfile.mkdtemp(prefix="v3-out-"))
        self.inner = str(self.dir)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        shutil.rmtree(self.dir, ignore_errors=True)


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

        proc = spawn(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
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

    def outbox(self, cap_bytes=OUTBOX_CAP):
        return _LocalOutbox(cap_bytes)

    def run(self, binary, args, timeout_s, outbox=None, writable=False):
        box = Path(tempfile.mkdtemp(prefix="v3-run-"))
        try:
            exe = box / Path(binary).name
            copy_binary(binary, exe)
            limits = [(resource.RLIMIT_CPU, int(timeout_s) + 5), (resource.RLIMIT_AS, self.run_memory_bytes)]
            if outbox is not None and writable:
                limits.append((resource.RLIMIT_FSIZE, outbox.cap))
            if hasattr(resource, "RLIMIT_NPROC") and os.getuid() != 0:
                limits.append((resource.RLIMIT_NPROC, self.run_nproc))
            proc, kill = self._spawn([str(exe)] + list(args), box, {"PATH": "/usr/bin:/bin"}, limits)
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

_LIVE = set()      # ("container" | "volume", name)
_LIVE_LOCK = threading.Lock()


def _docker(*args, timeout=60):
    proc = spawn(["docker", *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                 text=True)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        raise
    return subprocess.CompletedProcess(proc.args, proc.returncode, out, err)


def _track(kind, name, add=True):
    with _LIVE_LOCK:
        (_LIVE.add if add else _LIVE.discard)((kind, name))


def _remove(kind, name):
    try:
        if kind == "container":
            _docker("rm", "-f", name, timeout=60)
        else:
            _docker("volume", "rm", "-f", name, timeout=60)
    finally:
        _track(kind, name, add=False)


def _remove_all_live():
    with _LIVE_LOCK:
        items = sorted(_LIVE)  # containers sort before volumes
    for kind, name in items:
        try:
            _remove(kind, name)
        except Exception:
            pass


atexit.register(_remove_all_live)


class _DockerOutbox:
    """A tmpfs volume with a size cap, kept mounted by an idle holder container."""

    inner = "/out"

    def __init__(self, sandbox, cap):
        self.cap = cap
        self.sandbox = sandbox
        self.volume = "v3eval-out-" + secrets.token_hex(8)
        self.holder = "v3eval-hold-" + secrets.token_hex(8)

    def __enter__(self):
        _track("volume", self.volume)
        made = _docker("volume", "create", "--driver", "local", "--opt", "type=tmpfs", "--opt", "device=tmpfs",
                       "--opt", f"o=size={self.cap},uid=65534,gid=65534,mode=0700,noexec,nosuid,nodev", self.volume)
        if made.returncode != 0:
            self.__exit__()
            raise RuntimeError(f"docker volume create failed: {made.stderr.strip()[-300:]}")
        _track("container", self.holder)
        held = _docker("run", "-d", "--name", self.holder, *DockerSandbox.COMMON, "--pids-limit", "4",
                       "--memory", "32m", "--user", "65534:65534", "-v", f"{self.volume}:/out:ro",
                       "--entrypoint", "sleep", self.sandbox.build_image, "86400")
        if held.returncode != 0:
            self.__exit__()
            raise RuntimeError(f"outbox holder failed: {held.stderr.strip()[-300:]}")
        return self

    def __exit__(self, *exc):
        _remove("container", self.holder)
        _remove("volume", self.volume)


class DockerSandbox(Sandbox):
    name = "docker"

    COMMON = ["--network", "none", "--read-only", "--cap-drop", "ALL",
              "--security-opt", "no-new-privileges", "--ipc", "none", "--log-driver", "none"]

    def __init__(self, build_images=None, run_images=None, allow_unpinned=False,
                 build_memory="2g", build_pids=256, build_cpus="2",
                 run_memory="512m", run_pids=64, run_cpus="1", tree_images=None,
                 tree_memory="1g", tree_pids=128, tree_cpus="2"):
        self.build_choices = list(build_images or image_candidates("build"))
        self.run_choices = list(run_images or image_candidates("run"))
        # Optional third image for run_tree (a test suite that needs a tree and tools such as git).
        self.tree_choices = list(tree_images or [])
        self.tree_image = self.tree_choices[0] if self.tree_choices else None
        self.tree_limits = ["--memory", tree_memory, "--memory-swap", tree_memory,
                            "--pids-limit", str(tree_pids), "--cpus", tree_cpus]
        for image in self.build_choices + self.run_choices + self.tree_choices:
            if "@sha256:" not in image and not allow_unpinned:
                raise ValueError(f"image is not pinned by digest: {image}")
        self.build_image = self.build_choices[0]
        self.run_image = self.run_choices[0]
        self.build_limits = ["--memory", build_memory, "--memory-swap", build_memory,
                             "--pids-limit", str(build_pids), "--cpus", build_cpus]
        self.run_limits = ["--memory", run_memory, "--memory-swap", run_memory,
                           "--pids-limit", str(run_pids), "--cpus", run_cpus]

    @staticmethod
    def _user():
        uid = os.getuid()
        return ("65534:65534", True) if uid == 0 else (f"{uid}:{os.getgid()}", False)

    @staticmethod
    def _first_available(choices):
        """Use a local copy if one exists, else pull each source in order."""
        for image in choices:
            if _docker("image", "inspect", image).returncode == 0:
                return image, []
        errors = []
        for image in choices:
            pulled = _docker("pull", image, timeout=900)
            if pulled.returncode == 0:
                return image, errors
            errors.append(f"{image}: {pulled.stderr.strip()[-200:]}")
        raise RuntimeError("cannot pull any of: " + " | ".join(errors))

    def ensure_images(self):
        self.build_image, build_err = self._first_available(self.build_choices)
        self.run_image, run_err = self._first_available(self.run_choices)
        tree_err = []
        if self.tree_choices:
            self.tree_image, tree_err = self._first_available(self.tree_choices)
        return build_err + run_err + tree_err

    def _container(self, run_args, timeout_s):
        name = "v3eval-" + secrets.token_hex(8)
        _track("container", name)
        try:
            proc = spawn(["docker", "run", "--name", name] + run_args, stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)

            def kill():
                try:
                    _docker("kill", name, timeout=30)
                except Exception:
                    pass

            out, err, timed_out, wall = _wait(proc, timeout_s, kill)
            state = _docker("inspect", "-f", "{{.State.OOMKilled}} {{.State.ExitCode}}", name)
            if state.returncode != 0:
                raise RuntimeError(f"docker run failed: {err.strip()[-300:]}")
            parts = state.stdout.split()
            oom = parts[0] == "true"
            code = int(parts[1])
            if code == 125 and "docker:" in err:
                raise RuntimeError(f"docker could not start the container: {err.strip()[-300:]}")
            return SandboxResult(code, out, err, timed_out, oom, wall)
        finally:
            _remove("container", name)

    def build(self, workspace, argv, timeout_s, env=None, mounts=(), open_up=True):
        """Compile in workspace (mounted read-write at /work).

        mounts: extra (host path, container path, "ro" or "rw") bind mounts,
        such as vendored crate sources (ro) or a second target dir (rw).
        open_up=False skips making the tree world-writable when running as
        root (the caller did it once already).
        """
        workspace = Path(workspace).resolve()
        user, must_open = self._user()
        if must_open and open_up:
            for path in [workspace, *workspace.rglob("*")]:
                path.chmod(0o777 if path.is_dir() else 0o666)
        env = dict(env or {})
        env.update({"CARGO_HOME": "/tmp/cargo-home", "CARGO_TARGET_DIR": "/work/target",
                    "CARGO_TERM_COLOR": "never", "CARGO_NET_OFFLINE": "true", "HOME": "/tmp"})
        args = self.COMMON + self.build_limits + [
            "--user", user, "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=512m,mode=1777",
            "-v", f"{workspace}:/work:rw", "-w", "/work"]
        for host, inner, mode in mounts:
            args += ["-v", f"{Path(host).resolve()}:{inner}:{'rw' if mode == 'rw' else 'ro'}"]
        for key, value in sorted(env.items()):
            args += ["-e", f"{key}={value}"]
        return self._container(args + [self.build_image] + list(argv), timeout_s)

    def outbox(self, cap_bytes=OUTBOX_CAP):
        return _DockerOutbox(self, cap_bytes)

    def run(self, binary, args, timeout_s, outbox=None, writable=False):
        box = Path(tempfile.mkdtemp(prefix="v3-run-"))
        name = Path(binary).name
        try:
            copy_binary(binary, box / name, 0o555)
            box.chmod(0o555)
            return self.run_box(box, name, args, timeout_s, outbox, writable)
        finally:
            box.chmod(0o755)
            shutil.rmtree(box, ignore_errors=True)

    def run_box(self, box, name, args, timeout_s, outbox=None, writable=False):
        """Run box/name from a read-only dir that holds only that binary (see run)."""
        box = Path(box)
        mounts = ["-v", f"{box}:/sandbox:ro"]
        if outbox is not None:
            mounts += ["-v", f"{outbox.volume}:/out:{'rw' if writable else 'ro'}",
                       "--ulimit", f"fsize={outbox.cap}:{outbox.cap}"]
        run_args = self.COMMON + self.run_limits + [
            "--user", "65534:65534", "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=16m",
            *mounts, "-w", "/tmp", "--entrypoint", f"/sandbox/{name}", self.run_image] + list(args)
        return self._container(run_args, timeout_s)

    def run_tree(self, mounts, argv, timeout_s, env=None, workdir="/tmp", scratch=()):
        """Run argv in the tree image with read-only bind mounts, no network.

        For a test suite that needs its source tree and tools (git) at run
        time. Every mount is read-only; /tmp is a small exec-allowed tmpfs
        (tests write throwaway repos there). User nobody, no capabilities.

        scratch: inner paths that get their own small writable tmpfs over the
        read-only tree, for tests that write under the build's own scratch
        folder (cargo's CARGO_TARGET_TMPDIR, <tree>/target/tmp). Each is empty
        at start, size-capped, gone when the container ends, and adds no
        network, capability or host access. The mount point must already exist
        in the tree.
        """
        if not self.tree_image:
            raise RuntimeError("run_tree needs tree_images")
        args = self.COMMON + self.tree_limits + [
            "--user", "65534:65534", "--tmpfs", "/tmp:rw,nosuid,nodev,size=256m,mode=1777", "-w", workdir]
        for host, inner in mounts:
            args += ["-v", f"{Path(host).resolve()}:{inner}:ro"]
        for inner in scratch:
            if not inner.startswith("/") or ".." in inner.split("/") or "," in inner or ":" in inner:
                raise ValueError(f"bad scratch path {inner!r}")
            args += ["--tmpfs", f"{inner}:rw,nosuid,nodev,size=256m,mode=1777"]
        for key, value in sorted((env or {}).items()):
            args += ["-e", f"{key}={value}"]
        return self._container(args + ["--entrypoint", argv[0], self.tree_image] + list(argv[1:]), timeout_s)

    def describe(self):
        info = {"sandbox": self.name, "build_image": self.build_image, "run_image": self.run_image}
        if self.tree_image:
            info["tree_image"] = self.tree_image
        for key, image in (("build_image_id", self.build_image), ("run_image_id", self.run_image),
                           ("tree_image_id", self.tree_image)):
            if image is None:
                continue
            got = _docker("image", "inspect", "-f", "{{.Id}}", image)
            info[key] = got.stdout.strip() if got.returncode == 0 else None
        return info


def make_sandbox(kind: str) -> Sandbox:
    if kind == "docker":
        return DockerSandbox()
    if kind == "local":
        return LocalSandbox()
    raise ValueError(f"unknown sandbox {kind}")
