"""Tiny Rust source scanner. Not a parser: it is just good enough to find
items (fn, struct, impl, mod ...), their spans and signatures, without
being fooled by braces inside strings and comments. Standard library only.
"""
import re

ITEM_KW = ("fn", "struct", "enum", "union", "trait", "impl", "mod", "const",
           "static", "type", "use", "macro_rules")


def mask(text):
    """Return text of the same length with comments, strings and char
    literals blanked out (newlines are kept)."""
    out = list(text)
    n = len(text)
    i = 0

    def blank(a, b):
        for k in range(a, b):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif text.startswith("/*", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("/*", j):
                    depth += 1
                    j += 2
                elif text.startswith("*/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            blank(i, j)
            i = j
        elif c == "r" and re.match(r'r#*"', text[i:i + 40]) and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == "_")):
            m = re.match(r'r(#*)"', text[i:])
            close = '"' + m.group(1)
            j = text.find(close, i + len(m.group(0)))
            j = n if j < 0 else j + len(close)
            blank(i + 1, j)
            i = j
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            j = min(j + 1, n)
            blank(i + 1, j - 1)
            i = j
        elif c == "'":
            m = re.match(r"'(\\.[^']*|[^\\'])'", text[i:i + 14])
            if m:
                blank(i + 1, i + len(m.group(0)) - 1)
                i += len(m.group(0))
            else:
                i += 1  # lifetime
        else:
            i += 1
    return "".join(out)


def match_close(m, i):
    """m[i] is an opening bracket; return index of the matching close."""
    pairs = {"{": "}", "(": ")", "[": "]"}
    stack = []
    for j in range(i, len(m)):
        ch = m[j]
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in ")]}":
            if not stack or stack.pop() != ch:
                return -1
            if not stack:
                return j
    return -1


def _skip_ws(m, i):
    while i < len(m) and m[i].isspace():
        i += 1
    return i


def parse_items(text, m=None, start=0, end=None):
    """Items directly inside text[start:end]. Each item is a dict with
    kind, name, header, start, end (char offsets, end exclusive),
    body (start, end) or None, attrs (list of str), pub."""
    m = mask(text) if m is None else m
    end = len(text) if end is None else end
    items = []
    i = start
    while True:
        i = _skip_ws(m, i)
        if i >= end:
            break
        item_start = i
        attrs = []
        while m.startswith("#", i):
            j = m.find("[", i)
            k = match_close(m, j)
            attrs.append(text[i:k + 1])
            i = _skip_ws(m, k + 1)
        # header up to ; or { at bracket depth 0
        j = i
        depth = 0
        term = None
        is_use = re.match(r"(?:pub(?:\s*\([^)]*\))?\s+)?use\b", m[i:i + 40]) is not None
        while j < end:
            ch = m[j]
            if ch in "([" or (is_use and ch == "{"):
                depth += 1
            elif ch in ")]" or (is_use and ch == "}"):
                depth -= 1
            elif ch == "{" and depth <= 0:
                term = "{"
                break
            elif ch == ";" and depth <= 0:
                term = ";"
                break
            j += 1
        if term is None:
            break
        header = text[i:j]
        mh = m[i:j]
        body = None
        if term == "{":
            k = match_close(m, j)
            if k < 0:
                break
            body = (j + 1, k)
            stop = k + 1
        else:
            stop = j + 1
        kind, name = _classify(mh)
        pub = bool(re.match(r"\s*pub\b(?!\s*\()", mh))
        items.append({"kind": kind, "name": name, "header": header.strip(),
                      "start": item_start, "end": stop, "body": body,
                      "header_at": i, "attrs": attrs, "pub": pub, "vis_restricted": bool(re.match(r"\s*pub\s*\(", mh))})
        i = stop
    return items


_KW_RE = re.compile(
    r"^(?:pub(?:\s*\([^)]*\))?\s+)?(?:(?:default|async|const|unsafe|extern(?:\s+\"[^\"]*\")?)\s+)*"
    r"(fn|struct|enum|union|trait|impl|mod|static|type|use|macro_rules!?|const)\b\s*(.*)", re.S)


def _classify(mh):
    s = mh.strip()
    m = _KW_RE.match(s)
    if not m:
        return "other", None
    kw, rest = m.group(1).rstrip("!"), m.group(2)
    if kw == "impl":
        return "impl", rest.strip()
    nm = re.match(r"(?:r#)?([A-Za-z_]\w*)", rest)
    return kw, (nm.group(1) if nm else None)


_FN_QUALS = re.compile(
    r"\s*(?:pub(?:\s*\([^)]*\))?\s+)?"
    r"((?:(?:default|async|const|unsafe|extern(?:\s+\"[^\"]*\")?)\s+)*)fn\b")


def const_fn_span(header):
    """Header text of an item (attributes already cut off). Return the
    (start, end) offsets of the `const` keyword when the item is a `const fn`
    (any of `pub const fn`, `const unsafe fn`, `pub(crate) const fn` ...),
    else None. Comments and strings are blanked first. A `const NAME: T = ..`
    item has no `fn` after its qualifiers, so it is not a const fn."""
    mh = mask(header)
    m = _FN_QUALS.match(mh)
    if not m:
        return None
    c = re.search(r"\bconst\b", m.group(1))
    if not c:
        return None
    return m.start(1) + c.start(), m.start(1) + c.end()


def is_const_fn_header(header):
    return const_fn_span(header) is not None


def line_of(text, off):
    return text.count("\n", 0, off) + 1


def walk_functions(text, m=None):
    """Yield (owner, item, in_test) for every fn, descending into impl,
    trait and mod bodies. owner is the impl header text or mod name."""
    m = mask(text) if m is None else m

    def rec(start, end, owner, in_test):
        for it in parse_items(text, m, start, end):
            t = in_test or any("cfg(test)" in a.replace(" ", "") for a in it["attrs"]) \
                or any(re.match(r"#\[test\]", a) for a in it["attrs"])
            if it["kind"] == "fn":
                yield owner, it, t
            elif it["kind"] in ("impl", "trait", "mod") and it["body"]:
                yield from rec(it["body"][0], it["body"][1], it["name"] if it["kind"] != "mod" else owner, t)
    yield from rec(0, len(text), None, False)


def sig_of(item):
    """Signature without body, collapsed to one or few lines."""
    h = item["header"]
    return re.sub(r"\s+", " ", h).strip()
