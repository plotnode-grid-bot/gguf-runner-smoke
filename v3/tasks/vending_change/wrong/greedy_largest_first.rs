// Breaks: the fewest coins win. This version takes the biggest coin first and gives up if the rest cannot be paid.
pub fn vending_change(amount: u32, stock: (u32, u32, u32, u32)) -> Option<(u32, u32, u32, u32)> {
    let mut left = amount;
    let c25 = (left / 25).min(stock.3);
    left -= c25 * 25;
    let c12 = (left / 12).min(stock.2);
    left -= c12 * 12;
    let c5 = (left / 5).min(stock.1);
    left -= c5 * 5;
    if left > stock.0 {
        return None;
    }
    Some((left, c5, c12, c25))
}
