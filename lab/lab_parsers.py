"""Pure parsers for the lab workflow. Standard library only. No I/O here."""
import hashlib
import json
import re

MEM_FIELDS = ("VmHWM", "VmRSS", "RssAnon", "RssFile", "RssShmem", "VmSwap")


# ---------------------------------------------------------------- help text

_FLAG_RE = re.compile(r"-{1,2}[A-Za-z][\w-]*")


def _left_part(stripped):
    """The option names on a help line, before the description column.

    Names are separated by ', ' but some builds pad with several spaces after
    the comma, so those gaps are closed first.
    """
    joined = re.sub(r",\s+", ", ", stripped)
    return re.split(r"\s{2,}", joined, maxsplit=1)[0]


def parse_help_flags(text):
    """Return the set of option names (like '-ctk' and '--cache-type-k').

    Only lines that start an option are read: indent of 2 or less and a
    leading dash. Wrapped description lines are indented further.
    """
    flags = set()
    for line in text.splitlines():
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        if indent > 2 or not stripped.startswith("-"):
            continue
        left = _left_part(stripped)
        for tok in re.split(r"[,\s]+", left):
            if _FLAG_RE.fullmatch(tok):
                flags.add(tok)
    return flags


def pick_flag(flags, *aliases):
    """First alias present in the build, or None."""
    for a in aliases:
        if a in flags:
            return a
    return None


def parse_help_choices(text, flag):
    """Values a flag accepts, read from its help entry.

    Handles two layouts:
      llama-bench:  -lm, --load-mode <auto|none|mmap>  (default: auto)
      llama-cli:    -lm, --load-mode MODE   ...
                                            - none: no special mode
    """
    lines = text.splitlines()
    for i, line in enumerate(lines):
        indent = len(line) - len(line.lstrip(" "))
        if indent > 2 or not line.strip().startswith("-"):
            continue
        left = _left_part(line.strip())
        toks = re.split(r"[,\s]+", left)
        if flag not in toks:
            continue
        m = re.search(r"<([^<>]*\|[^<>]*)>", line)
        if m:
            return m.group(1).split("|")
        m = re.search(r"\[([^\[\]]*\|[^\[\]]*)\]", line)
        if m:
            return m.group(1).split("|")
        out = []
        for nxt in lines[i + 1:]:
            n_indent = len(nxt) - len(nxt.lstrip(" "))
            if nxt.strip() and n_indent <= 2 and nxt.strip().startswith("-"):
                break
            mm = re.match(r"\s+- ([\w+.-]+):", nxt)
            if mm:
                out.append(mm.group(1))
        return out
    return []


def clean_help(text):
    """Drop backend loader chatter that sits above the real help text."""
    keep = [ln for ln in text.splitlines() if not ln.startswith("load_backend:")]
    return "\n".join(keep) + "\n"


# ---------------------------------------------------------------- /proc

def parse_proc_status(text):
    """Pick the memory fields (kB) out of /proc/<pid>/status text."""
    out = {}
    for line in text.splitlines():
        key, _, rest = line.partition(":")
        if key in MEM_FIELDS:
            parts = rest.split()
            if parts and parts[0].isdigit():
                out[key] = int(parts[0])
    return out


class PeakTracker:
    """Keeps the maximum seen for each memory field."""

    def __init__(self):
        self.peaks = {}
        self.samples = 0

    def update(self, fields):
        if not fields:
            return
        self.samples += 1
        for k, v in fields.items():
            if v > self.peaks.get(k, -1):
                self.peaks[k] = v

    def snapshot(self):
        return dict(self.peaks)

    def reset(self):
        self.peaks = {}
        self.samples = 0


def parse_meminfo(text):
    out = {}
    for line in text.splitlines():
        key, _, rest = line.partition(":")
        parts = rest.split()
        if parts and parts[0].isdigit():
            out[key] = int(parts[0])
    return out


def parse_lscpu(text):
    """Core and thread layout from `lscpu` output."""
    want = {
        "Architecture": "architecture",
        "Model name": "model_name",
        "CPU(s)": "cpus",
        "On-line CPU(s) list": "online_list",
        "Thread(s) per core": "threads_per_core",
        "Core(s) per socket": "cores_per_socket",
        "Socket(s)": "sockets",
        "L3 cache": "l3_cache",
        "Hypervisor vendor": "hypervisor",
    }
    out = {}
    for line in text.splitlines():
        key, sep, rest = line.partition(":")
        if sep and key.strip() in want:
            out.setdefault(want[key.strip()], rest.strip())
    return out


def parse_cpu_flags(text):
    """Sorted flag list from lscpu 'Flags:' (x86) or 'Features:' (arm)."""
    for line in text.splitlines():
        key, sep, rest = line.partition(":")
        if sep and key.strip() in ("Flags", "Features"):
            return sorted(set(rest.split()))
    return []


def parse_time_v(text):
    """Read GNU `time -v` output."""
    out = {}
    m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", text)
    if m:
        out["max_rss_kb"] = int(m.group(1))
    m = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\):\s*([\d:.]+)", text)
    if m:
        secs = 0.0
        for part in m.group(1).split(":"):
            secs = secs * 60 + float(part)
        out["elapsed_s"] = secs
    m = re.search(r"Exit status:\s*(\d+)", text)
    if m:
        out["exit_status"] = int(m.group(1))
    m = re.search(r"Command terminated by signal (\d+)", text)
    if m:
        out["signal"] = int(m.group(1))
    m = re.search(r"Major \(requiring I/O\) page faults:\s*(\d+)", text)
    if m:
        out["major_faults"] = int(m.group(1))
    m = re.search(r"Minor \(reclaiming a frame\) page faults:\s*(\d+)", text)
    if m:
        out["minor_faults"] = int(m.group(1))
    return out


def is_oom(exit_code, signal=None, time_info=None):
    """True for an out-of-memory kill: signal 9, exit 137 or -9."""
    if signal == 9 or exit_code in (137, -9):
        return True
    if time_info and (time_info.get("signal") == 9 or time_info.get("exit_status") == 137):
        return True
    return False


def parse_build(version_text):
    """('12904', 'b7a59f3f5') from `llama-cli --version` text."""
    m = re.search(r"version:\s*(\S+)\s*\(build\s*(\d+),\s*commit\s*(\w+)\)", version_text)
    if m:
        return {"version": m.group(1), "build": m.group(2), "commit": m.group(3)}
    m = re.search(r"build\s*(\d+)", version_text)
    return {"build": m.group(1)} if m else {}


# ---------------------------------------------------------------- llama-cli

_CLI_SUMMARY = re.compile(
    r"\[\s*Prompt:\s*([0-9.]+)\s*t/s\s*\|\s*Generation:\s*([0-9.]+)\s*t/s\s*\]")
_PROMPT_TIMING = re.compile(
    r"prompt eval time\s*=\s*(?P<ms>[0-9.]+) ms\s*/\s*(?P<n>\d+) tokens?\s*"
    r"\(.*?,\s*(?P<tps>[0-9.]+) tokens per second\)")
_GEN_TIMING = re.compile(
    r"\|\s+eval time\s*=\s*(?P<ms>[0-9.]+) ms\s*/\s*(?P<n>\d+) tokens?\s*"
    r"\(.*?,\s*(?P<tps>[0-9.]+) tokens per second\)")


def parse_cli_perf(stdout, stderr=""):
    """Speeds and token counts from a llama-cli run.

    Prefers the per-slot timing lines (they carry token counts). Falls back to
    the one-line summary that llama-cli prints on stdout.
    """
    out = {}
    both = stderr + "\n" + stdout
    pm = None
    for pm in _PROMPT_TIMING.finditer(both):
        pass
    if pm:
        out["prompt_tokens"] = int(pm.group("n"))
        out["prompt_tps"] = float(pm.group("tps"))
        out["prompt_ms"] = float(pm.group("ms"))
    gm = None
    for gm in _GEN_TIMING.finditer(both):
        pass
    if gm:
        out["gen_tokens"] = int(gm.group("n"))
        out["gen_tps"] = float(gm.group("tps"))
        out["gen_ms"] = float(gm.group("ms"))
    sm = None
    for sm in _CLI_SUMMARY.finditer(both):
        pass
    if sm:
        out.setdefault("prompt_tps", float(sm.group(1)))
        out.setdefault("gen_tps", float(sm.group(2)))
    return out


_NCTX_SLOT = re.compile(r"n_ctx_slot\s*=\s*(\d+)")
_NCTX_SEQ = re.compile(r"n_ctx_seq\s*\((\d+)\)")
_NCTX = re.compile(r"\bn_ctx\s*=\s*(\d+)")
_NCTX_TRAIN = re.compile(r"n_ctx_train\s*(?:=|\()\s*(\d+)")
_NSLOTS = re.compile(r"n_slots\s*=\s*(\d+)")


def parse_n_ctx(text):
    """Effective context the log reports. Slot value wins."""
    out = {}
    for key, rx in (("n_ctx_slot", _NCTX_SLOT), ("n_ctx_seq", _NCTX_SEQ),
                    ("n_ctx", _NCTX), ("n_ctx_train", _NCTX_TRAIN),
                    ("n_slots", _NSLOTS)):
        ms = rx.findall(text)
        if ms:
            out[key] = int(ms[-1])
    for key in ("n_ctx_slot", "n_ctx_seq", "n_ctx"):
        if key in out:
            out["effective"] = out[key]
            break
    return out


def extract_completion(stdout, prompt_text=""):
    """Model text from llama-cli stdout.

    stdout holds a banner, the echoed prompt after a '> ' line, the answer,
    then '[ Prompt: ...' and 'Exiting...'. Returns (text, how).
    """
    body = re.split(r"(?m)^\[ Prompt:", stdout)[0]
    body = re.split(r"(?m)^Exiting\.\.\.", body)[0]
    m = re.search(r"(?m)^> ", body)
    if not m:
        return body.strip("\n"), "fallback-body"
    rest = body[m.end():]
    p = prompt_text.strip()
    if p and rest.startswith(p):
        return rest[len(p):].strip("\n"), "prompt-echo"
    if p:
        last = p.splitlines()[-1].strip()
        idx = rest.find(last) if last else -1
        if idx >= 0:
            return rest[idx + len(last):].strip("\n"), "prompt-echo-last-line"
    nl = rest.find("\n")
    return (rest[nl + 1:] if nl >= 0 else "").strip("\n"), "first-line-dropped"


def first_diff_offset(a, b):
    """Index of the first differing character, or None when equal."""
    if a == b:
        return None
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    return n


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


# ---------------------------------------------------------------- llama-bench

def _json_slice(text, open_ch, close_ch):
    a = text.find(open_ch)
    b = text.rfind(close_ch)
    if a < 0 or b < a:
        raise ValueError("no JSON found")
    return json.loads(text[a:b + 1])


def parse_bench_json(text):
    """Rows from `llama-bench -o json`. Tolerates log lines around the array."""
    rows = _json_slice(text, "[", "]")
    return [r for r in rows if isinstance(r, dict)]


def summarize_bench(rows):
    """{threads: {pp_tps, pp_std, tg_tps, tg_std}} from llama-bench rows.

    A prompt row has n_prompt > 0 and n_gen == 0. A generation row is the
    reverse. Rows that mix both (-pg) are kept under 'mixed'.
    """
    out = {}
    for r in rows:
        t = r.get("n_threads")
        slot = out.setdefault(t, {})
        npp, ntg = r.get("n_prompt", 0), r.get("n_gen", 0)
        avg, std = r.get("avg_ts"), r.get("stddev_ts")
        if npp and not ntg:
            slot["pp_tps"], slot["pp_std"], slot["pp_tokens"] = avg, std, npp
        elif ntg and not npp:
            slot["tg_tps"], slot["tg_std"], slot["tg_tokens"] = avg, std, ntg
        else:
            slot["mixed_tps"] = avg
    return out


# ---------------------------------------------------------------- batched-bench

def parse_batched_jsonl(text):
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if "pl" in d and "pp" in d:
                rows.append(d)
    return rows


def parse_batched_md(text):
    """Fallback for the markdown table."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 10 and cells[0].isdigit():
            try:
                rows.append({
                    "pp": int(cells[0]), "tg": int(cells[1]), "pl": int(cells[2]),
                    "n_kv": int(cells[3]), "t_pp": float(cells[4]),
                    "speed_pp": float(cells[5]), "t_tg": float(cells[6]),
                    "speed_tg": float(cells[7]), "t": float(cells[8]),
                    "speed": float(cells[9]),
                })
            except ValueError:
                continue
    return rows


def parse_batched(text):
    return parse_batched_jsonl(text) or parse_batched_md(text)


def summarize_batched(rows):
    """{parallel level: total tok/s and parts}.

    'speed' is all tokens (prompt plus generated) over total time.
    'speed_tg' is generated tokens over generation time.
    """
    out = {}
    for r in rows:
        out[str(r["pl"])] = {
            "total_tps": r.get("speed"),
            "gen_tps": r.get("speed_tg"),
            "prompt_tps": r.get("speed_pp"),
            "t_s": r.get("t"),
            "pp": r.get("pp"), "tg": r.get("tg"), "n_kv": r.get("n_kv"),
        }
    return out


# ---------------------------------------------------------------- llama-server

def summarize_completion(resp):
    """Fields we keep from a llama-server /completion response."""
    timings = resp.get("timings") or {}
    stop_type = resp.get("stop_type")
    stopped_limit = resp.get("stopped_limit")
    if stopped_limit is None and stop_type is not None:
        stopped_limit = stop_type == "limit"
    prompt_n = timings.get("prompt_n", resp.get("tokens_evaluated"))
    return {
        "prompt_tokens_evaluated": prompt_n,
        "tokens_evaluated": resp.get("tokens_evaluated"),
        "cache_n": timings.get("cache_n"),
        "tokens_cached": resp.get("tokens_cached"),
        "predicted_n": timings.get("predicted_n", resp.get("tokens_predicted")),
        "gen_tps": timings.get("predicted_per_second"),
        "prompt_tps": timings.get("prompt_per_second"),
        "stop_type": stop_type,
        "stopped_limit": stopped_limit,
        "truncated": resp.get("truncated"),
        "content_sha256": sha256_text(resp.get("content") or ""),
    }


# ---------------------------------------------------------------- model files

_SPLIT_RE = re.compile(r"^(?P<stem>.*)-(?P<i>\d{5})-of-(?P<n>\d{5})\.gguf$")


def split_parts(filename):
    """All part names when `filename` is one part of a split GGUF."""
    m = _SPLIT_RE.match(filename)
    if not m:
        return [filename]
    n = int(m.group("n"))
    width = len(m.group("n"))
    return ["%s-%0*d-of-%0*d.gguf" % (m.group("stem"), width, i, width, n)
            for i in range(1, n + 1)]


def slug(text):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-").lower()[:60]
