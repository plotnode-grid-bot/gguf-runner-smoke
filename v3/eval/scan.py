"""Source scan: reject constructs before anything is compiled.

The candidate source is untrusted. This scan is the only thing that stops
compile-time reads (include_str!, env!), because the build stage must see the
reference source to link the checker. It also blocks run-time access to files,
the environment, processes, threads and the network, and every way out of
safe Rust that the language offers by keyword (unsafe, extern, asm).

It works on tokens from rustlex, so text inside comments and string literals
never triggers a hit. It is deliberately strict: a few harmless programs are
rejected, which is better than letting one hostile program through.

What it cannot stop: a soundness bug in the compiler that gives memory access
from safe code. See v3/eval/README.md, "Residual risk".
"""
from v3.eval.rustlex import tokenize

ROOTS = {"std", "core", "alloc"}

# Macros that read files or the environment at compile time, or emit assembly.
BANNED_MACROS = {"include_str", "include_bytes", "include", "env", "option_env",
                 "asm", "global_asm", "naked_asm", "concat_idents", "llvm_asm"}

# Module names that must not appear as a path segment.
BANNED_MODULES = {"fs", "process", "net", "env", "os", "thread", "io", "arch", "intrinsics"}

BANNED_KEYWORDS = {"unsafe", "extern"}
BANNED_IDENTS = {"proc_macro"}

# Attribute names that change linking, file lookup or global hooks.
BANNED_ATTRS = {"path", "link", "link_name", "link_section", "no_mangle", "export_name",
                "global_allocator", "panic_handler", "linkage", "naked", "used",
                "no_main", "no_std", "no_builtins", "unsafe"}


def _hit(rule, tok, detail):
    return {"rule": rule, "line": tok.line, "detail": detail}


def _match_close(tokens, i, open_ch, close_ch):
    depth = 0
    for j in range(i, len(tokens)):
        t = tokens[j]
        if t.kind == "punct" and t.text == open_ch:
            depth += 1
        elif t.kind == "punct" and t.text == close_ch:
            depth -= 1
            if depth == 0:
                return j
    return len(tokens) - 1


def _check_attribute(tokens, i):
    """tokens[i] is '#'. Return a hit or None."""
    j = i + 1
    if j < len(tokens) and tokens[j].text == "!":
        return _hit("inner_attribute", tokens[i], "#![...] is not allowed")
    if j >= len(tokens) or tokens[j].text != "[":
        return None
    end = _match_close(tokens, j, "[", "]")
    for t in tokens[j + 1:end]:
        if t.kind == "ident" and t.text in BANNED_ATTRS:
            return _hit("attribute", t, f"attribute {t.text} is not allowed")
    return None


def _check_use(tokens, i):
    """tokens[i] is 'use'. Reject aliasing or globbing a std root, and banned modules in groups."""
    j = i + 1
    if j < len(tokens) and tokens[j].text == "::":
        j += 1
    if j >= len(tokens) or tokens[j].text not in ROOTS:
        return None
    root = tokens[j]
    end = j
    while end < len(tokens) and tokens[end].text != ";":
        end += 1
    body = tokens[j + 1:end]
    if body and body[0].text == "as":
        return _hit("use_alias", root, f"renaming {root.text} is not allowed")
    # Track how deep in the path we are, so `use std::*` and `use std::{a, *}`
    # are caught while `use std::collections::*` is allowed.
    stack = [0]   # number of path segments below the root, per brace level
    segs = 0      # segments since the last '{' or ','
    for k, t in enumerate(body):
        if t.text == "{":
            stack.append(stack[-1] + segs)
            segs = 0
        elif t.text == "}":
            stack.pop() if len(stack) > 1 else None
            segs = 0
        elif t.text == ",":
            segs = 0
        elif t.kind == "ident" and t.text not in ("self", "as"):
            segs += 1
        if t.text == "*" and stack[-1] + segs == 0:
            return _hit("use_glob", t, f"glob import from {root.text} is not allowed")
        if t.kind == "ident" and t.text in BANNED_MODULES:
            return _hit("module", t, f"{root.text}::{t.text} is not allowed")
        if t.kind == "ident" and t.text in BANNED_MACROS:
            return _hit("macro", t, f"importing {t.text} is not allowed")
        if t.text == "self" and k + 1 < len(body) and body[k + 1].text == "as" and k >= 1 and body[k - 1].text == "{":
            return _hit("use_alias", t, f"renaming {root.text} is not allowed")
    return None


def scan(source: str):
    """Return the first banned construct as {rule, line, detail}, or None."""
    tokens = tokenize(source)
    n = len(tokens)
    for i, t in enumerate(tokens):
        prev = tokens[i - 1] if i > 0 else None
        nxt = tokens[i + 1] if i + 1 < n else None
        if t.kind == "punct" and t.text == "#":
            hit = _check_attribute(tokens, i)
            if hit:
                return hit
            continue
        if t.kind != "ident":
            continue
        name = t.text
        if name in BANNED_KEYWORDS:
            return _hit("keyword", t, f"{name} is not allowed")
        if name in BANNED_IDENTS:
            return _hit("ident", t, f"{name} is not allowed")
        if name in BANNED_MACROS and nxt is not None and nxt.text == "!":
            return _hit("macro", t, f"{name}! is not allowed")
        if name in BANNED_MACROS and prev is not None and prev.text == "::":
            return _hit("macro", t, f"path to {name} is not allowed")
        if name in BANNED_MODULES and ((prev is not None and prev.text == "::") or (nxt is not None and nxt.text == "::")):
            return _hit("module", t, f"module path {name} is not allowed")
        if name == "use":
            hit = _check_use(tokens, i)
            if hit:
                return hit
        if name == "mod" and nxt is not None and nxt.kind == "ident" and i + 2 < n and tokens[i + 2].text == ";":
            return _hit("file_module", t, f"mod {nxt.text}; loads a file and is not allowed")
        if name == "crate" and prev is not None and prev.text == "extern":
            return _hit("keyword", t, "extern crate is not allowed")
    return None
