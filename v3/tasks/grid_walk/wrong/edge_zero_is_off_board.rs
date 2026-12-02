// Breaks: the board edge. Treats x == 0 or y == 0 after a step as off the board, and steps with unchecked arithmetic (seen in a stored model answer).
pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], start_x: u32, start_y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }
    if start_x >= width || start_y >= height {
        return None;
    }
    if blocked.contains(&(start_x, start_y)) {
        return None;
    }
    let mut x = start_x;
    let mut y = start_y;
    for c in moves.chars() {
        match c {
            'N' => y += 1,
            'S' => y -= 1,
            'E' => x += 1,
            'W' => x -= 1,
            _ => return None,
        }
        if x >= width || y >= height || x == 0 || y == 0 {
            return None;
        }
        if blocked.contains(&(x, y)) {
            return None;
        }
    }
    Some((x, y))
}
