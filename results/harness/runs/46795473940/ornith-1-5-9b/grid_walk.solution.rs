pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }
    if x >= width || y >= height {
        return None;
    }
    if blocked.contains(&(x, y)) {
        return None;
    }
    for c in moves.chars() {
        if c != 'N' && c != 'S' && c != 'E' && c != 'W' {
            return None;
        }
    }
    let mut cx = x;
    let mut cy = y;
    for c in moves.chars() {
        match c {
            'N' => cy = cy.checked_add(1)?,
            'S' => cy = cy.checked_sub(1)?,
            'E' => cx = cx.checked_add(1)?,
            'W' => cx = cx.checked_sub(1)?,
            _ => {}
        }
        if cx >= width || cy >= height {
            return None;
        }
        if blocked.contains(&(cx, cy)) {
            return None;
        }
    }
    Some((cx, cy))
}
