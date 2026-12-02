// Breaks: a dash with no tag after it is invalid. This version treats 1.2- as 1.2 with no tag.
use std::cmp::Ordering;

fn parse(v: &str) -> Option<([u32; 4], Option<&str>)> {
    let (nums, tag) = match v.split_once('-') {
        Some((n, "")) => (n, None),
        Some((n, t)) if t.bytes().all(|b| b.is_ascii_lowercase()) => (n, Some(t)),
        Some(_) => return None,
        None => (v, None),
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
