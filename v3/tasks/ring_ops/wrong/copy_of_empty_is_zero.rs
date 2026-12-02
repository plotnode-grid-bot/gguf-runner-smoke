// Nearly right. Breaks only * on an empty buffer: that must be an error, but this pushes 0.
use std::collections::VecDeque;

pub fn ring_ops(capacity: usize, ops: &str) -> Result<(Vec<u8>, Vec<u8>), usize> {
    let mut buf: VecDeque<u8> = VecDeque::new();
    let mut out = Vec::new();
    for (i, c) in ops.chars().enumerate() {
        let push = match c {
            '0'..='9' => Some(c as u8 - b'0'),
            '*' => Some(buf.back().copied().unwrap_or(0)),
            '<' => {
                out.push(buf.pop_front().ok_or(i)?);
                None
            }
            '>' => {
                buf.pop_back().ok_or(i)?;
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
                buf.pop_front();
            }
            buf.push_back(v);
        }
    }
    Ok((out, buf.into_iter().collect()))
}
