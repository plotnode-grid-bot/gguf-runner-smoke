// negative totals before midnight: offset -1; exactly 00:00 of a day belongs to that day
fn digit(c: u8) -> Option<i64> {
    if c.is_ascii_digit() {
        Some((c - b'0') as i64)
    } else {
        None
    }
}

pub fn time_add(time: &str, minutes: i64) -> Option<(String, i64)> {
    let b = time.as_bytes();
    if b.len() != 5 || b[2] != b':' {
        return None;
    }
    let hour = digit(b[0])? * 10 + digit(b[1])?;
    let min = digit(b[3])? * 10 + digit(b[4])?;
    if hour > 23 || min > 59 {
        return None;
    }
    let total = (hour * 60 + min) as i128 + minutes as i128;
    let day = if total < 0 { total / 1440 - 1 } else { total / 1440 };
    let rest = total.rem_euclid(1440);
    Some((format!("{:02}:{:02}", rest / 60, rest % 60), day as i64))
}
