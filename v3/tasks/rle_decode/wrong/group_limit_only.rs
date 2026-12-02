// Breaks: the limit applies to the whole decoded text. This version only checks each group on its own.
pub fn rle_decode(src: &str, max_chars: usize) -> Option<String> {
    let mut out = String::new();
    let mut count: usize = 0;
    let mut has = false;
    for c in src.chars() {
        if c.is_ascii_digit() {
            if !has && c == '0' {
                return None;
            }
            has = true;
            count = count.saturating_mul(10).saturating_add(c as usize - '0' as usize);
            continue;
        }
        let n = if has { count } else { 1 };
        if n > max_chars {
            return None;
        }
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
