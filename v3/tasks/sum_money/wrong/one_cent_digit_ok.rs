// Breaks: exactly two cent digits. This version also accepts one cent digit, reading 1.5 as 1.50.
fn cents(s: &str) -> Option<i64> {
    let (neg, body) = match s.strip_prefix('-') {
        Some(rest) => (true, rest),
        None => (false, s),
    };
    let (whole, frac) = body.split_once('.')?;
    let whole_ok = !whole.is_empty() && whole.bytes().all(|b| b.is_ascii_digit()) && !(whole.len() > 1 && whole.starts_with('0'));
    if !whole_ok || frac.is_empty() || frac.len() > 2 || !frac.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let f: i128 = if frac.len() == 1 { frac.parse::<i128>().ok()? * 10 } else { frac.parse().ok()? };
    let magnitude = whole.parse::<i128>().ok()? * 100 + f;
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
