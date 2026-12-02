// Breaks: an amount of 0 is allowed. This version treats a zero amount as malformed (seen in a stored model answer).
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
        for w in [words[0], words[2]] {
            if !w.bytes().all(|b| b.is_ascii_digit()) || (w.len() > 1 && w.starts_with('0')) {
                return None;
            }
        }
        let base = words[0].parse::<u64>().ok()?;
        let amount = words[2].parse::<u64>().ok()?;
        if base != current || amount == 0 {
            return None;
        }
        current = current.checked_add(amount)?;
    }
    Some(current)
}
