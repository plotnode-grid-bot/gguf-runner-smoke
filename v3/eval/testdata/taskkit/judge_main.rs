// Stand-in judge (TRUSTED side): reference + driver, no candidate.
// Regenerates the inputs, compares with the runner's outputs file, prints
// one `CHECKER_RESULT {json}` line. The outputs file is untrusted bytes.
use std::panic::{self, AssertUnwindSafe};

include!("task_meta.rs");
include!("common.rs");
include!("driver.rs");

fn json(s: &str) -> String {
    let mut out = String::new();
    for c in s.chars().take(300) {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

fn main() {
    let args = parse_args("--outputs");
    panic::set_hook(Box::new(|_| {}));
    let bytes = std::fs::read(&args.file).unwrap_or_default();
    let text = String::from_utf8_lossy(&bytes);
    // Accept lines in order only: line j must start with "j\t". Stop at the first other line.
    let mut got: Vec<String> = Vec::new();
    for line in text.split('\n') {
        let prefix = format!("{}\t", got.len());
        match line.strip_prefix(prefix.as_str()) {
            Some(rest) => got.push(rest.to_string()),
            None => break,
        }
    }
    let cases = inputs(&args);
    let planned = cases.len();
    let (mut run, mut mismatches, mut panics, mut timed_out) = (0usize, 0usize, 0usize, false);
    let mut failures: Vec<(usize, String, String, String)> = Vec::new();
    for (index, input) in cases.iter().enumerate() {
        let want = match panic::catch_unwind(AssertUnwindSafe(|| call_reference(input))) {
            Ok(w) => escape(&w),
            Err(_) => fail("reference panicked"),
        };
        let Some(out) = got.get(index) else { break };
        if out == "TIMEOUT" {
            timed_out = true;
            break;
        }
        run += 1;
        if out == "PANIC" {
            panics += 1;
        }
        if *out != want {
            mismatches += 1;
            if failures.len() < 1000 {
                failures.push((index, show(input), out.clone(), want));
            }
        }
    }
    failures.sort_by(|a, b| (a.1.len(), a.0).cmp(&(b.1.len(), b.0)));
    failures.truncate(5);
    let items: Vec<String> = failures
        .iter()
        .map(|(i, input, got, want)| {
            format!("{{\"index\":{},\"input\":\"{}\",\"got\":\"{}\",\"want\":\"{}\"}}", i, json(input), json(got), json(want))
        })
        .collect();
    println!(
        "CHECKER_RESULT {{\"task\":\"{}\",\"mode\":\"{}\",\"seed\":{},\"cases_planned\":{},\"cases_run\":{},\"mismatches\":{},\"panics\":{},\"missing\":{},\"timed_out\":{},\"failures\":[{}]}}",
        json(TASK_ID), json(&args.mode), args.seed, planned, run, mismatches, panics, planned - run, timed_out, items.join(",")
    );
}
