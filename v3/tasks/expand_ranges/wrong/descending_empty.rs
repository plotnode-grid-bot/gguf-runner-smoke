// Breaks: N greater than M swaps the two; it does not name nothing.
fn num(t: &str) -> Option<u32> {
    if t.is_empty() || !t.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    t.parse().ok()
}

pub fn expand_ranges(s: &str, max_len: usize) -> Option<Vec<u32>> {
    if s.is_empty() {
        return Some(Vec::new());
    }
    let mut spans: Vec<(u32, u32)> = Vec::new();
    for item in s.split(',') {
        let item = item.trim_matches(' ');
        let (a, b) = match item.split_once('-') {
            Some((x, y)) => (num(x)?, num(y)?),
            None => {
                let n = num(item)?;
                (n, n)
            }
        };
        if a > b {
            continue;
        }
        spans.push((a, b));
    }
    let mut out: Vec<u32> = Vec::new();
    for (lo, hi) in spans {
        if (hi - lo) as u64 + 1 > max_len as u64 {
            return None;
        }
        out.extend(lo..=hi);
        out.sort_unstable();
        out.dedup();
        if out.len() > max_len {
            return None;
        }
    }
    Some(out)
}
