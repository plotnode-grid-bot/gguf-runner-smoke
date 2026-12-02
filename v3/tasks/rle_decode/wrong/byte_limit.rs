// Breaks: the limit counts characters, not bytes. This version compares the byte length with max_chars.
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
        if n > max_chars || out.len() + n * c.len_utf8() > max_chars {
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
