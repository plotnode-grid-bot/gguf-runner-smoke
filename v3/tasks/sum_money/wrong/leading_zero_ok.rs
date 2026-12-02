// Breaks: no leading zero in the whole part. This version accepts 01.00.
fn cents(s: &str) -> Option<i64> {
    let (neg, body) = match s.strip_prefix('-') {
        Some(rest) => (true, rest),
        None => (false, s),
    };
    let (whole, frac) = body.split_once('.')?;
    if whole.is_empty() || whole.len() > 30 || !whole.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    if frac.len() != 2 || !frac.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let magnitude = whole.parse::<i128>().ok()? * 100 + frac.parse::<i128>().ok()?;
    i64::try_from(if neg { -magnitude } else { magnitude }).ok()
}

pub fn sum_money(items: &[&str]) -> Option<String> {
    let mut total: i64 = 0;
    for item in items {
        total = total.checked_add(cents(item)?)?;
    }
    let sign = if total < 0 { "-" } else { "" };
    let m = total.unsigned_abs();
    Some(format!("{sign}{}.{:02}", m / 100, m % 100))
}
