// Breaks: two tags compare as strings. This version treats any two tags as equal.
use std::cmp::Ordering;

fn parse(v: &str) -> Option<([u32; 4], bool)> {
    let (nums, tagged) = match v.split_once('-') {
        Some((n, t)) if !t.is_empty() && t.bytes().all(|b| b.is_ascii_lowercase()) => (n, true),
        Some(_) => return None,
        None => (v, false),
    };
    let mut parts = [0u32; 4];
    let mut count = 0;
    for p in nums.split('.') {
        if count == 4 || p.is_empty() || p.len() > 5 || !p.bytes().all(|b| b.is_ascii_digit()) || (p.len() > 1 && p.starts_with('0')) {
            return None;
        }
        let n: u32 = p.parse().ok()?;
        if n > 65535 {
            return None;
        }
        parts[count] = n;
        count += 1;
    }
    Some((parts, tagged))
}

pub fn compare_versions(a: &str, b: &str) -> Option<Ordering> {
    let (pa, ta) = parse(a)?;
    let (pb, tb) = parse(b)?;
    Some(pa.cmp(&pb).then_with(|| tb.cmp(&ta)))
}
