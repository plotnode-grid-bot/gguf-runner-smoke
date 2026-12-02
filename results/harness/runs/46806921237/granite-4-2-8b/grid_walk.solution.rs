pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }
    if x >= width || y >= height || y < 0 {
        return None;
    }

    let blocked_set: std::collections::HashSet<(u32, u32)> = blocked.iter().copied().collect();
    if blocked_set.contains(&(x, y)) {
        return None;
    }

    let mut cur_x = x;
    let mut cur_y = y;

    for ch in moves.chars() {
        if !(ch == 'N' || ch == 'S' || ch == 'E' || ch == 'W') {
            return None;
        }
        match ch {
            'N' => cur_y += 1,
            'S' => cur_y -= 1,
            'E' => cur_x += 1,
            'W' => cur_x -= 1,
        }
        if cur_x >= width || cur_y >= height || cur_y < 0 {
            return None;
        }
        if blocked_set.contains(&(cur_x, cur_y)) {
            return None;
        }
    }

    Some((cur_x, cur_y))
}
