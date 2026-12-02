// Breaks: no floating point. This version sums f64 values, which loses cents on large amounts.
pub fn sum_money(items: &[&str]) -> Option<String> {
    let mut total = 0.0f64;
    for s in items {
        let body = s.strip_prefix('-').unwrap_or(s);
        let (whole, frac) = body.split_once('.')?;
        if whole.is_empty() || !whole.bytes().all(|b| b.is_ascii_digit()) || (whole.len() > 1 && whole.starts_with('0')) {
            return None;
        }
        if frac.len() != 2 || !frac.bytes().all(|b| b.is_ascii_digit()) {
            return None;
        }
        let v: f64 = s.parse().ok()?;
        if v.abs() > 92233720368547758.07 {
            return None;
        }
        total += v;
        if total.abs() > 92233720368547758.07 {
            return None;
        }
    }
    let r = format!("{:.2}", total);
    Some(if r == "-0.00" { "0.00".to_string() } else { r })
}
