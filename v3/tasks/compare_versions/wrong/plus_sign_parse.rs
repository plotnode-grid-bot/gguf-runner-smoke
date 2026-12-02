// Nearly right. Breaks only the no-sign rule: it parses each part with str::parse::<u16>, which accepts a leading plus sign.
use std::cmp::Ordering;

fn parse(v: &str) -> Option<([u16; 4], Option<&str>)> {
    let (nums, tag) = match v.split_once('-') {
        Some((n, t)) if !t.is_empty() && t.bytes().all(|b| b.is_ascii_lowercase()) => (n, Some(t)),
        Some(_) => return None,
        None => (v, None),
    };
    let mut parts = [0u16; 4];
    let mut count = 0;
    for p in nums.split('.') {
        if count == 4 || (p.len() > 1 && p.starts_with('0')) {
            return None;
        }
        parts[count] = p.parse().ok()?;
        count += 1;
    }
    Some((parts, tag))
}

pub fn compare_versions(a: &str, b: &str) -> Option<Ordering> {
    let (pa, ta) = parse(a)?;
    let (pb, tb) = parse(b)?;
    Some(pa.cmp(&pb).then_with(|| match (ta, tb) {
        (None, None) => Ordering::Equal,
        (None, Some(_)) => Ordering::Greater,
        (Some(_), None) => Ordering::Less,
        (Some(x), Some(y)) => x.cmp(y),
    }))
}
