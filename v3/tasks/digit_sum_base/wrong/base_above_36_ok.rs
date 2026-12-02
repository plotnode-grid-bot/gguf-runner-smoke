// a base above 36 gives None
pub fn digit_sum_base(n: u64, base: u32) -> Option<(u32, u32)> {
    if base < 2 {
        return None;
    }
    let base = base as u64;
    let mut current = n;
    let mut steps = 0u32;
    while current >= base {
        let mut sum = 0u64;
        let mut rest = current;
        while rest > 0 {
            sum += rest % base;
            rest /= base;
        }
        current = sum;
        steps += 1;
    }
    Some((current as u32, steps))
}
