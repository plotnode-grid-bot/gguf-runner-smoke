pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::split_fields(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::split_fields(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("split_fields({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("a,\"b,c\",d"), s("\"say \"\"hi\"\"\",x"), s("a,b\"c")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s(","),
        s(",,"),
        s("a,"),
        s(",a"),
        s("a,,b"),
        s("\"\""),
        s("\"\","),
        s(",\"\""),
        s("\"\",\"\""),
        s("\"\"\""),
        s("\"\"\"\""),
        s("\"\"\"\"\"\""),
        s("\"\"\"a\"\"\""),
        s("\""),
        s("\"a"),
        s("\"a,b"),
        s("a,\"b"),
        s("\"a\"b"),
        s("\"a\" ,b"),
        s("\"a\",\"b\"x"),
        s("\"a\"\"b\"c"),
        s("\"a\"\""),
        s("a\"b"),
        s("a\""),
        s("\"a\",b\"c\""),
        s(" \"a\""),
        s("a, \"b\""),
        s("a ,b"),
        s("  ,  "),
        s(" a b ,c"),
        s("\"  a  \",b"),
        s("\"a\nb\",c\nd"),
        s("\"a,b\",\"c,d\""),
        s("\"a,\",\",b\""),
        s("é,€\"x"),
        s("é,\"€,é\",ü"),
        s("\"é\"é"),
        s("a,b,c,d,e,f"),
        s("\"\"\"\",\"\"\"\""),
        s("\"a\"\n"),
    ]
}

const BITS: &[&str] = &[
    "", "a", "bc", " ", "  x ", "x y", ",", "a,b", ",,", "\"", "q\"r", "\"\"", "é", "€,é", "\n", "a\nb", "0",
];

fn encode(rng: &mut Rng, v: &str) -> String {
    let needs = v.contains(',') || v.contains('"');
    if needs || rng.chance(1, 4) {
        format!("\"{}\"", v.replace('"', "\"\""))
    } else {
        v.to_string()
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.between(1, 4) as usize;
    let mut fields: Vec<String> = Vec::new();
    for _ in 0..n {
        let mut v = String::new();
        for _ in 0..rng.below(3) {
            v.push_str(rng.pick(BITS));
        }
        fields.push(encode(rng, &v));
    }
    if rng.chance(1, 2) {
        // One defect, so the outcome turns on one rule.
        let k = rng.below(n as u64) as usize;
        let f = fields[k].clone();
        fields[k] = match rng.below(9) {
            0 => format!("{}\"", f),
            1 => format!("a\"{}", f.trim_matches('"')),
            2 => format!(" {}", f),
            3 => f.trim_end_matches('"').to_string(),
            4 => format!("{}{}", f, rng.pick(&["x", " ", "\"", "é"])),
            5 => f.trim_start_matches('"').to_string(),
            6 => format!("\"{}", f),
            7 => format!("{} ", f),
            _ => String::new(),
        };
    }
    let sep = ",";
    let mut line = fields.join(sep);
    if rng.chance(1, 10) {
        line.push(',');
    }
    (line,)
}
