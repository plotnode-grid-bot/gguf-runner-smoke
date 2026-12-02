#!/usr/bin/env python3
"""Harness protocols on the rung2 tasks.

harness-v1: a stricter system prompt, then at most one repair turn.
harness-v2: the same repair turn, and the harness owns the entry header.

The repair compiler builds the model crate plus a signature stub. It does not
compile or run the hidden tests. A diagnostic that mentions those tests is
withheld.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_solution import isolate_reply  # noqa: E402
from grade_rust import extract_rust, grade_text  # noqa: E402
from metrics import measure  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROTOCOLS = ("harness-v1", "harness-v2")
CODE_LIMIT = 1800
DIAG_LIMIT = 1000
WITHHELD = "compiler output withheld because it included the hidden tests"


def signatures():
    data = json.loads((ROOT / "tasks" / "harness" / "signatures.json").read_text())
    return data


def signature_for(entry: str) -> str:
    try:
        return signatures()[entry]
    except KeyError as exc:
        raise SystemExit(f"no harness signature for {entry}") from exc


def show_signature(signature: str) -> str:
    """Parameter list only. A `fn` line in a prompt can be extracted as the answer."""
    return re.sub(r"^pub\s+fn\s+", "", signature.strip())


def user_prompt(protocol: str, task_id: str) -> str:
    if protocol not in PROTOCOLS:
        raise SystemExit(f"unknown protocol {protocol}")
    task = (ROOT / "tasks" / "rung2" / "prompts" / f"{task_id}.txt").read_text()
    if protocol == "harness-v1":
        return task if task.endswith("\n") else task + "\n"
    shown = show_signature(signature_for(task_id))
    tail = (ROOT / "prompts" / "harness-v2-tail.txt").read_text().rstrip()
    return task.rstrip() + "\n\n" + tail + "\n" + shown + "\n"


def _match_brace(code: str, open_at: int):
    i = open_at
    n = len(code)
    depth = 0
    while i < n:
        c = code[i]
        if c == "/" and i + 1 < n and code[i + 1] == "/":
            nxt = code.find("\n", i)
            if nxt < 0:
                return None
            i = nxt
            continue
        if c == "/" and i + 1 < n and code[i + 1] == "*":
            end = code.find("*/", i + 2)
            if end < 0:
                return None
            i = end + 2
            continue
        if c in {'"', "'"}:
            quote = c
            i += 1
            while i < n:
                if code[i] == "\\":
                    i += 2
                    continue
                if code[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return None


def _decl_start(code: str, fn_at: int) -> int:
    line = code.rfind("\n", 0, fn_at) + 1
    lead = code[line:fn_at]
    if re.fullmatch(r"[ \t]*(?:pub(?:\([^)\n]*\))?[ \t]+)?", lead):
        start = line
    else:
        start = fn_at
    while start > 0:
        prev = code.rfind("\n", 0, start - 1) + 1
        if code[prev:start].strip().startswith("#["):
            start = prev
            continue
        break
    return start


def apply_scaffold(code: str, entry: str, signature: str) -> str:
    """Force the entry header. Keep helpers and the body. Do not invent a body."""
    text = (code or "").strip()
    if not text:
        return signature + " {\n}\n"
    matches = list(re.finditer(rf"\bfn\s+{re.escape(entry)}\b", text))
    if not matches:
        return signature + " {\n" + text + "\n}\n"
    fn_at = matches[-1].start()
    open_at = text.find("{", fn_at)
    if open_at < 0:
        return text + "\n"
    close_at = _match_brace(text, open_at)
    if close_at is None:
        return text + "\n"
    start = _decl_start(text, fn_at)
    body = text[open_at + 1:close_at]
    prefix = text[:start].rstrip()
    suffix = text[close_at + 1:].strip()
    parts = [part for part in (prefix, signature + " {" + body + "}", suffix) if part]
    return "\n".join(parts).strip() + "\n"


def model_code(completion: str, entry: str, protocol: str) -> str:
    extracted = extract_rust(completion or "", entry)
    if protocol == "harness-v1":
        return extracted
    signature = signature_for(entry)
    if not extracted.strip():
        extracted = isolate_reply(completion or "")
    return apply_scaffold(extracted, entry, signature)


GUTTER = re.compile(r"^\s*\d+\s*[|+~-]")
BLOCK_START = re.compile(r"^(error|warning)\b")


def sanitize_diagnostics(blob: str, limit: int = DIAG_LIMIT) -> str:
    """Keep rustc errors from the stub and the model file. Drop hidden tests.

    Source lines (`12 | code`) and suggestion lines are kept. Error blocks come
    before warning blocks, so the size limit cuts warnings first.
    """
    text = blob or ""
    if "check.rs" in text or "tasks/rung2" in text or "test result:" in text:
        return WITHHELD
    blocks = []  # [kind, [lines]]
    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.lstrip()
        if stripped.startswith((
            "Compiling ",
            "Finished ",
            "Downloading ",
            "Updating ",
            "Running ",
            "Doc-tests ",
            "warning: `sol`",
            "error: could not compile",
        )):
            continue
        useful = (
            stripped.startswith(("error", "help:", "note:", "warning:"))
            or "-->" in line
            or line.startswith((" ", "\t", "|"))
            or stripped.startswith("|")
            or bool(GUTTER.match(line))
        )
        if not useful:
            continue
        line = re.sub(r"\S*signature\.rs", "signature.rs", line)
        line = re.sub(r"\S*lib\.rs", "lib.rs", line)
        start = BLOCK_START.match(line)
        if start or not blocks:
            blocks.append([start.group(1) if start else "error", []])
        blocks[-1][1].append(line)
    ordered = [b for b in blocks if b[0] == "error"] + [b for b in blocks if b[0] != "error"]
    cleaned = "\n".join(line for _, lines in ordered for line in lines).strip()
    if not cleaned:
        return "cargo check failed"
    if len(cleaned) > limit:
        return cleaned[:limit] + "\n…"
    return cleaned


def check_env(crate: Path) -> dict:
    """Environment for the signature check. Warnings are allowed so errors show."""
    return {
        "PATH": os.environ.get("PATH", "/usr/bin"),
        "HOME": os.environ.get("HOME", "/tmp"),
        "CARGO_TERM_COLOR": "never",
        "CARGO_TARGET_DIR": str(crate / "target"),
        "RUSTFLAGS": "-A warnings",
    }


def signature_check(code: str, entry: str):
    """Compile lib + the signature stub. Do not compile the hidden tests."""
    stub = ROOT / "tasks" / "harness" / "stubs" / f"{entry}.rs"
    if not stub.is_file():
        raise SystemExit(f"missing signature stub for {entry}")
    crate = Path(tempfile.mkdtemp(prefix=f"harness-{entry}-"))
    try:
        (crate / "src").mkdir()
        (crate / "tests").mkdir()
        (crate / "Cargo.toml").write_text(
            "[package]\nname = \"sol\"\nversion = \"0.1.0\"\nedition = \"2021\"\n"
        )
        (crate / "src" / "lib.rs").write_text(code if code.strip() else "// empty\n")
        (crate / "tests" / "signature.rs").write_text(stub.read_text())
        env = check_env(crate)
        try:
            proc = subprocess.run(
                ["cargo", "test", "--test", "signature", "--no-run", "--offline"],
                cwd=crate,
                capture_output=True,
                text=True,
                timeout=120,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return False, "timeout"
        blob = (proc.stdout or "") + "\n" + (proc.stderr or "")
        if proc.returncode != 0 and "offline" in blob.lower():
            proc = subprocess.run(
                ["cargo", "test", "--test", "signature", "--no-run"],
                cwd=crate,
                capture_output=True,
                text=True,
                timeout=180,
                env=env,
            )
            blob = (proc.stdout or "") + "\n" + (proc.stderr or "")
        if proc.returncode == 0:
            return True, blob
        if any(marker in blob for marker in ("error[E", "could not compile", "unclosed delimiter", "error: aborting")):
            return False, blob
        raise SystemExit("cargo failed before it compiled the model:\n" + blob[-2000:])
    finally:
        shutil.rmtree(crate, ignore_errors=True)


def _cap(text: str, limit: int) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit] + "\n…"


def build_repair_prompt(protocol: str, task_id: str, code: str, diagnostics: str) -> str:
    if protocol not in PROTOCOLS:
        raise SystemExit(f"unknown protocol {protocol}")
    template = (ROOT / "prompts" / "harness-repair.txt").read_text()
    task = (ROOT / "tasks" / "rung2" / "prompts" / f"{task_id}.txt").read_text().strip()
    mode = (ROOT / "prompts" / f"harness-mode-{protocol.removeprefix('harness-')}.txt").read_text().strip()
    if protocol == "harness-v2":
        mode = mode.replace("<<SIGNATURE>>", show_signature(signature_for(task_id)))
    if "<<" in mode:
        raise SystemExit("repair mode was not filled")
    shown = code.strip() if code.strip() else "// no function extracted"
    prompt = (
        template
        .replace("<<MODE>>", mode)
        .replace("<<TASK>>", task)
        .replace("<<CODE>>", _cap(shown, CODE_LIMIT))
        .replace("<<DIAGNOSTICS>>", _cap(diagnostics.strip(), DIAG_LIMIT))
    )
    if "<<" in prompt:
        raise SystemExit("repair template was not filled")
    return prompt if prompt.endswith("\n") else prompt + "\n"


def first_rustc(blob: str):
    match = re.search(r"error\[(E\d+)\]", blob or "")
    if match:
        return match.group(1)
    if "unclosed delimiter" in (blob or ""):
        return "parse"
    return None


def _read(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(errors="replace")


def _measured(directory: Path):
    stderr = _read(directory / "stderr.txt")
    log = _read(directory / "llama.log")
    return measure(_read(directory / "time.txt"), _read(directory / "completion.txt"), stderr + "\n" + log)


def _add(a, b, key):
    left, right = a.get(key), b.get(key)
    if left is None and right is None:
        return None
    return round((left or 0) + (right or 0), 2)


def combine_measures(first, second):
    """Sum two attempts. Per-attempt values stay under `attempts`."""
    if second is None:
        out = dict(first)
        out["attempts"] = [dict(first)]
        return out
    out = dict(second)
    out["attempts"] = [dict(first), dict(second)]
    out["elapsed_sec"] = _add(first, second, "elapsed_sec")
    out["user_sec"] = _add(first, second, "user_sec")
    out["sys_sec"] = _add(first, second, "sys_sec")
    rss = [value for value in (first.get("rss_kib"), second.get("rss_kib")) if isinstance(value, int)]
    out["rss_kib"] = max(rss) if rss else None
    for tokens, ms, rate in (
        ("eval_tokens", "eval_ms", "gen_tps"),
        ("prompt_tokens", "prompt_ms", "prompt_tps"),
    ):
        left_t, right_t = first.get(tokens), second.get(tokens)
        left_ms, right_ms = first.get(ms), second.get(ms)
        if None in (left_t, right_t, left_ms, right_ms):
            continue
        total_ms = left_ms + right_ms
        total = left_t + right_t
        out[tokens] = total
        out[ms] = round(total_ms, 2)
        if total_ms > 0:
            out[rate] = round(total / (total_ms / 1000.0), 2)
    for left, right, name in (
        ("prompt_tokens", "eval_tokens", "total_tokens"),
        ("prompt_ms", "eval_ms", "total_ms"),
    ):
        a, b = out.get(left), out.get(right)
        out[name] = None if a is None or b is None else (round(a + b, 2) if name == "total_ms" else a + b)
    caps = [first.get("hit_cap"), second.get("hit_cap")]
    if any(flag is True for flag in caps):
        out["hit_cap"] = True
    elif any(flag is None for flag in caps):
        out["hit_cap"] = None
    else:
        out["hit_cap"] = False
    return out


def _attempt_fields(grade):
    return {
        "attempt0_passed": bool(grade.get("passed")),
        "attempt0_error": grade.get("error"),
        "attempt0_tests_passed": grade.get("tests_passed", 0),
        "attempt0_tests_run": grade.get("tests_run", 0),
        "attempt0_extracted": bool(grade.get("extracted")),
    }


def _entry(task_id: str) -> str:
    catalog = json.loads((ROOT / "tasks" / "rung2" / "catalog.json").read_text())
    task = next(item for item in catalog if item["id"] == task_id)
    return task["entry"]


def gate(protocol: str, task_id: str, task_dir: Path):
    entry = _entry(task_id)
    attempt = task_dir / "attempt0"
    completion = _read(attempt / "completion.txt")
    code = model_code(completion, entry, protocol)
    (attempt / "solution.rs").write_text(code if code.strip() else "// no function extracted\n")
    ok, raw = signature_check(code, entry)
    leaked = "check.rs" in raw or "tasks/rung2" in raw or "test result:" in raw
    if leaked:
        raw = WITHHELD + "\n"
        ok = False
    (task_dir / "check-raw.txt").write_text(raw)
    if ok and not leaked:
        cleaned = "ok"
    elif leaked:
        cleaned = WITHHELD
    else:
        cleaned = sanitize_diagnostics(raw)
    (task_dir / "check.txt").write_text(cleaned + ("\n" if not cleaned.endswith("\n") else ""))
    (task_dir / "needs_repair").write_text("0\n" if ok else "1\n")
    if not ok:
        prompt = build_repair_prompt(protocol, task_id, code, cleaned)
        (task_dir / "repair-prompt.txt").write_text(prompt)
    elif (task_dir / "repair-prompt.txt").exists():
        (task_dir / "repair-prompt.txt").unlink()
    rustc = None if ok else first_rustc(raw)
    (task_dir / "check-error.txt").write_text("" if rustc is None else rustc + "\n")
    print(json.dumps({"task": task_id, "repair": not ok, "rustc": rustc}))


def _score(protocol, model_id, task_id, attempt_dir, code):
    os.environ["ARENA_SUITE"] = protocol
    os.environ["ARENA_PROTOCOL"] = protocol
    return grade_text(
        ROOT,
        model_id,
        task_id,
        _read(attempt_dir / "completion.txt"),
        _read(attempt_dir / "time.txt"),
        _read(attempt_dir / "stderr.txt"),
        attempt_dir,
        code=code,
        protocol=protocol,
    )


def _copy_final(task_dir: Path, attempt_dir: Path):
    for name in ("completion.txt", "stderr.txt", "llama.log", "time.txt"):
        src = attempt_dir / name
        if src.is_file():
            (task_dir / name).write_text(src.read_text(errors="replace"))
    solution = attempt_dir / "solution.rs"
    if solution.is_file():
        (task_dir / "solution.rs").write_text(solution.read_text(errors="replace"))
    tested = attempt_dir / "test-out.txt"
    if tested.is_file():
        (task_dir / "test-out.txt").write_text(tested.read_text(errors="replace"))


def grade(protocol: str, model_id: str, task_id: str, task_dir: Path, final_attempt: str):
    entry = _entry(task_id)
    final_dir = task_dir / final_attempt
    if final_attempt not in {"attempt0", "attempt1"}:
        raise SystemExit(f"bad attempt {final_attempt}")
    if not (final_dir / "completion.txt").is_file():
        raise SystemExit(f"missing {final_dir / 'completion.txt'}")
    attempt0_code = model_code(_read(task_dir / "attempt0" / "completion.txt"), entry, protocol)
    before = _score(protocol, model_id, task_id, task_dir / "attempt0", attempt0_code)
    if final_attempt == "attempt0":
        final = before
        repaired = False
    else:
        final_code = model_code(_read(final_dir / "completion.txt"), entry, protocol)
        final = _score(protocol, model_id, task_id, final_dir, final_code)
        repaired = True
    _copy_final(task_dir, final_dir)
    # attempt0 cargo test must remain beside the raw reply, not only inside grade.json
    (task_dir / "attempt0.completion.txt").write_text(_read(task_dir / "attempt0" / "completion.txt"))
    (task_dir / "attempt0.solution.rs").write_text(attempt0_code if attempt0_code.endswith("\n") else attempt0_code + "\n")
    if (task_dir / "attempt0" / "test-out.txt").is_file():
        (task_dir / "attempt0.test-out.txt").write_text(_read(task_dir / "attempt0" / "test-out.txt"))
    timing = _measured(task_dir / "attempt0")
    if repaired:
        timing = combine_measures(timing, _measured(final_dir))
    final.update(timing)
    final.update(_attempt_fields(before))
    final["repaired"] = repaired
    final["protocol"] = protocol
    final["attempt0_rustc"] = _read(task_dir / "check-error.txt").strip() or None
    (task_dir / "grade.json").write_text(json.dumps(final, indent=2) + "\n")
    print(json.dumps({
        "id": model_id,
        "task": task_id,
        "passed": final["passed"],
        "error": final["error"],
        "tests_passed": final["tests_passed"],
        "tests_run": final["tests_run"],
        "repaired": repaired,
        "attempt0_passed": final["attempt0_passed"],
        "attempt0_error": final["attempt0_error"],
    }))


def main():
    command = sys.argv[1]
    if command == "prompt":
        sys.stdout.write(user_prompt(sys.argv[2], sys.argv[3]))
        return
    if command == "gate":
        gate(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
        return
    if command == "grade":
        grade(sys.argv[2], sys.argv[3], sys.argv[4], Path(sys.argv[5]), sys.argv[6])
        return
    raise SystemExit(f"unknown command {command}")


if __name__ == "__main__":
    main()
