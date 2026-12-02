"""Shared test fixture: a tiny Rust crate plus a hand-made cargo-mutants
output for it. Used by test_extract.py and test_accept.py."""
import json
import os


def _w(path, text):
    with open(path, "w") as fh:
        fh.write(text)

CARGO = """[package]
name = "tiny"
version = "0.1.0"
edition = "2021"
"""

LIB = '''//! tiny crate
use std::fmt;

pub const LIMIT: u32 = 10;

pub struct Meter {
    pub value: u32,
}

/// Adds up to the limit.
pub fn cap_add(a: u32, b: u32) -> u32 {
    if a >= LIMIT {
        return a;
    }
    helper(a, b)
}

fn helper(a: u32, b: u32) -> u32 {
    a + b
}

impl fmt::Display for Meter {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.value)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn helper_adds() {
        assert_eq!(helper(1, 2), 3);
    }
}
'''

ITEST = '''use tiny::cap_add;

#[test]
fn cap_add_returns_big_unchanged() {
    assert_eq!(cap_add(50, 1), 50);
}
'''

# mutant: `a >= LIMIT` -> `a > LIMIT` in cap_add (survives: no test at the boundary)
DIFF = """--- src/lib.rs
+++ replace >= with > in cap_add
@@ -9,13 +9,13 @@
 }
 
 /// Adds up to the limit.
 pub fn cap_add(a: u32, b: u32) -> u32 {
-    if a >= LIMIT {
+    if a > /* ~ changed by cargo-mutants ~ */ LIMIT {
         return a;
     }
     helper(a, b)
 }
 
 fn helper(a: u32, b: u32) -> u32 {
"""


def make_project(root):
    os.makedirs(os.path.join(root, "src"))
    os.makedirs(os.path.join(root, "tests"))
    _w(os.path.join(root, "Cargo.toml"), CARGO)
    _w(os.path.join(root, "src", "lib.rs"), LIB)
    _w(os.path.join(root, "tests", "basic.rs"), ITEST)


def make_mutants_out(root, out):
    os.makedirs(os.path.join(out, "diff"))
    _w(os.path.join(out, "diff", "m1.diff"), DIFF)
    mut = {
        "name": "src/lib.rs:13:8: replace >= with > in cap_add", "package": "tiny", "file": "src/lib.rs",
        "function": {"function_name": "cap_add", "return_type": "-> u32",
                     "span": {"start": {"line": 12, "column": 1}, "end": {"line": 18, "column": 2}}},
        "span": {"start": {"line": 13, "column": 10}, "end": {"line": 13, "column": 12}},
        "replacement": ">", "genre": "BinaryOperator"}
    outcomes = {"outcomes": [
        {"scenario": "Baseline", "summary": "Success", "log_path": "log/baseline.log", "diff_path": None, "phase_results": []},
        {"scenario": {"Mutant": mut}, "summary": "MissedMutant", "log_path": "log/x.log", "diff_path": "diff/m1.diff", "phase_results": []},
        {"scenario": {"Mutant": dict(mut, name="other")}, "summary": "CaughtMutant", "log_path": "log/y.log", "diff_path": None, "phase_results": []},
    ], "total_mutants": 2, "missed": 1, "caught": 1}
    _w(os.path.join(out, "outcomes.json"), json.dumps(outcomes))
    return out


# ---- a second crate, for mutants inside `const fn` -------------------------

CONST_CARGO = CARGO.replace('name = "tiny"', 'name = "constfn"')

CONST_LIB = '''//! crate with const fns
pub struct Gauge {
    pub raw: u32,
}

pub const fn is_big(n: u32) -> bool {
    n >= 100
}

pub const fn scale(n: u32) -> u32 {
    n * 2
}

pub const BASE: u32 = scale(21);

pub const fn twice(n: u32) -> u32 {
    n * 2
}

const _: () = assert!(twice(3) == 6);

impl Gauge {
    pub const unsafe fn peek(&self) -> u32 {
        self.raw + 1
    }
}

pub fn cap(a: u32) -> u32 {
    if a >= 50 {
        0
    } else {
        a
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn base_is_set() {
        assert_eq!(BASE, 42);
    }
}
'''

# (name in the source, original text, mutated text)
CONST_MUTANTS = {
    "is_big": ("    n >= 100\n", "    n > 100\n"),
    "scale": ("    n * 2\n}\n\npub const BASE", "    n + 2\n}\n\npub const BASE"),
    "twice": ("    n * 2\n}\n\nconst _", "    n + 2\n}\n\nconst _"),
    "peek": ("        self.raw + 1\n", "        self.raw - 1\n"),
    "cap": ("    if a >= 50 {", "    if a > 50 {"),
}


def make_const_project(root):
    os.makedirs(os.path.join(root, "src"))
    os.makedirs(os.path.join(root, "tests"))
    _w(os.path.join(root, "Cargo.toml"), CONST_CARGO)
    _w(os.path.join(root, "src", "lib.rs"), CONST_LIB)


def const_task(fn_name):
    """A task record by hand for the mutant of `fn_name` in CONST_LIB, placed
    in the crate's existing test module."""
    import difflib
    old, new = CONST_MUTANTS[fn_name]
    assert CONST_LIB.count(old) == 1
    mutated = CONST_LIB.replace(old, new)
    diff = "".join(difflib.unified_diff(CONST_LIB.splitlines(True), mutated.splitlines(True),
                                        "src/lib.rs", "mutated", n=3))
    line = CONST_LIB[:CONST_LIB.index(old)].count("\n") + 1
    fn_line = CONST_LIB[:CONST_LIB.index("fn " + fn_name)].count("\n") + 1
    return {
        "id": "constfn-" + fn_name, "package": "constfn", "file": "src/lib.rs", "line": line,
        "function_name": fn_name,
        "function_source": CONST_LIB.split("\n")[fn_line - 1],
        "mutant_diff": diff,
        "context": {"target": {"kind": "lib", "name": None},
                    "placement": {"kind": "inline", "file": "src/lib.rs", "module": "tests", "existing_module": True},
                    "use_lines": ["use super::*;"], "examples": []},
    }
