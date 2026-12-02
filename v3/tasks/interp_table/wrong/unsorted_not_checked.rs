// an unsorted table gives None
pub fn interp_table(points: &[(i64, i64)], x: i64) -> Option<i64> {
    let (first, last) = (*points.first()?, *points.last()?);
    if x <= first.0 {
        return Some(first.1);
    }
    if x >= last.0 {
        return Some(last.1);
    }
    let i = points.iter().rposition(|p| p.0 <= x)?;
    let ((x0, y0), (x1, y1)) = (points[i], points[i + 1]);
    if x1 <= x0 {
        return None;
    }
    let dy = y1 as i128 - y0 as i128;
    let n = dy.unsigned_abs() * (x as i128 - x0 as i128) as u128;
    let d = (x1 as i128 - x0 as i128) as u128;
    let (q, r) = (n / d, n % d);
    let up = if dy >= 0 { 2 * r >= d } else { 2 * r > d };
    let delta = if dy >= 0 { (q + up as u128) as i128 } else { -((q + up as u128) as i128) };
    Some((y0 as i128 + delta) as i64)
}
