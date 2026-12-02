// Breaks: no sign is allowed (this drops the digit check and trusts str::parse, which accepts +4).
pub fn parse_ipv4(s: &str) -> Option<u32> {
    let parts: Vec<&str> = s.split('.').collect();
    if parts.len() != 4 {
        return None;
    }
    let mut result: u32 = 0;
    for part in parts {
        if part.is_empty() {
            return None;
        }
        if part.len() > 1 && part.starts_with('0') && !part.starts_with("0") {
            return None;
        }
        if part.len() > 4 {
            return None;
        }
        let value: u32 = part.parse().ok()?;
        if value > 255 {
            return None;
        }
        result = result * 256 + value;
    }
    Some(result)
}
