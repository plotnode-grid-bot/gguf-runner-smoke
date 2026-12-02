// Breaks: huge counts must give None without overflowing. This version builds the count with plain * and +, which panics past usize::MAX.
pub fn rle_decode(src: &str, max_chars: usize) -> Option<String> {
    let mut out = String::new();
    let mut used: usize = 0;
    let mut count: usize = 0;
    let mut has = false;
    for c in src.chars() {
        if c.is_ascii_digit() {
            if !has && c == '0' {
                return None;
            }
            has = true;
            count = count * 10 + (c as usize - '0' as usize);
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
