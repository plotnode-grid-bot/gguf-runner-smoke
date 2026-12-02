// Breaks: a single row or a single column is a valid grid. This version returns None when rows or cols is 1 and the other is larger than 1.
pub fn spiral_order(grid: &[i32], rows: usize, cols: usize) -> Option<Vec<i32>> {
    let total = rows.checked_mul(cols)?;
    if rows == 0 || cols == 0 || total != grid.len() {
        return None;
    }
    if (rows == 1) != (cols == 1) {
        return None;
    }
    let mut seen = vec![false; total];
    let mut out = Vec::with_capacity(total);
    // Directions in clockwise order, starting with up.
    let dirs: [(i64, i64); 4] = [(-1, 0), (0, 1), (1, 0), (0, -1)];
    let (mut r, mut c) = (rows as i64 - 1, 0i64);
    let mut d = 0;
    for _ in 0..total {
        seen[r as usize * cols + c as usize] = true;
        out.push(grid[r as usize * cols + c as usize]);
        let free = |r: i64, c: i64| {
            r >= 0 && c >= 0 && (r as usize) < rows && (c as usize) < cols && !seen[r as usize * cols + c as usize]
        };
        if !free(r + dirs[d].0, c + dirs[d].1) {
            d = (d + 1) % 4;
        }
        r += dirs[d].0;
        c += dirs[d].1;
    }
    Some(out)
}
