// the intermediate product can be bigger than an i64
pub fn interp_table(points: &[(i64, i64)], x: i64) -> Option<i64> {
    let (first, last) = (*points.first()?, *points.last()?);
    if points.windows(2).any(|w| w[0].0 >= w[1].0) {
        return None;
    }
    if x <= first.0 {
        return Some(first.1);
    }
    if x >= last.0 {
        return Some(last.1);
    }
    let i = points.iter().rposition(|p| p.0 <= x)?;
    let ((x0, y0), (x1, y1)) = (points[i], points[i + 1]);
    let num = (y1 - y0) * (x - x0);
    let den = x1 - x0;
    let delta = (2 * num as i128 + den as i128).div_euclid(2 * den as i128);
    Some((y0 as i128 + delta) as i64)
}
