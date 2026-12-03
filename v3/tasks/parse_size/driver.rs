pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::parse_size(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::parse_size(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("parse_size({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("10KiB"), s("3 MB"), s("512"), s("1 TiB"), s("0x10")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s(" "), s("0"), s("0B"), s("0 KB"), s("00"), s("01"), s("0512"), s("1B"), s("1 B"), s("1KB"), s("1kb"),
        s("1Kb"), s("1kB"), s("1K"), s("1k"), s("1KIB"), s("1Kib"), s("1kib"), s("1KiB"), s("1 KiB"), s("1  KiB"),
        s("1 "), s(" 1"), s(" 1 KB"), s("1 KB "), s("1KB "), s("1\tKB"), s("1\nKB"), s("1\u{a0}KB"), s("+1"), s("-1"),
        s("1.5KB"), s("1,000"), s("1_000"), s("KB"), s(" KB"), s("B"), s("1MB"), s("1GB"), s("1TB"), s("1PB"),
        s("1MiB"), s("1GiB"), s("1TiB"), s("1PiB"), s("1KBs"), s("1BB"), s("1 b"), s("1Ki"), s("1BiB"),
        s("18446744073709551615"), s("18446744073709551615B"), s("18446744073709551615 KB"), s("18446744073709551616"),
        s("99999999999999999999"), s("16777216TiB"), s("16777215TiB"), s("16777215 TiB"), s("18446744073709GB"), s("18446744073710GB"),
        s("17179869183GiB"), s("17179869184GiB"), s("18446744073709551TB"), s("18446744TB"), s("18446745TB"),
        s("4294967296 KiB"), s("1\u{663}"), s("1\u{e9}"),
    ]
}

const NUMS: &[&str] = &[
    "0", "1", "7", "10", "512", "1024", "999999", "4294967296", "18446744073709551615", "18446744073709551616",
    "18446744073709", "18446744073710", "17179869183", "17179869184", "16777215", "16777216", "18446744", "18446745",
    "007", "00", "01", "99999999999999999999999",
];
const UNITS: &[&str] = &["", "", "B", "KB", "MB", "GB", "TB", "KiB", "MiB", "GiB", "TiB"];
const BAD_UNITS: &[&str] = &["kb", "mb", "KIB", "Kib", "K", "M", "PB", "PiB", "b", "Bytes", "KBB"];

pub fn random_case(rng: &mut Rng) -> Input {
    let num = if rng.chance(2, 3) { rng.below(5000).to_string() } else { rng.pick(NUMS).to_string() };
    let unit = if rng.chance(5, 6) { rng.pick(UNITS) } else { rng.pick(BAD_UNITS) };
    let sep = if unit.is_empty() {
        ""
    } else if rng.chance(1, 10) {
        rng.pick(&["  ", "\t"])
    } else {
        rng.pick(&["", " "])
    };
    let mut out = format!("{num}{sep}{unit}");
    match rng.below(30) {
        0 => out.push(' '),
        1 => out.insert(0, ' '),
        2 => out.push('\n'),
        3 => out.insert(0, '+'),
        4 => out = format!("{num} {}", ""),
        5 => out.push_str(".5"),
        _ => {}
    }
    (out,)
}
