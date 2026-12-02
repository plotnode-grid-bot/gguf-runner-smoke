// Breaks: every cell is output once. This version walks layer by layer and repeats cells when the last layer is one row or one column.
pub fn spiral_order(grid: &[i32], rows: usize, cols: usize) -> Option<Vec<i32>> {
    let total = rows.checked_mul(cols)?;
    if rows == 0 || cols == 0 || total != grid.len() {
        return None;
    }
    let at = |r: usize, c: usize| grid[r * cols + c];
    let mut out = Vec::new();
    let (mut top, mut bottom, mut left, mut right) = (0usize, rows - 1, 0usize, cols - 1);
    while top <= bottom && left <= right {
        for r in (top..=bottom).rev() {
            out.push(at(r, left));
        }
        for c in left + 1..=right {
            out.push(at(top, c));
        }
        for r in top + 1..=bottom {
            out.push(at(r, right));
        }
        for c in (left..right).rev() {
            out.push(at(bottom, c));
        }
        if right == 0 || bottom == 0 {
            break;
        }
        left += 1;
        top += 1;
        right -= 1;
        bottom -= 1;
    }
    out.truncate(total.max(out.len()));
    Some(out)
}
