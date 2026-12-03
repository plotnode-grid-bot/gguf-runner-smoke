#!/usr/bin/env python3
"""Generate candidate records for one model.

    python3 -m v3.gen.generate --model ID --out DIR [--tasks all|a,b] [--samples K]
        [--protocol v3-whole-fn-1|v3-body-only-1|v3-kill-mutant-1] [--n-predict N] [--slots S]
        [--task-source dir|mutants:FILE.jsonl]
        [--prompt-path prefill|plain|chat|raw] [--n-cmpl] [--dry-run]
        [--llama-bin llama-bin] [--model-path FILE] [--meta /tmp/model.meta.json]
        [--run-id ID] [--deadline-minutes M] [--server-url URL]
        [--sampler-json JSON] [--reasoning-json JSON] [--messages FILE] [--config-id ID]
        [--shard-index I --shard-count N]

Writes DIR/candidates/<model>/<task>/<sample_id>.json (one per sample, in the
v3/schema candidate shape) and DIR/gen/<model>/generation.json (machine,
architecture, model meta, settings, memory guard decision, server flags, wall
time, tokens, per-request cache numbers), plus the templated prompts and the
server log under DIR/gen/<model>/.

Settings (reasoning control, sampler for samples 1 and up, slots, context,
n_predict, end markers, prompt path) come from v3/models.json; command line
values override them. Sample 0 is always temperature 0 with seed 1. Samples
1..K-1 use the model's sampler with seeds 1001, 1002, ... Samples 1.. of a
task wait until sample 0 of that task is done, so their identical prompt can
come from the server's prompt cache.

Request paths, recorded per record as generation.path:
  prefill  /apply-template, then "```rust" + newline is appended (assistant
           prefill), tokenized once, sent to /completion. Stop on "\\n```".
  plain    /apply-template without the prefill. Stop on "\\n```\\n" only.
  chat     /v1/chat/completions. The server splits reasoning from the answer:
           the answer goes to raw_completion, the reasoning to reasoning_text.
           Used for harmony templates (gpt-oss), where a prefill is not possible.
  raw      no chat template: system and user text, then the prefill, as text.
A prefill request falls back to chat when the template turns out to be
harmony, and to raw when /apply-template fails. The fallback is recorded.

Task sources: by default tasks come from --tasks-dir (v3/tasks). With
--task-source mutants:FILE.jsonl they are mutant-killer task records (see
v3/realwork/prompts.py); the protocol is then v3-kill-mutant-1. A task source
only changes where tasks and prompts come from; request paths, settings and
records are the same.

--n-cmpl sends samples 1.. of a task as one /completion request with n_cmpl
(one prompt evaluation, several completions; b12904 gives completion i the
seed + i). Off by default.

Configurations (v3/configs, see v3/rounds/configs.py) pass their overrides
here: --sampler-json replaces the registry sampler for samples 1 and up,
--reasoning-json replaces the reasoning setting, and --config-id is recorded
in generation.json. --messages FILE gives ready-made chat messages per task
(protocol v3-repair-1; the file is made by v3/rounds/repair.py). The
generator never reads grades itself.

--shard-index I --shard-count N (N 2..8) runs only shard I of N: the task
ids are sorted and dealt round robin (v3/gen/shards.py), and generation.json,
prompts and logs go to DIR/gen/<model>/shards/s<I>/ with a "shard" entry
(index, count, tasks). Candidates still go to DIR/candidates/<model>/.
`python3 -m v3.gen.shards fold` joins the shards. Without these options (or
with N 1) nothing about the output changes.

--dry-run renders and saves the requests for one model, or for every registry
model with --model all, without starting a server. With --server-url it also
templates and tokenizes through that server, but never asks for a completion.

A request that fails or times out is written with stop_reason "error". It is
never dropped and it never stops the job. No model-written code is compiled
or run here, and nothing is graded. That is also why there is no
--stop-when-solved option: generation cannot know what is solved.
"""
import argparse
import hashlib
import importlib.util
import json
import platform
import re
import shlex
import sys
import threading
import time
import traceback
import urllib.error
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.eval.extract import find_blocks, normalize  # noqa: E402
from v3.eval.rustlex import defines_fn, tokenize as rust_tokenize  # noqa: E402
from v3.gen import memory as M  # noqa: E402
from v3.gen import prompts as P  # noqa: E402
from v3.gen import registry as R  # noqa: E402
from v3.gen import shards as SH  # noqa: E402
from v3.gen.ggufmeta import kv_shape_of_file  # noqa: E402
from v3.gen.heartbeat import Heartbeat  # noqa: E402
from v3.gen.server import LlamaServer, ServerError, http_json, install_sigterm_handler  # noqa: E402
from v3.schema.candidate import MAX_COMPLETION_BYTES, CandidateError, is_id, validate_candidate  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "v3-generation-2"
GREEDY_SEED = 1
SAMPLE_SEED_BASE = 1000
SAMPLE_TEMPERATURE = 0.7
NO_PENALTIES = {"repeat_penalty": 1.0, "presence_penalty": 0.0, "frequency_penalty": 0.0, "dry_multiplier": 0.0}
FENCE_LINE_RE = re.compile(r"^[ \t]*(```|~~~)[^\n]*\n")
TIMING_KEYS = ("prompt_n", "prompt_ms", "prompt_per_second", "predicted_n", "predicted_ms",
               "predicted_per_second", "cache_n")
MAX_REASONING_BYTES = 200_000
MESSAGES_SCHEMA = "v3-messages-1"
MAX_MESSAGES_BYTES = 8_000_000
MAX_MESSAGE_CHARS = 64_000


# ---------------------------------------------------------------- plan

def sample_plan(k, temperature=SAMPLE_TEMPERATURE):
    """Sample ids, temperatures and seeds. Sample 0 is greedy."""
    if k < 1:
        raise ValueError("samples must be at least 1")
    plan = [{"sample_id": "s0", "temperature": 0.0, "seed": GREEDY_SEED}]
    for i in range(1, k):
        plan.append({"sample_id": f"s{i}", "temperature": temperature, "seed": SAMPLE_SEED_BASE + i})
    return plan


def resolve_tasks(tasks_dir, spec):
    tasks_dir = Path(tasks_dir)
    have = sorted(p.name for p in tasks_dir.iterdir() if (p / "task.json").is_file())
    if spec.strip() == "all":
        return have
    want = [t.strip() for t in spec.split(",") if t.strip()]
    unknown = [t for t in want if t not in have]
    if unknown or not want:
        raise SystemExit(f"unknown tasks: {', '.join(unknown) or '(none given)'}")
    return list(dict.fromkeys(want))


class DirTaskSource:
    """Tasks from a directory of task dirs (v3/tasks). The default task source.

    A task source has: protocols, default_protocol, resolve(spec) -> ids,
    load(id) -> task dict (id, entry, signature, ...), and
    build_messages(task, protocol, system_line) -> chat messages.
    """

    kind = "dir"
    protocols = tuple(sorted(P.PROTOCOLS))
    default_protocol = P.DEFAULT_PROTOCOL

    def __init__(self, tasks_dir):
        self.tasks_dir = Path(tasks_dir)

    def resolve(self, spec):
        return resolve_tasks(self.tasks_dir, spec)

    def load(self, task_id):
        return P.load_task(self.tasks_dir / task_id)

    def build_messages(self, task, protocol, system_line=None):
        return P.build_messages(task, protocol, system_line)


def load_task_source(spec, tasks_dir):
    """None or "dir" -> DirTaskSource(tasks_dir); "mutants:FILE.jsonl" -> mutant task records."""
    if not spec or spec == "dir":
        return DirTaskSource(tasks_dir)
    kind, _, arg = spec.partition(":")
    if kind == "mutants" and arg:
        from v3.realwork.prompts import MutantTaskSource
        return MutantTaskSource(arg)
    if kind == "quorra" and arg:
        from v3.jobs.quorra.source import QuorraTaskSource
        return QuorraTaskSource(arg)
    if kind == "saw" and arg:
        from v3.jobs.saw.source import SawTaskSource
        return SawTaskSource(arg)
    raise SystemExit(f"unknown task source {spec!r} (use dir, mutants:FILE.jsonl, quorra:DIR or saw:DEFS)")


def job_order(task_ids, plan, parallel, group=1):
    """Jobs (task, first sample index, count) and their dependency.

    Tasks go in groups of `parallel`. Within a group, all first samples come
    first, then the later samples. A job for samples > 0 depends on sample 0 of
    the same task. With group > 1 the later samples of a task are sent in
    chunks of up to `group` completions per request (n_cmpl).
    """
    jobs, deps = [], {}
    k = len(plan)
    group = max(1, group)
    for g in range(0, len(task_ids), max(1, parallel)):
        names = task_ids[g:g + parallel]
        for t in names:
            jobs.append((t, 0, 1))
            deps[(t, 0, 1)] = None
        later = []
        for t in names:
            chunks = [(t, s, min(group, k - s)) for s in range(1, k, group)]
            later.append(chunks)
        # Interleave tasks: first chunk of every task, then the second chunk, ...
        for i in range(max((len(c) for c in later), default=0)):
            for chunks in later:
                if i < len(chunks):
                    jobs.append(chunks[i])
                    deps[chunks[i]] = (chunks[i][0], 0, 1)
    return jobs, deps


class Scheduler:
    """Hands out jobs in order, holding back a job until its dependency is done."""

    def __init__(self, jobs, deps):
        self.pending = list(jobs)
        self.deps = deps
        self.done = set()
        self.cond = threading.Condition()

    def next(self):
        with self.cond:
            while self.pending:
                for i, job in enumerate(self.pending):
                    dep = self.deps.get(job)
                    if dep is None or dep in self.done:
                        return self.pending.pop(i)
                self.cond.wait(timeout=1.0)
            return None

    def finish(self, job):
        with self.cond:
            self.done.add(job)
            self.cond.notify_all()


# ---------------------------------------------------------------- messages file

def load_messages(path, protocol):
    """Read a --messages file: {"schema", "protocol", "tasks": {task: [messages]}}.

    Returns {task_id: messages}. Raises ValueError on any shape problem.
    """
    data = Path(path).read_bytes()
    if len(data) > MAX_MESSAGES_BYTES:
        raise ValueError("messages file too large")
    obj = json.loads(data.decode("utf-8"))
    if not isinstance(obj, dict) or obj.get("schema") != MESSAGES_SCHEMA:
        raise ValueError(f"messages file needs schema {MESSAGES_SCHEMA}")
    if obj.get("protocol") != protocol:
        raise ValueError(f"messages file is for protocol {obj.get('protocol')!r}, not {protocol!r}")
    tasks = obj.get("tasks")
    if not isinstance(tasks, dict):
        raise ValueError("messages file has no tasks object")
    out = {}
    for task_id, messages in tasks.items():
        if not is_id(task_id):
            raise ValueError(f"bad task id {task_id!r} in messages file")
        ok = isinstance(messages, list) and 1 <= len(messages) <= 8 and all(
            isinstance(m, dict) and set(m) == {"role", "content"} and m["role"] in ("system", "user", "assistant")
            and isinstance(m["content"], str) and len(m["content"]) <= MAX_MESSAGE_CHARS for m in messages)
        if not ok or messages[-1]["role"] != "user":
            raise ValueError(f"bad messages for task {task_id}")
        out[task_id] = [dict(m) for m in messages]
    return out


def task_messages(task_id, task, cfg, external=None):
    """Messages for one task: from the --messages file when given, else built here."""
    if external is not None:
        if task_id not in external:
            raise ValueError(f"no messages for task {task_id} in the messages file")
        messages = [dict(m) for m in external[task_id]]
        if cfg.system_line and messages[0]["role"] == "system":
            messages[0]["content"] = messages[0]["content"].rstrip() + "\n" + cfg.system_line.strip()
        return messages
    return P.build_messages(task, cfg.protocol, cfg.system_line)


# ---------------------------------------------------------------- settings

class Config:
    """Settings for one model run: registry values with command line overrides."""

    def __init__(self, model, protocol, settings, source, n_predict=None, slots=None, slot_ctx=None,
                 prompt_path=None, n_cmpl=False, threads=4):
        self.model = model
        self.protocol = protocol
        self.settings = settings
        self.source = source
        self.n_predict = n_predict or settings["n_predict"]
        self.slots = slots or settings["slots"]
        self.slot_ctx = slot_ctx or settings["slot_ctx"]
        self.path = prompt_path or settings["prompt_path"]
        self.n_cmpl = n_cmpl
        self.threads = threads
        self.sampler = dict(settings["sampler"])
        self.reasoning = dict(settings["reasoning"])
        self.extra_stop = list(settings["extra_stop"])

    @property
    def system_line(self):
        return self.reasoning["value"] if self.reasoning["mode"] == "system_line" else None

    @property
    def effort(self):
        return self.reasoning["value"] if self.reasoning["mode"] == "effort" else None

    def server_options(self):
        return {"reasoning_off": self.reasoning["mode"] != "effort",
                "reasoning_budget": self.settings["reasoning_budget"],
                "jinja": self.settings["jinja"]}

    def label(self):
        return f"{self.model} / {self.protocol} / {self.path} / {R.sampler_label(self.sampler)}"

    def describe(self):
        return {"model": self.model, "protocol": self.protocol, "settings_source": self.source,
                "requested_path": self.path, "n_predict": self.n_predict, "slots": self.slots,
                "slot_ctx": self.slot_ctx, "sampler": self.sampler, "reasoning": self.reasoning,
                "reasoning_budget": self.settings["reasoning_budget"], "jinja": self.settings["jinja"],
                "extra_stop": self.extra_stop, "n_cmpl": self.n_cmpl, "note": self.settings.get("note", ""),
                "configuration": self.label()}


# ---------------------------------------------------------------- server calls

class Client:
    """HTTP calls to llama-server. base_url may be a callable, so a restarted
    server on a new port is picked up."""

    def __init__(self, base_url, request_timeout):
        self._base = base_url
        self.request_timeout = request_timeout

    @property
    def base_url(self):
        base = self._base() if callable(self._base) else self._base
        return base.rstrip("/")

    def apply_template(self, messages, kwargs=None, effort=None):
        body = {"messages": messages, "chat_template_kwargs": dict(kwargs if kwargs is not None else P.TEMPLATE_KWARGS)}
        if effort:
            body["reasoning_effort"] = effort
        r = http_json(self.base_url + "/apply-template", body, timeout=120)
        prompt = r.get("prompt")
        if not isinstance(prompt, str) or not prompt:
            raise ValueError("apply-template returned no prompt")
        return prompt

    def tokenize(self, text, add_special):
        r = http_json(self.base_url + "/tokenize",
                      {"content": text, "add_special": add_special, "parse_special": True}, timeout=120)
        toks = r.get("tokens")
        if not isinstance(toks, list) or not all(isinstance(t, int) for t in toks):
            raise ValueError("tokenize returned no token list")
        return toks

    def completion(self, body):
        return http_json(self.base_url + "/completion", body, timeout=self.request_timeout)

    def chat(self, body):
        return http_json(self.base_url + "/v1/chat/completions", body, timeout=self.request_timeout)


def looks_harmony(templated):
    """True for a harmony (gpt-oss) prompt, where the reply starts with a channel header."""
    return "<|channel|>" in templated or templated.rstrip().endswith("<|start|>assistant")


def tokens_once(client, text, out):
    """Tokenize the prompt; drop a doubled leading BOS. Falls back to text."""
    try:
        with_special = client.tokenize(text, True)
        plain = client.tokenize(text, False)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        out.update(prompt=text, method=out["method"] + "+text", tokenize_error=str(exc)[:200])
        return out
    toks = with_special
    if len(toks) >= 2 and toks[0] == toks[1] and plain[:1] == toks[:1]:
        toks = toks[1:]
        out["bos_deduped"] = True
    out.update(prompt=toks, method=out["method"] + "+tokens", n_tokens=len(toks))
    return out


def prepare_prompt(client, messages, path="prefill", kwargs=None, effort=None):
    """Return a dict describing how to send this prompt.

    Keys: path (the path actually used), method, text (the prompt text when
    known), prompt (tokens or text, for /completion paths), messages (chat
    path), bos_deduped, notes (fallbacks taken).
    """
    out = {"path": path, "method": path, "text": None, "bos_deduped": False, "notes": [], "messages": messages}
    if path == "chat":
        out["method"] = "chat-endpoint"
        if client is not None:
            # Only to save the prompt for inspection; the chat endpoint templates it again.
            try:
                out["text"] = client.apply_template(messages, kwargs, effort)
            except (urllib.error.URLError, OSError, ValueError) as exc:
                out["notes"].append(f"apply-template failed ({str(exc)[:120]}); prompt text not saved")
        return out
    if path == "raw":
        out.update(text=P.raw_prompt(messages), method="raw-text")
        out["prompt"] = out["text"]
        return out
    if client is None:
        out.update(method="apply-template (dry run, not rendered)", prompt=None)
        return out
    try:
        templated = client.apply_template(messages, kwargs, effort)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        out["notes"].append(f"apply-template failed ({str(exc)[:120]}); fell back to raw")
        out.update(path="raw", text=P.raw_prompt(messages), method="raw-text")
        out["prompt"] = out["text"]
        return out
    if looks_harmony(templated):
        out["notes"].append("harmony template: assistant prefill is not possible; used the chat endpoint")
        out.update(path="chat", method="chat-endpoint", text=templated)
        return out
    out["text"] = templated + (P.PREFILL if path == "prefill" else "")
    out["method"] = "apply-template"
    return tokens_once(client, out["text"], out)


def sampler_fields(cfg, temperature):
    fields = {"temperature": temperature, "top_k": cfg.sampler["top_k"], "top_p": cfg.sampler["top_p"],
              "min_p": cfg.sampler["min_p"]}
    fields.update(NO_PENALTIES)
    return fields


def completion_body(prep, cfg, sample, count=1):
    body = {"prompt": prep["prompt"], "n_predict": cfg.n_predict, "seed": sample["seed"],
            "stop": list(P.stop_strings(prep["path"], cfg.extra_stop)), "cache_prompt": True, "stream": False}
    body.update(sampler_fields(cfg, sample["temperature"]))
    if count > 1:
        body["n_cmpl"] = count
    return body


def chat_body(prep, cfg, sample):
    body = {"messages": prep["messages"], "max_tokens": cfg.n_predict, "seed": sample["seed"],
            "stop": list(P.stop_strings("chat", cfg.extra_stop)), "cache_prompt": True, "stream": False,
            "chat_template_kwargs": P.template_kwargs(cfg.reasoning)}
    if cfg.effort:
        body["reasoning_effort"] = cfg.effort
    body.update(sampler_fields(cfg, sample["temperature"]))
    return body


def results_of_completion(resp, count, seed):
    """Normalize a /completion answer (one object, or a list for n_cmpl) to result dicts."""
    items = resp if isinstance(resp, list) else [resp]
    out = []
    for pos, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get("content"), str):
            raise ValueError("completion result has no content string")
        index = item.get("index") if isinstance(item.get("index"), int) else pos
        gs = item.get("generation_settings") or {}
        out.append({
            "index": index, "content": item["content"], "stop_type": item.get("stop_type"),
            "stopped_limit": item.get("stopped_limit"), "stopping_word": item.get("stopping_word") or "",
            "tokens_predicted": item.get("tokens_predicted"), "tokens_evaluated": item.get("tokens_evaluated"),
            "timings": item.get("timings") or {}, "id_slot": item.get("id_slot"), "truncated": item.get("truncated"),
            "seed_used": gs.get("seed") if isinstance(gs.get("seed"), int) else seed + index,
            "reasoning_text": None,
        })
    out.sort(key=lambda r: r["index"])
    if len(out) > count:
        out = out[:count]
    return out


def results_of_chat(resp, seed):
    choices = resp.get("choices") if isinstance(resp, dict) else None
    if not choices or not isinstance(choices[0], dict):
        raise ValueError("chat response has no choices")
    msg = choices[0].get("message") or {}
    content = msg.get("content")
    if content is None:
        content = ""
    if not isinstance(content, str):
        raise ValueError("chat response content is not text")
    finish = choices[0].get("finish_reason")
    usage = resp.get("usage") or {}
    reasoning = msg.get("reasoning_content")
    return [{
        "index": 0, "content": content, "stop_type": {"length": "limit", "stop": "eos"}.get(finish, finish),
        "stopped_limit": finish == "length", "stopping_word": "", "finish_reason": finish,
        "tokens_predicted": usage.get("completion_tokens"), "tokens_evaluated": usage.get("prompt_tokens"),
        "timings": resp.get("timings") or {}, "id_slot": None, "truncated": None, "seed_used": seed,
        "reasoning_text": reasoning if isinstance(reasoning, str) else None,
    }]


def stop_reason_of(resp):
    stop_type = resp.get("stop_type")
    if stop_type == "limit" or resp.get("stopped_limit") is True:
        return "length"
    if stop_type in ("eos", "word") or resp.get("stopped_eos") or resp.get("stopped_word"):
        return "stop"
    return "unknown"


def _first_block_body(text):
    """Text of the first fenced block, its completeness, or (text, None) with no fence."""
    blocks, saw = find_blocks(normalize(text))
    if not saw or not blocks:
        return text, None
    return blocks[0].text, blocks[0].complete


def compose(protocol, task, content, stop_type, stopping_word, path="prefill"):
    """Return (raw_completion, wrapped_completion or None, prefill_echo).

    prefill and raw paths: raw_completion is the whole assistant turn: the
    prefilled opening fence, the generated text, and the closing fence when
    that is what stopped it. When the model repeats the opening fence itself,
    the prefill is not added a second time (prefill_echo is then true).
    plain path: the reply as generated, plus the closing fence when the stop
    string ate it. chat path: the final answer exactly as the server gave it.
    """
    echo = False
    if path in ("prefill", "raw"):
        echo = bool(FENCE_LINE_RE.match(content))
        tail = P.FENCE_STOP if (stop_type == "word" and stopping_word == P.FENCE_STOP) else ""
        raw = ("" if echo else P.PREFILL) + content + tail
        body = FENCE_LINE_RE.sub("", content, count=1) if echo else content
        complete = stop_type != "limit"
    elif path == "plain":
        tail = P.FENCE_STOP if (stop_type == "word" and stopping_word == P.PLAIN_FENCE_STOP) else ""
        raw = content + tail
        body, complete = _first_block_body(raw)
        complete = (stop_type != "limit") if complete is None else complete
    else:
        raw = content
        body, complete = _first_block_body(raw)
        complete = (stop_type != "limit") if complete is None else complete
    wrapped = None
    if protocol == P.BODY_ONLY:
        if not complete or defines_fn(rust_tokenize(body), task["entry"]):
            wrapped = raw
        else:
            wrapped = P.wrap_body(body, task["signature"])
    return raw, wrapped, echo


def clip_utf8(text, limit):
    data = text.encode("utf-8", "surrogatepass")
    if len(data) <= limit:
        return text, False
    return data[:limit].decode("utf-8", "ignore"), True


# ---------------------------------------------------------------- records

def base_record(model, task_id, sample, protocol, ctx):
    return {
        "model": model, "task": task_id, "sample_id": sample["sample_id"], "protocol": protocol,
        "raw_completion": "", "stop_reason": "error",
        "temperature": sample["temperature"], "seed": sample["seed"],
        "prompt_sha256": None, "tokens": None, "timings": None,
        "llama_build": ctx.get("llama_build"), "gguf_sha256": ctx.get("gguf_sha256"),
        "cpu": ctx.get("cpu"), "run_id": ctx.get("run_id"),
    }


def write_record(path, rec, extra):
    """Validate and write. A record that fails validation becomes an error record."""
    try:
        clean = validate_candidate(rec)
    except CandidateError as exc:
        fallback = dict(rec, raw_completion="", stop_reason="error", tokens=None, timings=None)
        extra = dict(extra, error=f"record failed validation: {exc}")
        clean = validate_candidate(fallback)
    out = dict(clean)
    out.update(extra)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return out


# ---------------------------------------------------------------- the run

class Run:
    def __init__(self, args, cfg, tasks, plan, ctx, client, server=None, source=None):
        self.args = args
        self.source = source
        self.cfg = cfg
        self.tasks = tasks
        self.plan = plan
        self.ctx = ctx
        self.client = client
        self.server = server
        self.prompts = {}
        self.prompt_locks = {t: threading.Lock() for t in tasks}
        self.lock = threading.Lock()
        self.per_request = []
        self.paths_used = {}
        self.restarts_left = args.restarts
        self.restart_lock = threading.Lock()
        self.server_dead = False
        self.deadline = (time.monotonic() + args.deadline_minutes * 60) if args.deadline_minutes else None
        self.cand_dir = Path(args.out) / "candidates" / cfg.model
        self.gen_dir = SH.gen_dir(args.out, cfg.model, getattr(args, "shard_index", 0),
                                  getattr(args, "shard_count", 1))

    def prompt_for(self, task_id):
        with self.prompt_locks[task_id]:
            if task_id not in self.prompts:
                task = self.tasks[task_id]
                ext = getattr(self.args, "external_messages", None)
                if ext is not None or self.source is None:
                    messages = task_messages(task_id, task, self.cfg, ext)
                else:
                    messages = self.source.build_messages(task, self.cfg.protocol, self.cfg.system_line)
                prep = prepare_prompt(self.client, messages, self.cfg.path,
                                      P.template_kwargs(self.cfg.reasoning), self.cfg.effort)
                prep["messages_sha256"] = P.messages_sha256(messages, self.cfg.protocol)
                if prep.get("text"):
                    pdir = self.gen_dir / "prompts"
                    pdir.mkdir(parents=True, exist_ok=True)
                    (pdir / f"{task_id}.txt").write_text(prep["text"], encoding="utf-8")
                with self.lock:
                    self.paths_used[prep["path"]] = self.paths_used.get(prep["path"], 0) + 1
                self.prompts[task_id] = prep
            return self.prompts[task_id]

    def _settle(self, seconds=5.0):
        """After a broken connection, wait until the server is either healthy or gone.

        A server that is dying can still look alive for a moment.
        """
        if self.server is None:
            return
        end = time.monotonic() + seconds
        while time.monotonic() < end and self.server.alive():
            try:
                if http_json(self.server.base_url + "/health", timeout=2).get("status") == "ok":
                    return
            except (urllib.error.URLError, OSError, ValueError):
                pass
            time.sleep(0.2)

    def _check_server(self):
        """"up" or "down". Restarts a dead server when restarts are left."""
        if self.server is None:
            return "up"
        with self.restart_lock:
            if self.server_dead:
                return "down"
            if self.server.alive():
                return "up"
            if self.restarts_left <= 0:
                self.server_dead = True
                return "down"
            self.restarts_left -= 1
            try:
                self.server.restart()
                return "up"
            except ServerError:
                self.server_dead = True
                return "down"

    def _request(self, task_id, samples):
        """Send one request for `samples` (one, or several with n_cmpl).

        Returns (results, prep, body, error). Retries once when the server died
        during the request and was restarted.
        """
        error, prep, body = None, None, None
        attempts = 0
        for attempt in range(2):
            attempts = attempt + 1
            starts_before = self.server.starts if self.server is not None else 0
            try:
                prep = self.prompt_for(task_id)
                first = samples[0]
                if prep["path"] == "chat":
                    body = chat_body(prep, self.cfg, first)
                    results = results_of_chat(self.client.chat(body), first["seed"])
                else:
                    body = completion_body(prep, self.cfg, first, len(samples))
                    results = results_of_completion(self.client.completion(body), len(samples), first["seed"])
                return results, prep, body, None, attempts
            except urllib.error.HTTPError as exc:
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", "replace")[:300]
                except OSError:
                    pass
                error = f"HTTP {exc.code}: {detail}"
            except Exception as exc:  # noqa: BLE001 - a request must never crash the job
                error = f"{type(exc).__name__}: {str(exc)[:300]}"
                self._settle()
            if self._check_server() == "down":
                error += " (llama-server is down)"
                break
            if self.server is None or self.server.starts == starts_before:
                break
            # The server died during this request and was restarted: try once more.
        return None, prep, body, error, attempts

    def one(self, job):
        task_id, start, count = job
        samples = self.plan[start:start + count]
        t0 = time.monotonic()
        error = None
        results, prep, body, attempts = None, None, None, 0
        if self.deadline is not None and time.monotonic() > self.deadline:
            error = "not run: generation deadline reached"
        elif self.server_dead:
            error = "not run: llama-server is down"
        else:
            prep_path = None
            try:
                prep_path = self.prompt_for(task_id)["path"]
            except Exception:  # noqa: BLE001 - _request records the error
                pass
            if count > 1 and prep_path == "chat":
                # n_cmpl is for /completion only: send the samples one by one.
                results, error = [], None
                for s in samples:
                    res, prep, body, err, attempts = self._request(task_id, [s])
                    if res:
                        results.append(dict(res[0], index=len(results), seed_used=s["seed"],
                                            body_sha=P.prompt_sha256(body)))
                    else:
                        results.append({"error": err, "index": len(results)})
            else:
                results, prep, body, error, attempts = self._request(task_id, samples)
        wall = time.monotonic() - t0
        rows = []
        for i, sample in enumerate(samples):
            res = results[i] if results and i < len(results) else None
            err = error
            if res is not None and "error" in res:
                err, res = res["error"], None
            if res is None and err is None:
                err = f"n_cmpl answer had {len(results or [])} results for {count} samples"
            rows.append(self._write(task_id, sample, res, prep, body, err, wall, attempts, i, count))
        return rows

    def _write(self, task_id, sample, res, prep, body, error, wall, attempts, index, count):
        task = self.tasks[task_id]
        rec = base_record(self.cfg.model, task_id, sample, self.cfg.protocol, self.ctx)
        info = {"prefill": P.PREFILL if (prep or {}).get("path") in ("prefill", "raw") else None,
                "attempts": attempts, "wall_s": round(wall, 3)}
        extra = {"generation": info}
        if prep is not None:
            info.update(path=prep["path"], prompt_method=prep["method"], bos_deduped=prep["bos_deduped"],
                        messages_sha256=prep.get("messages_sha256"), notes=prep["notes"])
        if body is not None:
            rec["prompt_sha256"] = (res or {}).get("body_sha") or P.prompt_sha256(body)
        if count > 1:
            info["n_cmpl"] = {"index": index, "count": count}
        if res is not None:
            path = prep["path"]
            raw, wrapped, echo = compose(self.cfg.protocol, task, res["content"], res["stop_type"],
                                         res["stopping_word"], path)
            raw, clipped = clip_utf8(raw, MAX_COMPLETION_BYTES)
            timings = res["timings"]
            t = {k: timings[k] for k in TIMING_KEYS if isinstance(timings.get(k), (int, float))
                 and not isinstance(timings.get(k), bool)}
            t["wall_s"] = round(wall, 3)
            gen_n = res["tokens_predicted"] if res["tokens_predicted"] is not None else timings.get("predicted_n")
            prompt_total = res["tokens_evaluated"]
            rec.update(raw_completion=raw, stop_reason=stop_reason_of(res), timings=t,
                       seed=res["seed_used"] if isinstance(res["seed_used"], int) else sample["seed"],
                       tokens={"prompt": prompt_total if isinstance(prompt_total, int) else None,
                               "generated": gen_n if isinstance(gen_n, int) else None})
            info.update(stop_type=res["stop_type"], stopping_word=res["stopping_word"], prefill_echo=echo,
                        prompt_truncated=res["truncated"], id_slot=res["id_slot"], clipped=clipped)
            if res.get("finish_reason") is not None:
                info["finish_reason"] = res["finish_reason"]
            if wrapped is not None:
                extra["wrapped_completion"] = clip_utf8(wrapped, MAX_COMPLETION_BYTES)[0]
            if res.get("reasoning_text") is not None:
                extra["reasoning_text"] = clip_utf8(res["reasoning_text"], MAX_REASONING_BYTES)[0]
        else:
            info["error"] = error
        path = self.cand_dir / task_id / f"{sample['sample_id']}.json"
        written = write_record(path, rec, extra)
        timings = written.get("timings") or {}
        row = {"task": task_id, "sample_id": sample["sample_id"], "stop_reason": written["stop_reason"],
               "stop_type": info.get("stop_type"), "path": info.get("path"), "wall_s": info["wall_s"],
               "cache_n": timings.get("cache_n"), "prompt_n": timings.get("prompt_n"),
               "prompt_tokens": (written.get("tokens") or {}).get("prompt"),
               "generated": (written.get("tokens") or {}).get("generated"),
               "id_slot": info.get("id_slot"), "attempts": info["attempts"], "n_cmpl": count,
               "reasoning_chars": len(extra.get("reasoning_text") or ""),
               "error": written.get("generation", {}).get("error") or info.get("error")}
        with self.lock:
            self.per_request.append(row)
        return row

    def run(self, parallel):
        group = parallel if self.cfg.n_cmpl else 1
        jobs, deps = job_order(list(self.tasks), self.plan, parallel, group)
        sched = Scheduler(jobs, deps)

        def worker():
            while True:
                job = sched.next()
                if job is None:
                    return
                try:
                    self.one(job)
                except Exception:  # noqa: BLE001 - last line of defence: still write a record
                    task_id, start, count = job
                    err = "generator error: " + traceback.format_exc()[-400:]
                    for sample in self.plan[start:start + count]:
                        rec = base_record(self.cfg.model, task_id, sample, self.cfg.protocol, self.ctx)
                        write_record(self.cand_dir / task_id / f"{sample['sample_id']}.json", rec,
                                     {"generation": {"error": err}})
                        with self.lock:
                            self.per_request.append({"task": task_id, "sample_id": sample["sample_id"],
                                                     "stop_reason": "error", "error": err})
                finally:
                    sched.finish(job)

        threads = [threading.Thread(target=worker, daemon=True) for _ in range(max(1, parallel))]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        return sorted(self.per_request, key=lambda r: (r["task"], r["sample_id"]))


def totals(rows):
    out = {"requests": len(rows), "by_stop_reason": {}, "generated_tokens": 0, "prompt_tokens": 0,
           "prompt_tokens_evaluated": 0, "cache_n": 0, "errors": 0}
    for r in rows:
        out["by_stop_reason"][r["stop_reason"]] = out["by_stop_reason"].get(r["stop_reason"], 0) + 1
        for key, src in (("generated_tokens", "generated"), ("prompt_tokens", "prompt_tokens"),
                         ("prompt_tokens_evaluated", "prompt_n"), ("cache_n", "cache_n")):
            if isinstance(r.get(src), int):
                out[key] += r[src]
        if r["stop_reason"] == "error":
            out["errors"] += 1
    return out


def load_machine_info():
    path = ROOT / "scripts" / "machine_info.py"
    spec = importlib.util.spec_from_file_location("v3_machine_info", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_model_env(path):
    values = {}
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                parts = shlex.split(v)
                values[k.strip()] = parts[0] if parts else ""
    except OSError:
        pass
    return values


def build_ctx(args, machine, server_info):
    meta = machine.get("model_meta") or {}
    build = (server_info or {}).get("build") or {}
    llama_build = None
    if build.get("build"):
        llama_build = f"b{build['build']}" + (f"-{build['commit']}" if build.get("commit") else "")
    gguf = meta.get("gguf_sha256")
    return {"llama_build": llama_build, "gguf_sha256": gguf if isinstance(gguf, str) and len(gguf) == 64 else None,
            "cpu": (machine.get("cpu") or None), "run_id": args.run_id}


def apply_overrides(settings, sampler_json=None, reasoning_json=None):
    """Lay a configuration's sampler and reasoning overrides over the settings, then check them."""
    if sampler_json:
        sampler = json.loads(sampler_json)
        if not isinstance(sampler, dict):
            raise R.RegistryError("--sampler-json must be an object")
        settings["sampler"] = dict(settings["sampler"], **sampler)
    if reasoning_json:
        reasoning = json.loads(reasoning_json)
        if not isinstance(reasoning, dict):
            raise R.RegistryError("--reasoning-json must be an object")
        settings["reasoning"] = reasoning
    return R.check_settings(settings, "configuration override")


def make_config(args, reg, model):
    settings, source = R.settings_for(model, reg)
    if getattr(args, "sampler_json", None) or getattr(args, "reasoning_json", None):
        settings = apply_overrides(settings, args.sampler_json, args.reasoning_json)
        source += "+configuration"
    cfg = Config(model, args.protocol, settings, source, n_predict=args.n_predict, slots=args.slots,
                 slot_ctx=args.slot_ctx, prompt_path=args.prompt_path, n_cmpl=args.n_cmpl, threads=args.threads)
    if getattr(args, "no_prefill", False) and cfg.path == "prefill":
        cfg.path = "plain"      # the task source's replies are not code: no code-fence prefill
    return cfg


# ---------------------------------------------------------------- dry run

def dry_run(args, reg, tasks, plan, source=None):
    """Render and save every request for each model, without generating."""
    models = sorted(reg["models"]) if args.model == "all" else [args.model]
    client = Client(args.server_url, args.request_timeout) if args.server_url else None
    report = {}
    for model in models:
        cfg = make_config(args, reg, model)
        mdir = Path(args.out) / "dry-run" / model
        mdir.mkdir(parents=True, exist_ok=True)
        paths = {}
        for task_id, task in tasks.items():
            ext = getattr(args, "external_messages", None)
            if ext is not None:
                messages = task_messages(task_id, task, cfg, ext)
            else:
                messages = (source or DirTaskSource(args.tasks_dir)).build_messages(task, cfg.protocol, cfg.system_line)
            prep = prepare_prompt(client, messages, cfg.path, P.template_kwargs(cfg.reasoning), cfg.effort)
            bodies = []
            for sample in plan[:2]:
                if prep["path"] == "chat":
                    bodies.append(chat_body(prep, cfg, sample))
                else:
                    bodies.append(completion_body(prep, cfg, sample))
            doc = {"model": model, "task": task_id, "configuration": cfg.label(), "path": prep["path"],
                   "method": prep["method"], "notes": prep["notes"], "bos_deduped": prep["bos_deduped"],
                   "messages": messages, "prompt_text": prep.get("text"), "requests": bodies,
                   "server_options": cfg.server_options()}
            (mdir / f"{task_id}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
            if prep.get("text"):
                (mdir / f"{task_id}.txt").write_text(prep["text"], encoding="utf-8")
            paths[prep["path"]] = paths.get(prep["path"], 0) + 1
        report[model] = {"configuration": cfg.label(), "paths": paths}
    print(json.dumps(report, indent=1))
    return 0


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", required=True, help="model id; with --dry-run also 'all'")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--tasks-dir", type=Path, default=ROOT / "v3" / "tasks")
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--task-source", default=None,
                    help="dir (default: --tasks-dir) or mutants:FILE.jsonl (mutant-killer task records)")
    ap.add_argument("--protocol", default=None, help="default: the task source's protocol")
    ap.add_argument("--n-predict", type=int, default=None, help="default: the registry value")
    ap.add_argument("--slots", "--parallel", dest="slots", type=int, default=None,
                    help="server slots and parallel requests; default: the registry value")
    ap.add_argument("--slot-ctx", type=int, default=None, help="default: the registry value")
    ap.add_argument("--prompt-path", choices=R.PROMPT_PATHS, default=None, help="default: the registry value")
    ap.add_argument("--n-cmpl", action="store_true", help="send samples 1.. of a task as one n_cmpl request")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--registry", type=Path, default=R.REGISTRY)
    ap.add_argument("--llama-bin", type=Path, default=ROOT / "llama-bin")
    ap.add_argument("--model-path", type=Path, default=None, help="default: models/$FILE from /tmp/model.env")
    ap.add_argument("--model-env", type=Path, default=Path("/tmp/model.env"))
    ap.add_argument("--meta", type=Path, default=Path("/tmp/model.meta.json"))
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--request-timeout", type=float, default=1800.0)
    ap.add_argument("--ready-timeout", type=float, default=900.0)
    ap.add_argument("--deadline-minutes", type=float, default=None,
                    help="requests not started by then are recorded as errors")
    ap.add_argument("--restarts", type=int, default=1, help="server restarts allowed after a crash")
    ap.add_argument("--cache-ram", default="0",
                    help="server RAM prompt cache in MiB (0 = off, the default here; "
                         "'server-default' leaves the build's own default)")
    ap.add_argument("--heartbeat-seconds", type=float, default=30.0,
                    help="print a memory line this often while generating (0 = off)")
    ap.add_argument("--no-memory-guard", action="store_true")
    ap.add_argument("--mem-total-kib", type=int, default=None, help="for tests: pretend MemTotal")
    ap.add_argument("--memory-margin-gib", type=float, default=M.DEFAULT_MARGIN_GIB)
    ap.add_argument("--server-url", default=None, help="use a running server (tests); nothing is started")
    ap.add_argument("--dry-run", action="store_true", help="render and save requests; generate nothing")
    ap.add_argument("--sampler-json", default=None, help="configuration override of the registry sampler")
    ap.add_argument("--reasoning-json", default=None, help="configuration override of the registry reasoning")
    ap.add_argument("--messages", type=Path, default=None,
                    help="ready-made messages per task (v3-repair-1), from v3/rounds/repair.py")
    ap.add_argument("--config-id", default=None, help="configuration id, recorded in generation.json")
    ap.add_argument("--shard-index", type=int, default=0, help="this job's shard, 0 .. shard-count - 1")
    ap.add_argument("--shard-count", type=int, default=1, help=f"shards of the task list, 1..{SH.MAX_SHARDS}")
    args = ap.parse_args(argv)

    if not (is_id(args.model) or (args.dry_run and args.model == "all")):
        ap.error("bad model id")
    for name in ("n_predict", "slots", "slot_ctx"):
        if getattr(args, name) is not None and getattr(args, name) < 1:
            ap.error(f"{name} must be positive")
    if args.samples < 1:
        ap.error("samples must be positive")
    source = load_task_source(args.task_source, args.tasks_dir)
    args.no_prefill = bool(getattr(source, "no_prefill", False))
    args.protocol = args.protocol or source.default_protocol
    if args.protocol not in source.protocols and args.protocol not in P.EXTERNAL_MESSAGES:
        ap.error(f"protocol {args.protocol} is not one of {', '.join(source.protocols)} for this task source")
    if args.config_id is not None and not is_id(args.config_id):
        ap.error("bad configuration id")
    args.external_messages = None
    messages_sha = None
    if args.messages is not None:
        try:
            args.external_messages = load_messages(args.messages, args.protocol)
        except (OSError, ValueError) as exc:
            ap.error(f"--messages: {exc}")
        messages_sha = hashlib.sha256(args.messages.read_bytes()).hexdigest()
    elif args.protocol in P.EXTERNAL_MESSAGES:
        ap.error(f"protocol {args.protocol} needs --messages")
    reg = R.load(args.registry)
    try:
        make_config(args, reg, args.model if args.model != "all" else sorted(reg["models"])[0])
    except (ValueError, R.RegistryError) as exc:
        ap.error(str(exc))
    task_ids = source.resolve(args.tasks)
    if not 1 <= args.shard_count <= SH.MAX_SHARDS or not 0 <= args.shard_index < args.shard_count:
        ap.error(f"bad shard {args.shard_index} of {args.shard_count}")
    shard = None
    if args.shard_count > 1:
        if args.model == "all":
            ap.error("--shard-count needs one model")
        task_ids = SH.split(task_ids, args.shard_count, args.shard_index)
        if not task_ids:
            ap.error(f"shard {args.shard_index} of {args.shard_count} has no tasks")
        shard = {"index": args.shard_index, "count": args.shard_count, "tasks": list(task_ids)}
    tasks = {t: source.load(t) for t in task_ids}
    if args.dry_run:
        cfg0 = make_config(args, reg, args.model) if args.model != "all" else None
        return dry_run(args, reg, tasks, sample_plan(args.samples, cfg0.sampler["temperature"] if cfg0 else 0.7),
                       source)

    install_sigterm_handler()
    t_start = time.monotonic()
    started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    cfg = make_config(args, reg, args.model)
    plan = sample_plan(args.samples, cfg.sampler["temperature"])
    gen_dir = SH.gen_dir(args.out, args.model, args.shard_index, args.shard_count)
    gen_dir.mkdir(parents=True, exist_ok=True)

    mi = load_machine_info()
    machine = mi.collect(meta=mi.load_meta(str(args.meta)) or {})
    machine["arch"] = platform.machine()
    server = None
    heartbeat = None
    server_info = {"external_url": args.server_url} if args.server_url else {}
    guard = None
    fatal = None
    rows = []
    run = None
    try:
        if args.server_url:
            base_url = args.server_url
        else:
            model_path = args.model_path
            if model_path is None:
                env = read_model_env(args.model_env)
                model_path = ROOT / "models" / env.get("FILE", "")
            if not args.no_memory_guard:
                size = model_path.stat().st_size if model_path.is_file() else \
                    (reg["models"].get(args.model) or {}).get("size_bytes", 0)
                mem = cfg.settings["memory"]
                shape = kv_shape_of_file(model_path) if model_path.is_file() else None
                guard = M.choose_slots(size, args.mem_total_kib or M.mem_total_kib(), cfg.slots, cfg.slot_ctx,
                                       mem["overhead_gib"], mem["gib_per_2k_per_slot"], args.memory_margin_gib,
                                       kv_shape=shape)
                cfg.slots = guard["slots"]
            options = cfg.server_options()
            options["cache_ram_mib"] = None if args.cache_ram == "server-default" else int(args.cache_ram)
            server = LlamaServer(args.llama_bin / "llama-server", model_path, gen_dir / "logs",
                                 slots=cfg.slots, slot_ctx=cfg.slot_ctx, threads=cfg.threads,
                                 ready_timeout=args.ready_timeout, options=options)
            try:
                server.start()
            except ServerError as exc:
                fatal = str(exc)[:2000]
            server_info = server.info
            base_url = server.base_url if fatal is None else None
        ctx = build_ctx(args, machine, server_info)
        url = (lambda: server.base_url) if server is not None else base_url
        run = Run(args, cfg, tasks, plan, ctx, Client(url, args.request_timeout), server, source)
        if fatal:
            run.server_dead = True
        if args.heartbeat_seconds and args.heartbeat_seconds > 0:
            total = len(tasks) * len(plan)
            heartbeat = Heartbeat(
                lambda: server.proc.pid if (server is not None and server.proc is not None) else None,
                lambda: len(run.per_request), total, every_s=args.heartbeat_seconds,
                disk_path=str(args.out)).start()
        rows = run.run(cfg.slots)
        if server is not None:
            server_info = dict(server.info, starts=server.starts)
    finally:
        if heartbeat is not None:
            heartbeat.stop()
        if server is not None:
            server.stop()

    summary = {
        "schema": SCHEMA,
        "model": args.model,
        "run_id": args.run_id,
        "protocol": args.protocol,
        "task_source": source.kind,
        "configuration": cfg.label(),
        "config_id": args.config_id,
        "messages_sha256": messages_sha,
        "settings": cfg.describe(),
        "arch": machine["arch"],
        "tasks": task_ids,
        "samples": plan,
        "n_predict": cfg.n_predict,
        "parallel": cfg.slots,
        "memory_guard": guard,
        "paths_used": dict(run.paths_used) if run else {},
        "stop": {p: list(P.stop_strings(p, cfg.extra_stop)) for p in R.PROMPT_PATHS},
        "prefill": P.PREFILL,
        "sampler": dict(cfg.sampler, **NO_PENALTIES),
        "template_kwargs": P.template_kwargs(cfg.reasoning),
        "server": server_info,
        "telemetry": heartbeat.summary() if heartbeat is not None else None,
        "server_error": fatal,
        "machine": machine,
        "model_meta": machine.get("model_meta"),
        "started_at": started_at,
        "wall_s": round(time.monotonic() - t_start, 3),
        "totals": totals(rows),
        "per_request": rows,
        "notes": ["No --stop-when-solved: generation cannot grade, so it cannot know what is solved.",
                  "Output at temperature 0 can differ across CPU types and thread counts."],
    }
    if shard is not None:
        summary["shard"] = shard
    (gen_dir / "generation.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"model": args.model, "wall_s": summary["wall_s"], **summary["totals"],
                      "server_error": fatal}))
    return 1 if fatal else 0


if __name__ == "__main__":
    sys.exit(main())
