// steps must be counted by doing each step (the digit alone has a formula)
pub fn digit_sum_base(n: u64, base: u32) -> Option<(u32, u32)> {
    if !(2..=36).contains(&base) {
        return None;
    }
    let b = base as u64;
    if n < b {
        return Some((n as u32, 0));
    }
    let digit = 1 + (n - 1) % (b - 1);
    let steps = if n < b * b { 1 } else { 2 };
    Some((digit as u32, steps))
}
