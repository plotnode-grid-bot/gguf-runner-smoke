// Breaks: each kind has its own maximum. This version reports the largest of the three for every kind.
pub fn bracket_depths(s: &str) -> Option<(u32, u32, u32)> {
    let mut stack: Vec<u8> = Vec::new();
    let mut now = [0u32; 3];
    let mut best = [0u32; 3];
    for b in s.bytes() {
        let kind = match b {
            b'(' | b')' => 0,
            b'[' | b']' => 1,
            b'{' | b'}' => 2,
            _ => return None,
        };
        if matches!(b, b'(' | b'[' | b'{') {
            stack.push(b);
            now[kind] += 1;
            best[kind] = best[kind].max(now[kind]);
        } else {
            let open = stack.pop()?;
            let want = match b {
                b')' => b'(',
                b']' => b'[',
                _ => b'{',
            };
            if open != want {
                return None;
            }
            now[kind] -= 1;
        }
    }
    if stack.is_empty() {
        {
            let m = best[0].max(best[1]).max(best[2]);
            Some((m, m, m))
        }
    } else {
        None
    }
}
