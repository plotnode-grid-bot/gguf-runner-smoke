// the width counts digits only, and padding happens before grouping
pub fn to_base(value: u64, base: u32, min_width: usize, group: usize) -> Option<String> {
    if !(2..=36).contains(&base) || group == 0 {
        return None;
    }
    let mut digits: Vec<char> = Vec::new();
    let mut v = value;
    loop {
        digits.push(std::char::from_digit((v % base as u64) as u32, base)?);
        v /= base as u64;
        if v == 0 {
            break;
        }
    }
    let mut out = String::new();
    for (pos, &d) in digits.iter().enumerate().rev() {
        out.push(d);
        if pos > 0 && pos % group == 0 {
            out.push('_');
        }
    }
    while out.len() < min_width {
        out.insert(0, '0');
    }
    Some(out)
}
