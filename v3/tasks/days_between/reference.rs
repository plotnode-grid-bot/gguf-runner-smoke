fn is_leap(y: i64) -> bool {
    y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)
}

fn month_len(y: i64, m: u32) -> u32 {
    match m {
        2 => if is_leap(y) { 29 } else { 28 },
        4 | 6 | 9 | 11 => 30,
        _ => 31,
    }
}

// Day number, counting 1 January of year 1 as day 1. None when invalid.
fn day_number(date: (i32, u32, u32)) -> Option<i64> {
    let (y, m, d) = date;
    if !(1..=9999).contains(&y) || !(1..=12).contains(&m) {
        return None;
    }
    let y = y as i64;
    if d < 1 || d > month_len(y, m) {
        return None;
    }
    let before = y - 1;
    let mut n = before * 365 + before / 4 - before / 100 + before / 400;
    for earlier in 1..m {
        n += month_len(y, earlier) as i64;
    }
    Some(n + d as i64)
}

pub fn days_between(a: (i32, u32, u32), b: (i32, u32, u32)) -> Option<i64> {
    let x = day_number(a)?;
    let y = day_number(b)?;
    Some(y - x)
}
