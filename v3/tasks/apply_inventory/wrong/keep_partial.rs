// Breaks: if a step fails return None, with nothing kept. This version skips a failing step and carries on.
pub fn apply_inventory(stock: &[u32], ops: &[(usize, i32)]) -> Option<Vec<u32>> {
    let mut out: Vec<u32> = stock.to_vec();
    for &(item, change) in ops {
        let slot = out.get_mut(item)?;
        let next = i64::from(*slot) + i64::from(change);
        if let Ok(v) = u32::try_from(next) { *slot = v; }
    }
    Some(out)
}
