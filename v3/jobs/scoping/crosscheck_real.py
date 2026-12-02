#!/usr/bin/env python3
"""Run each data task's reference over this repo's real data and compare.

For every `data` task, the Rust reference is built once (offline, standard
library only) into a small program that reads one input per line on stdin
and prints the Debug text of the result. The expected value for each real
input comes from the trusted Python parser that already reads that format
in this repo (scripts/metrics.py, lab/lab_parsers.py), or, where no such
parser exists, from a stated fact about the data (every real record is
valid). Prints one summary line per task and exits 1 on any disagreement.

Usage: python3 v3/jobs/scoping/crosscheck_real.py [--work DIR] [--show N]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from lab import lab_parsers  # noqa: E402
from scripts import metrics  # noqa: E402

TASKS = ROOT / "v3" / "tasks"


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


MAIN = r'''
mod reference;
use std::io::{BufRead, Write};

fn unesc(s: &str) -> String {
    let mut out = String::new();
    let mut it = s.chars();
    while let Some(c) = it.next() {
        if c == '\\' {
            match it.next() {
                Some('t') => out.push('\t'),
                Some('n') => out.push('\n'),
                Some('r') => out.push('\r'),
                Some(o) => out.push(o),
                None => {}
            }
        } else {
            out.push(c);
        }
    }
    out
}

fn main() {
    let stdin = std::io::stdin();
    let mut out = std::io::stdout().lock();
    for line in stdin.lock().lines() {
        let line = line.unwrap();
        let parts: Vec<String> = line.split('\t').map(unesc).collect();
        let text = CALL;
        writeln!(out, "{}", text).unwrap();
    }
}
'''

CALLS = {
    "metrics_record": 'format!("{:?}", reference::metrics_record(&parts.chunks(2).map(|c| (c[0].clone(), c[1].clone())).collect::<Vec<_>>()))',
}


def run_reference(task: str, inputs: list[str], work: Path, source: Path | None = None) -> list[str]:
    """Build `source` (default: the task's reference.rs) and run it on inputs."""
    source = source or TASKS / task / "reference.rs"
    d = work / (task + ("" if source.name == "reference.rs" else "__" + source.stem))
    if d.exists():
        shutil.rmtree(d)
    (d / "src").mkdir(parents=True)
    (d / "Cargo.toml").write_text(f'[package]\nname = "x_{task}"\nversion = "0.0.0"\nedition = "2021"\n')
    shutil.copy(source, d / "src" / "reference.rs")
    call = CALLS.get(task, f'format!("{{:?}}", reference::{task}(&parts[0]))')
    (d / "src" / "main.rs").write_text(MAIN.replace("CALL", call))
    env = dict(os.environ, RUSTFLAGS="-A warnings")
    subprocess.run(["cargo", "build", "--offline", "--release", "-q"], cwd=d, check=True, env=env)
    exe = d / "target" / "release" / f"x_{task}"
    res = subprocess.run([str(exe)], input="\n".join(inputs) + "\n", capture_output=True, text=True, check=True)
    return res.stdout.splitlines()


def files(pattern: str) -> list[Path]:
    return sorted(Path(p) for p in glob.glob(str(ROOT / pattern), recursive=True))


def hundredths(x: float) -> int:
    return round(x * 100)


# ------------------------------------------------------------- per format

def timing_cases():
    """Every print_timing line in the stored llama.cpp logs."""
    seen, cases = set(), []
    for p in files("results/**/*.llama.log") + files("results/**/*.stderr.txt"):
        for line in p.read_text(errors="replace").splitlines():
            if "print_timing" in line and re.search(r"(eval|total) time\s*=", line) and line not in seen:
                seen.add(line)
                m = lab_parsers._PROMPT_TIMING.search(line)
                g = lab_parsers._GEN_TIMING.search(line)
                t = metrics._TOTAL.search(line)
                if m:
                    want = f'Some(("prompt", {hundredths(float(m["ms"]))}, {m["n"]}, Some({hundredths(float(m["tps"]))})))'
                elif g:
                    want = f'Some(("eval", {hundredths(float(g["ms"]))}, {g["n"]}, Some({hundredths(float(g["tps"]))})))'
                elif t:
                    want = f'Some(("total", {hundredths(float(t.group(1)))}, {t.group(2)}, None))'
                else:
                    want = "None"
                cases.append((esc(line), want))
    return cases


def gnu_time_cases():
    """Every GNU time -v report stored next to a generation or lab run."""
    cases = []
    for p in files("results/**/*.time.txt"):
        text = p.read_text(errors="replace")
        g = metrics.parse_gnu_time(text)
        v = lab_parsers.parse_time_v(text)
        assert g["rss_kib"] == v.get("max_rss_kb"), p
        sig = g["term_signal"]
        want = (f'Some(({g["rss_kib"]}, {hundredths(g["elapsed_sec"])}, {g["exit_status"]}, '
                f'{"None" if sig is None else f"Some({sig})"}))')
        cases.append((esc(text), want))
    return cases


def proc_cases():
    """Every /proc/meminfo line from the lab probes, plus the status fixture."""
    cases = []
    texts = [p.read_text() for p in files("results/lab/*/*/raw/probe/meminfo.txt")]
    for text in texts:
        parsed = lab_parsers.parse_meminfo(text)
        for line in text.splitlines():
            key = line.split(":", 1)[0]
            kb = line.endswith(" kB")
            want = f'Some(("{key}", {parsed[key] * (1024 if kb else 1)}, {"true" if kb else "false"}))'
            cases.append((esc(line), want))
    fixture = (ROOT / "lab/fixtures/proc-status.txt").read_text()
    mem = lab_parsers.parse_proc_status(fixture)
    for line in fixture.splitlines():
        key = line.split(":", 1)[0]
        if key in mem:
            cases.append((esc(line), f'Some(("{key}", {mem[key] * 1024}, true))'))
    return cases


def batched_cases():
    """Markdown rows printed from the real batched-bench JSONL, and the md fixture."""
    fmt = "|%6d | %6d | %4d | %6d | %8.3f | %8.2f | %8.3f | %8.2f | %8.3f | %8.2f |"
    lines = []
    for p in files("results/lab/*/*/raw/batched/pl*.stdout.txt") + [ROOT / "lab/fixtures/batched.jsonl"]:
        for d in lab_parsers.parse_batched_jsonl(p.read_text()):
            lines.append(fmt % (d["pp"], d["tg"], d["pl"], d["n_kv"], d["t_pp"], d["speed_pp"],
                                d["t_tg"], d["speed_tg"], d["t"], d["speed"]))
    lines += [ln for ln in (ROOT / "lab/fixtures/batched.md").read_text().splitlines() if ln.startswith("|")]
    cases = []
    for line in lines:
        rows = lab_parsers.parse_batched_md(line)
        if not rows:
            cases.append((esc(line), "None"))
            continue
        r = rows[0]
        vals = [r["pp"], r["tg"], r["pl"], r["n_kv"], round(r["t_pp"] * 1000), hundredths(r["speed_pp"]),
                round(r["t_tg"] * 1000), hundredths(r["speed_tg"]), round(r["t"] * 1000), hundredths(r["speed"])]
        cases.append((esc(line), "Some([" + ", ".join(map(str, vals)) + "])"))
    return cases


def diag_cases():
    """Header lines and the line after them from stored cargo output.

    No parser in this repo reads rendered rustc text, so the expectation is
    only partial: level and code from a plain regex, and Some for every
    header line rustc wrote. The Rust output is compared on that prefix.
    """
    cases = []
    head = re.compile(r"^(error|warning|note|help)(?:\[E(\d{4})\])?: \S")
    seen = set()
    for p in files("results/**/*.txt"):
        lines = p.read_text(errors="replace").split("\n")
        for i, line in enumerate(lines):
            m = head.match(line)
            if not m or line.endswith((" ", "\t", "\r")):
                continue
            text = line + ("\n" + lines[i + 1] if i + 1 < len(lines) else "")
            if text in seen:
                continue
            seen.add(text)
            code = "None" if m[2] is None else f"Some({int(m[2])})"
            cases.append((esc(text), f'PREFIX:Some(("{m[1]}", {code}, '))
    return cases


def metrics_cases():
    """Every metrics.jsonl record: the real ones must all be valid."""
    cases = []
    for p in files("results/**/metrics.jsonl"):
        for line in p.read_text().splitlines():
            pairs = json.loads(line, object_pairs_hook=lambda kv: kv)
            cases.append(("\t".join(esc(k) + "\t" + esc(json.dumps(v)) for k, v in pairs), "Ok(())"))
    return cases


SOURCES = {
    "llama_timing_line": (timing_cases, "scripts/metrics.py _TOTAL, lab/lab_parsers.py _PROMPT_TIMING/_GEN_TIMING"),
    "gnu_time_block": (gnu_time_cases, "scripts/metrics.py parse_gnu_time (and lab_parsers.parse_time_v for RSS)"),
    "proc_mem_line": (proc_cases, "lab/lab_parsers.py parse_meminfo, parse_proc_status"),
    "batched_bench_row": (batched_cases, "lab/lab_parsers.py parse_batched_md, from JSONL ground truth"),
    "rustc_diag_header": (diag_cases, "no trusted parser; level and code by regex only"),
    "metrics_record": (metrics_cases, "no trusted validator; every real record must be accepted"),
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--work", type=Path)
    ap.add_argument("--show", type=int, default=3)
    ap.add_argument("--wrong", action="store_true",
                    help="also run every wrong version on the real inputs and count how many real data alone catches")
    args = ap.parse_args(argv)
    work = args.work or Path(tempfile.mkdtemp(prefix="crosscheck-"))
    bad_total = 0
    for task, (make, source) in SOURCES.items():
        cases = make()
        got = run_reference(task, [c[0] for c in cases], work)
        bad = []
        for (inp, want), g in zip(cases, got):
            ok = g.startswith(want[7:]) if want.startswith("PREFIX:") else g == want
            if not ok:
                bad.append((inp, want, g))
        if len(got) != len(cases):
            bad.append(("<count>", str(len(cases)), str(len(got))))
        bad_total += len(bad)
        print(f"{task:20} real inputs {len(cases):5}  disagree {len(bad):3}  against: {source}")
        for inp, want, g in bad[: args.show]:
            print(f"    input {inp[:120]}\n    want  {want}\n    got   {g}")
        if args.wrong:
            for w in sorted((TASKS / task / "wrong").glob("*.rs")):
                wg = run_reference(task, [c[0] for c in cases], work, w)
                differ = sum(1 for a, b in zip(got, wg) if a != b)
                # Real lines are valid by construction: a wrong version that
                # rejects one is caught with no reference at all.
                rejects = sum(1 for a, b in zip(got, wg) if a != b and (b == "None" or b.startswith("Err")))
                print(f"    wrong {w.stem:26} differs on {differ:4} real inputs, rejects {rejects:4} the reference accepts")
    return 1 if bad_total else 0


if __name__ == "__main__":
    sys.exit(main())
