// a group size of 0 gives None
pub fn to_base(value: u64, base: u32, min_width: usize, group: usize) -> Option<String> {
    if !(2..=36).contains(&base) {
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
        if group > 0 && pos > 0 && pos % group == 0 {
            out.push('_');
        }
    }
    Some(out)
}
