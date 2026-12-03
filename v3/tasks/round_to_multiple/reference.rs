pub fn round_to_multiple(x: i64, step: i64) -> Option<i64> {
    if step <= 0 {
        return None;
    }
    let (x, s) = (x as i128, step as i128);
    let down = x.div_euclid(s) * s; // the multiple at or below x
    let rem = x - down; // 0 <= rem < s
    let up = down + s;
    let chosen = if rem * 2 < s {
        down
    } else if rem * 2 > s {
        up
    } else if x > 0 {
        up
    } else {
        down
    };
    i64::try_from(chosen).ok()
}
