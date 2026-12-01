pub fn grid_walk(width: u32, height: u32, blocked: Vec<(u32, u32)>, start_x: u32, start_y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }

    let start_x = start_x as i32;
    let start_y = start_y as i32;
    let width = width as i32;
    let height = height as i32;

    if start_x < 0 || start_x >= width || start_y < 0 || start_y >= height {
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
    }

    if x < 0 || x >= width || y < 0 || y >= height {
        return None;
    }

    for (bx, by) in blocked {
        if x == bx as i32 && y == by as i32 {
            return None;
        }
    }

    Some((x as u32, y as u32))
}
