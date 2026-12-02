#!/usr/bin/env python3
"""Write machine.json: hardware, runner image, toolchain, disk, SIMD flags, asset hashes."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SIMD = ("avx2", "avx512f", "avx512_vnni", "avx512_bf16", "amx_tile", "avx_vnni")


def parse_cpuinfo(text):
    cpu, flags = "", ""
    for line in text.splitlines():
        if not cpu and line.startswith("model name"):
            cpu = line.split(":", 1)[1].strip()
        if not flags and line.startswith("flags"):
            flags = line.split(":", 1)[1].strip()
        if cpu and flags:
            break
    names = sorted(set(flags.split()))
    return {
        "cpu": cpu,
        "cpu_flags_sha256": hashlib.sha256(" ".join(names).encode()).hexdigest() if names else None,
        "simd": [f for f in SIMD if f in names],
    }


def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def mem_kib(text):
    for line in text.splitlines():
        if line.startswith("MemTotal"):
            return int(line.split()[1])
    return None


def tool_version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def disk_free(path="/"):
    try:
        u = shutil.disk_usage(path)
        return {"free_bytes": u.free, "total_bytes": u.total}
    except OSError:
        return None


def load_meta(path="/tmp/model.meta.json"):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def collect(env=None, cpuinfo=None, meminfo=None, meta=None, versions=None, disk=None):
    env = os.environ if env is None else env
    info = parse_cpuinfo(read_text("/proc/cpuinfo") if cpuinfo is None else cpuinfo)
    versions = versions or {}
    return {
        "nproc": os.cpu_count(),
        "mem_kib": mem_kib(read_text("/proc/meminfo") if meminfo is None else meminfo),
        "cpu": info["cpu"],
        "cpu_flags_sha256": info["cpu_flags_sha256"],
        "simd": info["simd"],
        "image_os": env.get("ImageOS"),
        "image_version": env.get("ImageVersion"),
        "rustc": versions.get("rustc") or tool_version(["rustc", "--version"]),
        "cargo": versions.get("cargo") or tool_version(["cargo", "--version"]),
        "disk": disk if disk is not None else disk_free("/"),
        "model_meta": load_meta() if meta is None else meta,
    }


def main(argv):
    mid = argv[1]
    root = Path("results") / mid
    root.mkdir(parents=True, exist_ok=True)
    (root / "machine.json").write_text(json.dumps(collect(), indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
