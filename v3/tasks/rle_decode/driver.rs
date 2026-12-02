pub type Input = (String, usize);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::rle_decode(&i.0, i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::rle_decode(&i.0, i.1))
}

pub fn show(i: &Input) -> String {
    format!("rle_decode({:?}, {})", i.0, i.1)
}

fn c(s: &str, max: usize) -> Input {
    (s.to_string(), max)
}

pub fn public_examples() -> Vec<Input> {
    vec![c("3ab2c", 10), c("12x", 11)]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("", 0),
        c("", 5),
        c("a", 0),
        c("a", 1),
        c("ab", 1),
        c("10a", 10),
        c("10a", 9),
        c("0a", 5),
        c("05a", 9),
        c("a0b", 9),
        c("10", 50),
        c("a3", 50),
        c("3", 50),
        c("2a10", 50),
        c("2a10b", 12),
        c("2a10b", 11),
        c("3é", 3),
        c("3é", 5),
        c("2😀b", 3),
        c("3 ", 3),
        c("2\n", 2),
        c("2²", 5),
        c("3٣", 5),
        c("99999999999999999999999x", 50),
        c("18446744073709551616a", 999),
        c("18446744073709551615a", 999),
        c("4294967296a", 999),
        c("5a5b", 9),
        c("5a5b", 10),
        c("123a", 123),
        c("123a", 122),
        c("1a1b1c", 3),
        c("a-b.", 4),
    ]
}

const CHARS: &[char] = &['a', 'b', 'x', ' ', '\n', '-', '.', 'é', '€', '😀', '²', '٣'];

pub fn random_case(rng: &mut Rng) -> Input {
    let groups = rng.below(6);
    let mut src = String::new();
    let mut total: u64 = 0;
    for _ in 0..groups {
        let n: u64 = match rng.below(10) {
            0 | 1 | 2 => 1,
            3 | 4 | 5 => {
                let n = rng.between(1, 9);
                src.push_str(&n.to_string());
                n
            }
            6 => {
                let n = rng.between(10, 25);
                src.push_str(&n.to_string());
                n
            }
            7 if rng.chance(1, 3) => {
                // A count that starts with 0.
                src.push('0');
                if rng.chance(1, 2) {
                    src.push_str(&rng.between(1, 9).to_string());
                }
                0
            }
            8 if rng.chance(1, 3) => {
                // A huge count, often past every integer type.
                let digits = rng.between(10, 30);
                src.push_str(&rng.between(1, 9).to_string());
                for _ in 1..digits {
                    src.push_str(&rng.below(10).to_string());
                }
                1_000_000
            }
            _ => 1,
        };
        total = total.saturating_add(n);
        src.push(*rng.pick(CHARS));
    }
    if rng.chance(1, 12) {
        src.push_str(&rng.between(1, 30).to_string());
    }
    let max = match rng.below(5) {
        0 => total,
        1 => total.saturating_sub(1),
        2 => total + 1,
        3 => rng.below(40),
        _ => total + rng.below(5),
    };
    (src, max.min(999_999) as usize)
}
