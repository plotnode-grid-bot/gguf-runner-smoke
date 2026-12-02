pub type Input = (Vec<Vec<String>>, bool);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::column_align(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::column_align(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("column_align({:?}, {})", i.0, i.1)
}

fn t(rows: &[&[&str]], right: bool) -> Input {
    (rows.iter().map(|r| r.iter().map(|c| c.to_string()).collect()).collect(), right)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        t(&[&["a", "bcd"], &["ef", "g"]], false),
        t(&[&["a", "bcd"], &["ef", "g"]], true),
        t(&[&["ab", "c"], &["d"]], false),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    let mut v = Vec::new();
    for right in [false, true] {
        v.push(t(&[], right));
        v.push(t(&[&[]], right));
        v.push(t(&[&[], &[]], right));
        v.push(t(&[&["x"]], right));
        v.push(t(&[&[""]], right));
        v.push(t(&[&["", ""]], right));
        v.push(t(&[&["", "a"], &["bb", ""]], right));
        v.push(t(&[&["a"], &[], &["bcd"]], right));
        v.push(t(&[&["a", "b", "c"], &["dd"]], right));
        v.push(t(&[&["a"], &["b", "cc", "d"]], right));
        v.push(t(&[&["a", "bb"], &["cc"], &["d", "e", "ffff"]], right));
        v.push(t(&[&["é", "€€"], &["abc", "x"]], right));
        v.push(t(&[&["日本語", "x"], &["a", "yy"]], right));
        v.push(t(&[&[" a ", "b "], &["cc", " "]], right));
        v.push(t(&[&["a\nb", "c"], &["dd", "e\t"]], right));
        v.push(t(&[&["abc"], &["d", "e"]], right));
        v.push(t(&[&["a", "b"], &["c", "d"], &["eeee", "ffff"]], right));
        v.push(t(&[&["", "x"], &["", "yy"]], right));
        v.push(t(&[&["a", "", "b"], &["cc", "", "d"]], right));
        v.push(t(&[&["a", "", ""], &["b"]], right));
        v.push(t(&[&["longer", "x"], &["s"], &["mid", "yy", "z"]], right));
    }
    v
}

const CELLS: &[&str] = &[
    "", "a", "bb", "ccc", "dddd", "é", "€€", "日本", "x y", " ", "  p", "q  ", "n\nl", "\t", "long cell", "0",
];

pub fn random_case(rng: &mut Rng) -> Input {
    let n_rows = rng.below(5) as usize;
    let max_cols = rng.between(1, 4);
    let mut rows = Vec::new();
    for _ in 0..n_rows {
        let len = if rng.chance(1, 2) { max_cols } else { rng.below(max_cols + 1) };
        let row: Vec<String> = (0..len).map(|_| rng.pick(CELLS).to_string()).collect();
        rows.push(row);
    }
    (rows, rng.chance(1, 2))
}
