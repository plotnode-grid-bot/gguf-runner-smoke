// Breaks: amounts out of range are invalid, not a crash. This version parses the whole part as i64 and multiplies by 100 unchecked, which panics.
fn cents(s: &str) -> Option<i64> {
    let (neg, body) = match s.strip_prefix('-') {
        Some(rest) => (true, rest),
        None => (false, s),
    };
    let (whole, frac) = body.split_once('.')?;
    let whole_ok = !whole.is_empty() && whole.bytes().all(|b| b.is_ascii_digit()) && !(whole.len() > 1 && whole.starts_with('0'));
    if !whole_ok || frac.len() != 2 || !frac.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let magnitude = whole.parse::<i64>().ok()? * 100 + frac.parse::<i64>().ok()?;
    Some(if neg { -magnitude } else { magnitude })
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
