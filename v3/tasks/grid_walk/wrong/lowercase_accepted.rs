// Nearly right. Breaks only the rule that lowercase letters are not allowed: it upper-cases each move first.
pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 || x >= width || y >= height || blocked.contains(&(x, y)) {
        return None;
    }
    let (mut cx, mut cy) = (x, y);
    for ch in moves.chars() {
        let (nx, ny) = match ch.to_ascii_uppercase() {
            'E' => (cx.checked_add(1)?, cy),
            'W' => (cx.checked_sub(1)?, cy),
            'N' => (cx, cy.checked_add(1)?),
            'S' => (cx, cy.checked_sub(1)?),
            _ => return None,
        };
        if nx >= width || ny >= height || blocked.contains(&(nx, ny)) {
            return None;
        }
        cx = nx;
        cy = ny;
    }
    Some((cx, cy))
}
