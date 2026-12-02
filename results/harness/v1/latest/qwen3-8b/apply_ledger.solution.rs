pub fn apply_ledger(start: u64, ledger: &str) -> Option<u64> {
    let lines: Vec<&str> = ledger.lines().filter(|line| !line.trim().is_empty()).collect();
    let mut current = start;
    
    for line in lines {
        let parts: Vec<&str> = line.trim().split_whitespace().collect();
        if parts.len() != 3 {
            return None;
        }
        
        let base_str = parts[0];
        let op = parts[1];
        let amount_str = parts[2];
        
        if op != "add" {
            return None;
        }
        
        if base_str.parse::<u64>().is_err() || amount_str.parse::<u64>().is_err() {
            return None;
        }
        
        let base = base_str.parse::<u64>().unwrap();
        let amount = amount_str.parse::<u64>().unwrap();
        
        if base != current {
            return None;
        }
        
        if current.checked_add(amount).is_none() {
            return None;
        }
        
        current += amount;
    }
    
    Some(current)
}
