// Breaks: a trailing number with no unit is invalid (this reads it as seconds).
pub fn parse_duration(s: &str) -> Option<u64> {
    let b = s.as_bytes();
    let mut i = 0;
    let mut last_rank = 0;
    let mut total: u64 = 0;
    if b.is_empty() {
        return None;
    }
    while i < b.len() {
        let start = i;
        while i < b.len() && b[i].is_ascii_digit() {
            i += 1;
        }
        let digits = &s[start..i];
        if digits.is_empty() || (digits.len() > 1 && digits.starts_with('0')) {
            return None;
        }
        if i >= b.len() {
            total = total.checked_add(digits.parse::<u64>().ok()?)?;
            break;
        }
        let (rank, per) = match b[i] {
            b'h' => (1, 3600u64),
            b'm' => (2, 60),
            b's' => (3, 1),
            _ => return None,
        };
        if rank <= last_rank {
            return None;
        }
        last_rank = rank;
        i += 1;
        let n: u64 = digits.parse().ok()?;
        total = total.checked_add(n.checked_mul(per)?)?;
    }
    Some(total)
}
