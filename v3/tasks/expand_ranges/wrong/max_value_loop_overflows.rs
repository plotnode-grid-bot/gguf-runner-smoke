// Breaks: a range ending at 4294967295 must work.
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
        spans.push((a.min(b), a.max(b)));
    }
    let mut out: Vec<u32> = Vec::new();
    for (lo, hi) in spans {
        if (hi - lo) as u64 + 1 > max_len as u64 {
            return None;
        }
        let mut x = lo;
        while x <= hi {
            out.push(x);
            x += 1;
        }
        out.sort_unstable();
        out.dedup();
        if out.len() > max_len {
            return None;
        }
    }
    Some(out)
}
