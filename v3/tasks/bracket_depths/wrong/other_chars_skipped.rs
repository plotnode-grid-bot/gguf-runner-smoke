// Breaks: any character other than the six brackets gives None. This version skips them.
pub fn bracket_depths(s: &str) -> Option<(u32, u32, u32)> {
    let mut stack: Vec<u8> = Vec::new();
    let mut now = [0u32; 3];
    let mut best = [0u32; 3];
    for b in s.bytes() {
        let kind = match b {
            b'(' | b')' => 0,
            b'[' | b']' => 1,
            b'{' | b'}' => 2,
            _ => continue,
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
        Some((best[0], best[1], best[2]))
    } else {
        None
    }
}
