#!/usr/bin/env python3
"""Helpers for prepare_runner.sh: pins, model lock, header parsing, checksums.

Commands (called from the shell script):
  llama-url               print the llama.cpp tarball URL for this machine (uname -m)
  llama-check FILE        verify the llama.cpp tarball against pins.json
  plan MODEL_ID           write /tmp/model.env for the model
  probe HEADERS_FILE      print the size and fail when over the cap
  finish MODEL_PATH ...   verify the model file and write /tmp/model.meta.json
"""
import hashlib
import json
import os
import platform
import shlex
import sys
from pathlib import Path

GIB = 1024 ** 3
DEFAULT_MAX_GGUF_BYTES = 11 * GIB
TOFU = "TOFU"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def check_pin(actual, pinned):
    """Return (ok, note). A pin of TOFU accepts and reports the hash."""
    if pinned == TOFU:
        return True, f"pin is TOFU; computed sha256 {actual}"
    if actual == pinned:
        return True, "sha256 matches pin"
    return False, f"sha256 mismatch: got {actual}, pinned {pinned}"


def parse_header_blocks(text):
    """Split a curl -D dump into a list of {lowercase name: value} per response."""
    blocks, cur = [], None
    for raw in text.replace("\r", "").split("\n"):
        line = raw.strip()
        if line.upper().startswith("HTTP/"):
            cur = {"_status": line}
            blocks.append(cur)
        elif cur is not None and ":" in line:
            k, v = line.split(":", 1)
            cur[k.strip().lower()] = v.strip()
    return blocks


def header_facts(text):
    """Commit from any response, content-length from the last response that has one."""
    blocks = parse_header_blocks(text)
    commit, length = None, None
    for b in blocks:
        if b.get("x-repo-commit"):
            commit = b["x-repo-commit"]
        if b.get("content-length", "").isdigit() and b["_status"].split()[1:2] == ["200"]:
            length = int(b["content-length"])
    return commit, length


def max_bytes(env=None):
    env = os.environ if env is None else env
    raw = env.get("MAX_GGUF_BYTES", "").strip()
    return int(raw) if raw else DEFAULT_MAX_GGUF_BYTES


def over_cap(length, split, cap):
    return (not split) and length is not None and length > 0 and length > cap


ARCH_ALIASES = {"x86_64": "x86_64", "amd64": "x86_64", "x64": "x86_64",
                "aarch64": "aarch64", "arm64": "aarch64"}


def llama_pin(root=".", arch=None):
    """The llama.cpp tarball pin for this machine.

    pins.json keeps "llama_cpp" (x64, used by the old workflows) and
    "llama_cpp_by_arch" keyed by uname -m. x86_64 falls back to "llama_cpp".
    """
    pins = load_json(Path(root) / "pins.json", {})
    machine = ARCH_ALIASES.get((arch or platform.machine()).lower())
    by_arch = pins.get("llama_cpp_by_arch", {})
    if machine in by_arch:
        return by_arch[machine]
    if machine == "x86_64":
        return pins.get("llama_cpp", {})
    raise SystemExit(f"no llama.cpp pin for machine {arch or platform.machine()}")


def registry_row(mid, root="."):
    """A row of v3/models.json, or None."""
    reg = load_json(Path(root) / "v3" / "models.json", {}) or {}
    for item in reg.get("models", []):
        if item.get("id") == mid:
            return item
    return None


def model_row(mid, root="."):
    row = registry_row(mid, root)
    if row is not None:
        return row
    found = []
    for name in ("models.json", "pool.json", "candidates.json", "split.json"):
        rows = load_json(Path(root) / name)
        for item in rows or []:
            if item["id"] == mid:
                found.append(item)
    if len(found) != 1:
        raise SystemExit(
            f"model {mid} matched {len(found)} rows in models.json, pool.json, candidates.json, split.json"
        )
    return found[0]


def lock_entry(mid, root="."):
    lock = load_json(Path(root) / "models.lock.json", {})
    return lock.get(mid)


def env_text(values):
    return "".join(f"{k}={shlex.quote(str(v))}\n" for k, v in values.items())


def plan(mid, root=".", out="/tmp/model.env"):
    m = model_row(mid, root)
    lock = lock_entry(mid, root)
    values = {"REPO": m["repo"], "FILE": m["file"], "SPLIT": "1" if m.get("split") else "0"}
    if lock:
        if lock.get("repo", m["repo"]) != m["repo"] or lock.get("file", m["file"]) != m["file"]:
            raise SystemExit(f"models.lock.json entry for {mid} does not match its repo and file")
        values["REVISION"] = lock["revision"]
        values["EXPECT_SHA256"] = lock["sha256"]
    elif m.get("revision") and m.get("sha256"):
        # v3/models.json rows carry their own pins.
        values["REVISION"] = m["revision"]
        values["EXPECT_SHA256"] = m["sha256"]
    else:
        values["REVISION"] = "main"
        values["EXPECT_SHA256"] = ""
    if isinstance(m.get("size_bytes"), int) and m["size_bytes"] > max_bytes() and not os.environ.get("MAX_GGUF_BYTES"):
        # A registry model states its size; the generator's memory guard decides the fit.
        values["MAX_GGUF_BYTES"] = str(m["size_bytes"])
    Path(out).write_text(env_text(values), encoding="utf-8")
    return values


def finish(model_path, headers_text, revision, expect_sha, llama_sha, expect_len=None):
    """Check size and sha256. Return the meta dict. Raise SystemExit on failure."""
    size = Path(model_path).stat().st_size
    commit, length = header_facts(headers_text or "")
    length = expect_len if expect_len is not None else length
    if length is not None and size != length:
        raise SystemExit(f"partial file {model_path}: {size} bytes, expected {length}")
    sha = sha256_file(model_path)
    if expect_sha and sha != expect_sha:
        raise SystemExit(f"{model_path}: sha256 {sha} does not match models.lock.json {expect_sha}")
    pinned = revision if revision and revision != "main" else None
    return {
        "gguf_sha256": sha,
        "gguf_bytes": size,
        "hf_commit": commit or pinned,
        "hf_revision_requested": revision or "main",
        "locked": bool(expect_sha),
        "llama_tarball_sha256": llama_sha,
    }


def llama_sha_value(root="."):
    got = Path("/tmp/llama.sha256")
    if got.exists():
        return got.read_text().strip()
    pins = load_json(Path(root) / "pins.json", {})
    try:
        sha = llama_pin(root).get("sha256")
    except SystemExit:
        sha = pins.get("llama_cpp", {}).get("sha256")
    return None if sha == TOFU else sha


def main(argv):
    cmd = argv[1]
    if cmd == "llama-url":
        print(llama_pin()["url"])
        return 0
    if cmd == "llama-check":
        pins = llama_pin()
        actual = sha256_file(argv[2])
        ok, note = check_pin(actual, pins.get("sha256", TOFU))
        print(f"llama.cpp tarball: {note}")
        if not ok:
            return 1
        Path("/tmp/llama.sha256").write_text(actual + "\n")
        return 0
    if cmd == "plan":
        plan(argv[2])
        return 0
    if cmd == "probe":
        text = Path(argv[2]).read_text(errors="replace")
        _, length = header_facts(text)
        split = (argv[3] if len(argv) > 3 else "0") == "1"
        cap = max_bytes()
        if over_cap(length, split, cap):
            print(f"refusing: {length} bytes is over the single-runner cap of {cap} bytes (MAX_GGUF_BYTES)", file=sys.stderr)
            return 1
        print(length if length is not None else "")
        return 0
    if cmd == "finish":
        model_path, head, get, revision, expect_sha = argv[2:7]
        texts = []
        for h in (head, get):
            if h and Path(h).exists():
                texts.append(Path(h).read_text(errors="replace"))
        meta = finish(model_path, "\n".join(texts), revision, expect_sha, llama_sha_value())
        Path("/tmp/model.meta.json").write_text(json.dumps(meta, indent=2) + "\n")
        print(json.dumps(meta))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
