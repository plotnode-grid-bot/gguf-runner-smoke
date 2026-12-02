// the input must be exactly HH:MM, 5 bytes, both fields two digits
pub fn time_add(time: &str, minutes: i64) -> Option<(String, i64)> {
    let (h, m) = time.split_once(':')?;
    let hour: i64 = h.parse().ok()?;
    let min: i64 = m.parse().ok()?;
    if hour > 23 || min > 59 {
        return None;
    }
    let total = (hour * 60 + min) as i128 + minutes as i128;
    let day = total.div_euclid(1440);
    let rest = total.rem_euclid(1440);
    Some((format!("{:02}:{:02}", rest / 60, rest % 60), day as i64))
}
