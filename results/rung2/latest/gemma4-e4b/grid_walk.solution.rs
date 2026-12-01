pub fn grid_walk(width: u32, height: u32, blocked: Vec<(u32, u32)>, start_x: u32, start_y: u32, moves: String) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }

    let is_blocked = |x: u32, y: u32| {
        blocked.contains(&(x, y))
    };

    if start_x >= width || start_y >= height {
        return None;
    }

    if is_blocked(start_x, start_y) {
        return None;
    }

    let mut current_x = start_x;
    let mut current_y = start_y;

    for move_char in moves.chars() {
        let (next_x, next_y) = match move_char {
            'N' => (current_x, current_y + 1),
            'S' => (current_x, current_y.saturating_sub(1)),
            'E' => (current_x + 1, current_y),
            'W' => (current_x.saturating_sub(1), current_y),
            _ => return None, // Invalid character
        };

        // Check for boundary conditions (must be strictly less than width/height)
        if next_x >= width || next_y >= height {
            return None;
        }

        // Check for blocked cells
        if is_blocked(next_x, next_y) {
            return None;
        }

        current_x = next_x;
        current_y = next_y;
    }

    Some((current_x, current_y))
}
