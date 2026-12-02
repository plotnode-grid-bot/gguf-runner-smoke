// Breaks: hex digits may be upper or lower case (this accepts lowercase only).
fn hex_value(digits: &[u8]) -> Option<u32> {
    let mut value = 0u32;
    for &d in digits {
        if d.is_ascii_uppercase() {
            return None;
        }
        value = value * 16 + (d as char).to_digit(16)?;
    }
    Some(value)
}

pub fn hex_dump_line(line: &str) -> Option<(u32, Vec<u8>)> {
    let b = line.as_bytes();
    if b.len() < 5 || b[4] != b':' {
        return None;
    }
    let offset = hex_value(&b[..4])?;
    let rest = &b[5..];
    if rest.len() % 3 != 0 {
        return None;
    }
    let count = rest.len() / 3;
    if count == 0 || count > 16 || offset as usize + count > 0x10000 {
        return None;
    }
    let mut bytes = Vec::new();
    for chunk in rest.chunks(3) {
        if chunk[0] != b' ' {
            return None;
        }
        bytes.push(hex_value(&chunk[1..])? as u8);
    }
    Some((offset, bytes))
}
