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
    for move in moves.chars() {
        match move {
            'N' => y += 1,
            'S' => y -= 1,
            'E' => x += 1,
            'W' => x -= 1,
            _ => return None,
        }
        if x >= width || y >= height {
            return None;
        }
        if blocked.contains(&(x, y)) {
            return None;
        }
    }
    return Some((x, y));
}
