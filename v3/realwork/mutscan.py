"""Extract and scan a model-written test for the mutant-killer job.

Both work on untrusted text and never run anything.

extract_test(raw, stop_reason) takes the first complete rust code block that
holds a `#[test]` attribute (fences found by v3/eval/extract.py, so the same
fence rules apply as in the benchmark).

scan_test(source, rec) runs the benchmark deny-list (v3/eval/scan.py) and
then the rules of this job:
  - top level holds only `use` lines and exactly one fn, marked exactly
    #[test] (no #[should_panic], no #[ignore]), with no parameters;
  - no `mod` anywhere;
  - each `use` line is one the prompt offered (copied exactly), or imports
    from `super` (inline tests) or the crate itself (tests files), or from a
    pure part of std (collections, fmt, cmp, ...);
  - the test names the mutated function;
  - no way to tell the real build from the mutant build other than the
    function's behaviour: no line!/file!/column!/module_path!, no panic
    Location, no #[track_caller]; and no printing, clock, randomness, sleep,
    threads, process exit, files or sockets;
  - at most MAX_LINES lines.
It is a filter, not a security boundary. The sandboxes are the boundary.
"""
import re
from dataclasses import dataclass, field

from v3.eval.extract import _rust_like, find_blocks, normalize
from v3.eval.rustlex import tokenize
from v3.eval.scan import scan as base_scan
from v3.realwork import prompts as PR

MAX_LINES = 120

PURE_STD = {"collections", "fmt", "convert", "iter", "str", "string", "vec", "cmp", "ops", "char", "num",
            "option", "result", "borrow", "boxed", "slice", "array", "mem", "marker", "default", "clone",
            "hash", "rc", "cell", "sync", "f32", "f64", "u8", "u16", "u32", "u64", "u128", "usize", "i8", "i16",
            "i32", "i64", "i128", "isize", "ascii", "hint", "primitive", "any"}
EXTRA_MACROS = {"line", "column", "file", "module_path", "print", "println", "eprint", "eprintln", "dbg",
                "thread_local"}
# Most file, socket, process and clock names need a module the base scan bans
# (fs, net, process, env, thread, io) or one banned below (time, panic). These
# are the ones reachable through allowed paths, plus attribute names.
EXTRA_IDENTS = {"Location", "track_caller", "RandomState", "catch_unwind", "resume_unwind", "set_hook",
                "take_hook", "getrandom"}
EXTRA_MODULES = {"time", "panic", "ffi", "backtrace"}
TEST_ATTR_RE = re.compile(r"#\s*\[\s*test\s*\]")


@dataclass
class Extraction:
    status: str                 # ok, extraction_failed, truncated
    source: str = ""
    method: str = ""
    notes: list = field(default_factory=list)

    def as_dict(self):
        return {"status": self.status, "method": self.method, "notes": list(self.notes), "chars": len(self.source)}


def _has_test_attr(text):
    toks = tokenize(text)
    for i in range(len(toks) - 3):
        if toks[i].text == "#" and toks[i + 1].text == "[" and toks[i + 2].text == "test" and toks[i + 3].text == "]":
            return True
    return False


def extract_test(raw, stop_reason="unknown"):
    text = normalize(raw or "")
    notes = ["cut at chat template marker"] if len(text) < len(raw or "") else []
    blocks, saw_fence = find_blocks(text)
    for block in blocks:
        if block.complete and _rust_like(block) and _has_test_attr(block.text):
            return Extraction("ok", block.text.strip("\n") + "\n", "fenced", notes)
    if blocks and not blocks[-1].complete and _rust_like(blocks[-1]):
        if stop_reason == "length":
            return Extraction("truncated", "", "unclosed_fence", notes + ["token limit inside a code block"])
        if _has_test_attr(blocks[-1].text):
            return Extraction("ok", blocks[-1].text.strip("\n") + "\n", "unclosed_fence",
                              notes + ["last fence not closed"])
    if saw_fence and any(_rust_like(b) for b in blocks):
        return Extraction("extraction_failed", "", "fenced", notes + ["no code block holds a #[test] fn"])
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if ln.startswith("use ") or TEST_ATTR_RE.match(ln.strip())), None)
    end = next((i for i in range(len(lines) - 1, -1, -1) if lines[i].startswith("}")), None)
    if start is None or end is None or end < start:
        if start is not None and stop_reason == "length":
            return Extraction("truncated", "", "unfenced", notes + ["token limit before the code closed"])
        return Extraction("extraction_failed", "", "unfenced", notes + ["no #[test] fn found"])
    source = "\n".join(lines[start:end + 1])
    if not _has_test_attr(source):
        return Extraction("extraction_failed", "", "unfenced", notes + ["no #[test] fn found"])
    return Extraction("ok", source + "\n", "unfenced", notes)


# ---------------------------------------------------------------- items

def _close(toks, i, open_ch, close_ch):
    depth = 0
    for j in range(i, len(toks)):
        if toks[j].kind == "punct" and toks[j].text == open_ch:
            depth += 1
        elif toks[j].kind == "punct" and toks[j].text == close_ch:
            depth -= 1
            if depth == 0:
                return j
    return None


def top_items(source):
    """Top-level items as dicts: kind (use, fn, other), attrs, tokens range, text."""
    toks = tokenize(source)
    items, i, n = [], 0, len(toks)
    while i < n:
        start = i
        attrs = []
        while i + 1 < n and toks[i].text == "#" and toks[i + 1].text in ("[", "!"):
            j = i + 1 if toks[i + 1].text == "[" else i + 2
            end = _close(toks, j, "[", "]")
            if end is None:
                return items + [{"kind": "broken", "line": toks[i].line}]
            attrs.append("".join(t.text for t in toks[i:end + 1]))
            i = end + 1
        if i >= n:
            items.append({"kind": "other", "line": toks[start].line, "what": "dangling attribute"})
            break
        j = i
        while j < n and toks[j].kind == "ident" and toks[j].text in ("pub", "const", "async", "unsafe", "extern"):
            j += 1
        if j < n and toks[j].text == "(" and toks[j - 1].text == "pub":
            j = (_close(toks, j, "(", ")") or j) + 1
        head = toks[j] if j < n else toks[i]
        if head.text == "use":
            end = next((k for k in range(j, n) if toks[k].text == ";"), None)
            if end is None:
                return items + [{"kind": "broken", "line": head.line}]
            text = source[toks[i].start:toks[end].end]
            items.append({"kind": "use", "attrs": attrs, "line": head.line, "text": text,
                          "prefix": [t.text for t in toks[i:j]]})
            i = end + 1
            continue
        if head.text == "fn":
            k = j + 1
            name = toks[k].text if k < n and toks[k].kind == "ident" else None
            body = next((m for m in range(j, n) if toks[m].text in ("{", ";")), None)
            if body is None or toks[body].text == ";":
                return items + [{"kind": "broken", "line": head.line}]
            end = _close(toks, body, "{", "}")
            if end is None:
                return items + [{"kind": "broken", "line": head.line}]
            params_open = next((m for m in range(k, body) if toks[m].text == "("), None)
            params_close = _close(toks, params_open, "(", ")") if params_open is not None else None
            generics = any(t.text == "<" for t in toks[k + 1:params_open or body])
            items.append({"kind": "fn", "attrs": attrs, "line": head.line, "name": name,
                          "prefix": [t.text for t in toks[i:j]],
                          "params": None if params_close is None else toks[params_open + 1:params_close],
                          "generics": generics,
                          "text": source[toks[start].start:toks[end].end]})
            i = end + 1
            continue
        # anything else: skip to the end of the item
        k = i
        while k < n and toks[k].text not in (";", "{"):
            k += 1
        if k < n and toks[k].text == "{":
            k = _close(toks, k, "{", "}") or (n - 1)
        items.append({"kind": "other", "attrs": attrs, "line": head.line, "what": head.text})
        i = k + 1
    return items


# ---------------------------------------------------------------- scan

def _norm_use(text):
    text = re.sub(r"\s+", " ", text.strip())
    text = re.sub(r"\s*::\s*", "::", text)
    text = re.sub(r"\{\s*", "{", text)
    text = re.sub(r"\s*\}", "}", text)
    text = re.sub(r"\s*,\s*", ", ", text)
    return re.sub(r"\s*;$", ";", text)


def use_allowed(text, rec):
    """True when a `use` line is allowed for this task record."""
    norm = _norm_use(text)
    if norm in {_norm_use(x) for x in PR.allowed_use_lines(rec)}:
        return True
    m = re.match(r"use (::)?(\w+)((?:::\w+)*)(::\{[^;]*\}|::\*)?( as \w+)?;$", norm)
    if not m:
        return False
    root, rest = m.group(2), m.group(3)
    inline = rec["context"]["placement"]["kind"] == "inline"
    if root in ("std", "core", "alloc"):
        first = rest.split("::")[1] if rest else None
        return first in PURE_STD and not m.group(5)
    if inline and root in ("super", "crate"):
        return True
    if not inline and root == PR.crate_ident(rec):
        return True
    return False


def _hit(rule, line, detail):
    return {"rule": rule, "line": line, "detail": detail}


def scan_test(source, rec):
    """Return (hit or None, test fn name or None)."""
    hit = base_scan(source)
    if hit:
        return hit, None
    if source.count("\n") + 1 > MAX_LINES:
        return _hit("size", 1, f"more than {MAX_LINES} lines"), None
    toks = tokenize(source)
    for i, t in enumerate(toks):
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        prev = toks[i - 1] if i > 0 else None
        if t.kind != "ident":
            continue
        if t.text == "mod":
            return _hit("module", t.line, "mod is not allowed"), None
        if t.text in EXTRA_MACROS and nxt is not None and nxt.text == "!":
            return _hit("macro", t.line, f"{t.text}! is not allowed"), None
        if t.text in EXTRA_IDENTS:
            return _hit("ident", t.line, f"{t.text} is not allowed"), None
        if t.text in EXTRA_MODULES and ((prev is not None and prev.text == "::") or (nxt is not None and nxt.text == "::")):
            return _hit("module", t.line, f"module path {t.text} is not allowed"), None
    items = top_items(source)
    fns = [it for it in items if it["kind"] == "fn"]
    for it in items:
        if it["kind"] == "broken":
            return _hit("syntax", it["line"], "unbalanced item"), None
        if it["kind"] == "other":
            return _hit("item", it["line"], f"only `use` lines and one test fn are allowed (found {it['what']})"), None
        if it["kind"] == "use":
            if it["attrs"] or it["prefix"]:
                return _hit("use", it["line"], "attributes or `pub` on a use line are not allowed"), None
            if not use_allowed(it["text"], rec):
                return _hit("use", it["line"], f"use line not in the allow-list: {_norm_use(it['text'])[:120]}"), None
    if len(fns) != 1:
        return _hit("fn_count", fns[1]["line"] if len(fns) > 1 else 1, f"need exactly one fn, found {len(fns)}"), None
    fn = fns[0]
    attrs = [re.sub(r"\s+", "", a) for a in fn["attrs"]]
    if attrs != ["#[test]"]:
        return _hit("attribute", fn["line"], f"the fn must carry exactly #[test], found {attrs}"), None
    if fn["prefix"] or fn["generics"] or fn["params"] is None or fn["params"]:
        return _hit("signature", fn["line"], "the test must be a plain `fn name()`"), None
    name = rec["function_short_name"]
    if not any(t.kind == "ident" and t.text == name for t in toks):
        return _hit("target", 1, f"the test does not name the mutated function {name}"), None
    return None, fn["name"]


def split_uses(source):
    """(use lines as written, the source without them)."""
    uses, rest = [], source
    for it in top_items(source):
        if it["kind"] == "use":
            uses.append(it["text"])
            rest = rest.replace(it["text"], "", 1)
    return uses, rest.strip("\n") + "\n"
