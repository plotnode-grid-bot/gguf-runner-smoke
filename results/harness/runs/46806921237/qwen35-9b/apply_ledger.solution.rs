pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    let lines = text.split('\n');

    for line in lines {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }

        let fields: Vec<&str> = trimmed.split_whitespace().collect();
        if fields.len() != 3 {
            return None;
        }

        let base_str = fields[0];
        let action = fields[1];
        let amount_str = fields[2];

        if action != "add" {
            return None;
        }

        let base = parse_u64(base_str)?;
        let amount = parse_u64(amount_str)?;

        if base != current {
            return None;
        }

        let new_current = current.checked_add(amount)?;
        current = new_current;
    }

    Some(current)
}
fn parse_u64(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }

    if s == "0" {
        return Some(0);
    }

    if s.starts_with('0') {
        return None;
    }

    let mut chars = s.chars().peekable();
    let mut num: u64 = 0;

    while let Some(c) = chars.next() {
        if !c.is_ascii_digit() {
            return None;
        }
        let digit = c.to_digit(10)? as u64;
        num = num.checked_mul(10)?.checked_add(digit)?;
    }

    Some(num)
}
