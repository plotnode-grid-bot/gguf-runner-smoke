// Generic checker for one v3 task.
//
// materialize.py places this file at checker/src/main.rs, the task's
// driver.rs at checker/src/driver.rs and a generated task_meta.rs next to
// them. The checker compares the candidate crate with the reference crate on
// the task's inputs and prints one result line:
//
//     CHECKER_RESULT {"task":...,"mode":...,...}
//
// The evaluator reads only the last line that starts with that marker.
//
// Usage:
//   checker --mode public|hidden [--seed N] [--cases N] [--timeout-ms N]
//           [--dump-outputs PATH] [--nonce TEXT | --nonce-stdin]
//           [--only INDEX] [--list-inputs]
//
// Exit code 0 means a result line was printed (even with mismatches).
// Exit code 2 means bad arguments, 3 means an internal error (for example
// the reference panicked, which is a bug in the task).
//
// The random generator is splitmix64 (Steele, Lea, Flood 2014). Case i of a
// hidden run gets its own generator, seeded with
//     mix64(seed ^ mix64(i + 1))
// where mix64 is the splitmix64 output function. A seed therefore names the
// same inputs forever, and one case can be rebuilt from (seed, index) alone.

use std::io::Write;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::mpsc;
use std::time::Duration;

mod task_meta {
    include!("task_meta.rs");
}

/// Deterministic random numbers for drivers. splitmix64, documented above.
pub struct Rng {
    state: u64,
}

const GOLDEN: u64 = 0x9E37_79B9_7F4A_7C15;

/// The splitmix64 output function.
pub fn mix64(mut z: u64) -> u64 {
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

impl Rng {
    pub fn new(seed: u64) -> Rng {
        Rng { state: seed }
    }

    /// The generator used for case `index` of a hidden run with `seed`.
    pub fn for_case(seed: u64, index: u64) -> Rng {
        Rng::new(mix64(seed ^ mix64(index.wrapping_add(1))))
    }

    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(GOLDEN);
        mix64(self.state)
    }

    /// Uniform value in 0..n, without modulo bias. Returns 0 when n is 0.
    pub fn below(&mut self, n: u64) -> u64 {
        if n == 0 {
            return 0;
        }
        // Reject the top partial block so every remainder is equally likely.
        let zone = u64::MAX - (u64::MAX % n);
        loop {
            let v = self.next_u64();
            if v < zone {
                return v % n;
            }
        }
    }

    /// Uniform value in lo..=hi. Returns lo when hi < lo.
    pub fn between(&mut self, lo: u64, hi: u64) -> u64 {
        if hi <= lo {
            return lo;
        }
        let span = hi - lo;
        if span == u64::MAX {
            return self.next_u64();
        }
        lo + self.below(span + 1)
    }

    /// Uniform signed value in lo..=hi.
    pub fn between_i64(&mut self, lo: i64, hi: i64) -> i64 {
        if hi <= lo {
            return lo;
        }
        let span = (hi as i128 - lo as i128) as u64;
        let off = if span == u64::MAX { self.next_u64() } else { self.below(span + 1) };
        (lo as i128 + off as i128) as i64
    }

    /// One element of a non-empty slice.
    pub fn pick<'a, T>(&mut self, items: &'a [T]) -> &'a T {
        &items[self.below(items.len() as u64) as usize]
    }

    /// True with probability num/den.
    pub fn chance(&mut self, num: u64, den: u64) -> bool {
        self.below(den) < num
    }
}

#[allow(dead_code)]
mod task {
    use crate::Rng;
    include!("driver.rs");
}

const MARKER: &str = "CHECKER_RESULT ";
const MAX_FAILURES: usize = 5;
const MAX_FIELD_CHARS: usize = 1000;

struct Args {
    mode: String,
    seed: u64,
    cases: u64,
    timeout_ms: u64,
    dump: Option<String>,
    nonce: Option<String>,
    only: Option<u64>,
    list_inputs: bool,
}

fn usage_exit(msg: &str) -> ! {
    eprintln!("checker: {msg}");
    eprintln!(
        "usage: checker --mode public|hidden [--seed N] [--cases N] [--timeout-ms N] \
         [--dump-outputs PATH] [--nonce TEXT | --nonce-stdin] [--only INDEX] [--list-inputs]"
    );
    std::process::exit(2);
}

fn parse_u64(name: &str, v: Option<String>) -> u64 {
    match v.as_deref().map(str::parse::<u64>) {
        Some(Ok(n)) => n,
        _ => usage_exit(&format!("{name} needs an unsigned integer")),
    }
}

fn parse_args() -> Args {
    let mut a = Args {
        mode: String::new(),
        seed: 0,
        cases: task_meta::DEFAULT_CASES,
        timeout_ms: task_meta::CASE_TIMEOUT_MS,
        dump: None,
        nonce: None,
        only: None,
        list_inputs: false,
    };
    let mut nonce_stdin = false;
    let mut it = std::env::args().skip(1);
    while let Some(flag) = it.next() {
        match flag.as_str() {
            "--mode" => a.mode = it.next().unwrap_or_default(),
            "--seed" => a.seed = parse_u64("--seed", it.next()),
            "--cases" => a.cases = parse_u64("--cases", it.next()),
            "--timeout-ms" => a.timeout_ms = parse_u64("--timeout-ms", it.next()),
            "--only" => a.only = Some(parse_u64("--only", it.next())),
            "--dump-outputs" => match it.next() {
                Some(p) => a.dump = Some(p),
                None => usage_exit("--dump-outputs needs a path"),
            },
            "--nonce" => match it.next() {
                Some(n) => a.nonce = Some(n),
                None => usage_exit("--nonce needs a value"),
            },
            "--nonce-stdin" => nonce_stdin = true,
            "--list-inputs" => a.list_inputs = true,
            other => usage_exit(&format!("unknown argument {other:?}")),
        }
    }
    if a.mode != "public" && a.mode != "hidden" {
        usage_exit("--mode must be public or hidden");
    }
    if nonce_stdin {
        // Read the whole of stdin before any candidate code runs, so a
        // candidate that reads stdin later sees only end of file.
        let mut buf = String::new();
        if std::io::Read::read_to_string(&mut std::io::stdin(), &mut buf).is_err() {
            usage_exit("could not read the nonce from stdin");
        }
        a.nonce = Some(buf.trim().to_string());
    }
    a
}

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

/// Output text for the dump file: one line per case, no raw tabs or newlines.
fn dump_text(s: &str) -> String {
    s.replace('\\', "\\\\").replace('\n', "\\n").replace('\r', "\\r").replace('\t', "\\t")
}

struct Failure {
    index: u64,
    input: String,
    got: String,
    want: String,
}

struct Msg {
    index: u64,
    want: Result<String, ()>,
    got: Result<String, ()>,
    /// The input's text form, filled in only for a failing case.
    shown: Option<String>,
}

fn build_inputs(args: &Args) -> Vec<(u64, task::Input)> {
    let mut list = Vec::new();
    if args.mode == "public" {
        for (i, inp) in task::public_examples().into_iter().enumerate() {
            list.push((i as u64, inp));
        }
    } else {
        let edges = task::edge_cases();
        let n_edge = edges.len() as u64;
        for (i, inp) in edges.into_iter().enumerate() {
            list.push((i as u64, inp));
        }
        for k in 0..args.cases {
            let mut rng = Rng::for_case(args.seed, k);
            list.push((n_edge + k, task::random_case(&mut rng)));
        }
    }
    if let Some(only) = args.only {
        list.retain(|(i, _)| *i == only);
    }
    list
}

fn main() {
    let args = parse_args();
    // Silence panic messages from candidate code. A candidate may install its
    // own hook; that only changes what goes to stderr.
    std::panic::set_hook(Box::new(|_| {}));

    let inputs = build_inputs(&args);
    let planned = inputs.len() as u64;

    if args.list_inputs {
        let mut out = std::io::stdout().lock();
        for (i, inp) in &inputs {
            let _ = writeln!(out, "INPUT {}\t{}", i, dump_text(&task::show(inp)));
        }
        let _ = out.flush();
        return;
    }

    // Cases run on a worker thread so a case that hangs can be timed out.
    let (tx, rx) = mpsc::channel::<Msg>();
    let worker_inputs = inputs;
    let spawn = std::thread::Builder::new()
        .name("cases".into())
        .stack_size(64 * 1024 * 1024)
        .spawn(move || {
            for (index, input) in worker_inputs {
                let want = catch_unwind(AssertUnwindSafe(|| task::call_reference(&input)))
                    .map_err(|_| ());
                let got = catch_unwind(AssertUnwindSafe(|| task::call_candidate(&input)))
                    .map_err(|_| ());
                let failed = match (&want, &got) {
                    (Ok(w), Ok(g)) => w != g,
                    _ => true,
                };
                let shown = if failed {
                    Some(
                        catch_unwind(AssertUnwindSafe(|| task::show(&input)))
                            .unwrap_or_else(|_| "<show panicked>".to_string()),
                    )
                } else {
                    None
                };
                if tx.send(Msg { index, want, got, shown }).is_err() {
                    return;
                }
            }
        });
    if spawn.is_err() {
        eprintln!("checker: could not start the worker thread");
        std::process::exit(3);
    }

    let timeout = Duration::from_millis(args.timeout_ms.max(1));
    let mut run = 0u64;
    let mut mismatches = 0u64;
    let mut panics = 0u64;
    let mut timed_out = false;
    let mut ref_panic: Option<u64> = None;
    let mut failures: Vec<Failure> = Vec::new();
    let mut dump: Vec<String> = Vec::new();

    while run < planned {
        match rx.recv_timeout(timeout) {
            Ok(Msg { index, want, got, shown }) => {
                run += 1;
                let want = match want {
                    Ok(w) => w,
                    Err(()) => {
                        ref_panic = Some(index);
                        break;
                    }
                };
                let got = match got {
                    Ok(g) => g,
                    Err(()) => {
                        panics += 1;
                        "PANIC".to_string()
                    }
                };
                if args.dump.is_some() {
                    dump.push(format!("{}\t{}", index, dump_text(&got)));
                }
                if got != want {
                    mismatches += 1;
                    let text = shown.unwrap_or_default();
                    let f = Failure { index, input: clip(&text), got: clip(&got), want: clip(&want) };
                    failures.push(f);
                    failures.sort_by(|a, b| {
                        (a.input.len(), a.index).cmp(&(b.input.len(), b.index))
                    });
                    failures.truncate(MAX_FAILURES);
                }
            }
            Err(mpsc::RecvTimeoutError::Timeout) => {
                timed_out = true;
                break;
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => {
                // The worker died without a message: count as a timeout so the
                // remaining cases are not run.
                timed_out = true;
                break;
            }
        }
    }

    if let Some(index) = ref_panic {
        eprintln!("checker: the reference panicked on case {index}; the task is broken");
        std::process::exit(3);
    }

    if let Some(path) = &args.dump {
        let mut body = dump.join("\n");
        if !body.is_empty() {
            body.push('\n');
        }
        if std::fs::write(path, body).is_err() {
            eprintln!("checker: could not write {path}");
            std::process::exit(3);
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
    j.push(']');
    if let Some(n) = &args.nonce {
        j.push_str(&format!(",\"nonce\":{}", json_str(n)));
    }
    j.push('}');

    // Hold the stdout lock until the process exits, so a candidate thread that
    // is still running (after a timeout) cannot write after the result line.
    // The leading newline ends any partial line the candidate left behind.
    let mut out = std::io::stdout().lock();
    let _ = out.write_all(format!("\n{MARKER}{j}\n").as_bytes());
    let _ = out.flush();
    std::process::exit(0);
}
