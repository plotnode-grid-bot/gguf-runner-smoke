// Code shared by runner_main.rs and judge_main.rs. Both programs include
// this file, so they generate exactly the same inputs for a (mode, seed,
// cases) triple.
//
// The random generator is splitmix64 (Steele, Lea, Flood 2014). Case k of
// the random part of a hidden run gets its own generator, seeded with
//     mix64(seed ^ mix64(k + 1))
// where mix64 is the splitmix64 output function. A seed therefore names the
// same inputs forever, and one case can be rebuilt from (seed, k) alone.
//
// Case indexes: public mode numbers public_examples() from 0. Hidden mode
// numbers edge_cases() from 0, then the random cases follow.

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

#[allow(dead_code)]
impl Rng {
    pub fn new(seed: u64) -> Rng {
        Rng { state: seed }
    }

    /// The generator for random case `k` of a hidden run with `seed`.
    pub fn for_case(seed: u64, k: u64) -> Rng {
        Rng::new(mix64(seed ^ mix64(k.wrapping_add(1))))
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

    /// Uniform value in lo..=hi. Returns lo when hi <= lo.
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

    /// Uniform signed value in lo..=hi. Returns lo when hi <= lo.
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

#[allow(dead_code, unused_macros, unused_imports)]
mod task {
    use crate::Rng;
    include!("driver.rs");
}

pub struct Args {
    pub mode: String,
    pub seed: u64,
    pub cases: u64,
    pub timeout_ms: u64,
    pub file: Option<String>,
    pub only: Option<u64>,
    pub list_inputs: bool,
}

pub fn usage_exit(msg: &str, usage: &str) -> ! {
    eprintln!("{msg}");
    eprintln!("usage: {usage}");
    std::process::exit(2);
}

/// Parse the shared flags. `file_flag` is --out for the runner and
/// --outputs for the judge.
pub fn parse_args(file_flag: &str, usage: &str) -> Args {
    let mut a = Args {
        mode: String::new(),
        seed: 0,
        cases: task_meta::DEFAULT_CASES,
        timeout_ms: task_meta::CASE_TIMEOUT_MS,
        file: None,
        only: None,
        list_inputs: false,
    };
    let num = |name: &str, v: Option<String>| -> u64 {
        match v.as_deref().map(str::parse::<u64>) {
            Some(Ok(n)) => n,
            _ => usage_exit(&format!("{name} needs an unsigned integer"), usage),
        }
    };
    let mut it = std::env::args().skip(1);
    while let Some(flag) = it.next() {
        match flag.as_str() {
            "--mode" => a.mode = it.next().unwrap_or_default(),
            "--seed" => a.seed = num("--seed", it.next()),
            "--cases" => a.cases = num("--cases", it.next()),
            "--timeout-ms" => a.timeout_ms = num("--timeout-ms", it.next()),
            "--only" => a.only = Some(num("--only", it.next())),
            "--list-inputs" => a.list_inputs = true,
            f if f == file_flag => match it.next() {
                Some(p) => a.file = Some(p),
                None => usage_exit(&format!("{file_flag} needs a path"), usage),
            },
            other => usage_exit(&format!("unknown argument {other:?}"), usage),
        }
    }
    if a.mode != "public" && a.mode != "hidden" {
        usage_exit("--mode must be public or hidden", usage);
    }
    a
}

/// The inputs of a run, with their case indexes, in order.
pub fn build_inputs(mode: &str, seed: u64, cases: u64, only: Option<u64>) -> Vec<(u64, task::Input)> {
    let mut list = Vec::new();
    if mode == "public" {
        for (i, inp) in task::public_examples().into_iter().enumerate() {
            list.push((i as u64, inp));
        }
    } else {
        let edges = task::edge_cases();
        let n_edge = edges.len() as u64;
        for (i, inp) in edges.into_iter().enumerate() {
            list.push((i as u64, inp));
        }
        for k in 0..cases {
            let mut rng = Rng::for_case(seed, k);
            list.push((n_edge + k, task::random_case(&mut rng)));
        }
    }
    if let Some(only) = only {
        list.retain(|(i, _)| *i == only);
    }
    list
}

/// One output as it appears in an outputs file: backslash, tab, CR and LF
/// escaped so every case is exactly one line.
pub fn escape_line(s: &str) -> String {
    s.replace('\\', "\\\\").replace('\t', "\\t").replace('\r', "\\r").replace('\n', "\\n")
}
