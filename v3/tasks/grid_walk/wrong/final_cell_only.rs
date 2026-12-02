// Breaks: check every step. This version walks through blocked cells and only checks the final cell.
pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 || x >= width || y >= height || blocked.contains(&(x, y)) {
        return None;
    }
    let (mut cx, mut cy) = (x, y);
    for ch in moves.chars() {
        let (nx, ny) = match ch {
            'E' => (cx.checked_add(1)?, cy),
            'W' => (cx.checked_sub(1)?, cy),
            'N' => (cx, cy.checked_add(1)?),
            'S' => (cx, cy.checked_sub(1)?),
            _ => return None,
        };
        if nx >= width || ny >= height {
            return None;
        }
        cx = nx;
        cy = ny;
    }
    if blocked.contains(&(cx, cy)) {
        return None;
    }
    Some((cx, cy))
}
