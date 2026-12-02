pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;
    let lines: Vec<&str> = ledger.lines().collect();

    for (i, line) in lines.iter().enumerate() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }

        let fields: Vec<&str> = trimmed.split_whitespace().collect();
        if fields.len() != 3 {
            return None;
        }

        let (base_str, word, amount_str) = &fields[0..3];
        if word != "add" {
            return None;
        }

        let base = match u64::from_str_radix(base_str, 10) {
            Ok(n) => n,
            Err(_) => return None,
        };

        let amount = match u64::from_str_radix(amount_str, 10) {
            Ok(n) => n,
            Err(_) => return None,
        };

        // Check for leading zeros: if length > 1 and starts with '0', it's invalid.
        // Note: "0" is valid.
        if base_str.len() > 1 && base_str.starts_with('0') {
            return None;
        }
        if amount_str.len() > 1 && amount_str.starts_with('0') {
            return None;
        }

        // Check if base matches current
        if base != current {
            return None;
        }

        // Check for overflow before applying
        if current.checked_add(amount).is_none() {
            return None;
        }

        current = current.checked_add(amount).unwrap();
    }

    Some(current)
}
