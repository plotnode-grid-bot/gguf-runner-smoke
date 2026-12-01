pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let mut current = start;
    for line in ledger.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let words: Vec<&str> = line.split_whitespace().collect();
        if words.len() != 3 || words[1] != "add" || !words[0].parse::<u64>().ok().map(|n| n == current).unwrap_or(false) || !words[2].parse::<u64>().ok().map(|n| {
            if u64::MAX - current < n {
                return None;
            } else {
                current += n;
                true
            }
        }).unwrap_or(false) {
            return None;
        }
    }
    Some(current)
}
