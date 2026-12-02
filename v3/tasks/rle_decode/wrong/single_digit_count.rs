// Breaks: a count is a run of one or more digits. This version reads one digit as the count and the next character, even a digit, as the repeated character.
pub fn rle_decode(src: &str, max_chars: usize) -> Option<String> {
    let mut out = String::new();
    let mut used = 0usize;
    let mut chars = src.chars();
    while let Some(c) = chars.next() {
        let (n, ch) = if let Some(d) = c.to_digit(10) {
            if d == 0 {
                return None;
            }
            (d as usize, chars.next()?)
        } else {
            (1, c)
        };
        if used + n > max_chars {
            return None;
        }
        used += n;
        for _ in 0..n {
            out.push(ch);
        }
    }
    Some(out)
}
