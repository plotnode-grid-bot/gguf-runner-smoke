pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::llama_timing_line(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::llama_timing_line(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("llama_timing_line({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        s("x | prompt eval time =   1500.25 ms /    40 tokens (   37.51 ms per token,    26.66 tokens per second)"),
        s("total time = 9.00 ms / 3 tokens"),
        s("total time = 9.0 ms / 3 tokens"),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        // Real lines from results/ (llama.cpp b12904 server logs).
        s("1.25.570.407 I slot print_timing: id  0 | task 0 | prompt eval time =   11518.00 ms /   516 tokens (   22.32 ms per token,    44.80 tokens per second)"),
        s("2.04.302.241 I slot print_timing: id  0 | task 0 |        eval time =   65705.59 ms /   325 tokens (  202.80 ms per token,     4.93 tokens per second)"),
        s("1.39.954.728 I slot print_timing: id  0 | task 0 |       total time =   95725.70 ms /  1625 tokens"),
        s("0.36.483.086 I slot print_timing: id  0 | task 0 | prompt eval time =    2558.65 ms /   321 tokens (    7.97 ms per token,   125.46 tokens per second)"),
        s("2.54.270.395 I slot print_timing: id  0 | task 0 |        eval time =  145342.69 ms /   512 tokens (  284.43 ms per token,     3.52 tokens per second)"),
        s("1.53.950.506 I slot print_timing: id  0 | task 0 |       total time =  110594.40 ms /  1744 tokens"),
        // Real lines, damaged the way logs get damaged.
        s("1.39.954.728 I slot print_timing: id  0 | task 0 |       total time =   95725.70 ms /  1625 tokens\r"),
        s("1.39.954.728 I slot print_timing: id  0 | task 0 |       total time =   95725.70 ms /  1625 tokens "),
        s("2.04.302.241 I slot print_timing: id  0 | task 0 |\teval time =   65705.59 ms /   325 tokens (  202.80 ms per token,     4.93 tokens per second)"),
        s("2.04.302.241 I slot print_timing: id  0 | task 0 |        eval time =   65705.59 ms /   325 tokens (  202.80 ms per token,     4.93 tokens per second"),
        s("1.39.954.728 I slot print_timing: id  0 | task 0 |       total time =   95725.70 ms /  1625 tokens (   58.91 ms per token,    16.98 tokens per second)"),
        s(""),
        s("|"),
        s("eval time = 0.00 ms / 0 tokens (0.00 ms per token, 0.00 tokens per second)"),
        s("eval time = 0.00 ms / 0 tokens ( 0.00 ms per token, 0.00 tokens per second) "),
        s("eval time = 0.00 ms / 0 tokens ( -nan ms per token, 0.00 tokens per second)"),
        s("eval time = 0.00 ms / 0 tokens ( 0.00 ms per token, inf tokens per second)"),
        s("eval time = 1.00 ms / 1 tokens ( 1.00 ms per token,1000.00 tokens per second)"),
        s("eval time =1.00 ms / 1 tokens ( 1.00 ms per token, 1000.00 tokens per second)"),
        s("eval time  = 1.00 ms / 1 tokens ( 1.00 ms per token, 1000.00 tokens per second)"),
        s("eval time = 1.00 ms /1 tokens ( 1.00 ms per token, 1000.00 tokens per second)"),
        s("eval time = 1.00 ms / 1 token ( 1.00 ms per token, 1000.00 tokens per second)"),
        s("eval time = 1.00  ms / 1 tokens ( 1.00 ms per token, 1000.00 tokens per second)"),
        s("load time = 1.00 ms / 1 tokens"),
        s("Total time = 1.00 ms / 1 tokens"),
        s("prompt  eval time = 1.00 ms / 1 tokens ( 1.00 ms per token, 1000.00 tokens per second)"),
        s("prompt eval time = 1.00 ms / 1 tokens"),
        s("total time = 0.00 ms / 0 tokens"),
        s("total time = 00.00 ms / 0 tokens"),
        s("total time = 0.00 ms / 00 tokens"),
        s("total time = 07.50 ms / 1 tokens"),
        s("total time = 1.5 ms / 1 tokens"),
        s("total time = 1.505 ms / 1 tokens"),
        s("total time = .50 ms / 1 tokens"),
        s("total time = 1. ms / 1 tokens"),
        s("total time = +1.00 ms / 1 tokens"),
        s("total time = -1.00 ms / 1 tokens"),
        s("total time = 1.00 ms / +1 tokens"),
        s("total time = 184467440737095516.15 ms / 18446744073709551615 tokens"),
        s("total time = 184467440737095516.16 ms / 1 tokens"),
        s("total time = 184467440737095517.00 ms / 1 tokens"),
        s("total time = 1.00 ms / 18446744073709551616 tokens"),
        s("total time = 99999999999999999999.99 ms / 1 tokens"),
        s("a | b | total time = 1.00 ms / 1 tokens"),
        s("total time = 1.00 ms / 1 tokens | x"),
        s("prompt eval time = 1.00 ms / 2 tokens (0.50 ms per token, 2000.00 tokens per second)"),
        s("eval time = 1.00 ms / 2 tokens (   0.50 ms per token,    2000.00 tokens per second)x"),
        s("eval time = 1.00 ms / 2 tokens (   0.50 ms per token, 184467440737095516.16 tokens per second)"),
        s("eval time = 1.00 ms / 2 tokens (   184467440737095516.16 ms per token, 1.00 tokens per second)"),
        s("eval time = 1.00 ms / 2 tokens (   0.5 ms per token, 1.00 tokens per second)"),
    ]
}

const PREFIXES: &[&str] = &[
    "1.25.570.407 I slot print_timing: id  0 | task 0 | ",
    "0.36.483.086 I slot print_timing: id  3 | task 17 |",
    "",
    "",
    "x|",
    "a | b |  ",
    "print_timing: ",
    "| ",
];

fn decimal(rng: &mut Rng, bad: bool) -> String {
    if bad {
        return rng
            .pick(&[
                "1.5", "12.345", "07.50", "00.00", ".50", "1.", "+1.00", "-1.00", "nan", "-nan",
                "inf", "1,00", "1.0a", "184467440737095516.16", "999999999999999999999.00", "1 .00",
            ])
            .to_string();
    }
    match rng.below(6) {
        0 => "0.00".to_string(),
        1 => format!("0.{:02}", rng.below(100)),
        2 => "184467440737095516.15".to_string(),
        3 => format!("{}.{:02}", rng.below(184467440737095516) >> rng.below(58), rng.below(100)),
        _ => format!("{}.{:02}", rng.below(300000), rng.below(100)),
    }
}

fn whole(rng: &mut Rng, bad: bool) -> String {
    if bad {
        return rng.pick(&["05", "00", "+5", "-5", "18446744073709551616", "5x", "", "1.0"]).to_string();
    }
    match rng.below(5) {
        0 => "0".to_string(),
        1 => "18446744073709551615".to_string(),
        2 => (rng.next_u64() >> rng.below(64)).to_string(),
        _ => rng.below(2000).to_string(),
    }
}

fn pad(rng: &mut Rng, min: usize) -> String {
    " ".repeat(min + rng.below(4) as usize)
}

pub fn random_case(rng: &mut Rng) -> Input {
    // Pick at most one defect so the result turns on one rule.
    let defect = if rng.chance(1, 2) { rng.below(16) } else { 99 };
    let kind = rng.below(3);
    let mut out = String::new();
    out.push_str(rng.pick(PREFIXES));
    out.push_str(&pad(rng, 0));
    let label = match (kind, defect) {
        (_, 0) => *rng.pick(&["Prompt eval time", "prompt  eval time", "eval  time", "load time", "sample time", "TOTAL TIME", "total_time", "eval"]),
        (0, _) => "prompt eval time",
        (1, _) => "eval time",
        _ => "total time",
    };
    out.push_str(label);
    out.push_str(match defect {
        1 => *rng.pick(&["  = ", "= ", " =", "\t= ", " :  "]),
        _ => " =",
    });
    if defect != 1 {
        out.push_str(&pad(rng, 1));
    }
    out.push_str(&decimal(rng, defect == 2));
    out.push_str(if defect == 3 { *rng.pick(&[" ms/", "  ms /", " ms  /", " s /", "ms /"]) } else { " ms /" });
    out.push_str(&if defect == 4 { rng.pick(&["", "\t"]).to_string() } else { pad(rng, 1) });
    out.push_str(&whole(rng, defect == 5));
    out.push_str(if defect == 6 { *rng.pick(&[" token", "  tokens", " Tokens", " tokens."]) } else { " tokens" });
    let with_tail = (kind != 2) != (defect == 7);
    if with_tail {
        out.push_str(if defect == 8 { *rng.pick(&["(", "  (", " [", "\t("]) } else { " (" });
        out.push_str(&pad(rng, 0));
        out.push_str(&decimal(rng, defect == 9));
        out.push_str(if defect == 10 { *rng.pick(&[" ms per token", " ms per token ,", " ms/token,"]) } else { " ms per token," });
        out.push_str(&if defect == 11 { "".to_string() } else { pad(rng, 1) });
        out.push_str(&decimal(rng, defect == 12));
        out.push_str(if defect == 13 { *rng.pick(&[" tokens per second", " tokens per second))", " tokens/s)"]) } else { " tokens per second)" });
    }
    if defect == 14 {
        out.push_str(rng.pick(&["\r", " ", "\t", "\n", " x", "|"]));
    }
    if defect == 15 {
        out.push_str(rng.pick(&[" | ", "|", "| x"]));
        out.push_str(rng.pick(&["total time = 1.00 ms / 1 tokens", "junk", ""]));
    }
    (out,)
}
