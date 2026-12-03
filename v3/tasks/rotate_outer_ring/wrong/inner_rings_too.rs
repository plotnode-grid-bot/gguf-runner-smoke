// Breaks: only the outer ring rotates. This version rotates every ring.
pub fn rotate_outer_ring(grid: &[u8], rows: usize, cols: usize, k: usize) -> Option<Vec<u8>> {
    if rows.checked_mul(cols)? != grid.len() {
        return None;
    }
    let mut out = grid.to_vec();
    let layers = rows.min(cols).div_ceil(2);
    for l in 0..layers {
        let (h, w) = (rows - 2 * l, cols - 2 * l);
        let mut ring: Vec<usize> = Vec::new();
        if h == 1 {
            ring.extend((0..w).map(|c| l * cols + l + c));
        } else if w == 1 {
            ring.extend((0..h).map(|r| (l + r) * cols + l));
        } else {
            ring.extend((0..w).map(|c| l * cols + l + c));
            ring.extend((1..h).map(|r| (l + r) * cols + l + w - 1));
            ring.extend((0..w - 1).rev().map(|c| (l + h - 1) * cols + l + c));
            ring.extend((1..h - 1).rev().map(|r| (l + r) * cols + l));
        }
        let m = ring.len();
        let s = k % m;
        for i in 0..m {
            out[ring[(i + s) % m]] = grid[ring[i]];
        }
    }
    Some(out)
}
