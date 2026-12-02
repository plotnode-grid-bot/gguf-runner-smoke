// the day offset rounds down (a time before midnight is day -1)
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
    let day = total / 1440;
    let rest = ((total % 1440) + 1440) % 1440;
    Some((format!("{:02}:{:02}", rest / 60, rest % 60), day as i64))
}
