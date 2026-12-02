// Breaks: < removes the oldest value. This version pops the newest, like a stack.
pub fn ring_ops(capacity: usize, ops: &str) -> Result<(Vec<u8>, Vec<u8>), usize> {
    let mut buf: Vec<u8> = Vec::new();
    let mut out = Vec::new();
    for (i, c) in ops.chars().enumerate() {
        let push = match c {
            '0'..='9' => Some(c as u8 - b'0'),
            '*' => Some(*buf.last().ok_or(i)?),
            '<' => {
                out.push(buf.pop().ok_or(i)?);
                None
            }
            '>' => {
                buf.pop().ok_or(i)?;
                None
            }
            ' ' | '\u{b7}' => None,
            _ => return Err(i),
        };
        if let Some(v) = push {
            if capacity == 0 {
                return Err(i);
            }
            if buf.len() == capacity {
                buf.remove(0);
            }
            buf.push(v);
        }
    }
    Ok((out, buf))
}
