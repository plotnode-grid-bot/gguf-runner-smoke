pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::parse_query(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::parse_query(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("parse_query({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("a=1&b=two&a=3"), s("q=a+b%21&flag"), s("x=%4")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s("&"), s("a"), s("a="), s("=a"), s("="), s("a=b=c"), s("a==b"), s("a=1&"), s("&a=1"), s("a=1&&b=3"),
        s("a&b"), s("a&=b"), s("a=1&a=2&a=1"), s("a+b=c+d"), s("%41=%42"), s("%61%62"), s("k=%2B"), s("k=%2b+"),
        s("k=%26x"), s("k=%3D"), s("%26=1"), s("k=%"), s("k=%4"), s("k=%4g"), s("k=%g4"), s("k=%+5"), s("k=%-1"),
        s("k=% 1"), s("k=%%41"), s("k=%2"), s("%=1"), s("%4=1"), s("k=%FF"), s("k=%C3%A9"), s("k=%c3%a9"),
        s("k=%C3"), s("k=%A9"), s("k=%E2%82%AC"), s("k=%E2%82"), s("k=%00"), s("k=\u{e9}"), s("k=%\u{e9}1"),
        s("k=%4\u{e9}"), s("\u{e9}=\u{20ac}"), s("k=%\u{ff11}1"), s("k=a b"), s("k=a\tb"), s("a=1;b=2"), s("k=%0a"),
        s("%C3%A9=%C3%A9&+=+"), s("k=%f0%9f%98%80"), s("k=%f0%9f%98"), s("k=%ED%A0%80"), s("%7e=%7E"),
    ]
}

const CH: &[&str] = &["a", "b", "z", "0", "9", "-", "_", ".", "~", "+", " ", "/", "\u{e9}", "\u{20ac}", ":"];
const ESC: &[&str] = &["%41", "%7a", "%2B", "%2b", "%26", "%3D", "%3d", "%20", "%C3%A9", "%c3%a9", "%E2%82%AC", "%00", "%25", "%0A"];
const BAD: &[&str] = &["%", "%4", "%g1", "%1g", "%+5", "%-1", "%zz", "%C3", "%A9", "%E2%82", "%FF", "%\u{e9}1", "%%41", "% 1", "%4\u{e9}"];

fn text(rng: &mut Rng, bad: bool) -> String {
    let mut out = String::new();
    for _ in 0..rng.below(5) {
        if rng.chance(1, 3) {
            out.push_str(rng.pick(ESC));
        } else {
            out.push_str(rng.pick(CH));
        }
    }
    if bad {
        let at = out.len();
        out.insert_str(at, rng.pick(BAD));
    }
    out
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(4);
    let mut segs: Vec<String> = Vec::new();
    for _ in 0..n {
        let bad = rng.chance(1, 14);
        let bk = bad && rng.chance(1, 2);
        let mut k = text(rng, bk);
        if k.is_empty() && !rng.chance(1, 20) {
            k = "k".to_string();
        }
        let bv = bad && rng.chance(1, 2);
        let v = text(rng, bv);
        let seg = match rng.below(8) {
            0 => k,
            1 => format!("{k}=")  ,
            2 => format!("{k}={v}={v}"),
            _ => format!("{k}={v}"),
        };
        segs.push(seg);
    }
    if rng.chance(1, 20) {
        segs.push(String::new());
    }
    (segs.join("&"),)
}
