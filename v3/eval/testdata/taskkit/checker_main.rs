// Stand-in checker for the evaluator tests. It follows v3/CONTRACT.md, plus
// two proposed additions: `--nonce <hex>` is echoed in the result as "nonce",
// and the result line starts on a fresh line. The real checker lives in
// v3/taskkit/checker_main.rs and is owned by the task tooling.
use std::io::Write;
use std::panic::{self, AssertUnwindSafe};
use std::sync::{mpsc, Arc};
use std::time::Duration;

include!("config.rs");

pub struct Rng {
    state: u64,
}

impl Rng {
    pub fn new(seed: u64) -> Rng {
        Rng { state: seed ^ 0x2545_F491_4F6C_DD1D }
    }

    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    pub fn below(&mut self, n: u64) -> u64 {
        if n == 0 {
            0
        } else {
            self.next_u64() % n
        }
    }

    pub fn pick<'a, T>(&mut self, items: &'a [T]) -> &'a T {
        &items[self.below(items.len() as u64) as usize]
    }

    pub fn chance(&mut self, num: u64, den: u64) -> bool {
        self.below(den) < num
    }
}

include!("driver.rs");

struct Args {
    mode: String,
    seed: u64,
    cases: u64,
    nonce: String,
    dump: Option<String>,
}

fn parse_args() -> Result<Args, String> {
    let mut args = Args { mode: String::new(), seed: 0, cases: 0, nonce: String::new(), dump: None };
    let mut it = std::env::args().skip(1);
    while let Some(flag) = it.next() {
        let value = it.next().ok_or_else(|| format!("{} needs a value", flag))?;
        match flag.as_str() {
            "--mode" => args.mode = value,
            "--seed" => args.seed = value.parse().map_err(|_| "bad seed".to_string())?,
            "--cases" => args.cases = value.parse().map_err(|_| "bad cases".to_string())?,
            "--nonce" => args.nonce = value,
            "--dump-outputs" => args.dump = Some(value),
            _ => return Err(format!("unknown flag {}", flag)),
        }
    }
    if args.mode != "public" && args.mode != "hidden" {
        return Err("mode must be public or hidden".to_string());
    }
    Ok(args)
}

fn esc(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    for c in s.chars().take(300) {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

fn main() {
    let args = match parse_args() {
        Ok(a) => a,
        Err(e) => {
            eprintln!("checker: {}", e);
            std::process::exit(2);
        }
    };
    panic::set_hook(Box::new(|_| {}));
    let mut inputs: Vec<Input> = Vec::new();
    if args.mode == "public" {
        inputs.extend(public_examples());
    } else {
        inputs.extend(edge_cases());
        let mut rng = Rng::new(args.seed);
        for _ in 0..args.cases {
            inputs.push(random_case(&mut rng));
        }
    }
    let planned = inputs.len();
    let (mut run, mut mismatches, mut panics, mut timed_out) = (0usize, 0usize, 0usize, false);
    let mut failures: Vec<(usize, String, String, String)> = Vec::new();
    let mut dump = String::new();
    for (index, input) in inputs.into_iter().enumerate() {
        let want = match panic::catch_unwind(AssertUnwindSafe(|| call_reference(&input))) {
            Ok(w) => w,
            Err(_) => {
                eprintln!("checker: reference panicked on case {}", index);
                std::process::exit(3);
            }
        };
        let shown = show(&input);
        let shared = Arc::new(input);
        let worker = Arc::clone(&shared);
        let (tx, rx) = mpsc::channel();
        let spawned = std::thread::Builder::new().spawn(move || {
            let got = panic::catch_unwind(AssertUnwindSafe(|| call_candidate(&worker)))
                .unwrap_or_else(|_| "PANIC".to_string());
            let _ = tx.send(got);
        });
        if spawned.is_err() {
            eprintln!("checker: cannot start a case thread");
            std::process::exit(4);
        }
        let got = match rx.recv_timeout(Duration::from_millis(CASE_TIMEOUT_MS)) {
            Ok(g) => g,
            Err(mpsc::RecvTimeoutError::Timeout) => {
                timed_out = true;
                break;
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => "PANIC".to_string(),
        };
        run += 1;
        dump.push_str(&format!("{}\t{}\n", index, got.replace('\n', "\\n")));
        if got == "PANIC" {
            panics += 1;
        }
        if got != want {
            mismatches += 1;
            if failures.len() < 1000 {
                failures.push((index, shown, got, want));
            }
        }
    }
    if let Some(path) = &args.dump {
        let _ = std::fs::write(path, dump);
    }
    failures.sort_by(|a, b| (a.1.len(), a.0).cmp(&(b.1.len(), b.0)));
    failures.truncate(5);
    let shown: Vec<String> = failures
        .iter()
        .map(|(i, input, got, want)| {
            format!(
                "{{\"index\":{},\"input\":\"{}\",\"got\":\"{}\",\"want\":\"{}\"}}",
                i,
                esc(input),
                esc(got),
                esc(want)
            )
        })
        .collect();
    let line = format!(
        "{{\"task\":\"{}\",\"mode\":\"{}\",\"seed\":{},\"cases_planned\":{},\"cases_run\":{},\"mismatches\":{},\"panics\":{},\"timed_out\":{},\"nonce\":\"{}\",\"failures\":[{}]}}",
        esc(TASK_ID),
        esc(&args.mode),
        args.seed,
        planned,
        run,
        mismatches,
        panics,
        timed_out,
        esc(&args.nonce),
        shown.join(",")
    );
    let out = std::io::stdout();
    let mut lock = out.lock();
    let _ = write!(lock, "\nCHECKER_RESULT {}\n", line);
    let _ = lock.flush();
    std::process::exit(0);
}
