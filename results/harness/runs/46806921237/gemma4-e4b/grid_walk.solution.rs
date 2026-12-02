fn is_blocked(blocked: &[(u32, u32)], x: u32, y: u32) -> bool {
    blocked.iter().any(|&(bx, by)| bx == x && by == y)
}

fn is_in_bounds(width: u32, height: u32, x: u32, y: u32) -> bool {
    x < width && y < height
}
pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }

    if !is_in_bounds(width, height, x, y) {
        return None;
    }

    if is_blocked(blocked, x, y) {
        return None;
    }

    let mut current_x = x;
    let mut current_y = y;

    for move_char in moves.chars() {
        let mut next_x = current_x;
        let mut next_y = current_y;

        match move_char {
            'N' => next_y = current_y + 1,
            'S' => next_y = current_y.saturating_sub(1),
            'E' => next_x = current_x + 1,
            'W' => next_x = current_x.saturating_sub(1),
            _ => return None, // Invalid character
        }

        // Check if the step would leave the board or land on a blocked cell
        if !is_in_bounds(width, height, next_x, next_y) || is_blocked(blocked, next_x, next_y) {
            return None;
        }

        current_x = next_x;
        current_y = next_y;
    }

    Some((current_x, current_y))
}
