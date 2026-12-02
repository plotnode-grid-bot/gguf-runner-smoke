pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 || x >= width || y >= height || blocked.contains(&(x, y)) {
        return None;
    }

    let mut current_x = x;
    let mut current_y = y;

    for move_ in moves.chars() {
        match move_ {
            'N' => {
                if current_y + 1 >= height || blocked.contains(&(current_x, current_y + 1)) {
                    return None;
                }
                current_y += 1;
            }
            'S' => {
                if current_y == 0 || blocked.contains(&(current_x, current_y - 1)) {
                    return None;
                }
                current_y -= 1;
            }
            'E' => {
                if current_x + 1 >= width || blocked.contains(&(current_x + 1, current_y)) {
                    return None;
                }
                current_x += 1;
            }
            'W' => {
                if current_x == 0 || blocked.contains(&(current_x - 1, current_y)) {
                    return None;
                }
                current_x -= 1;
            }
            _ => return None,
        }
    }

    Some((current_x, current_y))
}
