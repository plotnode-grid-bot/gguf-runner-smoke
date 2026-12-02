#!/usr/bin/env python3
"""Parse llama.cpp and GNU time output. Missing numbers stay None. Never invent tokens."""
import re

_ELAPSED_HMS = re.compile(
    r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\):\s*"
    r"(\d+):(\d+):(\d+(?:\.\d+)?)"
)
_ELAPSED_MS = re.compile(
    r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\):\s*"
    r"(\d+):(\d+(?:\.\d+)?)"
)
_FOOTER = re.compile(
    r"\[\s*Prompt:\s*([0-9.]+)\s*t/s\s*\|\s*Generation:\s*([0-9.]+)\s*t/s\s*\]"
)
_LOAD = re.compile(r"load time\s*=\s*([0-9.]+)\s*ms")
_PROMPT = re.compile(
    r"prompt eval time\s*=\s*([0-9.]+)\s*ms\s*/\s*(\d+)\s*tokens"
    r".*?([0-9.]+)\s*tokens per second",
    re.S,
)
_EVAL = re.compile(
    r"(?<!prompt )eval time\s*=\s*([0-9.]+)\s*ms\s*/\s*(\d+)\s*(?:runs|tokens)"
    r".*?([0-9.]+)\s*tokens per second",
    re.S,
)
_TOTAL = re.compile(r"total time\s*=\s*([0-9.]+)\s*ms\s*/\s*(\d+)\s*tokens")
_SIGNAL = re.compile(r"Command terminated by signal (\d+)")
_BUILD = re.compile(r"(?m)^build\s*:\s*(\S+)")


def _float_field(text, label):
    match = re.search(rf"{re.escape(label)}:\s*([0-9.]+)", text)
    return float(match.group(1)) if match else None


def _int_field(text, label):
    match = re.search(rf"{re.escape(label)}:\s*(\d+)", text)
    return int(match.group(1)) if match else None


def parse_elapsed(text):
    """Seconds. Anchor past the label, because the label itself contains colons.

    `0:07.69` is minutes:seconds. A greedy `.*:` used to keep only `07.69` and
    then reject a single number, so the board showed n/a while RSS still parsed.
    """
    if not text:
        return None
    match = _ELAPSED_HMS.search(text)
    if match:
        hours, minutes, seconds = match.groups()
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    match = _ELAPSED_MS.search(text)
    if match:
        minutes, seconds = match.groups()
        return int(minutes) * 60 + float(seconds)
    return None


def parse_signal(text):
    """Signal number when GNU time says the command was killed, else None."""
    match = _SIGNAL.search(text or "")
    return int(match.group(1)) if match else None


def infra_failure(time_text, exit_text, completion):
    """Why a generation counts as an infrastructure failure, or None.

    Two cases: the process died from a signal (OOM kill, cancel), or it exited
    non-zero and wrote nothing. Neither says anything about the model's code.
    """
    sig = parse_signal(time_text)
    if sig is not None:
        return f"signal {sig}"
    try:
        code = int((exit_text or "").strip())
    except ValueError:
        return None
    if code != 0 and not (completion or "").strip():
        return f"exit {code} with empty completion"
    return None


def parse_gnu_time(text):
    cpu = re.search(r"Percent of CPU this job got:\s*([0-9.]+)\s*%", text or "")
    return {
        "elapsed_sec": parse_elapsed(text or ""),
        "user_sec": _float_field(text or "", "User time (seconds)"),
        "sys_sec": _float_field(text or "", "System time (seconds)"),
        "cpu_pct": float(cpu.group(1)) if cpu else None,
        "rss_kib": _int_field(text or "", "Maximum resident set size (kbytes)"),
        "major_faults": _int_field(text or "", "Major (requiring I/O) page faults"),
        "minor_faults": _int_field(text or "", "Minor (reclaiming a frame) page faults"),
        "voluntary_cs": _int_field(text or "", "Voluntary context switches"),
        "involuntary_cs": _int_field(text or "", "Involuntary context switches"),
        "fs_in": _int_field(text or "", "File system inputs"),
        "fs_out": _int_field(text or "", "File system outputs"),
        "exit_status": _int_field(text or "", "Exit status"),
        "term_signal": parse_signal(text),
    }


def parse_llama(text):
    text = text or ""
    out = {
        "prompt_tps": None,
        "gen_tps": None,
        "load_ms": None,
        "prompt_ms": None,
        "prompt_tokens": None,
        "eval_ms": None,
        "eval_tokens": None,
        "total_ms": None,
        "total_tokens": None,
        "llama_build": None,
    }
    footer = _FOOTER.search(text)
    if footer:
        out["prompt_tps"] = float(footer.group(1))
        out["gen_tps"] = float(footer.group(2))
    load = _LOAD.search(text)
    if load:
        out["load_ms"] = float(load.group(1))
    prompt = _PROMPT.search(text)
    if prompt:
        out["prompt_ms"] = float(prompt.group(1))
        out["prompt_tokens"] = int(prompt.group(2))
        out["prompt_tps"] = float(prompt.group(3))
    ev = _EVAL.search(text)
    if ev:
        out["eval_ms"] = float(ev.group(1))
        out["eval_tokens"] = int(ev.group(2))
        out["gen_tps"] = float(ev.group(3))
    total = _TOTAL.search(text)
    if total:
        out["total_ms"] = float(total.group(1))
        out["total_tokens"] = int(total.group(2))
    build = _BUILD.search(text)
    if build:
        out["llama_build"] = build.group(1)
    return out


def companion_text(directory):
    """stderr plus the llama log. Either file may be missing."""
    parts = []
    for name in ("stderr.txt", "llama.log"):
        path = directory / name
        if path.is_file():
            parts.append(path.read_text(errors="replace"))
    return "\n".join(parts)


def measure(time_text, completion, stderr=""):
    host = parse_gnu_time(time_text or "")
    host.update(parse_llama((completion or "") + "\n" + (stderr or "")))
    host["completion_chars"] = len(completion or "")
    tokens = host.get("eval_tokens")
    host["hit_cap"] = None if tokens is None else bool(tokens >= 512)
    return host
