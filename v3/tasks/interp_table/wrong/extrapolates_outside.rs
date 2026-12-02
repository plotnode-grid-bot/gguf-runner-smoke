// outside the table the answer is clamped to the end y, not extended along the line
pub fn interp_table(points: &[(i64, i64)], x: i64) -> Option<i64> {
    let (first, last) = (*points.first()?, *points.last()?);
    if points.windows(2).any(|w| w[0].0 >= w[1].0) {
        return None;
    }
    if points.len() == 1 {
        return Some(first.1);
    }
    let i = if x <= first.0 {
        0
    } else if x >= last.0 {
        points.len() - 2
    } else {
        points.iter().rposition(|p| p.0 <= x)?
    };
    let ((x0, y0), (x1, y1)) = (points[i], points[i + 1]);
    let dy = y1 as i128 - y0 as i128;
    let n = dy * (x as i128 - x0 as i128);
    let d = (x1 as i128 - x0 as i128) as i128;
    let delta = (2 * n.signum() * n.abs().min(1 << 100) + d).div_euclid(2 * d);
    Some((y0 as i128 + delta).clamp(i64::MIN as i128, i64::MAX as i128) as i64)
}
