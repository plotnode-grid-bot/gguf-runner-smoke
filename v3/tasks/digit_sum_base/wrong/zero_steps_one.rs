// a number already below the base needs no step
pub fn digit_sum_base(n: u64, base: u32) -> Option<(u32, u32)> {
    if !(2..=36).contains(&base) {
        return None;
    }
    let base = base as u64;
    let mut current = n;
    let mut steps = 0u32;
    loop {
        let mut sum = 0u64;
        let mut rest = current;
        while rest > 0 {
            sum += rest % base;
            rest /= base;
        }
        current = sum;
        steps += 1;
        if current < base {
            break;
        }
    }
    Some((current as u32, steps))
}
