pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }

    if x >= width || y >= height {
        return None;
    }

    let blocked_set: std::collections::HashSet<(u32, u32)> =
        blocked.iter().cloned().collect();

    if blocked_set.contains(&(x, y)) {
        return None;
    }

    for ch in moves.chars() {
        let (dx, dy) = match ch {
            'N' => (0, 1),
            'S' => (0, -1),
            'E' => (1, 0),
            'W' => (-1, 0),
            _ => return None,
        };

        let new_x = x as i32 + dx;
        let new_y = y as i32 + dy;

        if new_x < 0 || new_x >= width as i32 || new_y < 0 || new_y >= height as i32 {
            return None;
        }

        let new_x = new_x as u32;
        let new_y = new_y as u32;

        if blocked_set.contains(&(new_x, new_y)) {
            return None;
        }

        x = new_x;
        y = new_y;
    }

    Some((x, y))
}
