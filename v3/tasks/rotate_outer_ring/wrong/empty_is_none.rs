// Breaks: an empty grid gives Some of an empty vector. This version gives None.
pub fn rotate_outer_ring(grid: &[u8], rows: usize, cols: usize, k: usize) -> Option<Vec<u8>> {
    if rows.checked_mul(cols)? != grid.len() {
        return None;
    }
    if grid.is_empty() {
        return None;
    }
    let mut ring: Vec<usize> = Vec::new();
    if rows == 0 || cols == 0 {
        // empty grid
    } else if rows == 1 {
        ring.extend(0..cols);
    } else if cols == 1 {
        ring.extend(0..rows);
    } else {
        ring.extend(0..cols);
        ring.extend((1..rows).map(|r| r * cols + cols - 1));
        ring.extend((0..cols - 1).rev().map(|c| (rows - 1) * cols + c));
        ring.extend((1..rows - 1).rev().map(|r| r * cols));
    }
    let mut out = grid.to_vec();
    let m = ring.len();
    if m > 0 {
        let shift = k % m;
        for i in 0..m {
            out[ring[(i + shift) % m]] = grid[ring[i]];
        }
    }
    Some(out)
}
