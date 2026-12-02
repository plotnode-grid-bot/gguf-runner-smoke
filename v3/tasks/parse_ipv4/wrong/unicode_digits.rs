// Breaks: only ASCII digits 0 to 9 are digits (this accepts any Unicode numeric character and counts it as the digit's value).
pub fn parse_ipv4(s: &str) -> Option<u32> {
    let parts: Vec<&str> = s.split('.').collect();
    if parts.len() != 4 {
        return None;
    }
    let mut result: u32 = 0;
    for part in parts {
        if part.is_empty() || !part.bytes().all(|b| b.is_ascii_digit() || b >= 0x80) {
            return None;
        }
        if part.len() > 1 && part.starts_with('0') {
            return None;
        }
        if part.len() > 3 {
            return None;
        }
        let value: u32 = part.chars().fold(0u32, |a, c| a.saturating_mul(10).saturating_add(c.to_digit(10).unwrap_or(0)));
        if value > 255 {
            return None;
        }
        result = result * 256 + value;
    }
    Some(result)
}
