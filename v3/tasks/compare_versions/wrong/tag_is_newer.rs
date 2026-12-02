// Breaks: a version without a tag is newer than the same numbers with a tag. This version ranks the tagged one higher.
use std::cmp::Ordering;

fn parse(v: &str) -> Option<([u32; 4], Option<&str>)> {
    let (nums, tag) = match v.split_once('-') {
        Some((n, t)) if !t.is_empty() && t.bytes().all(|b| b.is_ascii_lowercase()) => (n, Some(t)),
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
    Some(pa.cmp(&pb).then_with(|| ta.cmp(&tb)))
}
