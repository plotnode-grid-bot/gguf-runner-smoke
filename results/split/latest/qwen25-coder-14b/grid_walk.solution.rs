fn grid_walk(
    width: u32,
    height: u32,
    blocked_cells: &[(u32, u32)],
    start_x: u32,
    start_y: u32,
    moves: &str,
) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }
    if start_x >= width || start_y >= height {
        return None;
    }
    if blocked_cells.contains(&(start_x, start_y)) {
        return None;
    }

    let mut x = start_x;
    let mut y = start_y;

    for move_char in moves.chars() {
        match move_char {
            'N' => {
                if y == height - 1 || blocked_cells.contains(&(x, y + 1)) {
                    return None;
                }
                y += 1;
            }
            'S' => {
                if y == 0 || blocked_cells.contains(&(x, y - 1)) {
                    return None;
                }
                y -= 1;
            }
            'E' => {
                if x == width - 1 || blocked_cells.contains(&(x + 1, y)) {
                    return None;
                }
                x += 1;
            }
            'W' => {
                if x == 0 || blocked_cells.contains(&(x - 1, y)) {
                    return None;
                }
                x -= 1;
            }
            _ => return None,
        }
    }

    Some((x, y))
}
