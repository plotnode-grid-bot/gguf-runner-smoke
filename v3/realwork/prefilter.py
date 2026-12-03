#!/usr/bin/env python3
"""Trusted pre-filter for the mutant plan: drop mutants no test can kill or prove. No model.

    python3 -m v3.realwork.prefilter --src PRIVATE_COPY --target-dir DIR [--tasks data/tasks.jsonl]
        [--triage data/triage.json] [--out data/prefilter.json] [--ids a,b] [--cases 20000]

PRIVATE_COPY is a private copy of the target at the pinned commit (with .git:
the privacy-gate suite calls git). Files in it are edited and restored, as
accept.py does. Like accept.py this runs the target's own code outside any
sandbox; it never runs model output. Every kept mutant of the triage gets:

  reach   accept.py's preflight (reach_preflight, the code behind
          `accept.py --preflight`): "probe", "const_fn_demoted_probe" or
          "unprovable". Unprovable: the mutant is in a const fn that a const
          context needs, so every verdict on it would be not_checkable. Dropped.

  equivalence, only for functions a generated harness can drive (free or
          associated fns without `self`, no generics, every parameter an
          integer, bool, char, &str, String, &[u8], Vec<u8>, [u8; N], &[&str]
          or &[String]):
            a bounded differential check. One harness, the same text in both
            builds, calls the function on up to --cases inputs (every
            combination when the pools are small, else a fixed pseudo-random
            pick) and prints a hash of `{:?}` of each result (a panic is
            "PANIC"). Pools: boundary values of each type, every literal in
            the function, its sibling signatures and the record's style
            examples (existing project tests) plus their neighbours, and
            seeded edits of those strings. It is built once on the real code
            and once on the mutant.
            "differs": some input gives another result (the number of the
              first such case is kept). Kept.
            "no_difference": no input told them apart, AND the same harness
              does tell apart every other mutant of the same line that
              compiles (from `cargo mutants --list --diff`; at least one),
              which shows its inputs exercise each operator of that line. Then the crate's whole suite runs on the
              mutant; if it passes too the mutant is "likely_equivalent" and
              dropped.
            "insensitive": no difference, but the harness misses another
              mutant of the line too (or the line has no other mutant), so
              its inputs are not evidence (for example a VIN parser fed
              random bytes). Kept.
            "sensitivity_unchecked": no difference, and whether the inputs
              are sensitive could not be established at all, because
              `cargo mutants --list` could not be run (it is not on the
              machine, or it failed). Kept, and never dropped: an unmade
              measurement is not a negative result.
            A harness that does not compile, a timeout or a crash is not
            evidence either way: "not_drivable", kept.
          other functions: "not_drivable", kept with the old label
          "survived_the_suite" (cargo-mutants found no failing test). They
          are never called equivalent.
  A mutant with a hand-proven kill (examples/) is never dropped; if the
  differential check finds no difference for one, that is reported as a
  miss of the method.
Nothing here asks a model; no mutant is dropped on a model's say-so.
"""
import argparse
import itertools
import json
import os
import random
import re
import subprocess
import sys
import time
import warnings
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from v3.realwork import prompts as PR  # noqa: E402
import accept  # noqa: E402  (flat module through v3.realwork)
import extract_tasks as ex  # noqa: E402
import rustscan as rs  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SCHEMA = "v3-mutant-prefilter-1"
MARK = "MKDIFF"
MAX_CASES = 20000
SEED = 20261202
HARNESS_MOD = "mk_diff_harness"
METHOD = {
    "reach": "accept.py --preflight (reach_preflight): unprovable when the demoted const fn probe build does not "
             "compile",
    "equivalence": "likely_equivalent when the crate's whole suite passes on the mutant AND a bounded differential "
                   "check (generated harness, same text in both builds, up to {cases} inputs from boundary values, "
                   "literals of the function, its siblings and existing tests, and seeded edits) finds no input "
                   "whose {{:?}} result or panic differs, AND the same harness tells apart every other mutant of "
                   "the same line (so its inputs exercise each operator there); only for functions the harness can drive. "
                   "Others keep the label survived_the_suite and are never called equivalent.",
}

INT_RANGES = {
    "u8": (0, 2 ** 8 - 1), "u16": (0, 2 ** 16 - 1), "u32": (0, 2 ** 32 - 1), "u64": (0, 2 ** 64 - 1),
    "u128": (0, 2 ** 128 - 1), "usize": (0, 2 ** 64 - 1),
    "i8": (-2 ** 7, 2 ** 7 - 1), "i16": (-2 ** 15, 2 ** 15 - 1), "i32": (-2 ** 31, 2 ** 31 - 1),
    "i64": (-2 ** 63, 2 ** 63 - 1), "i128": (-2 ** 127, 2 ** 127 - 1), "isize": (-2 ** 63, 2 ** 63 - 1),
}
BASE_INTS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 16, 17, 24, 28, 29, 30, 31, 32, 33, 59, 60, 63, 64, 99,
             100, 101, 127, 128, 255, 256, 365, 366, 999, 1000, 1023, 1024, 1969, 1970, 2000, 2023, 2024, 9999,
             10000, 65535, 65536, -1, -2, -9, -10, -100, -128, -129]
BASE_CHARS = ["a", "z", "A", "Z", "0", "9", " ", "-", "_", ".", ":", "/", "@", "\n", "\t", "é", "\0"]
BASE_STRS = ["", " ", "a", "A", "0", "9", "abc", "ABC", "123", "a b", "a-b", "a_b", "a.b", "a:b", "a/b", "*", "**",
             "?", "\n", "\t", "é", "x" * 40, "0" * 12, "1234567890", "12345678901234567890"]


# ---------------------------------------------------------------- signature

def split_params(text):
    out, depth, cur = [], 0, ""
    for ch in text:
        if ch in "<([":
            depth += 1
        elif ch in ">)]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return [p.strip() for p in out if p.strip()]


def param_kind(ty):
    """A drivable kind for a parameter type, or None."""
    t = re.sub(r"&\s*'\w+\s+", "&", ty.strip())
    t = re.sub(r"\s+", "", t)
    if t in INT_RANGES:
        return ("int", t)
    if t in ("bool", "char"):
        return (t, t)
    if t in ("&str", "String"):
        return ("str", t)
    if t in ("&[u8]", "Vec<u8>"):
        return ("bytes", t)
    m = re.fullmatch(r"\[u8;(\d+)\]", t)
    if m and 1 <= int(m.group(1)) <= 8:
        return ("u8array", int(m.group(1)))
    if t in ("&[&str]", "&[String]", "Vec<String>"):
        return ("strs", t)
    return None


def drivable(rec):
    """(call path, [(kind, type)], None) or (None, None, why)."""
    src = rec["function_source"]
    code = "\n".join(ln for ln in src.split("\n") if not ln.strip().startswith("///"))
    m = rs.mask(code)
    brace = m.find("{")
    if brace < 0:
        return None, None, "no body"
    head = re.sub(r"\s+", " ", code[:brace]).strip()
    hm = re.match(r"(?:#\[[^\]]*\]\s*)*(?:pub(?:\([^)]*\))?\s+)?((?:const|async|unsafe|extern\s+\"[^\"]*\")\s+)*"
                  r"fn\s+(\w+)\s*(<[^>]*>)?\s*\(", head)
    if not hm:
        return None, None, "signature not understood"
    close = rs.match_close(head, hm.end() - 1)
    if close < 0:
        return None, None, "signature not understood"
    quals, name, generics = hm.group(1) or "", hm.group(2), hm.group(3)
    params = head[hm.end():close]
    rest = head[close + 1:].strip()
    ret = rest[2:].strip() if rest.startswith("->") else None
    if rest and ret is None:
        return None, None, "where clause or other tail"
    if "async" in quals or "unsafe" in quals or "extern" in quals:
        return None, None, "async, unsafe or extern fn"
    if generics and not re.fullmatch(r"<\s*'\w+(\s*,\s*'\w+)*\s*>", generics):
        return None, None, "generic fn"
    if ret and re.search(r"\bimpl\b", ret):
        return None, None, "returns impl Trait"
    kinds = []
    for p in split_params(params):
        if re.match(r"&?\s*(mut\s+)?self\b", p) or p.startswith("self"):
            return None, None, "method with self (needs a value of the type)"
        pm = re.match(r"(?:mut\s+)?\w+\s*:\s*(.+)$", p, re.S)
        if not pm:
            return None, None, f"parameter pattern not understood: {p[:40]}"
        k = param_kind(pm.group(1))
        if k is None:
            return None, None, f"parameter type not drivable: {pm.group(1).strip()[:40]}"
        kinds.append(k)
    owner = rec.get("function_owner")
    if owner:
        if "<" in owner or " for " in owner:
            return None, None, "generic or trait impl owner"
        call = f"{ex.fn_owner_base(owner)}::{name}"
    else:
        call = name
    return call, kinds, None


# ---------------------------------------------------------------- literals and pools

STR_RE = re.compile(r'(b?)"((?:[^"\\]|\\.)*)"', re.S)
CHAR_RE = re.compile(r"(b?)'((?:[^'\\]|\\.|\\u\{[0-9a-fA-F]+\}))'")
INT_RE = re.compile(r"(?<![\w.])(0x[0-9a-fA-F_]+|0b[01_]+|0o[0-7_]+|\d[\d_]*)(?:[iu](?:8|16|32|64|128|size))?(?![\w.])")


def _unescape(s):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        return _unescape_raw(s)


def _unescape_raw(s):
    try:
        return re.sub(r"\\u\{([0-9a-fA-F]+)\}", lambda m: chr(int(m.group(1), 16)),
                      s).encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")
    except (UnicodeDecodeError, UnicodeEncodeError, ValueError):
        return s


def literals(text):
    """Integer, string, char and byte-string literals in Rust text (comments skipped)."""
    nocomment = re.sub(r"//[^\n]*", "", text)
    strs, bstrs, chars, ints = [], [], [], []
    for m in STR_RE.finditer(nocomment):
        (bstrs if m.group(1) else strs).append(_unescape(m.group(2)))
    for m in CHAR_RE.finditer(nocomment):
        v = _unescape(m.group(2))
        if len(v) == 1:
            (ints.append(ord(v)) if m.group(1) else chars.append(v))
    code = STR_RE.sub('""', nocomment)
    for m in INT_RE.finditer(code):
        try:
            ints.append(int(m.group(1).replace("_", ""), 0))
        except ValueError:
            pass
    return ints, strs, bstrs, chars


def _uniq(xs, cap=None):
    out = list(dict.fromkeys(xs))
    return out[:cap] if cap else out


def string_edits(seeds, rng, n_random):
    """Seeds, then every one-character edit of each short seed (digits to all digits, letters to a few
    letters, deletions), then n_random seeded multi-point edits."""
    out = list(seeds)
    alpha = {"digit": "0123456789", "lower": "abcxyz", "upper": "ABCXYZ", "other": " -_.:/@"}

    def cls(ch):
        return "digit" if ch.isdigit() else "lower" if ch.islower() else "upper" if ch.isupper() else "other"
    for s in seeds:
        if len(s) > 48:
            continue
        for i, ch in enumerate(s):
            for r in alpha[cls(ch)]:
                if r != ch:
                    out.append(s[:i] + r + s[i + 1:])
            out.append(s[:i] + s[i + 1:])
            out.append(s[:i] + ch + s[i:])
    seeds = [s for s in seeds if s]
    for _ in range(n_random if seeds else 0):
        s = list(rng.choice(seeds))
        for _k in range(rng.randint(2, 4)):
            if not s:
                break
            i = rng.randrange(len(s))
            s[i] = rng.choice(alpha[cls(s[i])])
        out.append("".join(s))
    return _uniq(out)


def shaped_strings(near, rng, n=1500):
    """Strings whose length or shape sits on the numbers the function names: runs of n characters for every
    small literal n and its neighbours, `word value` lines with a value of that length, random digit runs and
    digit groups with separators, upper-case alphanumeric runs. Seeded, so the same in every build."""
    lens = sorted({v for v in near if 0 <= v <= 64} | {7, 8, 9, 10, 11, 12, 13, 15, 16, 17})
    out = []
    for k in lens:
        out += ["x" * k, "1" * k, "a " + "x" * k, "ab " + "1" * k]
    alnum = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"
    seps = [" ", "-", ".", "", "(", ") ", "+1 ", ","]
    for _ in range(n):
        k = rng.choice(lens)
        shape = rng.randrange(4)
        if shape == 0:
            out.append("".join(rng.choice("0123456789") for _ in range(k)))
        elif shape == 1:
            out.append("".join(rng.choice(alnum) for _ in range(k)))
        elif shape == 2:
            groups = [("".join(rng.choice("0123456789") for _ in range(g))) for g in rng.choice(
                [(3, 3, 4), (1, 3, 3, 4), (2, 4, 4), (3, 4), (4, 4, 4, 4)])]
            out.append(rng.choice(seps).join(groups) if rng.random() < 0.7 else
                       "".join(rng.choice(seps) + g for g in groups))
        else:
            out.append(rng.choice(["a ", "x: ", "", "id "]) + "".join(rng.choice(alnum.lower()) for _ in range(k)))
    return _uniq(out)


def pools(rec, kinds, seed=SEED):
    """One pool per parameter slot (a [u8; N] is N slots). Deterministic."""
    rng = random.Random(seed)
    texts = [rec["function_source"]] + [s["signature"] for s in rec.get("siblings") or []] + \
        list(rec["context"].get("examples") or [])
    ints, strs, bstrs, chars = [], [], [], []
    for t in texts:
        i, s, b, c = literals(t)
        ints += i
        strs += s
        bstrs += b
        chars += c
    near = []
    for v in ints:
        near += [v - 1, v, v + 1]
    # sums and differences of two literals (and neighbours): boundaries that sit on
    # arithmetic of the function's constants, such as the last day of a 400-year era
    lits = _uniq(ints)[:40]
    combos = []
    for a, b in itertools.combinations(lits, 2):
        for v in (a + b, a - b, b - a):
            combos += [v - 1, v, v + 1]
    out = []
    for kind, ty in kinds:
        if kind == "int":
            lo, hi = INT_RANGES[ty]
            vals = [v for v in _uniq(BASE_INTS + near + combos + [lo, lo + 1, hi, hi - 1]) if lo <= v <= hi]
            out.append(("int", ty, sorted(vals)))
        elif kind == "bool":
            out.append(("bool", ty, [False, True]))
        elif kind == "char":
            out.append(("char", ty, _uniq(BASE_CHARS + chars + [s for s in strs if len(s) == 1])))
        elif kind == "str":
            seeds = _uniq(strs + BASE_STRS + chars)
            out.append(("str", ty, _uniq(string_edits(seeds, rng, 3000)[:4500] + shaped_strings(near, rng))))
        elif kind == "bytes":
            seeds = _uniq([s.encode("utf-8", "replace") for s in strs + BASE_STRS] + [s.encode("latin-1", "replace")
                                                                                     for s in bstrs])
            vals = list(seeds) + [bytes([v % 256]) for v in near if 0 <= v < 256]
            vals += [bytes([0] * n) for n in (1, 2, 31, 32, 33, 64, 65)] + [bytes([255] * n) for n in (1, 32, 33)]
            digits = [v for v in range(10)]
            vals += [s.encode() for s in shaped_strings(near, rng)[:1500]]
            for _ in range(1500):
                n = rng.choice([0, 1, 2, 3, 4, 5, 8, 9, 10, 15, 16, 17, 20, 32, 33])
                pick = rng.choice([digits, [v % 256 for v in near if 0 <= v < 256] or digits, list(range(256))])
                vals.append(bytes(rng.choice(pick) for _ in range(n)))
            out.append(("bytes", ty, _uniq(vals)[:4000]))
        elif kind == "u8array":
            vals = [v for v in _uniq(BASE_INTS + near) if 0 <= v <= 255]
            for _ in range(ty):
                out.append(("int", "u8", sorted(vals)))
        elif kind == "strs":
            base = _uniq(strs + BASE_STRS[:12])[:40]
            vals = [[]] + [[s] for s in base]
            for _ in range(400):
                vals.append([rng.choice(base) for _ in range(rng.randint(2, 4))])
            seen, uniq = set(), []
            for v in vals:
                if tuple(v) not in seen:
                    seen.add(tuple(v))
                    uniq.append(v)
            out.append(("strs", ty, uniq))
    return out


# ---------------------------------------------------------------- harness

def rs_str(s):
    out = []
    for ch in s:
        o = ord(ch)
        if ch in '"\\':
            out.append("\\" + ch)
        elif 32 <= o < 127:
            out.append(ch)
        else:
            out.append("\\u{%x}" % o)
    return '"' + "".join(out) + '"'


def rs_bytes(b):
    return "&[" + ",".join(str(x) for x in b) + "]"


def rs_char(c):
    return "'\\u{%x}'" % ord(c)


def related(s, rng):
    """A string derived from s: each character that is not a letter or digit is kept, dropped, or replaced
    by 0 to 3 random characters; letters and digits are kept. Pairs such as a pattern and a text it
    should match, or a prefix and a line."""
    out = []
    for ch in s:
        if ch.isalnum():
            out.append(ch)
            continue
        r = rng.randrange(4)
        if r == 0:
            out.append(ch)
        elif r == 1:
            continue
        else:
            out.append("".join(rng.choice("ab/._-1") for _ in range(rng.randrange(4))))
    return "".join(out)


def joint_cases(slot_pools, rng, n=4000):
    """Extra cases where one string argument is derived from another (see related()). Appends the derived
    strings to the pools and returns index tuples. Empty with fewer than two string slots."""
    strs = [i for i, p in enumerate(slot_pools) if p[0] == "str"]
    if len(strs) < 2:
        return []
    cases = []
    for _ in range(n):
        i, j = rng.sample(strs, 2)
        base = rng.choice(slot_pools[i][2][:600])
        slot_pools[j][2].append(related(base, rng))
        ix = [rng.randrange(len(p[2])) for p in slot_pools]
        ix[i] = slot_pools[i][2].index(base)
        ix[j] = len(slot_pools[j][2]) - 1
        cases.append(ix)
    return cases


def harness(call, kinds, slot_pools, cases=MAX_CASES, seed=SEED, extra=()):
    """Rust text of the harness module (same text for the real code and the mutant).
    extra: index tuples run after the main cases."""
    decl, args = [], []
    for i, (kind, ty, vals) in enumerate(slot_pools):
        if kind == "int":
            decl.append(f"let p{i}: &[{ty}] = &[{','.join(str(v) for v in vals)}];")
        elif kind == "bool":
            decl.append(f"let p{i}: &[bool] = &[false, true];")
        elif kind == "char":
            decl.append(f"let p{i}: &[char] = &[{','.join(rs_char(c) for c in vals)}];")
        elif kind == "str":
            decl.append(f"let p{i}: &[&str] = &[{','.join(rs_str(s) for s in vals)}];")
        elif kind == "bytes":
            decl.append(f"let p{i}: &[&[u8]] = &[{','.join(rs_bytes(b) for b in vals)}];")
        elif kind == "strs":
            decl.append(f"let p{i}: &[&[&str]] = &[{','.join('&[' + ','.join(rs_str(s) for s in v) + ']' for v in vals)}];")
    slot = 0
    for kind, ty in kinds:
        if kind == "u8array":
            args.append("[" + ",".join(f"p{slot + k}[ix[{slot + k}]]" for k in range(ty)) + "]")
            slot += ty
            continue
        a = f"p{slot}[ix[{slot}]]"
        if kind == "str" and ty == "String":
            a += ".to_string()"
        elif kind == "bytes" and ty == "Vec<u8>":
            a += ".to_vec()"
        elif kind == "strs" and ty == "&[String]":
            a = f"&{a}.iter().map(|s| s.to_string()).collect::<Vec<String>>()"
        elif kind == "strs" and ty == "Vec<String>":
            a = f"{a}.iter().map(|s| s.to_string()).collect::<Vec<String>>()"
        args.append(a)
        slot += 1
    n = len(slot_pools)
    extra_text = ",".join("[" + ",".join(str(x) for x in ix) + "]" for ix in extra)
    shown = "(" + ", ".join(f"&p{i}[ix[{i}]]" for i in range(n)) + ("," if n == 1 else "") + ")"
    body = "\n".join("        " + d for d in decl)
    return f"""

#[cfg(test)]
#[allow(warnings, clippy::all)]
mod {HARNESS_MOD} {{
    use super::*;

    #[test]
    fn {HARNESS_MOD}_run() {{
{body}
        let sizes: [u64; {n}] = [{', '.join(f'p{i}.len() as u64' for i in range(n))}];
        let total: u64 = sizes.iter().fold(1u64, |a, b| a.saturating_mul(*b));
        let exhaustive = total <= {cases};
        let n = if exhaustive {{ total }} else {{ {cases} }};
        let mut state: u64 = {seed};
        ::std::panic::set_hook(Box::new(|_| {{}}));
        let extra: &[[usize; {n}]] = &[{extra_text}];
        println!();
        for case in 0..n + extra.len() as u64 {{
            let mut ix = [0usize; {n}];
            let mut c = case;
            for k in 0..{n} {{
                if case >= n {{
                    ix[k] = extra[(case - n) as usize][k];
                }} else if exhaustive {{
                    ix[k] = (c % sizes[k]) as usize;
                    c /= sizes[k];
                }} else {{
                    state = state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                    ix[k] = ((state >> 33) % sizes[k]) as usize;
                }}
            }}
            let got = ::std::panic::catch_unwind(::std::panic::AssertUnwindSafe(|| format!("{{:?}}", {call}({', '.join(args)}))));
            let got = match got {{ Ok(s) => s, Err(_) => String::from("PANIC") }};
            let mut h = ::std::collections::hash_map::DefaultHasher::new();
            ::std::hash::Hash::hash(&got, &mut h);
            let mut shown = format!("{{:?}}", {shown});
            shown.truncate(160);
            println!("{MARK}\\t{{}}\\t{{:016x}}\\t{{}}", case, ::std::hash::Hasher::finish(&h), shown);
        }}
        println!("{MARK}_END\\t{{}}", n + extra.len() as u64);
    }}
}}
"""


# ---------------------------------------------------------------- running

def _env(target_dir):
    return dict(os.environ, CARGO_NET_OFFLINE="true", CARGO_BUILD_JOBS="2", RUST_BACKTRACE="0",
                CARGO_TERM_COLOR="never", CARGO_TARGET_DIR=str(target_dir))


def target_args(rec):
    tgt = rec["context"]["target"]
    if tgt["kind"] == "bin":
        return ["--bin", tgt["name"] or rec["package"]]
    return ["--lib"]


def run_harness(rec, workdir, target_dir, text, timeout):
    """Write text (the file with the harness), run the harness test. Returns (status, {case: (hash, shown)})."""
    path = Path(workdir) / rec["file"]
    orig = path.read_text(encoding="utf-8")
    try:
        path.write_text(text, encoding="utf-8")
        cmd = ["cargo", "test", "--offline", "-p", rec["package"], *target_args(rec), f"{HARNESS_MOD}_run",
               "--", "--nocapture", "--test-threads", "1"]
        r = accept.run(cmd, str(workdir), _env(target_dir), timeout)
    finally:
        path.write_text(orig, encoding="utf-8")
    if r["status"] == "timeout":
        return "timeout", {}
    outs, end = {}, None
    for ln in r["out"].split("\n"):
        if ln.startswith(MARK + "\t"):
            parts = ln.split("\t", 3)
            if len(parts) == 4:
                outs[int(parts[1])] = (parts[2], parts[3])
        elif ln.startswith(MARK + "_END\t"):
            end = int(ln.split("\t")[1])
    if not outs and end is None:
        if accept.classify_run(r, f"{HARNESS_MOD}_run") == "build_error" or "could not compile" in r["out"]:
            return "build_error", {"tail": accept._tail(r["out"], "error")}
        return "not_run", {}
    # the whole run ended normally only with the end marker, every case and exit 0
    if r["code"] != 0 or end is None or len(outs) != end:
        return "crash", outs
    return "ok", outs


def suite_passes(rec, workdir, target_dir, timeout):
    path = Path(workdir) / rec["file"]
    orig = path.read_text(encoding="utf-8")
    try:
        path.write_text(accept.apply_diff(orig, rec["mutant_diff"]), encoding="utf-8")
        r = accept.run(["cargo", "test", "--offline", "-p", rec["package"]], str(workdir), _env(target_dir), timeout)
    finally:
        path.write_text(orig, encoding="utf-8")
    return r["status"] == "exit" and r["code"] == 0


def same_line_mutants(workdir, rec, cache):
    """Other mutants cargo-mutants makes on the line of rec's mutant: [(name, diff)].

    Raises ListingUnavailable when `cargo mutants --list` cannot be run or its
    output cannot be read. That is a different thing from a line with no other
    mutant, and the caller has to tell them apart: without the listing there is
    no sensitivity check at all, and reporting that as "the inputs are not
    sensitive" would be a measurement that was never made.
    """
    key = (rec["package"], rec["file"])
    if key not in cache:
        try:
            r = subprocess.run(["cargo", "mutants", "--list", "--json", "--diff",
                                "-p", rec["package"], "-f", rec["file"]],
                               cwd=str(workdir), capture_output=True, text=True, timeout=300,
                               env=dict(os.environ, CARGO_NET_OFFLINE="true"))
        except (OSError, subprocess.SubprocessError) as exc:
            raise ListingUnavailable(f"cargo mutants --list could not be run: {exc}") from exc
        if r.returncode != 0:
            raise ListingUnavailable(f"cargo mutants --list exited {r.returncode}: "
                                     f"{(r.stderr or '').strip()[-200:]}")
        try:
            cache[key] = json.loads(r.stdout)
        except ValueError as exc:
            raise ListingUnavailable(f"cargo mutants --list output could not be read: {exc}") from exc
    out = []
    for m in cache[key]:
        name = m.get("name") or ""
        if name == rec["mutant_name"] or (m.get("span") or {}).get("start", {}).get("line") != rec["line"]:
            continue
        if m.get("file") == rec["file"] and m.get("diff"):
            out.append((name, m["diff"]))
    return out


class ListingUnavailable(RuntimeError):
    """`cargo mutants --list` could not be run or read, so sensitivity is unknown."""


def _same_code(text):
    """Text without the cargo-mutants marker comment and with whitespace runs collapsed."""
    return re.sub(r"\s+", " ", text.replace("/* ~ changed by cargo-mutants ~ */", " "))


def tells_apart(base, outs):
    """First case where outs differs from base (a missing case counts), or None."""
    for case in sorted(base):
        if case not in outs or outs[case][0] != base[case][0]:
            return case
    return None


class Prefilter:
    def __init__(self, records, workdir, target_dir, cases=MAX_CASES, timeout=600, log=None, max_siblings=6):
        self.records = records
        self.workdir = Path(workdir)
        self.target_dir = Path(target_dir)
        self.cases = cases
        self.timeout = timeout
        self.original = {}
        self.listing = {}
        self.max_siblings = max_siblings
        self.log = log or (lambda *_: None)

    def reach(self, rec):
        return accept.reach_preflight(rec, str(self.workdir), timeout=self.timeout, target_dir=str(self.target_dir))

    def differential(self, rec):
        call, kinds, why = drivable(rec)
        if why:
            return {"result": "not_drivable", "why": why}
        slot_pools = pools(rec, kinds)
        extra = joint_cases(slot_pools, random.Random(SEED + 1))
        h = harness(call, kinds, slot_pools, self.cases, extra=extra)
        key = (rec["file"], rec["function_name"], h)
        orig = (self.workdir / rec["file"]).read_text(encoding="utf-8")
        if key not in self.original:
            self.original[key] = run_harness(rec, self.workdir, self.target_dir, orig.rstrip("\n") + "\n" + h,
                                             self.timeout)
        st, base = self.original[key]
        if st != "ok" or not base:
            return {"result": "not_drivable", "why": f"harness on the real code: {st}",
                    "detail": (base.get("tail") if isinstance(base, dict) and "tail" in base else None)}
        mtext = accept.apply_diff(orig, rec["mutant_diff"]).rstrip("\n") + "\n" + h
        st, outs = run_harness(rec, self.workdir, self.target_dir, mtext, self.timeout)
        info = {"call": call, "cases": len(base)}
        if st == "build_error":
            return dict(info, result="not_drivable", why="harness on the mutant did not compile")
        case = tells_apart(base, outs)
        if case is not None:
            # the case number, not the input text: inputs are generated strings and digit runs, and this
            # report is committed to a public repo (rerun the harness to see the input)
            return dict(info, result="differs", witness_case=case,
                        how="mutant stopped (timeout or crash)" if case not in outs else "other result")
        if st != "ok":
            return dict(info, result="not_drivable", why=f"harness on the mutant: {st}")
        # Sensitivity: the same inputs must tell apart every other (compiling) mutant of this line.
        killed, missed = [], []
        mine = _same_code(accept.apply_diff(orig, rec["mutant_diff"]))
        try:
            siblings = same_line_mutants(self.workdir, rec, self.listing)
        except ListingUnavailable as exc:
            # No listing means no sensitivity check. Say so, and keep the mutant:
            # a claim of "insensitive" here would be a measurement never made.
            return dict(info, result="sensitivity_unchecked", why=str(exc))
        for name, diff in siblings[:self.max_siblings]:
            try:
                sib = accept.apply_diff(orig, diff)
            except ValueError:
                continue
            if _same_code(sib) == mine:  # the same mutant under another name
                continue
            stext = sib.rstrip("\n") + "\n" + h
            sst, souts = run_harness(rec, self.workdir, self.target_dir, stext, self.timeout)
            if sst == "build_error":
                continue
            (killed if tells_apart(base, souts) is not None else missed).append(name.split(": ", 1)[-1])
            if missed:
                break
        if killed and not missed:
            return dict(info, result="no_difference", sensitive_to=killed)
        return dict(info, result="insensitive", told_apart=killed, not_told_apart=missed,
                    why="no difference, but the inputs do not tell every other mutant of this line apart either")

    def one(self, rec, proven):
        entry = {"id": rec["id"], "mutant": rec["mutant_name"].split(": ", 1)[-1], "proven_by": proven}
        t0 = time.monotonic()
        try:
            entry["reach"] = self.reach(rec)["reach"]
        except ValueError as exc:
            entry["reach"] = "error"
            entry["error"] = str(exc)[:200]
            return entry
        if entry["reach"] == "unprovable":
            entry["drop"] = "unprovable"
            entry["detail"] = ("mutant in a const fn that a const context needs: the demoted probe build does not "
                               "compile, so reach cannot be proven (every verdict would be not_checkable)")
            return entry
        diff = self.differential(rec)
        entry["differential"] = diff
        if diff["result"] == "no_difference":
            ok = suite_passes(rec, self.workdir, self.target_dir, self.timeout)
            entry["suite_passes_on_mutant"] = ok
            if ok:
                entry["label"] = "likely_equivalent"
                if proven:
                    entry["method_miss"] = True
                    entry["label"] = "survived_the_suite"
                else:
                    entry["drop"] = "likely_equivalent"
                    entry["detail"] = (f"the suite passes on the mutant and {diff['cases']} inputs of "
                                       f"{diff['call']} give the same result")
            else:
                entry["label"] = "killed_by_suite"
        elif diff["result"] == "differs":
            entry["label"] = "differs"
        else:
            entry["label"] = "survived_the_suite"
        entry["seconds"] = round(time.monotonic() - t0, 1)
        return entry


def run(records, kept, workdir, target_dir, commit, cases=MAX_CASES, timeout=600, log=print, partial=None):
    """partial: a JSONL file of finished entries (commit and id), read first and appended to, so an
    interrupted run goes on where it stopped."""
    from v3.realwork import triage as T
    proven = T.proven_ids(list(records.values()))
    pf = Prefilter(records, workdir, target_dir, cases, timeout)
    done = {}
    if partial and Path(partial).is_file():
        for ln in Path(partial).read_text().splitlines():
            e = json.loads(ln)
            if e.get("commit") == commit and e.get("cases") == cases:
                done[e["entry"]["id"]] = e["entry"]
    entries = []
    for n, row in enumerate(kept):
        if row["id"] in done:
            entries.append(done[row["id"]])
            continue
        e = pf.one(records[row["id"]], proven.get(row["id"]))
        entries.append(e)
        if partial:
            with open(partial, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"commit": commit, "cases": cases, "entry": e}) + "\n")
        log(f"{n + 1}/{len(kept)} {e['id']} reach={e.get('reach')} "
            f"diff={(e.get('differential') or {}).get('result')} label={e.get('label')} drop={e.get('drop')}")
    return report(entries, commit, cases)


def report(entries, commit, cases=MAX_CASES):
    drops = [e for e in entries if e.get("drop")]
    diff = Counter((e.get("differential") or {}).get("result") for e in entries if e.get("differential"))
    counts = {
        "checked": len(entries),
        "unprovable": sum(1 for e in drops if e["drop"] == "unprovable"),
        "likely_equivalent": sum(1 for e in drops if e["drop"] == "likely_equivalent"),
        "kept": len(entries) - len(drops),
        "reach": dict(sorted(Counter(e.get("reach") for e in entries).items())),
        "differential": {k: diff.get(k, 0) for k in ("differs", "no_difference", "insensitive",
                                                     "sensitivity_unchecked", "not_drivable")},
        "labels": dict(sorted(Counter(e.get("label") or e.get("drop") for e in entries).items())),
        "method_misses": sum(1 for e in entries if e.get("method_miss")),
    }
    return {"schema": SCHEMA, "commit": commit, "method": {k: v.format(cases=cases) for k, v in METHOD.items()},
            "cases": cases, "seed": SEED, "counts": counts,
            "dropped": [{"id": e["id"], "reason": e["drop"], "detail": e["detail"]} for e in drops],
            "entries": entries}


def load(path=DATA / "prefilter.json"):
    path = Path(path)
    return json.loads(path.read_text()) if path.is_file() else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, required=True, help="private copy of the target at the pinned commit")
    ap.add_argument("--target-dir", type=Path, required=True)
    ap.add_argument("--tasks", type=Path, default=DATA / "tasks.jsonl")
    ap.add_argument("--triage", type=Path, default=DATA / "triage.json")
    ap.add_argument("--target", type=Path, default=DATA / "target.json")
    ap.add_argument("--out", type=Path, default=DATA / "prefilter.json")
    ap.add_argument("--ids", default="")
    ap.add_argument("--cases", type=int, default=MAX_CASES)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--partial", type=Path, default=None, help="resume file (JSONL of finished entries)")
    args = ap.parse_args(argv)
    target = json.loads(args.target.read_text())
    head = subprocess.run(["git", "-C", str(args.src), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if head != target["commit"]:
        print(f"the copy is at {head}, the pinned commit is {target['commit']}", file=sys.stderr)
        return 2
    records = PR.load_records(args.tasks)
    kept = json.loads(args.triage.read_text())["kept"]
    if args.ids:
        want = set(args.ids.split(","))
        kept = [k for k in kept if k["id"] in want]
    out = run(records, kept, args.src, args.target_dir, target["commit"], args.cases, args.timeout,
              log=lambda s: print(s, file=sys.stderr, flush=True), partial=args.partial)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out["counts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
