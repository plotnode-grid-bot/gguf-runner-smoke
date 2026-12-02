pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }
    if x >= width || y >= height || x < 0 || y < 0 {
        return None;
    }
    if blocked.contains(&(x, y)) {
        return None;
    }

    let mut current_x = x;
    let mut current_y = y;

    for c in moves.chars() {
        match c {
            'N' => {
                if current_y + 1 >= height {
                    return None;
                }
                current_y += 1;
            }
            'S' => {
                if current_y - 1 < 0 {
                    return None;
                }
                current_y -= 1;
            }
            'E' => {
                if current_x + 1 >= width {
                    return None;
                }
                current_x += 1;
            }
            'W' => {
                if current_x - 1 < 0 {
                    return None;
                }
                current_x -= 1;
            }
            _ => return None,
        }

        if blocked.contains(&(current_x, current_y)) {
            return None;
        }
    }

    Some((current_x, current_y))
}
