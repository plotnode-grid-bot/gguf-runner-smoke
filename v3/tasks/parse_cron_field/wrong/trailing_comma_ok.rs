// Breaks: an empty item is invalid.
fn num(t: &str) -> Option<u32> {
    if t.is_empty() || !t.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    t.parse().ok()
}

pub fn parse_cron_field(field: &str, min: u32, max: u32) -> Option<Vec<u32>> {
    let mut out: Vec<u32> = Vec::new();
    for item in field.split(',') {
        if item.is_empty() && !field.is_empty() {
            continue;
        }
        let (base, step) = match item.split_once('/') {
            Some((b, s)) => (b, Some(num(s)?)),
            None => (item, None),
        };
        if step == Some(0) {
            return None;
        }
        let (lo, hi) = if base == "*" {
            (min, max)
        } else if let Some((a, b)) = base.split_once('-') {
            let (a, b) = (num(a)?, num(b)?);
            if a > b {
                return None;
            }
            (a, b)
        } else {
            let n = num(base)?;
            (n, if step.is_some() { max } else { n })
        };
        if lo < min || hi > max || lo > hi {
            return None;
        }
        let step = step.unwrap_or(1);
        let mut x = lo;
        loop {
            out.push(x);
            match x.checked_add(step) {
                Some(n) if n <= hi => x = n,
                _ => break,
            }
        }
    }
    out.sort_unstable();
    out.dedup();
    Some(out)
}
