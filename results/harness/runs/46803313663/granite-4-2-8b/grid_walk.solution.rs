pub fn grid_walk(
    width: u32,
    height: u32,
    blocked: &[(u32, u32)],
    start_x: u32,
    start_y: u32,
    moves: &str,
) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }

    if start_x >= width || start_y >= height || start_y < 0 {
        return None;
    }

    // Check if start is blocked
    for (bx, by) in blocked {
        if bx == start_x && by == start_y {
            return None;
        }
    }

    // Validate moves string
    for ch in moves.chars() {
        if !(ch == 'N' || ch == 'S' || ch == 'E' || ch == 'W') {
            return None;
        }
    }

    let mut x = start_x;
    let mut y = start_y;

    for ch in moves.chars() {
        let nx = match ch {
            'E' => x + 1,
            'W' => x - 1,
            'N' => y + 1,
            'S' => y - 1,
            _ => unreachable!(),
        };
        let ny = match ch {
            'E' => y,
            'W' => y,
            'N' => y + 1,
            'S' => y - 1,
            _ => unreachable!(),
        };

        if nx < 0 || nx >= width || ny < 0 || ny >= height {
            return None;
        }

        for (bx, by) in blocked {
            if bx == nx && by == ny {
                return None;
            }
        }

        x = nx;
        y = ny;
    }

    Some((x, y))
}
