// Breaks: counts reach u32::MAX. This version loops down from the stock and multiplies in u32, which overflows or runs too long.
pub fn vending_change(amount: u32, stock: (u32, u32, u32, u32)) -> Option<(u32, u32, u32, u32)> {
    // best = (coins, c25, c12, c5, c1); smaller coins wins, then larger c25, c12, c5.
    let mut best: Option<(u32, u32, u32, u32, u32)> = None;
    for c25 in (0..=stock.3).rev() {
        if c25 * 25 > amount {
            continue;
        }
        let r25 = amount - c25 * 25;
        for c12 in 0..=stock.2.min(r25 / 12) {
            let r12 = r25 - c12 * 12;
            for c5 in 0..=stock.1.min(r12 / 5) {
                let c1 = r12 - c5 * 5;
                if c1 > stock.0 {
                    continue;
                }
                let total = c1 + c5 + c12 + c25;
                let better = match best {
                    None => true,
                    Some((t, a, b, c, _)) => total < t || (total == t && (c25, c12, c5) > (a, b, c)),
                };
                if better {
                    best = Some((total, c25, c12, c5, c1));
                }
            }
        }
    }
    best.map(|(_, c25, c12, c5, c1)| (c1, c5, c12, c25))
}
