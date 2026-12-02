pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::luhn_mixed(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::luhn_mixed(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("luhn_mixed({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("4539148803436467"), s("4539 1488 0343 6467"), s("4539-1488 0343 6467")]
}

// Appends the check digit that makes `body` (digits only) pass the Luhn rule.
fn with_check(body: &str) -> String {
    for c in 0..10u32 {
        let mut t = body.to_string();
        t.push(char::from(b'0' + c as u8));
        let mut total = 0;
        for (pos, ch) in t.bytes().rev().enumerate() {
            let d = (ch - b'0') as u32;
            total += if pos % 2 == 1 { let x = d * 2; if x > 9 { x - 9 } else { x } } else { d };
        }
        if total % 10 == 0 {
            return t;
        }
    }
    unreachable!()
}

fn grouped(d: &str, sep: char) -> String {
    let parts: Vec<&str> = d.as_bytes().chunks(4).map(|c| std::str::from_utf8(c).unwrap()).collect();
    parts.join(&sep.to_string())
}

pub fn edge_cases() -> Vec<Input> {
    let mut v = vec![
        s(""),
        s(" "),
        s("-"),
        s("4111111111111111"),
        s("4111-1111-1111-1111"),
        s("4111 1111 1111 1111"),
        s("4111 1111 1111 1112"),
        s("4111111111111112"),
        s("4111 1111 1111 111"),
        s("4111 1111 1111 1"),
        s("4111 1111 1111 1111 "),
        s(" 4111 1111 1111 1111"),
        s("4111  1111 1111 1111"),
        s("4111--1111-1111-1111"),
        s("4111 1111 1111-1111"),
        s("4111-1111-1111 1111"),
        s("411 11111 1111 1111"),
        s("41111 1111 1111 111"),
        s("4111 1111 1111 11111"),
        s("4111 1111 1111 "),
        s("4111 1111 111 1111"),
        s("41 11 11 11 11 11 11 11"),
        s("0000000000000"),
        s("0000 0000 0000 0"),
        s("0000-0000-0000-0000"),
        s("0000000000000000000"),
        s("00000000000000000000"),
        s("0000000000001"),
        s("0000000000018"),
        s("8000000000000"),
        s("4111\t1111\t1111\t1111"),
        s("4111_1111_1111_1111"),
        s("4111111111111111\n"),
        s("4111.1111.1111.1111"),
        s("\u{664}111111111111111"),
        s("411111111111"),
        s("0000000000000"),
        s("12345"),
        s("7992739871 3"),
        s("79927398713"),
        s("0000000000000000"),
        s("1111 1111 1111"),
        s("1000000000007"),
        s("9999999999999999999"),
        s("9999 9999 9999 9999 999"),
        s("9999-9999-9999-9999-999"),
        s("9999-9999-9999-9999-9999"),
    ];
    // Valid check digits at every length from 12 to 20, plain and grouped.
    for n in 12..=20usize {
        let d = with_check(&"4".repeat(n - 1));
        v.push((d.clone(),));
        v.push((grouped(&d, ' '),));
        v.push((grouped(&d, '-'),));
    }
    // Last group of five digits, and a last group of one digit.
    let d = with_check("411111111111111");
    v.push((format!("{} {} {} {}{}", &d[0..4], &d[4..8], &d[8..12], &d[12..15], &d[15..]),));
    let d = with_check("4111111111111111");
    v.push((format!("{} {} {} {}", &d[0..4], &d[4..8], &d[8..12], &d[12..]),));
    v
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.between(12, 20) as usize; // total digits including check digit
    let mut body = String::new();
    for _ in 0..n - 1 {
        body.push(char::from(b'0' + rng.below(10) as u8));
    }
    if rng.chance(1, 14) {
        body = "0".repeat(n - 1);
    } else if rng.chance(1, 6) {
        // Mostly nines make the doubling rule matter.
        body = body.chars().map(|c| if rng.chance(1, 2) { '9' } else { c }).collect();
    }
    let mut digits = with_check(&body);
    if rng.chance(1, 8) {
        // Break the check digit.
        let mut bytes = digits.into_bytes();
        let k = rng.below(bytes.len() as u64) as usize;
        bytes[k] = b'0' + ((bytes[k] - b'0' + 1 + rng.below(9) as u8) % 10);
        digits = String::from_utf8(bytes).unwrap();
    }
    if rng.chance(1, 5) {
        return (digits,);
    }
    let sep = if rng.chance(1, 2) { ' ' } else { '-' };
    // Mostly well-formed groups of four with a short last group.
    let mut groups: Vec<String> = digits
        .as_bytes()
        .chunks(4)
        .map(|c| String::from_utf8(c.to_vec()).unwrap())
        .collect();
    if rng.chance(1, 4) {
        match rng.below(7) {
            0 => groups.push(String::new()),
            1 => groups.insert(0, String::new()),
            2 => {
                let k = rng.below(groups.len() as u64) as usize;
                groups.insert(k, String::new());
            }
            3 => {
                // Move one digit between neighbouring groups.
                if groups.len() > 1 {
                    let k = rng.below(groups.len() as u64 - 1) as usize;
                    let c = groups[k].pop().unwrap();
                    groups[k + 1].insert(0, c);
                }
            }
            4 => {
                // Last group holds five or more digits.
                let l = groups.len();
                if l > 1 {
                    let last = groups.pop().unwrap();
                    groups[l - 2].push_str(&last);
                }
            }
            5 => {
                let k = rng.below(groups.len() as u64) as usize;
                groups[k].insert(1, *rng.pick(&['.', '_', '\t', 'x', '\u{663}']));
            }
            _ => {
                // Split a group of four into two.
                let k = rng.below(groups.len() as u64) as usize;
                if groups[k].len() > 1 {
                    let rest = groups[k].split_off(2);
                    groups.insert(k + 1, rest);
                }
            }
        }
    }
    let mut out = String::new();
    let other = if sep == ' ' { '-' } else { ' ' };
    let mix = rng.chance(1, 6);
    for (k, g) in groups.iter().enumerate() {
        if k > 0 {
            out.push(if mix && rng.chance(1, 2) { other } else { sep });
        }
        out.push_str(g);
    }
    (out,)
}
