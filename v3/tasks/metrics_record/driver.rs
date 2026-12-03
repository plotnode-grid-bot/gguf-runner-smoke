pub type Input = (Vec<(String, String)>,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::metrics_record(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::metrics_record(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("metrics_record(&{:?})", i.0)
}

fn rec(pairs: &[(&str, &str)]) -> Input {
    (pairs.iter().map(|(k, v)| (k.to_string(), v.to_string())).collect(),)
}

const BASE: [(&str, &str); 12] = [
    ("elapsed_sec", "12.5"), ("error", "null"), ("eval_tokens", "null"), ("gen_tps", "9.1"),
    ("id", "\"model-a\""), ("passed", "true"), ("prompt_tokens", "null"), ("prompt_tps", "80.0"),
    ("rss_kib", "4000000"), ("task", "\"task_b\""), ("tests_passed", "6"), ("tests_run", "6"),
];

fn base_with(key: &str, value: &str) -> Input {
    let mut r = rec(&BASE);
    for p in r.0.iter_mut() {
        if p.0 == key {
            p.1 = value.to_string();
        }
    }
    r
}

fn base_without(key: &str) -> Input {
    let mut r = rec(&BASE);
    r.0.retain(|p| p.0 != key);
    r
}

fn base_plus(key: &str, value: &str) -> Input {
    let mut r = rec(&BASE);
    r.0.push((key.to_string(), value.to_string()));
    r
}

pub fn public_examples() -> Vec<Input> {
    vec![rec(&BASE), base_with("tests_passed", "5"), base_with("gen_tps", "+9.1")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        // Real record from results/harness/runs/46794173821/metrics.jsonl.
        rec(&[("attempt0_error", "\"compile\""), ("attempt0_passed", "false"), ("attempt0_rustc", "\"E0277\""), ("attempt0_tests_passed", "0"), ("attempt0_tests_run", "0"), ("elapsed_sec", "214.17"), ("error", "null"), ("eval_tokens", "605"), ("gen_tps", "3.63"), ("id", "\"ornith-1-5-9b\""), ("passed", "true"), ("prompt_tokens", "1474"), ("prompt_tps", "35.19"), ("repaired", "true"), ("rss_kib", "10788748"), ("task", "\"apply_ledger\""), ("tests_passed", "11"), ("tests_run", "11")]),
        // Real record from results/harness/runs/46794173821/metrics.jsonl.
        rec(&[("attempt0_error", "null"), ("attempt0_passed", "false"), ("attempt0_rustc", "null"), ("attempt0_tests_passed", "7"), ("attempt0_tests_run", "10"), ("elapsed_sec", "90.4"), ("error", "null"), ("eval_tokens", "271"), ("gen_tps", "3.62"), ("id", "\"ornith-1-5-9b\""), ("passed", "false"), ("prompt_tokens", "430"), ("prompt_tps", "33.98"), ("repaired", "false"), ("rss_kib", "10788676"), ("task", "\"grid_walk\""), ("tests_passed", "7"), ("tests_run", "10")]),
        // Real record from results/harness/runs/46794173821/metrics.jsonl.
        rec(&[("attempt0_error", "\"compile\""), ("attempt0_passed", "false"), ("attempt0_rustc", "\"E0308\""), ("attempt0_tests_passed", "0"), ("attempt0_tests_run", "0"), ("elapsed_sec", "177.98"), ("error", "\"compile\""), ("eval_tokens", "519"), ("gen_tps", "3.75"), ("id", "\"qwen35-9b\""), ("passed", "false"), ("prompt_tokens", "1427"), ("prompt_tps", "41.21"), ("repaired", "true"), ("rss_kib", "11432512"), ("task", "\"clip_spans\""), ("tests_passed", "0"), ("tests_run", "0")]),
        // Real record from results/harness/runs/46803313663/metrics.jsonl.
        rec(&[("attempt0_error", "\"compile\""), ("attempt0_passed", "false"), ("attempt0_rustc", "\"E0277\""), ("attempt0_tests_passed", "0"), ("attempt0_tests_run", "0"), ("elapsed_sec", "362.73"), ("error", "\"no-code\""), ("eval_tokens", "1024"), ("gen_tps", "4.02"), ("id", "\"deepseek-coder-6.7b\""), ("passed", "false"), ("prompt_tokens", "1835"), ("prompt_tps", "18.6"), ("repaired", "true"), ("rss_kib", "8201980"), ("task", "\"apply_ledger\""), ("tests_passed", "0"), ("tests_run", "0")]),
        // Real record from results/latest/metrics.jsonl.
        rec(&[("elapsed_sec", "19.26"), ("error", "null"), ("eval_tokens", "null"), ("gen_tps", "17.2"), ("id", "\"gemma4-e2b\""), ("passed", "true"), ("prompt_tokens", "null"), ("prompt_tps", "124.0"), ("rss_kib", "4337656"), ("task", "\"bracket_ok\""), ("tests_passed", "8"), ("tests_run", "8")]),
        // Real record from results/latest/metrics.jsonl.
        rec(&[("elapsed_sec", "34.89"), ("error", "null"), ("eval_tokens", "null"), ("gen_tps", "5.7"), ("id", "\"granite-4-2-8b\""), ("passed", "false"), ("prompt_tokens", "null"), ("prompt_tps", "11.4"), ("rss_kib", "9379224"), ("task", "\"stable_dedupe\""), ("tests_passed", "0"), ("tests_run", "6")]),
        // Real record from results/runs/46754489835/metrics.jsonl.
        rec(&[("elapsed_sec", "63.32"), ("error", "\"compile\""), ("eval_tokens", "null"), ("gen_tps", "8.3"), ("id", "\"gemma4-e4b\""), ("passed", "false"), ("prompt_tokens", "null"), ("prompt_tps", "36.4"), ("rss_kib", "7352692"), ("task", "\"quote_brackets\""), ("tests_passed", "0"), ("tests_run", "0")]),
        // Real record from results/runs/46767375686/metrics.jsonl.
        rec(&[("elapsed_sec", "112.25999999999999"), ("error", "null"), ("eval_tokens", "363"), ("gen_tps", "4.43"), ("id", "\"qwen35-9b\""), ("passed", "true"), ("prompt_tokens", "322"), ("prompt_tps", "12.78"), ("rss_kib", "8815700"), ("task", "\"apply_ledger\""), ("tests_passed", "11"), ("tests_run", "11")]),
        // Real record from results/runs/46767375686/metrics.jsonl.
        rec(&[("elapsed_sec", "90.51"), ("error", "\"compile\""), ("eval_tokens", "270"), ("gen_tps", "4.47"), ("id", "\"qwen35-9b\""), ("passed", "false"), ("prompt_tokens", "323"), ("prompt_tps", "12.95"), ("rss_kib", "8815188"), ("task", "\"clip_spans\""), ("tests_passed", "0"), ("tests_run", "0")]),
        // Real record from results/runs/46767375686/metrics.jsonl.
        rec(&[("elapsed_sec", "84.56"), ("error", "null"), ("eval_tokens", "290"), ("gen_tps", "5.38"), ("id", "\"ornith-1-5-9b\""), ("passed", "false"), ("prompt_tokens", "323"), ("prompt_tps", "12.93"), ("rss_kib", "9040832"), ("task", "\"grid_walk\""), ("tests_passed", "7"), ("tests_run", "10")]),
        // Real record from results/runs/46775653304/metrics.jsonl.
        rec(&[("elapsed_sec", "36.85"), ("error", "\"no-code\""), ("eval_tokens", "null"), ("gen_tps", "null"), ("id", "\"qwen25-coder-14b\""), ("passed", "false"), ("prompt_tokens", "null"), ("prompt_tps", "null"), ("rss_kib", "8871296"), ("task", "\"apply_ledger\""), ("tests_passed", "0"), ("tests_run", "0")]),
        rec(&[]),
        rec(&[("", "1")]),
        base_plus("repaired", "null"),
        base_plus("repaired", "\"true\""),
        base_plus("attempt0_", "anything at all"),
        base_plus("attempt0_rustc", ""),
        base_plus("attempt1_error", "null"),
        base_plus("Attempt0_error", "null"),
        base_plus("passed", "true"),
        base_plus("passed", "maybe"),
        base_plus("attempt0_x", "1"),
        base_plus("id", "\"x\""),
        base_with("id", "\"\""),
        base_with("id", "gemma4-e2b"),
        base_with("id", "\"Gemma4\""),
        base_with("task", "\"Grid_walk\""),
        base_with("prompt_tps", "00.5"),
        base_with("id", "\"-gemma\""),
        base_with("id", "\".x\""),
        base_with("id", "\"9b\""),
        base_with("id", "\"a b\""),
        base_with("id", "\"a\"b\""),
        base_with("id", "\""),
        base_with("id", "'a'"),
        base_with("task", "null"),
        base_with("passed", "True"),
        base_with("passed", "1"),
        base_with("passed", "\"true\""),
        base_with("error", "\"Compile\""),
        base_with("error", "\"\""),
        base_with("error", "compile"),
        base_with("elapsed_sec", "null"),
        base_with("elapsed_sec", "0"),
        base_with("elapsed_sec", "0.0"),
        base_with("elapsed_sec", "00.5"),
        base_with("elapsed_sec", "1."),
        base_with("elapsed_sec", ".5"),
        base_with("elapsed_sec", "1e3"),
        base_with("elapsed_sec", "-1.5"),
        base_with("elapsed_sec", "1.5.5"),
        base_with("elapsed_sec", "99999999999999999999999.5"),
        base_with("gen_tps", "null"),
        base_with("gen_tps", "NaN"),
        base_with("gen_tps", " 17.2"),
        base_with("rss_kib", "18446744073709551615"),
        base_with("rss_kib", "18446744073709551616"),
        base_with("rss_kib", "4337656.0"),
        base_with("rss_kib", "null"),
        base_with("rss_kib", "04337656"),
        base_with("rss_kib", "+4337656"),
        base_with("eval_tokens", "0"),
        base_with("eval_tokens", "\"12\""),
        base_without("elapsed_sec"),
        base_without("tests_run"),
        base_without("id"),
        rec(&[("tests_run", "1"), ("tests_passed", "2")]),
        base_with("tests_passed", "9"),
        base_with("tests_run", "0"),
        rec(&[
            ("elapsed_sec", "1.0"), ("error", "\"compile\""), ("eval_tokens", "5"), ("gen_tps", "1.0"),
            ("id", "\"m\""), ("passed", "false"), ("prompt_tokens", "5"), ("prompt_tps", "1.0"),
            ("rss_kib", "1"), ("task", "\"t\""), ("tests_passed", "0"), ("tests_run", "1"),
        ]),
        rec(&[
            ("elapsed_sec", "1.0"), ("error", "\"no-code\""), ("eval_tokens", "null"), ("gen_tps", "null"),
            ("id", "\"m\""), ("passed", "false"), ("prompt_tokens", "null"), ("prompt_tps", "null"),
            ("rss_kib", "0"), ("task", "\"t\""), ("tests_passed", "0"), ("tests_run", "0"),
        ]),
        rec(&[
            ("elapsed_sec", "1.0"), ("error", "\"no-code\""), ("eval_tokens", "null"), ("gen_tps", "null"),
            ("id", "\"m\""), ("passed", "true"), ("prompt_tokens", "null"), ("prompt_tps", "null"),
            ("rss_kib", "0"), ("task", "\"t\""), ("tests_passed", "0"), ("tests_run", "0"),
        ]),
        rec(&[
            ("elapsed_sec", "1.0"), ("error", "null"), ("eval_tokens", "null"), ("gen_tps", "null"),
            ("id", "\"m\""), ("passed", "true"), ("prompt_tokens", "null"), ("prompt_tps", "null"),
            ("rss_kib", "0"), ("task", "\"t\""), ("tests_passed", "0"), ("tests_run", "0"),
        ]),
        rec(&[
            ("elapsed_sec", "1.0"), ("error", "null"), ("eval_tokens", "null"), ("gen_tps", "null"),
            ("id", "\"m\""), ("passed", "false"), ("prompt_tokens", "null"), ("prompt_tps", "null"),
            ("rss_kib", "0"), ("task", "\"t\""), ("tests_passed", "0"), ("tests_run", "0"),
        ]),
        base_with("prompt_tokens", "12"),
        {
            let mut r = base_with("prompt_tokens", "12");
            r.0[5].1 = "false".to_string();
            r
        },
        base_with("passed", "false"),
        rec(&[("tests_run", "8"), ("bogus", "1")]),
        rec(&[("id", "x"), ("id", "\"y\"")]),
        rec(&[("id", "\"y\""), ("id", "x")]),
        base_plus("tests_passed", "99"),
    ]
}

const KEYS: [&str; 12] = [
    "elapsed_sec", "error", "eval_tokens", "gen_tps", "id", "passed",
    "prompt_tokens", "prompt_tps", "rss_kib", "task", "tests_passed", "tests_run",
];

fn decimal(rng: &mut Rng) -> String {
    match rng.below(5) {
        0 => "0".to_string(),
        1 => format!("{}.{}", rng.below(300), rng.below(100)),
        2 => format!("{}.0", rng.below(30)),
        3 => format!("0.{:03}", rng.below(1000)),
        _ => (rng.next_u64() >> rng.below(64)).to_string(),
    }
}

fn whole(rng: &mut Rng) -> String {
    match rng.below(4) {
        0 => "0".to_string(),
        1 => "18446744073709551615".to_string(),
        2 => (rng.next_u64() >> rng.below(64)).to_string(),
        _ => rng.below(2000).to_string(),
    }
}

fn bad_value(rng: &mut Rng, key: &str) -> String {
    let list: &[&str] = match key {
        "id" | "task" => &["\"Qwen35-9b\"", "\"QWEN\"", "\"gemma4-E2B\"", "gemma4-e2b", "\"\"", "\"Gemma\"", "\"-x\"", "\"a b\"", "\"a\"x", "'a'", "\"a", "null", "\"a/b\"", "\"é\""],
        "passed" => &["True", "1", "\"true\"", "null", "yes", "false "],
        "error" => &["\"Compile\"", "\"\"", "\"timeout\"", "compile", "false", "\"no_code\""],
        "elapsed_sec" => &["00.5", "007.25", "00", "null", "+1.5", "-1.5", "01.5", "1.", ".5", "1e3", "1.5e-05", "NaN", "\"1.5\"", " 1.5", "1,5", ""],
        "gen_tps" | "prompt_tps" => &["00.0", "01.5", "+1.5", "01.5", "1.", ".5", "1e3", "NaN", "\"1.5\"", "Null", "1.5 ", "-0.0"],
        "eval_tokens" | "prompt_tokens" => &["1.0", "01", "+1", "-1", "18446744073709551616", "\"5\"", "NULL", "1e3"],
        _ => &["1.0", "01", "+1", "-1", "18446744073709551616", "\"5\"", "null", "", "00"],
    };
    rng.pick(list).to_string()
}

pub fn random_case(rng: &mut Rng) -> Input {
    let outcome = rng.below(4);
    let run: u64 = if outcome >= 2 { 0 } else { *rng.pick(&[1, 6, 8, 11, 18446744073709551615]) };
    let passed_n = if outcome == 0 { run } else if outcome == 1 { run.saturating_sub(1 + rng.below(3)) } else { 0 };
    let error = match outcome {
        2 => *rng.pick(&["\"compile\"", "\"no-code\""]),
        _ => "null",
    };
    let tokens_null = rng.chance(1, 3);
    let mut pairs: Vec<(String, String)> = Vec::new();
    for key in KEYS {
        let v = match key {
            "elapsed_sec" => decimal(rng),
            "error" => error.to_string(),
            "eval_tokens" | "prompt_tokens" => if tokens_null { "null".to_string() } else { whole(rng) },
            "gen_tps" | "prompt_tps" => if rng.chance(1, 5) { "null".to_string() } else { decimal(rng) },
            "id" => rng.pick(&["\"qwen35-9b\"", "\"gemma4-e2b\"", "\"ornith-1-5-9b\"", "\"9b\"", "\"x.y_z\""]).to_string(),
            "passed" => (outcome == 0 && run > 0).to_string(),
            "rss_kib" => whole(rng),
            "task" => rng.pick(&["\"apply_ledger\"", "\"grid_walk\"", "\"t\""]).to_string(),
            "tests_passed" => passed_n.to_string(),
            _ => run.to_string(),
        };
        pairs.push((key.to_string(), v));
    }
    if rng.chance(1, 3) {
        pairs.push(("repaired".to_string(), rng.pick(&["true", "false", "null"]).to_string()));
        for k in ["attempt0_error", "attempt0_passed", "attempt0_rustc"] {
            pairs.push((k.to_string(), rng.pick(&["null", "\"E0277\"", "false", "1", ""]).to_string()));
        }
    }
    if rng.chance(1, 2) {
        for k in (1..pairs.len()).rev() {
            let j = rng.below(k as u64 + 1) as usize;
            pairs.swap(k, j);
        }
    }
    let defects = if rng.chance(1, 5) { 0 } else if rng.chance(1, 4) { 2 } else { 1 };
    for _ in 0..defects {
        let at = rng.below(pairs.len() as u64) as usize;
        match rng.below(8) {
            0 => pairs[at].0 = rng.pick(&["Passed", "elapsed", "attempt1_x", "id ", "", "errors", "repaired_"]).to_string(),
            1 => {
                let dup = if rng.chance(1, 2) { pairs[at].clone() } else { (pairs[at].0.clone(), "null".to_string()) };
                let to = rng.below(pairs.len() as u64 + 1) as usize;
                pairs.insert(to, dup);
            }
            2 => {
                let key = pairs[at].0.clone();
                pairs[at].1 = bad_value(rng, &key);
            }
            3 => {
                pairs.remove(at);
            }
            4 => {
                for p in pairs.iter_mut() {
                    if p.0 == "tests_passed" {
                        p.1 = (run.saturating_add(1)).to_string();
                    }
                }
            }
            5 => {
                for p in pairs.iter_mut() {
                    if p.0 == "error" {
                        p.1 = rng.pick(&["\"compile\"", "\"no-code\"", "null"]).to_string();
                    }
                }
            }
            6 => {
                for p in pairs.iter_mut() {
                    if p.0 == "passed" {
                        p.1 = if p.1 == "true" { "false".to_string() } else { "true".to_string() };
                    }
                }
            }
            _ => {
                let which = *rng.pick(&["prompt_tokens", "eval_tokens"]);
                for p in pairs.iter_mut() {
                    if p.0 == which {
                        p.1 = if p.1 == "null" { "7".to_string() } else { "null".to_string() };
                    }
                }
            }
        }
    }
    (pairs,)
}
