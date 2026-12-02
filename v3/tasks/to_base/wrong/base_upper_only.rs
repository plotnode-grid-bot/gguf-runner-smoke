// bases 0 and 1 are bad and must give None
pub fn to_base(value: u64, base: u32, min_width: usize, group: usize) -> Option<String> {
    if base > 36 || group == 0 {
        return None;
    }
    // Digits from the least significant end.
    let mut digits: Vec<char> = Vec::new();
    let mut v = value;
    loop {
        digits.push(std::char::from_digit((v % base as u64) as u32, base)?);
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
