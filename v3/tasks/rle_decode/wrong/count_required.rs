// Breaks: a group without a count has a count of 1. This version requires a count before every character.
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
            count = count.saturating_mul(10).saturating_add(c as usize - '0' as usize);
            continue;
        }
        if !has {
            return None;
        }
        if count > max_chars - used {
            return None;
        }
        used += count;
        for _ in 0..count {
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
