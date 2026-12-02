// Breaks: * follows the same full-buffer rule as a digit. This version always appends the copy, so the buffer can grow past capacity.
use std::collections::VecDeque;

pub fn ring_ops(capacity: usize, ops: &str) -> Result<(Vec<u8>, Vec<u8>), usize> {
    let mut buf: VecDeque<u8> = VecDeque::new();
    let mut out = Vec::new();
    for (i, c) in ops.chars().enumerate() {
        match c {
            '0'..='9' => {
                if capacity == 0 {
                    return Err(i);
                }
                if buf.len() >= capacity {
                    buf.pop_front();
                }
                buf.push_back(c as u8 - b'0');
            }
            '*' => {
                let v = *buf.back().ok_or(i)?;
                buf.push_back(v);
            }
            '<' => out.push(buf.pop_front().ok_or(i)?),
            '>' => {
                buf.pop_back().ok_or(i)?;
            }
            ' ' | '\u{b7}' => {}
            _ => return Err(i),
        }
    }
    Ok((out, buf.into_iter().collect()))
}
