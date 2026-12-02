// Judge: regenerates the inputs of a run, computes the REFERENCE output for
// each, compares them with the runner's outputs file and prints one line:
//
//     CHECKER_RESULT {"task":...,"mode":...,...}
//
// The judge workspace holds no candidate code. Exit code 0 means a result
// was printed (even with mismatches); 2 means bad arguments; 3 means an
// internal error (the outputs file is unreadable, or the reference
// panicked, which is a bug in the task).
//
// Rules for the outputs file:
//   - a case whose line says PANIC, where the reference did not panic, is a
//     mismatch (the reference must never panic);
//   - a line saying TIMEOUT is a mismatch, sets timed_out, and every later
//     case counts as missing;
//   - when the file ends early, "missing" counts the first case without a
//     line and every later case; the first one is reported as a mismatch
//     with got MISSING;
//   - cases_run counts cases the runner wrote a line for, so
//     cases_run + missing always equals cases_planned;
//   - lines that do not parse, or carry an index that is not the next one
//     expected, are ignored.
//
// Usage: judge --mode public|hidden [--seed N] [--cases N] --outputs PATH
//              [--only INDEX] [--list-inputs]

use std::collections::BTreeMap;
use std::io::Write;
use std::panic::{catch_unwind, AssertUnwindSafe};

include!("common.rs");

const USAGE: &str =
    "judge --mode public|hidden [--seed N] [--cases N] --outputs PATH [--only INDEX] [--list-inputs]";
const MARKER: &str = "CHECKER_RESULT ";
const MAX_FAILURES: usize = 5;
const MAX_FIELD_CHARS: usize = 1000;

/// JSON string literal with full escaping.
fn json_str(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 || c == '\u{7f}' || c == '\u{2028}' || c == '\u{2029}' => {
                out.push_str(&format!("\\u{:04x}", c as u32));
            }
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

fn clip(s: &str) -> String {
    if s.chars().count() <= MAX_FIELD_CHARS {
        return s.to_string();
    }
    let mut t: String = s.chars().take(MAX_FIELD_CHARS).collect();
    t.push_str("...");
    t
}

struct Failure {
    index: u64,
    input: String,
    got: String,
    want: String,
}

/// index -> output text, first line wins. Bad lines are skipped.
fn read_outputs(text: &str) -> BTreeMap<u64, String> {
    let mut map = BTreeMap::new();
    for line in text.split('\n') {
        let line = line.strip_suffix('\r').unwrap_or(line);
        if let Some((idx, out)) = line.split_once('\t') {
            if let Ok(i) = idx.parse::<u64>() {
                map.entry(i).or_insert_with(|| out.to_string());
            }
        }
    }
    map
}

fn main() {
    let args = parse_args("--outputs", USAGE);
    let inputs = build_inputs(&args.mode, args.seed, args.cases, args.only);

    if args.list_inputs {
        let mut out = std::io::stdout().lock();
        for (i, inp) in &inputs {
            let _ = writeln!(out, "INPUT {}\t{}", i, escape_line(&task::show(inp)));
        }
        let _ = out.flush();
        return;
    }

    let path = match &args.file {
        Some(p) => p.clone(),
        None => usage_exit("--outputs is required", USAGE),
    };
    let text = match std::fs::read(&path) {
        Ok(b) => String::from_utf8_lossy(&b).into_owned(),
        Err(e) => {
            eprintln!("judge: cannot read {path}: {e}");
            std::process::exit(3);
        }
    };
    let outputs = read_outputs(&text);

    let planned = inputs.len() as u64;
    let mut run = 0u64;
    let mut mismatches = 0u64;
    let mut panics = 0u64;
    let mut missing = 0u64;
    let mut timed_out = false;
    let mut failures: Vec<Failure> = Vec::new();

    for (pos, (index, input)) in inputs.iter().enumerate() {
        let got = match outputs.get(index) {
            Some(g) => g.as_str(),
            None => {
                // The runner stopped (crash or kill) before this case. The
                // first missing case is the likely culprit: report it as a
                // mismatch with got MISSING. Later cases are not run.
                missing = planned - pos as u64;
                "MISSING"
            }
        };
        let want = match catch_unwind(AssertUnwindSafe(|| task::call_reference(input))) {
            Ok(w) => escape_line(&w),
            Err(_) => {
                eprintln!("judge: the reference panicked on case {index}; the task is broken");
                std::process::exit(3);
            }
        };
        // cases_run counts cases the runner wrote a line for (PANIC and TIMEOUT
        // included). cases_run + missing always equals cases_planned.
        if got != "MISSING" {
            run += 1;
        }
        if got == "PANIC" {
            panics += 1;
        }
        if got == "TIMEOUT" {
            timed_out = true;
            missing = planned - (pos as u64 + 1);
        }
        if got != want {
            mismatches += 1;
            failures.push(Failure {
                index: *index,
                input: clip(&task::show(input)),
                got: clip(got),
                want: clip(&want),
            });
            failures.sort_by(|a, b| (a.input.len(), a.index).cmp(&(b.input.len(), b.index)));
            failures.truncate(MAX_FAILURES);
        }
        if timed_out || missing > 0 {
            break;
        }
    }

    let mut j = String::new();
    j.push('{');
    j.push_str(&format!("\"task\":{}", json_str(task_meta::TASK_ID)));
    j.push_str(&format!(",\"mode\":{}", json_str(&args.mode)));
    j.push_str(&format!(",\"seed\":{}", args.seed));
    j.push_str(&format!(",\"cases_planned\":{planned}"));
    j.push_str(&format!(",\"cases_run\":{run}"));
    j.push_str(&format!(",\"mismatches\":{mismatches}"));
    j.push_str(&format!(",\"panics\":{panics}"));
    j.push_str(&format!(",\"missing\":{missing}"));
    j.push_str(&format!(",\"timed_out\":{timed_out}"));
    j.push_str(",\"failures\":[");
    for (k, f) in failures.iter().enumerate() {
        if k > 0 {
            j.push(',');
        }
        j.push_str(&format!(
            "{{\"index\":{},\"input\":{},\"got\":{},\"want\":{}}}",
            f.index,
            json_str(&f.input),
            json_str(&f.got),
            json_str(&f.want)
        ));
    }
    j.push_str("]}");
    let mut out = std::io::stdout().lock();
    let _ = out.write_all(format!("{MARKER}{j}\n").as_bytes());
    let _ = out.flush();
}
