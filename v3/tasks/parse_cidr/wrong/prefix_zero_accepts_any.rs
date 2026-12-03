// Breaks: prefix 0 only accepts 0.0.0.0.
fn num(t: &str, max_digits: usize) -> Option<u32> {
    let digits = !t.is_empty() && t.len() <= max_digits && t.bytes().all(|b| b.is_ascii_digit());
    if !digits || (t.len() > 1 && t.starts_with('0')) {
        return None;
    }
    t.parse().ok()
}

pub fn parse_cidr(s: &str) -> Option<(u32, u8)> {
    let (addr, len) = s.split_once('/')?;
    let len = num(len, 2)?;
    if len > 32 {
        return None;
    }
    let parts: Vec<&str> = addr.split('.').collect();
    if parts.len() != 4 {
        return None;
    }
    let mut ip: u32 = 0;
    for p in parts {
        let v = num(p, 3)?;
        if v > 255 {
            return None;
        }
        ip = (ip << 8) | v;
    }
    if len == 0 {
        return Some((ip, 0));
    }
    let host_bits = 32 - len;
    let host_mask = if host_bits == 32 { u32::MAX } else { (1u32 << host_bits) - 1 };
    if ip & host_mask != 0 {
        return None;
    }
    Some((ip, len as u8))
}
