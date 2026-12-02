// Breaks: a missing part counts as 0. This version compares the part lists as they are, so 1.2 is older than 1.2.0.
use std::cmp::Ordering;

fn parse(v: &str) -> Option<(Vec<u32>, Option<&str>)> {
    let (nums, tag) = match v.split_once('-') {
        Some((n, t)) if !t.is_empty() && t.bytes().all(|b| b.is_ascii_lowercase()) => (n, Some(t)),
        Some(_) => return None,
        None => (v, None),
    };
    let mut parts = Vec::new();
    for p in nums.split('.') {
        if p.is_empty() || p.len() > 5 || !p.bytes().all(|b| b.is_ascii_digit()) || (p.len() > 1 && p.starts_with('0')) {
            return None;
        }
        let n: u32 = p.parse().ok()?;
        if n > 65535 {
            return None;
        }
        parts.push(n);
    }
    if parts.len() > 4 {
        return None;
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
