"""Chat messages and request fingerprints for one task.

Three protocols:

- v3-whole-fn-1 (default): the model writes the whole function. The user
  message is the task's prompt.md, then a "Signature:" line and the exact
  signature from task.json in a rust fence.
- v3-body-only-1 (A/B test only): the user message shows the header and the
  model writes the body. The generator wraps the reply with the header and
  stores it in wrapped_completion; raw_completion stays as the model wrote it.

- v3-repair-1: a second try at a task whose earlier attempts in this run did
  not compile. The messages are built by v3/rounds/repair.py from the task
  text, the earlier source and its compiler output, and handed to the
  generator as a file (generate.py --messages). This module only holds the
  system prompt for it.

For every protocol the assistant turn is prefilled with PREFILL, so the
opening fence is part of the prompt and the stop string FENCE_STOP can only
match the closing fence.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT_DIR = HERE / "prompts"

WHOLE_FN = "v3-whole-fn-1"
BODY_ONLY = "v3-body-only-1"
REPAIR = "v3-repair-1"
PROTOCOLS = {
    WHOLE_FN: {"system_file": "system-whole-fn.txt"},
    BODY_ONLY: {"system_file": "system-body-only.txt"},
    REPAIR: {"system_file": "system-repair.txt"},
}
# Protocols whose messages come from a file made outside the generator.
EXTERNAL_MESSAGES = (REPAIR,)
DEFAULT_PROTOCOL = WHOLE_FN

PREFILL = "```rust\n"
FENCE_STOP = "\n```"
# Chat template end markers printed as text by some models. The server already
# stops on the model's own end-of-generation tokens; these catch the text form.
END_MARKERS = (
    "<|im_end|>", "<|endoftext|>", "</s>", "<|eot_id|>", "<|end|>", "<end_of_turn>",
    "<|im_start|>", "<|end_of_text|>", "<｜end▁of▁sentence｜>", "<|start_header_id|>",
    "<|EOT|>", "<|file_separator|>", "<|return|>",
)
STOP_STRINGS = (FENCE_STOP,) + END_MARKERS
# Without a prefill the reply opens its own fence ("```rust"), so the stop must
# not match "\n```" followed by a language tag. "\n```\n" matches only a bare
# fence line, which in a reply that was asked for "```rust" is the closing one.
PLAIN_FENCE_STOP = "\n```\n"


def stop_strings(path, extra=()):
    """Stop strings for a request path (see generate.py)."""
    if path == "chat":
        # Stops act on the raw text, analysis channel included, so only the
        # model's own final markers are safe here.
        return tuple(dict.fromkeys(extra))
    fence = PLAIN_FENCE_STOP if path == "plain" else FENCE_STOP
    return tuple(dict.fromkeys((fence,) + END_MARKERS + tuple(extra)))
# Passed to /apply-template so thinking templates render with thinking off.
TEMPLATE_KWARGS = {"enable_thinking": False}


def template_kwargs(reasoning):
    """chat_template_kwargs for a registry reasoning setting."""
    if reasoning.get("mode") == "effort":
        return {"reasoning_effort": reasoning["value"]}
    return dict(TEMPLATE_KWARGS)


def load_task(task_dir):
    task_dir = Path(task_dir)
    meta = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    for key in ("id", "entry", "signature"):
        if not isinstance(meta.get(key), str) or not meta[key]:
            raise ValueError(f"{task_dir}/task.json: missing {key}")
    meta["prompt"] = (task_dir / "prompt.md").read_text(encoding="utf-8")
    return meta


def system_text(protocol):
    if protocol not in PROTOCOLS:
        raise ValueError(f"unknown protocol {protocol}")
    return (PROMPT_DIR / PROTOCOLS[protocol]["system_file"]).read_text(encoding="utf-8").strip()


def user_text(task, protocol):
    prompt = task["prompt"].strip()
    sig = task["signature"].strip()
    if protocol == WHOLE_FN:
        return f"{prompt}\n\nSignature:\n```rust\n{sig}\n```"
    if protocol == BODY_ONLY:
        return f"{prompt}\n\nHeader:\n```rust\n{sig} {{\n```"
    if protocol in EXTERNAL_MESSAGES:
        raise ValueError(f"{protocol} messages come from v3/rounds/repair.py (generate.py --messages)")
    raise ValueError(f"unknown protocol {protocol}")


def build_messages(task, protocol=DEFAULT_PROTOCOL, system_line=None):
    """System and user messages. The prefill is added after templating.

    system_line is an extra last line of the system prompt, for models whose
    reasoning is switched off by a prompt line.
    """
    system = system_text(protocol)
    if system_line:
        system += "\n" + system_line.strip()
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user_text(task, protocol)},
    ]


def raw_prompt(messages):
    """A plain-text prompt for a model with no chat template, ending in the prefill."""
    return "\n\n".join(m["content"] for m in messages) + "\n\n" + PREFILL


def canonical_sha256(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


# Fields of a /completion body that change the output. cache_prompt and
# timeouts do not.
OUTPUT_FIELDS = ("prompt", "messages", "n_predict", "max_tokens", "temperature", "seed", "stop", "top_k",
                 "top_p", "min_p", "repeat_penalty", "presence_penalty", "frequency_penalty",
                 "dry_multiplier", "samplers", "ignore_eos", "n_cmpl", "reasoning_effort",
                 "chat_template_kwargs")


def prompt_sha256(body):
    """sha256 over the request body fields that affect the output."""
    return canonical_sha256({k: body.get(k) for k in OUTPUT_FIELDS if k in body})


def messages_sha256(messages, protocol):
    """Template-independent id of the prompt: same for every model."""
    return canonical_sha256({"protocol": protocol, "messages": messages, "prefill": PREFILL})


def wrap_body(body_text, signature):
    """Wrap a body-only reply with the header. Returns the wrapped text.

    body_text is the code the model wrote after the prefilled fence, without
    the closing fence. Lines are indented by four spaces.
    """
    lines = body_text.replace("\r\n", "\n").strip("\n").split("\n")
    indented = "\n".join(("    " + line) if line.strip() else "" for line in lines)
    return f"```rust\n{signature.strip()} {{\n{indented}\n}}\n```\n"
