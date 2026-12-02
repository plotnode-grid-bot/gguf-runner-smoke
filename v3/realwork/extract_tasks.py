#!/usr/bin/env python3
"""Turn cargo-mutants output into one task record per surviving mutant.

usage: extract_tasks.py --mutants-out DIR/mutants.out --src PROJECT_ROOT
                        --out tasks.jsonl [--max-prompt-tokens 2500] [--stats]

A task record holds everything a small model needs to write ONE new test
that passes on the real code and fails on the mutant. Standard library only.
"""
import argparse
import hashlib
import json
import os
import re
import statistics
import textwrap
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rustscan as rs  # noqa: E402

CHARS_PER_TOKEN = 3.5
IO_PATTERNS = [
    r"\bstd::fs\b", r"\bfs::", r"\bFile::", r"\bCommand::", r"\bstd::process\b",
    r"\bstd::env\b", r"\benv::", r"\bTcpStream\b", r"\bUdpSocket\b", r"\bstd::net\b",
    r"\bSystemTime\b", r"\bInstant::", r"\bread_to_string\b", r"\bstdin\(\)",
    r"\bprintln!", r"\beprintln!", r"\bprocess::exit\b",
]


def est_tokens(s):
    return int(len(s) / CHARS_PER_TOKEN + 0.999)


# ---------------------------------------------------------------- reading

def load_survivors(mutants_out):
    with open(os.path.join(mutants_out, "outcomes.json")) as f:
        data = json.load(f)
    res = []
    for o in data["outcomes"]:
        sc = o.get("scenario")
        if not isinstance(sc, dict) or "Mutant" not in sc:
            continue
        if o.get("summary") != "MissedMutant":
            continue
        diff = ""
        dp = o.get("diff_path")
        if dp:
            p = os.path.join(mutants_out, dp)
            if os.path.exists(p):
                with open(p) as f:
                    diff = f.read()
        res.append((sc["Mutant"], diff))
    return res


def crate_dir_of(src_root, relfile):
    d = os.path.dirname(os.path.join(src_root, relfile))
    while True:
        if os.path.exists(os.path.join(d, "Cargo.toml")):
            return os.path.relpath(d, src_root)
        nd = os.path.dirname(d)
        if nd == d or not d.startswith(src_root):
            return "."
        d = nd


# ---------------------------------------------------------------- diff helpers

def parse_diff(diff):
    """Return list of hunks: dict(old_start, lines=[(tag, text)])."""
    hunks, cur = [], None
    for ln in diff.split("\n"):
        if ln.startswith("@@"):
            m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", ln)
            cur = {"old_start": int(m.group(1)), "lines": []}
            hunks.append(cur)
        elif cur is not None and ln[:1] in (" ", "-", "+"):
            cur["lines"].append((ln[0], ln[1:]))
    return hunks


def shrink_diff(diff, context=2):
    """Rebuild the diff with fewer context lines around the changes."""
    head = [l for l in diff.split("\n") if l.startswith("--- ") or l.startswith("+++ ")][:2]
    out = list(head)
    for h in parse_diff(diff):
        ls = h["lines"]
        changed = [i for i, (t, _) in enumerate(ls) if t != " "]
        if not changed:
            continue
        a, b = max(0, changed[0] - context), min(len(ls), changed[-1] + 1 + context)
        sel = ls[a:b]
        old_n = sum(1 for t, _ in sel if t in " -")
        new_n = sum(1 for t, _ in sel if t in " +")
        old_start = h["old_start"] + sum(1 for t, _ in ls[:a] if t in " -")
        out.append(f"@@ -{old_start},{old_n} +{old_start},{new_n} @@")
        out += [t + x for t, x in sel]
    return "\n".join(out) + "\n"


def changed_lines(diff):
    before = [x for h in parse_diff(diff) for t, x in h["lines"] if t == "-"]
    after = [x for h in parse_diff(diff) for t, x in h["lines"] if t == "+"]
    return before, after


# ---------------------------------------------------------------- file model

class FileModel:
    def __init__(self, path):
        self.path = path
        with open(path, encoding="utf-8") as f:
            self.text = f.read()
        self.m = rs.mask(self.text)
        self.items = rs.parse_items(self.text, self.m)
        self.fns = list(rs.walk_functions(self.text, self.m))  # (owner, item, in_test)

    def line_start_off(self, line):
        off = 0
        for _ in range(line - 1):
            off = self.text.index("\n", off) + 1
        return off

    def enclosing_fn(self, line):
        best = None
        for owner, it, in_test in self.fns:
            a, b = rs.line_of(self.text, it["start"]), rs.line_of(self.text, it["end"] - 1)
            if a <= line <= b and (best is None or it["start"] > best[1]["start"]):
                best = (owner, it, in_test)
        return best

    def doc_start(self, it):
        """Start offset including doc comments directly above the item."""
        off = it["start"]
        lines = self.text[:off].split("\n")
        k = len(lines) - 2  # line above
        start_line = len(lines) - 1
        while k >= 0 and lines[k].strip().startswith("///"):
            start_line = k
            k -= 1
        return sum(len(l) + 1 for l in lines[:start_line])

    def test_modules(self):
        res = []
        for it in self.items:
            if it["kind"] == "mod" and any("cfg(test)" in a.replace(" ", "") for a in it["attrs"]):
                res.append(it)
        return res

    def all_items(self):
        """(owner, item) for non-test items at top level and inside impls."""
        out = []
        for it in self.items:
            if any("cfg(test)" in a.replace(" ", "") for a in it["attrs"]):
                continue
            if it["kind"] in ("impl", "trait") and it["body"]:
                for sub in rs.parse_items(self.text, self.m, it["body"][0], it["body"][1]):
                    out.append((it["name"], sub))
                out.append((None, it))
            else:
                out.append((None, it))
        return out


def short_name(fn_name):
    return re.split(r"::", fn_name)[-1] if fn_name else ""


# ---------------------------------------------------------------- siblings

def signature_of(fm, owner, it, max_lines=8):
    if it["kind"] in ("struct", "enum", "union") and it["body"]:
        txt = fm.text[it["start"]:it["end"]]
        txt = re.sub(r"^\s*#\[.*\]\s*\n", "", txt, flags=re.M)
        lines = [l.rstrip() for l in txt.strip().split("\n") if l.strip() and not l.strip().startswith("///")]
        if len(lines) > max_lines:
            lines = lines[:max_lines - 1] + ["    ..."]
            lines.append("}")
        return "\n".join(lines)
    if it["kind"] in ("const", "static", "type", "use"):
        return re.sub(r"\s+", " ", it["header"])[:160] + ";"
    sig = rs.sig_of(it) + ";"
    sig = sig.replace(" {", "")
    if owner and it["kind"] == "fn":
        return f"// in impl {owner}\n{sig}"
    return sig


def sibling_signatures(fm, fn_item, fn_src_masked, owner):
    """Signatures of other module items the function mentions."""
    found = []
    seen = set()
    for ow, it in fm.all_items():
        if it["kind"] in ("impl", "mod", "use", "other") or not it["name"]:
            continue
        if it["start"] == fn_item["start"]:
            continue
        nm = it["name"]
        if not re.search(r"(?<![A-Za-z0-9_])" + re.escape(nm) + r"(?![A-Za-z0-9_])", fn_src_masked):
            continue
        key = (ow, nm)
        if key in seen:
            continue
        seen.add(key)
        found.append({"name": nm, "kind": it["kind"], "owner": ow,
                      "signature": signature_of(fm, ow, it),
                      "line": rs.line_of(fm.text, it["start"])})
    return found


def use_lines_for(fm, fn_src_masked):
    res = []
    for it in fm.items:
        if it["kind"] != "use":
            continue
        names = re.findall(r"[A-Za-z_]\w*", fm.m[it["start"]:it["end"]])
        names = [n for n in names if n not in ("use", "pub", "crate", "self", "super", "std", "as")]
        if any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(n) + r"(?![A-Za-z0-9_])", fn_src_masked) for n in names):
            res.append(re.sub(r"\s+", " ", fm.text[it["start"]:it["end"]].strip()))
    return res


# ---------------------------------------------------------------- tests context

def _tests_in(fm, mod_item):
    ts = []
    for it in rs.parse_items(fm.text, fm.m, mod_item["body"][0], mod_item["body"][1]):
        if it["kind"] == "fn" and any(a.startswith("#[test]") for a in it["attrs"]):
            ts.append(it)
    return ts


def _example_tests(text, m, tests, fn_names, k=2, max_lines=25):
    """Pick up to k short tests, preferring ones that mention the function."""
    scored = []
    for t in tests:
        ls = text.rfind("\n", 0, t["start"]) + 1
        src = textwrap.dedent(" " * (t["start"] - ls) + text[t["start"]:t["end"]]) if text[ls:t["start"]].strip() == "" else text[t["start"]:t["end"]]
        n = src.count("\n") + 1
        if n > max_lines:
            continue
        hit = any(x in src for x in fn_names if x)
        scored.append((0 if hit else 1, n, t["start"], src))
    scored.sort()
    return [s[3] for s in scored[:k]]


def test_context(src_root, relfile, crate_dir, fm, fn_item, fn_owner, owner_pub):
    fn_names = [fn_item["name"]]
    cdir = os.path.join(src_root, crate_dir)
    rel_in_crate = os.path.relpath(os.path.join(src_root, relfile), cdir)
    has_lib = os.path.exists(os.path.join(cdir, "src", "lib.rs"))
    is_main = rel_in_crate in ("src/main.rs",) or rel_in_crate.startswith("src/bin/")
    if is_main or not has_lib:
        target = {"kind": "bin", "name": None}
    else:
        target = {"kind": "lib", "name": None}
    # public API reachable from tests/ ?
    tests_dir = os.path.join(cdir, "tests")
    reachable = (target["kind"] == "lib" and fn_item["pub"] and (fn_owner is None or owner_pub)
                 and (rel_in_crate == "src/lib.rs" or _mod_is_pub(cdir, rel_in_crate)))
    mods = fm.test_modules()
    ctx = {"target": target}
    if reachable and os.path.isdir(tests_dir):
        files = sorted(f for f in os.listdir(tests_dir) if f.endswith(".rs"))
        style = None
        for f in files:
            p = os.path.join(tests_dir, f)
            tfm = FileModel(p)
            tests = [it for it in tfm.items if it["kind"] == "fn" and any(a.startswith("#[test]") for a in it["attrs"])]
            score = 2 * sum(1 for t in tests if fn_item["name"] in tfm.text[t["start"]:t["end"]])
            if re.search(r"\buse\s+" + re.escape(pkg_ident(cdir)) + r"\b", tfm.text):
                score += 1  # library-style tests: they import the crate itself
            if style is None or score > style[0]:
                style = (score, f, tfm, tests)
        if style and style[0] >= 1:
            _, f, tfm, tests = style
            ctx["placement"] = {"kind": "tests_file", "file": os.path.join(crate_dir, "tests", "mk_%s.rs"),
                                "style_file": os.path.join(crate_dir, "tests", f)}
            ctx["use_lines"] = [re.sub(r"\s+", " ", tfm.text[i["start"]:i["end"]].strip()) for i in tfm.items if i["kind"] == "use"]
            ctx["examples"] = _example_tests(tfm.text, tfm.m, tests, fn_names)
            ctx["target"] = {"kind": "test", "name": "mk_%s"}
            mod_path = rel_in_crate[len("src/"):-3].replace("/", "::") if rel_in_crate != "src/lib.rs" else ""
            what = (fn_owner_base(fn_owner) if fn_owner else fn_item["name"])
            ctx["suggested_import"] = "use %s::%s%s;" % (os.path.basename(cdir).replace("-", "_") if False else pkg_ident(cdir),
                                                         (mod_path + "::") if mod_path else "", what)
            return ctx
    if mods:
        mod = mods[0]
        tests = _tests_in(fm, mod)
        ctx["placement"] = {"kind": "inline", "file": relfile, "module": mod["name"], "existing_module": True}
        ctx["use_lines"] = [re.sub(r"\s+", " ", fm.text[i["start"]:i["end"]].strip())
                            for i in rs.parse_items(fm.text, fm.m, mod["body"][0], mod["body"][1]) if i["kind"] == "use"]
        ctx["examples"] = _example_tests(fm.text, fm.m, tests, fn_names)
    else:
        ctx["placement"] = {"kind": "inline", "file": relfile, "module": "mk_tests", "existing_module": False}
        ctx["use_lines"] = ["use super::*;"]
        ctx["examples"] = []
        # borrow style from a sibling integration test if there is one
        if os.path.isdir(tests_dir):
            for f in sorted(os.listdir(tests_dir)):
                if f.endswith(".rs"):
                    tfm = FileModel(os.path.join(tests_dir, f))
                    tests = [it for it in tfm.items if it["kind"] == "fn" and any(a.startswith("#[test]") for a in it["attrs"])]
                    ctx["examples"] = _example_tests(tfm.text, tfm.m, tests, fn_names, k=1)
                    break
    return ctx


def pkg_ident(cdir):
    try:
        with open(os.path.join(cdir, "Cargo.toml"), encoding="utf-8") as fh:
            t = fh.read()
        m = re.search(r'^name\s*=\s*"([^"]+)"', t, re.M)
        return m.group(1).replace("-", "_")
    except OSError:
        return os.path.basename(cdir).replace("-", "_")


def fn_owner_base(owner):
    base = re.sub(r"<[^>]*>\s*", "", owner).split(" for ")[-1].strip()
    return re.sub(r"<.*", "", base).strip()


def _mod_is_pub(cdir, rel_in_crate):
    """Is src/<name>.rs declared `pub mod <name>;` in lib.rs?"""
    parts = rel_in_crate.split("/")
    if len(parts) != 2:
        return False
    name = parts[1][:-3]
    try:
        with open(os.path.join(cdir, "src", "lib.rs"), encoding="utf-8") as fh:
            lib = fh.read()
    except OSError:
        return False
    return re.search(r"^\s*pub\s+mod\s+" + re.escape(name) + r"\s*;", lib, re.M) is not None


# ---------------------------------------------------------------- features

def features(fn_src, fn_name, relfile, mutant):
    feats = {"touches_io": [], "in_main_rs": relfile.endswith("main.rs") or "/bin/" in relfile,
             "display_or_debug_fmt": bool(re.search(r"(Display|Debug)", fn_name or "")) and (fn_name or "").endswith("fmt"),
             "fn_lines": fn_src.count("\n") + 1, "genre": mutant.get("genre")}
    for p in IO_PATTERNS:
        if re.search(p, fn_src):
            feats["touches_io"].append(p.replace("\\b", "").replace("\\", ""))
    return feats


# ---------------------------------------------------------------- prompt

def window_function(fn_src, mut_line_in_fn, radius=22):
    lines = fn_src.split("\n")
    if len(lines) <= 2 * radius + 4:
        return fn_src
    a, b = max(1, mut_line_in_fn - radius), min(len(lines), mut_line_in_fn + radius)
    head = lines[:1]
    out = head + (["    // ... %d lines omitted ..." % (a - 1)] if a > 1 else []) + lines[a:b]
    if b < len(lines):
        out += ["    // ... %d lines omitted ..." % (len(lines) - b)] + lines[-1:]
    return "\n".join(out)


def render_prompt(rec, budget=2500):
    """Build the prompt text with trimming rules. Returns (text, trims)."""
    trims = []
    ctx = rec["context"]
    diff = rec["mutant_diff_short"]
    sibs = list(rec["siblings"])
    examples = list(ctx["examples"])
    uses = list(ctx["use_lines"])
    fn_src = rec["function_source"]
    use_decl = list(rec["use_lines"])

    def build():
        p = []
        p.append("Write ONE new Rust unit test. It must pass on the code below and FAIL on the mutated version.\n")
        p.append(f"File: {rec['file']}\nFunction: {rec['function_name']}\n")
        p.append("## Function under test\n```rust\n" + fn_src + "\n```\n")
        p.append("## Mutation (the bug the test must catch)\n```diff\n" + diff + "```\n")
        if use_decl or sibs:
            p.append("## Other items it uses (signatures only)\n```rust\n" +
                     "\n".join(use_decl + [s["signature"] for s in sibs]) + "\n```\n")
        pl = ctx["placement"]
        p.append("## Where the test goes\n" + (
            f"A new `#[test] fn` inside `mod {pl['module']}` in {pl['file']}." if pl["kind"] == "inline"
            else f"A new integration test file in {os.path.dirname(pl['file'])}/ (uses only the public API).") + "\n")
        if ctx.get("suggested_import") and ctx["suggested_import"] not in uses:
            uses.append(ctx["suggested_import"])
        if uses:
            p.append("Imports available in that test module:\n```rust\n" + "\n".join(uses) + "\n```\n")
        if examples:
            p.append("## Example test from this project (style)\n```rust\n" + "\n\n".join(examples) + "\n```\n")
        p.append("Reply with ONE `#[test] fn` in a rust code block. No file, network, process, time or random access.")
        return "\n".join(p)

    text = build()
    steps = [
        ("diff_context_2->1", lambda: _set(diff_ref, shrink_diff(rec["mutant_diff"], 1))),
        ("siblings_max_6", lambda: sibs.__setitem__(slice(None), sibs[:6])),
        ("siblings_drop_non_fn", lambda: sibs.__setitem__(slice(None), [s for s in sibs if s["kind"] in ("fn", "const")])),
        ("examples_to_1", lambda: examples.__setitem__(slice(None), examples[:1])),
        ("examples_drop_long", lambda: examples.__setitem__(slice(None), [e for e in examples if e.count("\n") < 12])),
        ("window_function", None),
        ("siblings_none", lambda: sibs.clear()),
        ("examples_none", lambda: examples.clear()),
    ]
    diff_ref = [diff]

    def _set(ref, v):
        ref[0] = v
    if est_tokens(fn_src) > budget // 2:  # a long function is the cost: cut it first
        steps.insert(0, steps.pop([n for n, _ in steps].index("window_function")))
    for name, fn in steps:
        if est_tokens(text) <= budget:
            break
        if name == "window_function":
            fn_src = window_function(rec["function_source"], rec["mutant_line_in_function"])
        elif fn:
            fn()
            diff = diff_ref[0]
        trims.append(name)
        text = build()
    return text, trims


# ---------------------------------------------------------------- main

def make_record(mutant, diff, src_root, cache):
    relfile = mutant["file"]
    path = os.path.join(src_root, relfile)
    if path not in cache:
        cache[path] = FileModel(path)
    fm = cache[path]
    line = mutant["span"]["start"]["line"]
    fn = mutant.get("function") or {}
    enc = fm.enclosing_fn(line)
    if enc is None:
        return None
    owner, it, in_test = enc
    ds = fm.doc_start(it)
    fn_src = fm.text[ds:it["end"]].rstrip()
    fn_masked = fm.m[it["start"]:it["end"]]
    fn_first_line = rs.line_of(fm.text, ds)
    crate_dir = crate_dir_of(src_root, relfile)
    owner_pub = True
    if owner:
        base = re.sub(r"<[^>]*>\s*", "", owner).split(" for ")[-1].strip()
        base = re.sub(r"<.*", "", base).strip()
        for t in fm.items:
            if t["kind"] in ("struct", "enum", "union") and t["name"] == base:
                owner_pub = t["pub"]
        if " for " in owner and re.search(r"\b(Display|Debug|Default|From)\b", owner):
            owner_pub = True
    before, after = changed_lines(diff)
    rec_id = hashlib.sha1(mutant["name"].encode()).hexdigest()[:10]
    sibs = sibling_signatures(fm, it, fn_masked, owner)
    use_decl = use_lines_for(fm, fn_masked)
    ctx = test_context(src_root, relfile, crate_dir, fm, it, owner, owner_pub)
    tag = "mk_" + rec_id
    if ctx["placement"]["kind"] == "tests_file":
        ctx["placement"]["file"] = ctx["placement"]["file"].replace("mk_%s", tag)
        ctx["target"]["name"] = tag
    rec = {
        "id": f"{mutant.get('package', 'pkg')}-{rec_id}",
        "package": mutant.get("package"),
        "crate_dir": crate_dir,
        "file": relfile,
        "line": line,
        "column": mutant["span"]["start"]["column"],
        "function_name": fn.get("function_name") or it["name"],
        "function_short_name": it["name"],
        "function_owner": owner,
        "function_span": [fn_first_line, rs.line_of(fm.text, it["end"] - 1)],
        "function_source": fn_src,
        "mutant_name": mutant["name"],
        "mutant_genre": mutant.get("genre"),
        "mutant_replacement": mutant.get("replacement"),
        "mutant_diff": diff,
        "mutant_diff_short": shrink_diff(diff, 2),
        "mutated_before": before,
        "mutated_after": after,
        "mutant_line_in_function": max(1, line - fn_first_line + 1),
        "siblings": sibs,
        "use_lines": use_decl,
        "context": ctx,
        "in_test_code": bool(in_test),
        "features": features(fn_src, fn.get("function_name"), relfile, mutant),
        "commands": {"suite": f"cargo test -p {mutant.get('package')}"},
    }
    return rec


def percentile(xs, p):
    xs = sorted(xs)
    if not xs:
        return 0
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mutants-out", required=True, action="append")
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-prompt-tokens", type=int, default=2500)
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args(argv)
    cache, recs, skipped = {}, [], []
    for mo in a.mutants_out:
        for mutant, diff in load_survivors(mo):
            r = make_record(mutant, diff, a.src, cache)
            if r is None:
                skipped.append(mutant["name"])
                continue
            full_prompt, _ = render_prompt(r, budget=10 ** 9)
            trimmed, trims = render_prompt(r, a.max_prompt_tokens)
            r["prompt_tokens_full"] = est_tokens(full_prompt)
            r["prompt_tokens_trimmed"] = est_tokens(trimmed)
            r["trims_applied"] = trims
            r["fits_budget"] = r["prompt_tokens_trimmed"] <= a.max_prompt_tokens
            recs.append(r)
    with open(a.out, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    for s in skipped:
        print("skipped (not inside a fn, e.g. a const initialiser):", s, file=sys.stderr)
    if a.stats:
        for key in ("prompt_tokens_full", "prompt_tokens_trimmed"):
            xs = [r[key] for r in recs]
            if xs:
                print(f"{key}: n={len(xs)} min={min(xs)} p50={percentile(xs, 50)} p90={percentile(xs, 90)} max={max(xs)} mean={int(statistics.mean(xs))}")
        print("fit budget:", sum(1 for r in recs if r["fits_budget"]), "of", len(recs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
