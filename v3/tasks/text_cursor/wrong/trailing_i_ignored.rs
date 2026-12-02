// Breaks: an I at the end of cmds gives None. This version ignores it.
pub fn text_cursor(text: &str, cmds: &str) -> Option<(String, usize)> {
    if !text.is_ascii() || !cmds.is_ascii() || text.len() > 16 {
        return None;
    }
    let mut buf: Vec<u8> = text.bytes().collect();
    let mut cur = buf.len();
    let mut it = cmds.bytes();
    while let Some(c) = it.next() {
        match c {
            b'L' => cur = cur.saturating_sub(1),
            b'R' => {
                if cur < buf.len() {
                    cur += 1;
                }
            }
            b'H' => cur = 0,
            b'E' => cur = buf.len(),
            b'B' => {
                if cur > 0 {
                    buf.remove(cur - 1);
                    cur -= 1;
                }
            }
            b'D' => {
                if cur < buf.len() {
                    buf.remove(cur);
                }
            }
            b'I' => {
                let ch = match it.next() {
                    Some(ch) => ch,
                    None => break,
                };
                if !(32..=126).contains(&ch) {
                    return None;
                }
                if buf.len() < 16 {
                    buf.insert(cur, ch);
                    cur += 1;
                }
            }
            _ => return None,
        }
    }
    Some((String::from_utf8(buf).ok()?, cur))
}
