// Breaks: parts compare as numbers. This version compares them as strings, so 10 sorts before 9.
use std::cmp::Ordering;

fn parse(v: &str) -> Option<(Vec<String>, Option<String>)> {
    let (nums, tag) = match v.split_once('-') {
        Some((n, t)) if !t.is_empty() && t.bytes().all(|b| b.is_ascii_lowercase()) => (n, Some(t.to_string())),
        Some(_) => return None,
        None => (v, None),
    };
    let mut parts: Vec<String> = Vec::new();
    for p in nums.split('.') {
        if p.is_empty() || !p.bytes().all(|b| b.is_ascii_digit()) || (p.len() > 1 && p.starts_with('0')) || p.len() > 5 || p.parse::<u32>().ok()? > 65535 {
            return None;
        }
        parts.push(p.to_string());
    }
    if parts.len() > 4 {
        return None;
    }
    while parts.len() < 4 {
        parts.push("0".to_string());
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
        (Some(x), Some(y)) => x.cmp(&y),
    }))
}
