#!/usr/bin/env python3
"""Generate candidate records for one model.

    python3 -m v3.gen.generate --model ID --out DIR [--tasks all|a,b] [--samples K]
        [--protocol v3-whole-fn-1|v3-body-only-1] [--n-predict 1024] [--parallel 4]
        [--llama-bin llama-bin] [--model-path FILE] [--meta /tmp/model.meta.json]
        [--run-id ID] [--deadline-minutes M] [--server-url URL]

Writes DIR/candidates/<model>/<task>/<sample_id>.json (one per sample, in the
v3/schema candidate shape) and DIR/gen/<model>/generation.json (machine,
model meta, server flags, wall time, tokens, per-request cache numbers), plus
the templated prompts and the server log under DIR/gen/<model>/.

One llama-server is started for the model with 4 slots, and up to 4 requests
run at once. Sample 0 is temperature 0 with seed 1. Samples 1..K-1 are
temperature 0.7 with seeds 1001, 1002, ... Samples 1.. of a task wait until
sample 0 of that task is done, so their identical prompt can come from the
server's prompt cache.

A request that fails or times out is written with stop_reason "error". It is
never dropped and it never stops the job. No model-written code is compiled
or run here, and nothing is graded. That is also why there is no
--stop-when-solved option: generation cannot know what is solved.
"""
import argparse
import importlib.util
import json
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

from v3.eval.rustlex import defines_fn, tokenize as rust_tokenize  # noqa: E402
from v3.gen import prompts as P  # noqa: E402
from v3.gen.server import LlamaServer, ServerError, http_json, install_sigterm_handler  # noqa: E402
from v3.schema.candidate import MAX_COMPLETION_BYTES, CandidateError, is_id, validate_candidate  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "v3-generation-1"
GREEDY_SEED = 1
SAMPLE_SEED_BASE = 1000
SAMPLE_TEMPERATURE = 0.7
SAMPLER = {"top_k": 40, "top_p": 0.95, "min_p": 0.05, "repeat_penalty": 1.0}
FENCE_LINE_RE = re.compile(r"^[ \t]*(```|~~~)[^\n]*\n")
TIMING_KEYS = ("prompt_n", "prompt_ms", "prompt_per_second", "predicted_n", "predicted_ms",
               "predicted_per_second", "cache_n")


# ---------------------------------------------------------------- plan

def sample_plan(k):
    """Sample ids, temperatures and seeds. Sample 0 is greedy."""
    if k < 1:
        raise ValueError("samples must be at least 1")
    plan = [{"sample_id": "s0", "temperature": 0.0, "seed": GREEDY_SEED}]
    for i in range(1, k):
        plan.append({"sample_id": f"s{i}", "temperature": SAMPLE_TEMPERATURE, "seed": SAMPLE_SEED_BASE + i})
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


def job_order(task_ids, plan, parallel):
    """Jobs (task, sample index) and their dependency.

    Tasks go in groups of `parallel`. Within a group, all first samples come
    first, then all second samples, and so on. A sample > 0 depends on sample 0
    of the same task.
    """
    jobs, deps = [], {}
    for g in range(0, len(task_ids), max(1, parallel)):
        group = task_ids[g:g + parallel]
        for s in range(len(plan)):
            for t in group:
                jobs.append((t, s))
                deps[(t, s)] = (t, 0) if s > 0 else None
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

    def apply_template(self, messages):
        r = http_json(self.base_url + "/apply-template",
                      {"messages": messages, "chat_template_kwargs": P.TEMPLATE_KWARGS}, timeout=120)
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


def prepare_prompt(client, messages):
    """Template the chat, add the prefill, and tokenize once.

    The templated text may already hold the BOS token as text, and the server
    adds one more when it tokenizes a string prompt. So the prompt is sent as
    tokens, with a doubled leading token removed. If tokenizing fails, the
    text is sent instead.
    """
    text = client.apply_template(messages) + P.PREFILL
    out = {"text": text, "method": "apply-template", "bos_deduped": False}
    try:
        with_special = client.tokenize(text, True)
        plain = client.tokenize(text, False)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        out.update(prompt=text, method="apply-template+text", tokenize_error=str(exc)[:200])
        return out
    toks = with_special
    if len(toks) >= 2 and toks[0] == toks[1] and plain[:1] == toks[:1]:
        toks = toks[1:]
        out["bos_deduped"] = True
    out.update(prompt=toks, method="apply-template+tokens", n_tokens=len(toks))
    return out


def completion_body(prompt, sample, n_predict):
    body = {
        "prompt": prompt,
        "n_predict": n_predict,
        "temperature": sample["temperature"],
        "seed": sample["seed"],
        "stop": list(P.STOP_STRINGS),
        "cache_prompt": True,
        "stream": False,
    }
    body.update(SAMPLER)
    return body


def stop_reason_of(resp):
    stop_type = resp.get("stop_type")
    if stop_type == "limit" or resp.get("stopped_limit") is True:
        return "length"
    if stop_type in ("eos", "word") or resp.get("stopped_eos") or resp.get("stopped_word"):
        return "stop"
    return "unknown"


def compose(protocol, task, content, stop_type, stopping_word):
    """Return (raw_completion, wrapped_completion or None, prefill_echo).

    raw_completion is the whole assistant turn: the prefilled opening fence,
    the generated text, and the closing fence when that is what stopped it.
    When the model repeats the opening fence itself, the prefill is not added
    a second time (prefill_echo is then true).
    """
    echo = bool(FENCE_LINE_RE.match(content))
    tail = P.FENCE_STOP if (stop_type == "word" and stopping_word == P.FENCE_STOP) else ""
    raw = ("" if echo else P.PREFILL) + content + tail
    wrapped = None
    if protocol == P.BODY_ONLY:
        body = FENCE_LINE_RE.sub("", content, count=1) if echo else content
        if stop_type == "limit" or defines_fn(rust_tokenize(body), task["entry"]):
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
    def __init__(self, args, tasks, plan, ctx, client, server=None):
        self.args = args
        self.tasks = tasks
        self.plan = plan
        self.ctx = ctx
        self.client = client
        self.server = server
        self.prompts = {}
        self.prompt_locks = {t: threading.Lock() for t in tasks}
        self.lock = threading.Lock()
        self.per_request = []
        self.restarts_left = args.restarts
        self.restart_lock = threading.Lock()
        self.server_dead = False
        self.deadline = (time.monotonic() + args.deadline_minutes * 60) if args.deadline_minutes else None
        self.cand_dir = Path(args.out) / "candidates" / args.model
        self.gen_dir = Path(args.out) / "gen" / args.model

    def prompt_for(self, task_id):
        with self.prompt_locks[task_id]:
            if task_id not in self.prompts:
                task = self.tasks[task_id]
                messages = P.build_messages(task, self.args.protocol)
                prep = prepare_prompt(self.client, messages)
                prep["messages_sha256"] = P.messages_sha256(messages, self.args.protocol)
                pdir = self.gen_dir / "prompts"
                pdir.mkdir(parents=True, exist_ok=True)
                (pdir / f"{task_id}.txt").write_text(prep["text"], encoding="utf-8")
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

    def one(self, job):
        task_id, s = job
        sample = self.plan[s]
        task = self.tasks[task_id]
        rec = base_record(self.args.model, task_id, sample, self.args.protocol, self.ctx)
        extra = {"generation": {"prefill": P.PREFILL, "attempts": 0}}
        info = extra["generation"]
        t0 = time.monotonic()
        resp = None
        error = None
        if self.deadline is not None and time.monotonic() > self.deadline:
            error = "not run: generation deadline reached"
        elif self.server_dead:
            error = "not run: llama-server is down"
        else:
            for attempt in range(2):
                info["attempts"] = attempt + 1
                starts_before = self.server.starts if self.server is not None else 0
                try:
                    prep = self.prompt_for(task_id)
                    body = completion_body(prep["prompt"], sample, self.args.n_predict)
                    rec["prompt_sha256"] = P.prompt_sha256(body)
                    info.update(messages_sha256=prep["messages_sha256"], prompt_method=prep["method"],
                                bos_deduped=prep["bos_deduped"])
                    resp = self.client.completion(body)
                    if not isinstance(resp, dict) or not isinstance(resp.get("content"), str):
                        raise ValueError("response has no content string")
                    error = None
                    break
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
                resp = None
                if self._check_server() == "down":
                    error += " (llama-server is down)"
                    break
                if self.server is None or self.server.starts == starts_before:
                    break
                # The server died during this request and was restarted: try once more.
        wall = time.monotonic() - t0
        info["wall_s"] = round(wall, 3)
        if resp is not None:
            content = resp["content"]
            stop_type = resp.get("stop_type")
            stopping_word = resp.get("stopping_word") or ""
            raw, wrapped, echo = compose(self.args.protocol, task, content, stop_type, stopping_word)
            raw, clipped = clip_utf8(raw, MAX_COMPLETION_BYTES)
            timings = resp.get("timings") or {}
            t = {k: timings[k] for k in TIMING_KEYS if isinstance(timings.get(k), (int, float))
                 and not isinstance(timings.get(k), bool)}
            t["wall_s"] = round(wall, 3)
            gen_n = resp.get("tokens_predicted", timings.get("predicted_n"))
            prompt_total = resp.get("tokens_evaluated")
            rec.update(raw_completion=raw, stop_reason=stop_reason_of(resp), timings=t,
                       tokens={"prompt": prompt_total if isinstance(prompt_total, int) else None,
                               "generated": gen_n if isinstance(gen_n, int) else None})
            info.update(stop_type=stop_type, stopping_word=stopping_word, prefill_echo=echo,
                        prompt_truncated=resp.get("truncated"), id_slot=resp.get("id_slot"),
                        clipped=clipped)
            if wrapped is not None:
                extra["wrapped_completion"] = clip_utf8(wrapped, MAX_COMPLETION_BYTES)[0]
        else:
            info["error"] = error
        path = self.cand_dir / task_id / f"{sample['sample_id']}.json"
        written = write_record(path, rec, extra)
        timings = written.get("timings") or {}
        row = {"task": task_id, "sample_id": sample["sample_id"], "stop_reason": written["stop_reason"],
               "stop_type": info.get("stop_type"), "wall_s": info["wall_s"],
               "cache_n": timings.get("cache_n"), "prompt_n": timings.get("prompt_n"),
               "prompt_tokens": (written.get("tokens") or {}).get("prompt"),
               "generated": (written.get("tokens") or {}).get("generated"),
               "id_slot": info.get("id_slot"), "attempts": info["attempts"],
               "error": written.get("generation", {}).get("error") or info.get("error")}
        with self.lock:
            self.per_request.append(row)
        return row

    def run(self, parallel):
        jobs, deps = job_order(list(self.tasks), self.plan, parallel)
        sched = Scheduler(jobs, deps)

        def worker():
            while True:
                job = sched.next()
                if job is None:
                    return
                try:
                    self.one(job)
                except Exception:  # noqa: BLE001 - last line of defence: still write a record
                    task_id, s = job
                    sample = self.plan[s]
                    rec = base_record(self.args.model, task_id, sample, self.args.protocol, self.ctx)
                    err = "generator error: " + traceback.format_exc()[-400:]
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--tasks-dir", type=Path, default=ROOT / "v3" / "tasks")
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--protocol", default=P.DEFAULT_PROTOCOL, choices=sorted(P.PROTOCOLS))
    ap.add_argument("--n-predict", type=int, default=1024)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--slot-ctx", type=int, default=4096)
    ap.add_argument("--threads", type=int, default=4)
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
    ap.add_argument("--server-url", default=None, help="use a running server (tests); nothing is started")
    args = ap.parse_args(argv)

    if not is_id(args.model):
        ap.error("bad model id")
    if args.samples < 1 or args.n_predict < 1 or args.parallel < 1:
        ap.error("samples, n-predict and parallel must be positive")
    install_sigterm_handler()
    t_start = time.monotonic()
    started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    task_ids = resolve_tasks(args.tasks_dir, args.tasks)
    tasks = {t: P.load_task(args.tasks_dir / t) for t in task_ids}
    plan = sample_plan(args.samples)
    gen_dir = args.out / "gen" / args.model
    gen_dir.mkdir(parents=True, exist_ok=True)

    mi = load_machine_info()
    machine = mi.collect(meta=mi.load_meta(str(args.meta)) or {})
    server = None
    server_info = {"external_url": args.server_url} if args.server_url else {}
    fatal = None
    rows = []
    try:
        if args.server_url:
            base_url = args.server_url
        else:
            model_path = args.model_path
            if model_path is None:
                env = read_model_env(args.model_env)
                model_path = ROOT / "models" / env.get("FILE", "")
            server = LlamaServer(args.llama_bin / "llama-server", model_path, gen_dir / "logs",
                                 slots=args.parallel, slot_ctx=args.slot_ctx, threads=args.threads,
                                 ready_timeout=args.ready_timeout)
            try:
                server.start()
            except ServerError as exc:
                fatal = str(exc)[:2000]
            server_info = server.info
            base_url = server.base_url if fatal is None else None
        ctx = build_ctx(args, machine, server_info)
        url = (lambda: server.base_url) if server is not None else base_url
        run = Run(args, tasks, plan, ctx, Client(url, args.request_timeout), server)
        if fatal:
            run.server_dead = True
        rows = run.run(args.parallel)
        if server is not None:
            server_info = dict(server.info, starts=server.starts)
    finally:
        if server is not None:
            server.stop()

    summary = {
        "schema": SCHEMA,
        "model": args.model,
        "run_id": args.run_id,
        "protocol": args.protocol,
        "tasks": task_ids,
        "samples": plan,
        "n_predict": args.n_predict,
        "parallel": args.parallel,
        "stop": list(P.STOP_STRINGS),
        "prefill": P.PREFILL,
        "sampler": SAMPLER,
        "template_kwargs": P.TEMPLATE_KWARGS,
        "server": server_info,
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
    (gen_dir / "generation.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"model": args.model, "wall_s": summary["wall_s"], **summary["totals"],
                      "server_error": fatal}))
    return 1 if fatal else 0


if __name__ == "__main__":
    sys.exit(main())
