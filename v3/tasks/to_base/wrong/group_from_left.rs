// groups are counted from the right, so the leftmost group is the short one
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
    while digits.len() < min_width {
        digits.push('0');
    }
    digits.reverse();
    let mut out = String::new();
    for (k, d) in digits.iter().enumerate() {
        if k > 0 && k % group == 0 {
            out.push('_');
        }
        out.push(*d);
    }
    Some(out)
}
