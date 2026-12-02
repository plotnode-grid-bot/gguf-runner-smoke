#!/usr/bin/env python3
"""Convert stored old-format replies into v3 candidate records.

    python3 v3/eval/tools/import_old_results.py --results results --out DIR

Reads every `<task>.completion.txt` (and `<task>.attempt0.completion.txt` from
the repair protocols) with `<task>.grade.json` beside it. Only Rust grades are
imported. The old grade's verdict fields are NOT carried over: the v3
evaluator grades everything again.

The old files are full llama-cli transcripts. The model reply is cut out:
after the banner and the echoed prompt (which llama-cli ends with
"(truncated)" for long prompts, or which matches a known prompt file), and
before the "[ Prompt: ... ]" trailer.

sample_id is `r<run id>` (plus `-a0` for the first attempt of a repair
protocol, `-a1` for the repaired reply). A copy under a `latest/` dir whose reply
matches a run copy (same model, task, protocol) is skipped; a `latest/` reply
with no run copy gets `latest-<sha12>`. Identical replies from different runs
are all kept.

harness-v2 replies are body-only: that protocol told the model not to write
the entry header. When the reply defines no `fn <entry>` and a signature is
known in tasks/harness/signatures.json, the first Rust block is wrapped as
`<signature> { <body> }` and the record gets `wrapped_at_import: true` plus
`original_sha256`. A truncated reply (token limit inside an unclosed block)
is left as it is, so it still grades as truncated.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from v3.eval.extract import find_blocks, normalize, _rust_like  # noqa: E402
from v3.eval.rustlex import defines_fn, tokenize  # noqa: E402
from v3.schema.candidate import MAX_COMPLETION_BYTES, validate_candidate  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
RUN_RE = re.compile(r"^\d{6,}$")


def prompt_texts(task: str, repo: Path):
    """Known prompt files for a task, longest first."""
    texts = []
    for path in repo.glob(f"tasks/**/prompts/{task}.txt"):
        texts.append(path.read_text(errors="replace").strip())
    return sorted(texts, key=len, reverse=True)


def isolate_reply(transcript: str, prompts=(), repair_prompt=None):
    """Return (reply, note)."""
    text = transcript.replace("\r\n", "\n")
    text = re.split(r"(?m)^\[ Prompt:", text)[0]
    text = re.split(r"(?m)^Exiting\.\.\.", text)[0]
    m = re.search(r"(?m)^> ", text)
    if not m:
        return text.strip("\n"), "no prompt marker"
    after = text[m.end():]
    cut = re.search(r"(?m)\(truncated\)\n", after)
    if cut:
        return after[cut.end():].strip("\n"), "after truncated echo"
    for prompt in ([repair_prompt] if repair_prompt else []) + list(prompts):
        if prompt and after.startswith(prompt):
            return after[len(prompt):].strip("\n"), "after known prompt"
    return after.strip("\n"), "prompt echo not removed"


def harness_signatures(repo: Path):
    path = repo / "tasks" / "harness" / "signatures.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def wrap_body(reply: str, entry: str, signature: str, stop: str):
    """Return the wrapped reply, or None when it should be left as it is."""
    text = normalize(reply)
    if defines_fn(tokenize(text), entry):
        return None
    blocks, _ = find_blocks(text)
    rust = [b for b in blocks if _rust_like(b)]
    if not rust or (not rust[0].complete and stop == "length"):
        return None
    body = rust[0].text.strip("\n")
    indented = "\n".join(("    " + line) if line.strip() else "" for line in body.split("\n"))
    return f"```rust\n{signature} {{\n{indented}\n}}\n```\n"


def run_id_of(path: Path):
    for part in reversed(path.parts):
        if RUN_RE.match(part):
            return part
    return None


def stop_reason(grade):
    cap = grade.get("hit_cap")
    return "length" if cap is True else "stop" if cap is False else "unknown"


def records_for(completion: Path, repo: Path):
    name = completion.name[: -len(".completion.txt")]
    attempt = None
    if name.endswith(".attempt0"):
        name, attempt = name[: -len(".attempt0")], "a0"
    grade_path = completion.with_name(f"{name}.grade.json")
    if not grade_path.is_file():
        return None, "no grade.json"
    grade = json.loads(grade_path.read_text())
    if grade.get("language") != "rust":
        return None, "not rust"
    if attempt is None and completion.with_name(f"{name}.attempt0.completion.txt").is_file():
        attempt = "a1"
    model = completion.parent.name
    repair = completion.with_name(f"{name}.repair-prompt.txt")
    reply, note = isolate_reply(completion.read_text(errors="replace"), prompt_texts(name, repo),
                                repair.read_text(errors="replace").strip() if attempt == "a1" and repair.is_file() else None)
    reply = reply.encode("utf-8")[:MAX_COMPLETION_BYTES].decode("utf-8", "ignore")
    run_id = run_id_of(completion.relative_to(repo) if completion.is_relative_to(repo) else completion)
    sha = hashlib.sha256(reply.encode()).hexdigest()
    sample = f"r{run_id}" if run_id else f"latest-{sha[:12]}"
    if attempt:
        sample += f"-{attempt}"
    tokens = {"prompt": grade.get("prompt_tokens"), "generated": grade.get("eval_tokens")}
    timings = {k: grade.get(k) for k in ("elapsed_sec", "prompt_ms", "eval_ms", "prompt_tps", "gen_tps")}
    rec = {
        "model": model, "task": name, "sample_id": sample, "protocol": str(grade.get("protocol") or "unknown"),
        "temperature": 0, "seed": 1, "raw_completion": reply,
        "stop_reason": stop_reason(grade) if attempt != "a0" else "unknown",
        "tokens": tokens if attempt != "a0" else None, "timings": timings if attempt != "a0" else None,
        "llama_build": grade.get("llama_build"), "run_id": run_id,
        "import": {"source": completion.as_posix(), "note": note},
    }
    signature = harness_signatures(repo).get(name)
    if rec["protocol"] == "harness-v2" and signature:
        wrapped = wrap_body(reply, name, signature, rec["stop_reason"])
        if wrapped is not None:
            rec["original_sha256"] = sha
            rec["raw_completion"] = wrapped
            rec["wrapped_at_import"] = True
    validate_candidate(rec)
    return rec, None


def main(argv=None):
    ap = argparse.ArgumentParser(description="old results to v3 candidate records")
    ap.add_argument("--results", type=Path, default=ROOT / "results")
    ap.add_argument("--repo", type=Path, default=ROOT)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    repo = args.repo.resolve()
    seen = {}  # (model, task, protocol, reply sha) -> records with distinct run ids
    skipped = {}
    for path in sorted(args.results.resolve().rglob("*.completion.txt")):
        rec, why = records_for(path, repo)
        if rec is None:
            skipped[why] = skipped.get(why, 0) + 1
            continue
        digest = hashlib.sha256(rec["raw_completion"].encode()).hexdigest()
        group = seen.setdefault((rec["model"], rec["task"], rec["protocol"], digest), [])
        if not rec["run_id"] and group:
            skipped["duplicate copy"] = skipped.get("duplicate copy", 0) + 1
            continue
        if any(r["run_id"] == rec["run_id"] for r in group):
            skipped["duplicate copy"] = skipped.get("duplicate copy", 0) + 1
            continue
        if rec["run_id"]:
            dropped = [r for r in group if not r["run_id"]]
            if dropped:
                skipped["duplicate copy"] = skipped.get("duplicate copy", 0) + len(dropped)
            group[:] = [r for r in group if r["run_id"]]
        group.append(rec)
    written = 0
    by_key = {}
    for rec in (r for group in seen.values() for r in group):
        key = (rec["model"], rec["task"], rec["sample_id"])
        if key in by_key:
            skipped["same sample id"] = skipped.get("same sample id", 0) + 1
            continue
        by_key[key] = rec
    for (model, task, sample), rec in sorted(by_key.items()):
        out = args.out / model / task / f"{sample}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
        written += 1
    print(json.dumps({"written": written, "skipped": dict(sorted(skipped.items()))}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
