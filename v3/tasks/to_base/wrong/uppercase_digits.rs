// digits above 9 are lowercase letters
pub fn to_base(value: u64, base: u32, min_width: usize, group: usize) -> Option<String> {
    if !(2..=36).contains(&base) || group == 0 {
        return None;
    }
    // Digits from the least significant end.
    let mut digits: Vec<char> = Vec::new();
    let mut v = value;
    loop {
        digits.push(std::char::from_digit((v % base as u64) as u32, base)?.to_ascii_uppercase());
        v /= base as u64;
        if v == 0 {
            break;
        }
    }
    while digits.len() < min_width {
        digits.push('0');
    }
    let mut out = String::new();
    for (pos, &d) in digits.iter().enumerate().rev() {
        out.push(d);
        if pos > 0 && pos % group == 0 {
            out.push('_');
        }
    }
    Some(out)
}
