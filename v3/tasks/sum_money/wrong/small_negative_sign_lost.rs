// Breaks: a minus sign whenever the total is below zero. This version formats whole and cents separately, so -0.25 loses its sign.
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
    let mut total: i64 = 0;
    for item in items {
        total = total.checked_add(cents(item)?)?;
    }
    Some(format!("{}.{:02}", total / 100, (total % 100).unsigned_abs()))
}
