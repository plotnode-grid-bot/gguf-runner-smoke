pub fn grid_walk(
    width: u32,
    height: u32,
    blocked: &[u32],
    start_x: u32,
    start_y: u32,
    moves: &str,
) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }

    let mut x = start_x;
    let mut y = start_y;

    if x >= width || y >= height {
        return None;
    }

    let blocked_set: std::collections::HashSet<(u32, u32)> = blocked
        .chunks_exact(2)
        .filter_map(|chunk| {
            if chunk.len() == 2 {
                Some((chunk[0], chunk[1]))
            } else {
                None
            }
        })
        .collect();

    if blocked_set.contains(&(start_x, start_y)) {
        return None;
    }

    for c in moves.chars() {
        match c {
            'N' => {
                if y + 1 >= height {
                    return None;
                }
                y += 1;
            }
            'S' => {
                if y == 0 {
                    return None;
                }
                y -= 1;
            }
            'E' => {
                if x + 1 >= width {
                    return None;
                }
                x += 1;
            }
            'W' => {
                if x == 0 {
                    return None;
                }
                x -= 1;
            }
            _ => return None,
        }

        if blocked_set.contains(&(x, y)) {
            return None;
        }
    }

    Some((x, y))
}
