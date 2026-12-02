// Breaks: an amount above the balance is skipped. This version moves what is left.
pub fn bank_transfers(balances: &[u64], transfers: &[(usize, usize, u64)]) -> (Vec<u64>, Vec<usize>) {
    let mut bal = balances.to_vec();
    let mut skipped = Vec::new();
    for (i, &(from, to, amount)) in transfers.iter().enumerate() {
        let valid = from < bal.len() && to < bal.len() && from != to;
        if !valid {
            skipped.push(i);
            continue;
        }
        let amount = amount.min(bal[from]).min(u64::MAX - bal[to]);
        bal[from] -= amount;
        bal[to] += amount;
    }
    (bal, skipped)
}
