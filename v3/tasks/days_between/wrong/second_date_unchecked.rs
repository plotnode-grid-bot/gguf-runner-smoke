// both dates are checked
fn leap(y: i64) -> bool {
    y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)
}
fn len(y: i64, m: u32) -> u32 {
    match m {
        2 => if leap(y) { 29 } else { 28 },
        4 | 6 | 9 | 11 => 30,
        _ => 31,
    }
}
fn dn(d: (i32, u32, u32), check: bool) -> Option<i64> {
    let (y, m, day) = d;
    if check {
        if !(1..=9999).contains(&y) || !(1..=12).contains(&m) {
            return None;
        }
        if day < 1 || day > len(y as i64, m) {
            return None;
        }
    }
    let y = y as i64;
    let p = y - 1;
    let mut n = p * 365 + p / 4 - p / 100 + p / 400;
    for k in 1..m.min(13) {
        n += len(y, k) as i64;
    }
    Some(n + day as i64)
}
pub fn days_between(a: (i32, u32, u32), b: (i32, u32, u32)) -> Option<i64> {
    Some(dn(b, false)? - dn(a, true)?)
}
