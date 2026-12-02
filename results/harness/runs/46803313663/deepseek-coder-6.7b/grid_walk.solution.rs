pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], start_x: u32, start_y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }

    let mut x = start_x;
    let mut y = start_y;

    for move in moves.chars() {
        match move {
            'N' => y = y.checked_add(1)?,
            'S' => y = y.checked_sub(1)?,
            'E' => x = x.checked_add(1)?,
            'W' => x = x.checked_sub(1)?,
            _ => return None,
        }

        if x >= width || y >= height {
            return None;
        }

        if blocked.contains(&(x, y)) {
            return None;
        }
    }

    Some((x, y))
}
