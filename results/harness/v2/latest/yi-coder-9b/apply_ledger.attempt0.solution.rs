pub fn apply_ledger(start: u64, text: &str) -> Option<u64> {
    let mut current = start;
    for line in text.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let words: Vec<&str> = line.split_whitespace().collect();
        if words.len() != 3 || words[1] != "add" {
            return None;
        }
        let base = words[0].parse::<u64>().unwrap_or(std::u64::MAX);
        let amount = words[2].parse::<u64>().unwrap_or(std::u64::MAX);
        if base != current || amount == 0 || base == std::u64::MAX || amount == std::u64::MAX {
            return None;
        }
        if current.wrapping_add(amount) < current {
            return None;
        }
        current = current.wrapping_add(amount);
    }
    Some(current)
}
