// Nearly right. Breaks only on digits from other scripts such as ² or ٣: it treats every numeric character as part of a count.
pub fn rle_decode(src: &str, max_chars: usize) -> Option<String> {
    let mut out = String::new();
    let mut used: usize = 0;
    let mut count: usize = 0;
    let mut has = false;
    for c in src.chars() {
        if c.is_numeric() {
            let d = c.to_digit(10)? as usize;
            if !has && d == 0 {
                return None;
            }
            has = true;
            count = count.saturating_mul(10).saturating_add(d);
            continue;
        }
        let n = if has { count } else { 1 };
        if n > max_chars - used {
            return None;
        }
        used += n;
        for _ in 0..n {
            out.push(c);
        }
        count = 0;
        has = false;
    }
    if has {
        return None;
    }
    Some(out)
}
