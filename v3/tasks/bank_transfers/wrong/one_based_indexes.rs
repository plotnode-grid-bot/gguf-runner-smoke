// Breaks: skipped indexes count from 0. This version counts from 1.
pub fn bank_transfers(balances: &[u64], transfers: &[(usize, usize, u64)]) -> (Vec<u64>, Vec<usize>) {
    let mut bal = balances.to_vec();
    let mut skipped = Vec::new();
    for (i, &(from, to, amount)) in transfers.iter().enumerate() {
        let valid = from < bal.len() && to < bal.len() && from != to;
        if !valid || amount > bal[from] || bal[to].checked_add(amount).is_none() {
            skipped.push(i + 1);
            continue;
        }
        bal[from] -= amount;
        bal[to] += amount;
    }
    (bal, skipped)
}
