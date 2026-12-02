fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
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
