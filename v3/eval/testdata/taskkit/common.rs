// Shared by the stand-in runner and judge: the seeded Rng, argument parsing,
// input generation and output escaping. Test stand-in only; the real kit
// lives in v3/taskkit.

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

pub struct Args {
    pub mode: String,
    pub seed: u64,
    pub cases: u64,
    pub file: String,
}

pub fn parse_args(file_flag: &str) -> Args {
    let mut args = Args { mode: String::new(), seed: 0, cases: 0, file: String::new() };
    let mut it = std::env::args().skip(1);
    while let Some(flag) = it.next() {
        let value = it.next().unwrap_or_default();
        match flag.as_str() {
            "--mode" => args.mode = value,
            "--seed" => args.seed = value.parse().unwrap_or_else(|_| fail("bad seed")),
            "--cases" => args.cases = value.parse().unwrap_or_else(|_| fail("bad cases")),
            f if f == file_flag => args.file = value,
            _ => fail("unknown flag"),
        }
    }
    if (args.mode != "public" && args.mode != "hidden") || args.file.is_empty() {
        fail("usage: --mode public|hidden --seed N --cases N FILEFLAG PATH");
    }
    args
}

pub fn fail(msg: &str) -> ! {
    eprintln!("kit: {}", msg);
    std::process::exit(2)
}

pub fn inputs(args: &Args) -> Vec<Input> {
    let mut out = Vec::new();
    if args.mode == "public" {
        out.extend(public_examples());
    } else {
        out.extend(edge_cases());
        let mut rng = Rng::new(args.seed);
        for _ in 0..args.cases {
            out.push(random_case(&mut rng));
        }
    }
    out
}

pub fn escape(s: &str) -> String {
    s.replace('\\', "\\\\").replace('\t', "\\t").replace('\r', "\\r").replace('\n', "\\n")
}
