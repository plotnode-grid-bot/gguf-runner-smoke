pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;
    for line in ledger.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let words: Vec<&str> = line.split_whitespace().collect();
        if words.len() != 3 || words[1] != "add" {
            return None;
        }
        let base = words[0].parse().unwrap_or(std::u64::MAX);
        let amount = words[2].parse().unwrap_or(std::u64::MAX);
        if base != current || amount > std::u64::MAX - current {
            return None;
        }
        current += amount;
    }
    Some(current)
}
