"""Pull the Rust source out of a raw model reply.

The reply is untrusted text. This module only selects and joins text; it never
runs anything. The result is either a source string, or a status that ends the
pipeline early: extraction_failed or truncated.

Rules, in order:
1. Normalize line ends. Cut at the first chat template marker (such as
   <|im_end|>) and drop everything after it.
2. Fences count only when the fence is the first thing on its line (spaces
   before it are allowed). ``` and ~~~ both work, with or without a language
   tag. A line such as `/// ```` inside a doc comment is not a fence.
3. Take the first complete Rust-like block that defines `fn <entry>` (checked
   on tokens, so a comment that mentions it does not count). Join other
   complete Rust-like blocks that define a name the entry block uses and does
   not define itself (a helper in its own block). Usage blocks are not joined.
4. If no complete block defines the entry and the last fence is unclosed:
   `truncated` when stop_reason is "length", else the text to the end.
5. No fence at all: from the first line that starts an item to the last line
   that closes a brace at column 0.
6. Add `pub` to a top-level entry function that lacks it.
"""
import re
from dataclasses import dataclass, field

from v3.eval.rustlex import defined_names, defines_fn, tokenize

TEMPLATE_MARKERS = (
    "<|im_end|>", "<|endoftext|>", "</s>", "<|eot_id|>", "<|end|>", "<end_of_turn>",
    "<|im_start|>", "<|end_of_text|>", "<｜end▁of▁sentence｜>", "<|start_header_id|>",
)
RUST_LANGS = {"", "rust", "rs"}
FENCE_RE = re.compile(r"^([ \t]*)(`{3,}|~{3,})[ \t]*([^`\s]*)[^`]*$")
ITEM_START_RE = re.compile(
    r"^(pub(\([^)]*\))?\s+)?(fn|const|struct|enum|impl|trait|static|mod)\s"
    r"|^(pub\s+)?use\s+[\w:{}*, ]+;\s*$"
    r"|^(pub\s+)?type\s+\w+\s*[<=]"
    r"|^#!?\["
)


@dataclass
class Extraction:
    status: str                 # ok, extraction_failed, truncated
    source: str = ""
    method: str = ""            # fenced, fenced_joined, unclosed_fence, unfenced
    pub_added: bool = False
    notes: list = field(default_factory=list)

    def as_dict(self):
        return {"status": self.status, "method": self.method, "pub_added": self.pub_added,
                "notes": list(self.notes), "chars": len(self.source)}


@dataclass
class _Block:
    lang: str
    text: str
    complete: bool
    line: int


def strip_run_on(text: str) -> str:
    """Cut at the first chat template marker."""
    cut = len(text)
    for marker in TEMPLATE_MARKERS:
        at = text.find(marker)
        if 0 <= at < cut:
            cut = at
    return text[:cut]


def normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("﻿"):
        text = text[1:]
    return strip_run_on(text)


def find_blocks(text: str):
    """Return (blocks, saw_fence). The last block may be incomplete."""
    lines = text.split("\n")
    blocks = []
    i = 0
    saw = False
    while i < len(lines):
        m = FENCE_RE.match(lines[i])
        if not m:
            i += 1
            continue
        saw = True
        indent, fence, lang = len(m.group(1)), m.group(2), m.group(3).lower()
        body = []
        j = i + 1
        closed = False
        while j < len(lines):
            stripped = lines[j].strip()
            if stripped and set(stripped) == {fence[0]} and len(stripped) >= len(fence):
                closed = True
                break
            line = lines[j]
            lead = len(line) - len(line.lstrip(" \t"))
            body.append(line[min(indent, lead):])
            j += 1
        blocks.append(_Block(lang, "\n".join(body), closed, i + 1))
        i = j + 1
    return blocks, saw


def _rust_like(block) -> bool:
    lang = block.lang.split(",")[0]
    return lang in RUST_LANGS or lang.startswith("rust")


def _join(blocks, primary_index):
    primary = blocks[primary_index]
    ptoks = tokenize(primary.text)
    used = {t.text for t in ptoks if t.kind == "ident"}
    have = defined_names(ptoks)
    chosen = {primary_index}
    for k, block in enumerate(blocks):
        if k == primary_index or not block.complete or not _rust_like(block):
            continue
        toks = tokenize(block.text)
        names = defined_names(toks)
        if "main" in names or "test" in {t.text for t in toks if t.kind == "ident"}:
            continue
        if names & have or not (names & used):
            continue
        chosen.add(k)
        have |= names
    return [blocks[k].text for k in sorted(chosen)]


def _unfenced(text: str):
    lines = text.split("\n")
    start = next((i for i, line in enumerate(lines) if ITEM_START_RE.match(line)), None)
    if start is None:
        return None, False
    end = None
    for i in range(len(lines) - 1, start - 1, -1):
        if lines[i].startswith("}"):
            end = i
            break
    if end is None:
        return "\n".join(lines[start:]), False
    return "\n".join(lines[start:end + 1]), True


def add_pub(source: str, entry: str):
    """Insert `pub ` before a top-level `fn <entry>` that lacks it."""
    toks = tokenize(source)
    depth = 0
    for i, tok in enumerate(toks):
        if tok.kind == "punct" and tok.text in "{([":
            depth += 1
        elif tok.kind == "punct" and tok.text in "})]":
            depth -= 1
        if depth != 0 or tok.text != "fn" or i + 1 >= len(toks) or toks[i + 1].text != entry:
            continue
        k = i
        while k > 0 and (toks[k - 1].text in ("const", "async", "unsafe", "extern") or toks[k - 1].kind == "str"):
            k -= 1
        if k > 0 and toks[k - 1].text == "pub":
            return source, False
        if k > 0 and toks[k - 1].text == ")" :
            return source, False  # pub(crate) and similar: leave it, the checker build decides
        at = toks[k].start
        return source[:at] + "pub " + source[at:], True
    return source, False


def _finish(source: str, entry: str, method: str, notes) -> Extraction:
    source = source.strip("\n") + "\n"
    fixed, added = add_pub(source, entry)
    return Extraction("ok", fixed, method, added, notes)


def extract(raw: str, entry: str, stop_reason: str = "unknown") -> Extraction:
    text = normalize(raw or "")
    notes = []
    if len(text) < len(raw or ""):
        notes.append("cut at chat template marker")
    blocks, saw_fence = find_blocks(text)
    rust_blocks = [b for b in blocks if _rust_like(b)]
    for k, block in enumerate(blocks):
        if block.complete and _rust_like(block) and defines_fn(tokenize(block.text), entry):
            parts = _join(blocks, k)
            method = "fenced_joined" if len(parts) > 1 else "fenced"
            return _finish("\n\n".join(parts), entry, method, notes)
    if blocks and not blocks[-1].complete and _rust_like(blocks[-1]):
        if stop_reason == "length":
            return Extraction("truncated", "", "unclosed_fence", False, notes + ["token limit inside a code block"])
        if defines_fn(tokenize(blocks[-1].text), entry):
            return _finish(blocks[-1].text, entry, "unclosed_fence", notes + ["last fence not closed"])
    if saw_fence and rust_blocks:
        return Extraction("extraction_failed", "", "fenced", False, notes + [f"no code block defines fn {entry}"])
    source, closed = _unfenced(text)
    if source is None or not defines_fn(tokenize(source), entry):
        return Extraction("extraction_failed", "", "unfenced", False, notes + [f"no source defines fn {entry}"])
    if not closed and stop_reason == "length":
        return Extraction("truncated", "", "unfenced", False, notes + ["token limit before the code closed"])
    return _finish(source, entry, "unfenced", notes)
