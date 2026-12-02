// Breaks: a transfer from an account to itself is skipped. This version applies it, which changes nothing, and does not report it.
pub fn bank_transfers(balances: &[u64], transfers: &[(usize, usize, u64)]) -> (Vec<u64>, Vec<usize>) {
    let mut bal = balances.to_vec();
    let mut skipped = Vec::new();
    for (i, &(from, to, amount)) in transfers.iter().enumerate() {
        let valid = from < bal.len() && to < bal.len();
        if !valid || amount > bal[from] || bal[to].checked_add(amount).is_none() {
            skipped.push(i);
            continue;
        }
        if from != to {
            bal[from] -= amount;
            bal[to] += amount;
        }
    }
    (bal, skipped)
}
