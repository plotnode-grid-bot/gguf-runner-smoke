fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;

    for line in ledger.split('\n') {
        let trimmed_line = line.trim();
        if trimmed_line.is_empty() {
            continue;
        }

        let parts: Vec<&str> = trimmed_line.split_whitespace().collect();
        if parts.len() != 3 {
            return None;
        }

        let base = parts[0].parse::<u64>();
        let operation = parts[1];
        let amount = parts[2].parse::<u64>();

        if operation != "add" || base.is_err() || amount.is_err() {
            return None;
        }

        let base = base.unwrap();
        let amount = amount.unwrap();

        if base != current {
            continue;
        }

        if let Some(new_current) = current.checked_add(amount) {
            current = new_current;
        } else {
            return None;
        }
    }

    Some(current)
}
