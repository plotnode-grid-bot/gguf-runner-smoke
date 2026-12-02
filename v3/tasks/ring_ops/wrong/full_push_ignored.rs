// Breaks: a push into a full buffer drops the oldest value. This version keeps the old values and ignores the new one.
use std::collections::VecDeque;

pub fn ring_ops(capacity: usize, ops: &str) -> Result<(Vec<u8>, Vec<u8>), usize> {
    let mut buf: VecDeque<u8> = VecDeque::new();
    let mut out = Vec::new();
    for (i, c) in ops.chars().enumerate() {
        let push = match c {
            '0'..='9' => Some(c as u8 - b'0'),
            '*' => Some(*buf.back().ok_or(i)?),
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
            if buf.len() < capacity {
                buf.push_back(v);
            }
        }
    }
    Ok((out, buf.into_iter().collect()))
}
