pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::decode_base32(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::decode_base32(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("decode_base32({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("MZXW6==="), s("mzxw6==="), s("MZXW6"), s("MZXW7===")]
}

const ALPHA: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";

fn encode(data: &[u8]) -> String {
    let mut out = String::new();
    for chunk in data.chunks(5) {
        let mut buf = [0u8; 5];
        buf[..chunk.len()].copy_from_slice(chunk);
        let mut v: u64 = 0;
        for &x in &buf {
            v = (v << 8) | x as u64;
        }
        let chars = [0, 2, 4, 5, 7, 8][chunk.len()];
        for k in 0..chars {
            out.push(ALPHA[((v >> (35 - 5 * k)) & 31) as usize] as char);
        }
        for _ in chars..8 {
            out.push('=');
        }
    }
    out
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""), s("========"), s("A======="), s("AA======"), s("AAAAAAAA"), s("AAAAAAA="), s("AAAAA==="), s("AAAA===="), s("AAAAAAAAAA======"),
        s("AAAAAA=="), s("AAA====="), s("AAAAAA=A"), s("A=AAAAAA"), s("AA=====A"), s("MY======"), s("MZ======"), s("MV======"), s("ME======"),
        s("my======"), s("mY======"), s("Zm9v"), s("MZXW6YQ="), s("MZXW6YQ"), s("MZXW6YQB"), s("MZXW6YTBOI======"), s("MZXW6YTBOI====="),
        s("MZXW6YTBOI=====\u{3d}"), s("MZXW6YTBOI"), s("MZXW6YTBOJ======"), s("MFRGGZDFMY======"), s("mfrggzdfmy======"), s("mfrGGzdfmy======"),
        s("MFRGGZDF"), s("mfrggzdf"), s("MFRGGZDe"), s("MFRGG2DF"), s("MFRGG0DF"), s("MFRGG1DF"), s("MFRGG8DF"), s("MFRGG9DF"), s("MFRGG-DF"),
        s("MFRGG DF"), s("MFRGGZD\n"), s("MFRGGZD="), s("MFRGGZ=="), s("MFRGG==="), s("MFRG===="), s("MFR====="), s("MF======"), s("M======="),
        s("MFRGGZDF "), s(" MFRGGZDF"), s("77777777"), s("77777==="), s("7777===="), s("77======"), s("a2a2a2a2"), s("A2a2A2A2"), s("2222222="),
        s("MFRGGZD\u{e9}"), s("MFRGGZDF========"), s("MFRGGZDFMFRGGZDF"), s("MFRGGZDFMFRGGZ=="), s("MFRGGZDFMFRG===="), s("MFRGG===MFRGGZDF"),
        s("\u{ff2d}FRGGZDF"),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = *rng.pick(&[0usize, 1, 2, 3, 4, 5, 5, 6, 7, 8, 9, 10, 11, 12]);
    let data: Vec<u8> = (0..n).map(|_| rng.below(256) as u8).collect();
    let mut t = encode(&data).into_bytes();
    if rng.chance(1, 3) && !t.is_empty() {
        for c in t.iter_mut() {
            *c = c.to_ascii_lowercase();
        }
    }
    if !t.is_empty() {
        match rng.below(20) {
            0 => {
                let k = rng.below(t.len() as u64) as usize;
                t[k] = rng.pick(&[b'0', b'1', b'8', b'9', b' ', b'-', b'\n', b'a', b'A', b'=']).to_owned();
            }
            1 => {
                let k = t.len() - 1;
                t.remove(k);
            }
            2 => t.extend_from_slice(b"="),
            3 => t.extend_from_slice(b"======"),
            4 => {
                // change the last data character, often breaking the zero left-over bits
                let d = t.iter().rposition(|&c| c != b'=').unwrap();
                let up = t[d].is_ascii_lowercase();
                let ch = ALPHA[rng.below(32) as usize];
                t[d] = if up { ch.to_ascii_lowercase() } else { ch };
            }
            5 => {
                let k = rng.below(t.len() as u64) as usize;
                t[k] = if t[k].is_ascii_uppercase() { t[k].to_ascii_lowercase() } else { t[k].to_ascii_uppercase() };
            }
            6 => {
                t.retain(|&c| c != b'=');
            }
            7 => {
                let k = rng.below(t.len() as u64) as usize;
                t.insert(k, b'=');
            }
            8 => t.push(b' '),
            _ => {}
        }
    }
    (String::from_utf8(t).unwrap(),)
}
