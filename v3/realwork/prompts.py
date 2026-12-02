"""Prompts for the mutant-killer job (protocol v3-kill-mutant-1).

A prompt asks a model for ONE new Rust #[test] function that passes on the
real code and fails on one surviving mutant. It is built only from a task
record (see README, "What a task record holds"), in this order:

  1. the task in one line
  2. a short plain summary from the function's doc comment (left out when
     the function has no doc comment)
  3. the function's source and its signature
  4. where the test goes, and which items are private
  5. type definitions and the exact `use` lines that are already in scope
  6. two existing tests from the same module, as style examples
  7. the mutant as a small diff, and "the current tests still pass"
  8. the rules
  9. the output format

The prompt is kept under BUDGET tokens (chars / 3.5) with the trimming rules
of the realwork README, applied in the same order.

MutantTaskSource is the "task source" the generator uses for this job: it
reads task records from a JSONL file instead of v3/tasks. Nothing here
compiles or runs anything.
"""
import json
import re
import textwrap
from pathlib import Path

PROTOCOL = "v3-kill-mutant-1"
BUDGET = 2500
CHARS_PER_TOKEN = 3.5
MARKER_RE = re.compile(r"\s*/\* ~ changed by cargo-mutants ~ \*/")

SYSTEM = ("You write Rust unit tests that catch bugs.\n"
          "Reply with one fenced rust code block and nothing else.")

PRIVACY_NOTE = ("This crate scans its own source for personal data. Do not write email addresses, phone "
                "numbers, card numbers, IP addresses or map coordinates as one string literal; build them "
                "with format! from parts, as the existing tests do.")


def est_tokens(text):
    return int(len(text) / CHARS_PER_TOKEN + 0.999)


# ---------------------------------------------------------------- pieces

def split_doc(source):
    """(doc lines without ///, the rest of the source)."""
    lines = source.split("\n")
    doc = []
    k = 0
    while k < len(lines) and lines[k].strip().startswith("///"):
        doc.append(lines[k].strip()[3:].strip())
        k += 1
    return doc, "\n".join(lines[k:])


def summary(doc_lines, max_lines=3, width=100):
    """Two or three plain lines from the doc comment, or ''."""
    text = " ".join(x for x in doc_lines if x and not x.startswith("```") and not x.startswith("#"))
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return ""
    lines = textwrap.wrap(text, width)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;: ") + " ..."
    return "\n".join(lines)


def signature(code):
    """The function header up to its opening brace, on one line."""
    m = re.search(r"((?:pub(?:\([^)]*\))?\s+)?(?:const\s+|async\s+|unsafe\s+)*fn\s+\w+.*?)\{", code, re.S)
    if not m:
        return code.split("\n")[0].strip()
    return re.sub(r"\s+", " ", m.group(1)).strip()


def visibility(sig_text):
    s = sig_text.strip()
    if s.startswith("pub(") or s.startswith("pub ("):
        return "restricted (" + s[: s.index(")") + 1] + ")"
    if s.startswith("pub "):
        return "pub"
    return "private"


def clean_diff(diff):
    return MARKER_RE.sub("", diff).rstrip("\n") + "\n"


def window_function(code, line_in_fn, radius=22):
    lines = code.split("\n")
    if len(lines) <= 2 * radius + 4:
        return code
    a, b = max(1, line_in_fn - radius), min(len(lines), line_in_fn + radius)
    out = lines[:1] + (["    // ... %d lines omitted ..." % (a - 1)] if a > 1 else []) + lines[a:b]
    if b < len(lines):
        out += ["    // ... %d lines omitted ..." % (len(lines) - b)] + lines[-1:]
    return "\n".join(out)


def shrink_diff(diff, context):
    """Same as extract_tasks.shrink_diff (kept here so this module has no path tricks)."""
    head = [ln for ln in diff.split("\n") if ln.startswith("--- ") or ln.startswith("+++ ")][:2]
    out = list(head)
    hunk = None
    hunks = []
    for ln in diff.split("\n"):
        if ln.startswith("@@"):
            m = re.match(r"@@ -(\d+)", ln)
            hunk = {"start": int(m.group(1)), "lines": []}
            hunks.append(hunk)
        elif hunk is not None and ln[:1] in (" ", "-", "+"):
            hunk["lines"].append((ln[0], ln[1:]))
    for h in hunks:
        ls = h["lines"]
        changed = [i for i, (t, _) in enumerate(ls) if t != " "]
        if not changed:
            continue
        a, b = max(0, changed[0] - context), min(len(ls), changed[-1] + 1 + context)
        sel = ls[a:b]
        old_n = sum(1 for t, _ in sel if t in " -")
        new_n = sum(1 for t, _ in sel if t in " +")
        start = h["start"] + sum(1 for t, _ in ls[:a] if t in " -")
        out.append(f"@@ -{start},{old_n} +{start},{new_n} @@")
        out += [t + x for t, x in sel]
    return "\n".join(out) + "\n"


def crate_ident(rec):
    imp = rec["context"].get("suggested_import") or ""
    m = re.match(r"use\s+(\w+)::", imp)
    return m.group(1) if m else rec["package"].replace("-", "_")


def use_names(line):
    """Names a `use` line brings into scope (rough, like accept.use_leaves)."""
    names = set()
    for m in re.finditer(r"(\w+)\s*(?:as\s+(\w+))?\s*[,};]", line):
        n = m.group(2) or m.group(1)
        if n not in ("self", "super", "crate"):
            names.add(n)
    return names


def scope_use_lines(rec):
    """The `use` lines in scope where the test goes. The evaluator writes the
    same lines for a new tests file, so the prompt and the file agree."""
    ctx = rec["context"]
    lines = [re.sub(r"\s+", " ", ln.strip()) for ln in ctx.get("use_lines") or []]
    if ctx["placement"]["kind"] == "tests_file":
        imp = ctx.get("suggested_import")
        if imp:
            have = set().union(*[use_names(ln) for ln in lines]) if lines else set()
            if not use_names(imp) <= have:
                lines.append(re.sub(r"\s+", " ", imp.strip()))
    else:
        if "use super::*;" not in lines:
            lines.insert(0, "use super::*;")
        lines += [re.sub(r"\s+", " ", ln.strip()) for ln in rec.get("use_lines") or []]
    return list(dict.fromkeys(lines))


def allowed_use_lines(rec):
    """The `use` lines a test may contain: copies of the ones the prompt shows."""
    return scope_use_lines(rec)


# ---------------------------------------------------------------- prompt

def render(rec, budget=BUDGET):
    """Return (user text, trims applied)."""
    ctx = rec["context"]
    pl = ctx["placement"]
    doc, code = split_doc(rec["function_source"])
    first_line = rec["function_span"][0] + len(doc)
    sig = signature(code)
    fn_vis = visibility(sig)
    name = rec["function_short_name"]
    line_in_code = max(1, rec["mutant_line_in_function"] - len(doc))
    state = {
        "code": code,
        "diff": clean_diff(rec["mutant_diff_short"]),
        "sibs": list(rec.get("siblings") or []),
        "examples": list(ctx.get("examples") or []),
    }
    borrowed = pl["kind"] == "tests_file" or not pl.get("existing_module")

    def build():
        p = []
        p.append(f"Write ONE new Rust `#[test]` function that catches the bug shown below. "
                 f"Add no new dependencies. Reply with one fenced rust block.")
        summ = summary(doc)
        if summ:
            p.append(f"## What `{name}` does (from its doc comment)\n{summ}")
        owner = f", in `impl {rec['function_owner']}`" if rec.get("function_owner") else ""
        p.append(f"## Function under test\n`{rec['function_name']}` in {rec['file']}, line {first_line}{owner}.\n"
                 f"Signature: `{sig}`\n```rust\n{state['code']}\n```")
        vis = [f"- `{name}` is {fn_vis}."]
        for s in state["sibs"]:
            head = s["signature"].split("\n")
            head = head[1] if head[0].startswith("// in impl") and len(head) > 1 else head[0]
            vis.append(f"- `{s['name']}` ({s['kind']}) is {visibility(head)}.")
        if pl["kind"] == "inline":
            mod = pl["module"]
            where = (f"Your test goes inside the existing `mod {mod}` at the end of {pl['file']}"
                     if pl.get("existing_module") else
                     f"Your test goes inside a new `mod {mod}` at the end of {pl['file']}")
            where += ", which has `use super::*;`, so private items of that file can be used."
        else:
            where = (f"Your test goes in a new integration test file {pl['file']}. It sees only `pub` items, "
                     f"through the crate name `{crate_ident(rec)}`. Private items cannot be used.")
        p.append("## Where the test goes, and what it can see\n" + where + "\n" + "\n".join(vis))
        defs = [s["signature"] for s in state["sibs"]]
        uses = allowed_use_lines(rec)
        block = []
        if defs:
            block.append("Items the function uses (signatures only):\n```rust\n" + "\n".join(defs) + "\n```")
        block.append("`use` lines already in scope there. Do not repeat them. If you need an import, copy one "
                     "of these lines exactly; no other `use` lines are allowed:\n```rust\n" + "\n".join(uses) +
                     "\n```")
        p.append("## Types and imports\n" + "\n".join(block))
        if state["examples"]:
            label = "Existing tests from this module (style)" if not borrowed else \
                "Existing tests from another file of this crate (style only: their helpers are not in scope " \
                "where your test goes)"
            p.append(f"## {label}\n```rust\n" + "\n\n".join(state["examples"]) + "\n```")
        p.append("## The bug (a mutant)\nThe current tests still pass with this change:\n```diff\n" +
                 state["diff"] + "```")
        rules = [
            f"- Call `{name}` in the test. Assert what its contract implies (its name, doc and the code), "
            "not what the changed code does.",
            "- The test must pass on the original code and fail with the change applied.",
            "- No file, network, process, time, thread, environment or randomness access. No printing.",
            "- Exactly one `#[test] fn` with a new name. No `mod`, no `#[should_panic]`, no `#[ignore]`.",
        ]
        if rec["package"] == "privacy-gate":
            rules.append("- " + PRIVACY_NOTE)
        p.append("## Rules\n" + "\n".join(rules))
        p.append("## Output format\nOne ```rust block with only the test function (and copied `use` lines "
                 "if needed). No text before or after it.")
        return "\n\n".join(p)

    def windowed():
        state["code"] = window_function(code, line_in_code)

    steps = [
        ("diff_context_2->1", lambda: state.__setitem__("diff", clean_diff(shrink_diff(rec["mutant_diff"], 1)))),
        ("siblings_max_6", lambda: state.__setitem__("sibs", state["sibs"][:6])),
        ("siblings_drop_non_fn", lambda: state.__setitem__(
            "sibs", [s for s in state["sibs"] if s["kind"] in ("fn", "const")])),
        ("examples_to_1", lambda: state.__setitem__("examples", state["examples"][:1])),
        ("examples_drop_long", lambda: state.__setitem__(
            "examples", [e for e in state["examples"] if e.count("\n") < 12])),
        ("window_function", windowed),
        ("siblings_none", lambda: state.__setitem__("sibs", [])),
        ("examples_none", lambda: state.__setitem__("examples", [])),
    ]
    if est_tokens(code) > budget // 2:
        steps.insert(0, steps.pop([n for n, _ in steps].index("window_function")))
    trims = []
    text = build()
    for step, fn in steps:
        if est_tokens(SYSTEM) + est_tokens(text) <= budget:
            break
        fn()
        trims.append(step)
        text = build()
    return text, trims


def build_messages(rec, protocol=PROTOCOL, system_line=None, budget=BUDGET):
    if protocol != PROTOCOL:
        raise ValueError(f"unknown protocol {protocol} for mutant tasks")
    system = SYSTEM + ("\n" + system_line.strip() if system_line else "")
    user, _ = render(rec, budget)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ---------------------------------------------------------------- task source

def load_records(path):
    recs = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            recs[rec["id"]] = rec
    return recs


class MutantTaskSource:
    """Task source for v3/gen/generate.py: task records from a JSONL file.

    A task dict carries id, entry (the mutated function's short name),
    signature (its header) and the record itself.
    """

    kind = "mutants"
    protocols = (PROTOCOL,)
    default_protocol = PROTOCOL

    def __init__(self, path, budget=BUDGET):
        self.path = Path(path)
        self.budget = budget
        self.records = load_records(self.path)

    def resolve(self, spec):
        have = sorted(self.records)
        if spec.strip() == "all":
            return have
        want = [t.strip() for t in spec.split(",") if t.strip()]
        unknown = [t for t in want if t not in self.records]
        if unknown or not want:
            raise SystemExit(f"unknown mutant tasks: {', '.join(unknown) or '(none given)'}")
        return list(dict.fromkeys(want))

    def load(self, task_id):
        rec = self.records[task_id]
        _, code = split_doc(rec["function_source"])
        return {"id": task_id, "entry": rec["function_short_name"], "signature": signature(code), "record": rec}

    def build_messages(self, task, protocol, system_line=None):
        return build_messages(task["record"], protocol, system_line, self.budget)
