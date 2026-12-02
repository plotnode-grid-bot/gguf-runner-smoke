pub fn rle_decode(src: &str, max_chars: usize) -> Option<String> {
    let mut out = String::new();
    let mut used: usize = 0;
    let mut count: usize = 0;
    let mut has_count = false;
    for c in src.chars() {
        if c.is_ascii_digit() {
            if !has_count && c == '0' {
                return None;
            }
            has_count = true;
            // Saturating is enough: any saturated count is far above the limit.
            count = count.saturating_mul(10).saturating_add(c as usize - '0' as usize);
            continue;
        }
        let n = if has_count { count } else { 1 };
        if n > max_chars - used {
            return None;
        }
        used += n;
        for _ in 0..n {
            out.push(c);
        }
        count = 0;
        has_count = false;
    }
    if has_count {
        return None;
    }
    Some(out)
}
