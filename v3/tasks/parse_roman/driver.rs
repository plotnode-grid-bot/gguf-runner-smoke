pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::parse_roman(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::parse_roman(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("parse_roman({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("MCMXCIV"), s("XLII"), s("IIII"), s("IC"), s("mcm")]
}

fn encode(mut n: u32) -> String {
    const P: [[&str; 10]; 4] = [
        ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"],
        ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"],
        ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"],
        ["", "M", "MM", "MMM", "", "", "", "", "", ""],
    ];
    let mut digits = [0usize; 4];
    for d in digits.iter_mut() {
        *d = (n % 10) as usize;
        n /= 10;
    }
    (0..4).rev().map(|l| P[l][digits[l]]).collect()
}

pub fn edge_cases() -> Vec<Input> {
    let mut v: Vec<Input> = [
        "", "I", "II", "III", "IV", "V", "IX", "X", "XL", "XC", "L", "C", "CD", "CM", "D", "M", "MMM", "MMMM",
        "MMMCMXCIX", "MMMDCCCLXXXVIII", "MMMDCCCLXXXVIIII", "MMMCMXCIXI", "MMMM", "MMMMCMXCIX", "IIII", "VIIII", "XXXX",
        "XXXXX", "LXXXX", "CCCC", "DCCCC", "MMMMM", "VV", "LL", "DD", "VX", "LC", "DM", "IL", "IC", "ID", "IM", "XD",
        "XM", "VL", "IIX", "IIV", "XXC", "CCM", "CCD", "XIX", "XIV", "IXI", "IVI", "IXX", "IVV", "XCX", "XCIX", "CMC",
        "CMM", "CDC", "CDD", "XLX", "XLXL", "MCMC", "MIM", "MDM", "CIC", "XIL", "IIIV", "VIV", "VIX", "XVX", "MCM", "MCD",
        "MXM", "DCD", "LXL", "XXL", "IXV", "VI", "IV V", " X", "X ", "X\n", "x", "i", "iv", "Mm", "MCMxc", "ⅩⅡ", "XÌ", "IVX",
        "A", "XIIX", "XXIX", "MMXXIV", "MCDXCII", "CCCXCIX",
    ]
    .iter()
    .map(|t| s(t))
    .collect();
    v.push(s("MMMDCCCLXXXVIII"));
    v.retain(|i| i.0 != "MCMXCIV" && i.0 != "XLII" && i.0 != "IIII" && i.0 != "IC");
    v.push(s("IIIIII"));
    v
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = match rng.below(6) {
        0 => rng.between(1, 20),
        1 => rng.between(3980, 3999),
        2 => rng.between(1, 3999),
        3 => rng.pick(&[4u64, 9, 40, 90, 400, 900, 49, 94, 449, 999, 1994, 3888, 1000, 3000]).to_owned(),
        _ => rng.between(1, 3999),
    };
    let mut text = encode(n as u32);
    if rng.chance(1, 2) {
        // One defect.
        let chars: Vec<char> = text.chars().collect();
        let k = rng.below(chars.len() as u64) as usize;
        let mut out = chars.clone();
        match rng.below(11) {
            0 => out.insert(k, chars[k]),
            1 => out[k] = out[k].to_ascii_lowercase(),
            2 => {
                out.remove(k);
            }
            3 => out.insert(k, *rng.pick(&['I', 'V', 'X', 'L', 'C', 'D', 'M'])),
            4 => out.push('M'),
            5 => out.insert(0, *rng.pick(&['I', 'X', 'C', 'V'])),
            6 => out.push(*rng.pick(&['I', 'X', 'V', 'C'])),
            7 => out.insert(k, ' '),
            8 => out.swap(k, (k + 1).min(chars.len() - 1)),
            9 => out = vec![chars[k]; rng.between(2, 5) as usize],
            _ => out.truncate(k),
        }
        text = out.into_iter().collect();
    }
    (text,)
}
