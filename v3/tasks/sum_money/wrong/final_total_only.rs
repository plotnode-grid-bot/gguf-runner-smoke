// Breaks: every running total must fit. This version sums in i128 and only checks the final total.
fn cents(s: &str) -> Option<i64> {
    let (neg, body) = match s.strip_prefix('-') {
        Some(rest) => (true, rest),
        None => (false, s),
    };
    let (whole, frac) = body.split_once('.')?;
    let whole_ok = !whole.is_empty()
        && whole.bytes().all(|b| b.is_ascii_digit())
        && !(whole.len() > 1 && whole.starts_with('0'));
    if !whole_ok || frac.len() != 2 || !frac.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let magnitude = whole.parse::<i128>().ok()? * 100 + frac.parse::<i128>().ok()?;
    i64::try_from(if neg { -magnitude } else { magnitude }).ok()
}

pub fn sum_money(items: &[&str]) -> Option<String> {
    let mut total: i128 = 0;
    for item in items {
        total += cents(item)? as i128;
    }
    let total = i64::try_from(total).ok()?;
    let sign = if total < 0 { "-" } else { "" };
    let m = total.unsigned_abs();
    Some(format!("{sign}{}.{:02}", m / 100, m % 100))
}
