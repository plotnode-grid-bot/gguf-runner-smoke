#!/usr/bin/env python3
"""A tiny stand-in for llama-server b12904, for tests only.

It accepts the same command line, prints the real b12904 help text for
--help, and answers /health, /props, /apply-template, /tokenize and
/completion with the JSON shape b12904 uses. Tokens are characters: "<bos>"
is token 1 and any other character c is ord(c) + 1000.

What it replies depends on the entry name found in the prompt
("pub fn NAME("):
  *slow*   waits 0.4 s before answering
  *hang*   waits 30 s (for client timeouts)
  *fail*   answers HTTP 500
  *long*   never closes the fence (hits n_predict)
  *echo*   repeats the opening fence itself
  *crash*  kills the whole server the first time (state in FAKE_STATE_DIR)
  *marker* prints a chat end marker as text instead of closing the fence
anything else: a whole function, the closing fence, then chatter.

Environment: FAKE_HELP_FILE (help text), FAKE_LOAD_DELAY (seconds of 503 on
/health), FAKE_STATE_DIR (crash marker), FAKE_TASKS_DIR (reply with the
task's reference.rs when one exists, for end to end runs).
"""
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HELP = Path(os.environ.get("FAKE_HELP_FILE") or REPO / "lab" / "fixtures" / "help-llama-server.txt")
VERSION = "version: 1.1.0-dev (build 12904, commit b7a59f3f5)\nbuilt with GNU 11.4.0 for Linux x86_64\n"
BOS = 1


def arg(argv, *names, default=None):
    for i, a in enumerate(argv):
        if a in names and i + 1 < len(argv):
            return argv[i + 1]
    return default


def tokenize(text, add_special, parse_special=True):
    toks = [BOS] if add_special else []
    i = 0
    while i < len(text):
        if parse_special and text.startswith("<bos>", i):
            toks.append(BOS)
            i += 5
        else:
            toks.append(ord(text[i]) + 1000)
            i += 1
    return toks


def detok(toks):
    return "".join("<bos>" if t == BOS else chr(t - 1000) for t in toks)


def model_output(entry):
    body = f"pub fn {entry}(x: u32) -> u32 {{\n    x\n}}\n"
    ref = Path(os.environ.get("FAKE_TASKS_DIR") or "/nonexistent") / entry / "reference.rs"
    if ref.is_file():
        body = ref.read_text().rstrip("\n") + "\n"
    if "long" in entry:
        return body + "// more\n" * 500
    if "echo" in entry:
        return "```rust\n" + body + "```\nDone."
    if "marker" in entry:
        return body + "<|im_end|>\nuser: thanks"
    return body + "```\n\nThis function returns x. <|im_end|> and more"


class State:
    def __init__(self, n_slots, state_dir):
        self.lock = threading.Lock()
        self.slots = threading.Semaphore(n_slots)
        self.free = list(range(n_slots))
        self.active = 0
        self.max_active = 0
        self.requests = 0
        self.double_bos = 0
        self.seen = set()
        self.bodies = []
        self.state_dir = state_dir
        self.ready_at = time.monotonic() + float(os.environ.get("FAKE_LOAD_DELAY", "0"))


def make_handler(st):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def send(self, code, obj):
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def body(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")

        def do_GET(self):
            if self.path == "/health":
                if time.monotonic() < st.ready_at:
                    return self.send(503, {"error": {"code": 503, "message": "Loading model"}})
                return self.send(200, {"status": "ok"})
            if self.path == "/props":
                return self.send(200, {"total_slots": len(st.free) or 4, "build_info": "b12904-b7a59f3f5",
                                       "chat_template": "{{ fake }}", "bos_token": "<bos>",
                                       "default_generation_settings": {"n_ctx": 4096}})
            if self.path == "/fake/stats":
                with st.lock:
                    return self.send(200, {"max_active": st.max_active, "requests": st.requests,
                                           "double_bos": st.double_bos, "bodies": st.bodies})
            self.send(404, {"error": "not found"})

        def do_POST(self):
            req = self.body()
            if self.path == "/apply-template":
                text = "<bos>"
                for m in req["messages"]:
                    text += f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n"
                text += "<|im_start|>assistant\n"
                if (req.get("chat_template_kwargs") or {}).get("enable_thinking") is False:
                    text += "<think>\n\n</think>\n\n"
                return self.send(200, {"prompt": text})
            if self.path == "/tokenize":
                return self.send(200, {"tokens": tokenize(req["content"], req.get("add_special", False),
                                                          req.get("parse_special", True))})
            if self.path == "/completion":
                return self.completion(req)
            self.send(404, {"error": "not found"})

        def completion(self, req):
            prompt = req["prompt"]
            toks = prompt if isinstance(prompt, list) else tokenize(prompt, True)
            text = detok(toks)
            m = re.search(r"pub fn (\w+)\(", text)
            entry = m.group(1) if m else "unknown"
            with st.lock:
                st.requests += 1
                st.bodies.append({k: v for k, v in req.items() if k != "prompt"})
                if len(toks) >= 2 and toks[0] == BOS and toks[1] == BOS:
                    st.double_bos += 1
            if "crash" in entry and st.state_dir:
                marker = Path(st.state_dir) / "crashed"
                if not marker.exists():
                    marker.write_text("1")
                    os._exit(3)
            if "fail" in entry:
                return self.send(500, {"error": {"code": 500, "message": "fake failure"}})
            st.slots.acquire()
            with st.lock:
                slot = st.free.pop(0)
                st.active += 1
                st.max_active = max(st.max_active, st.active)
                key = tuple(toks)
                cached = key in st.seen
                st.seen.add(key)
            try:
                time.sleep(0.15)
                if "slow" in entry:
                    time.sleep(0.4)
                if "hang" in entry:
                    time.sleep(30)
                out = model_output(entry)
                n_predict = int(req.get("n_predict", -1))
                cut, stop_type, word = None, "eos", ""
                for s in req.get("stop") or []:
                    at = out.find(s)
                    if at >= 0 and (cut is None or at < cut):
                        cut, word = at, s
                if cut is not None and (n_predict < 0 or cut <= n_predict):
                    content, stop_type = out[:cut], "word"
                elif 0 <= n_predict < len(out):
                    content, stop_type, word = out[:n_predict], "limit", ""
                else:
                    content = out
                cache_n = len(toks) - 1 if cached else 0
                self.send(200, {
                    "index": 0, "content": content, "tokens": [], "id_slot": slot, "stop": True,
                    "model": "model.gguf", "tokens_predicted": len(content), "tokens_evaluated": len(toks),
                    "generation_settings": {"n_predict": n_predict, "seed": req.get("seed"),
                                            "temperature": req.get("temperature")},
                    "prompt": text, "has_new_line": "\n" in content, "truncated": False,
                    "stop_type": stop_type, "stopping_word": word, "tokens_cached": len(toks) + len(content),
                    "timings": {"cache_n": cache_n, "prompt_n": len(toks) - cache_n, "prompt_ms": 1.0,
                                "prompt_per_token_ms": 0.1, "prompt_per_second": 1000.0,
                                "predicted_n": len(content), "predicted_ms": 2.0,
                                "predicted_per_token_ms": 0.1, "predicted_per_second": 500.0},
                })
            finally:
                with st.lock:
                    st.active -= 1
                    st.free.append(slot)
                st.slots.release()

    return Handler


def main(argv):
    if "--help" in argv or "-h" in argv:
        sys.stdout.write(HELP.read_text())
        return 0
    if "--version" in argv:
        sys.stderr.write(VERSION)
        return 0
    host = arg(argv, "--host", default="127.0.0.1")
    port = int(arg(argv, "--port", default="9931"))
    n_slots = int(arg(argv, "-np", "--parallel", default="1"))
    ctx = int(arg(argv, "-c", "--ctx-size", default="4096"))
    log = arg(argv, "--log-file")
    model = arg(argv, "-m", "--model")
    if not model or not Path(model).is_file():
        sys.stderr.write("error: failed to load model\n")
        return 1
    if log:
        with open(log, "a") as fh:
            fh.write(f"srv load_model: argv {' '.join(argv)}\n")
            fh.write(f"srv init: initializing slots, n_slots = {n_slots}\n")
            fh.write(f"slot init: id 0 | task -1 | new slot, n_ctx_slot = {ctx // max(1, n_slots)}\n")
    st = State(n_slots, os.environ.get("FAKE_STATE_DIR"))
    srv = ThreadingHTTPServer((host, port), make_handler(st))
    srv.daemon_threads = True
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
