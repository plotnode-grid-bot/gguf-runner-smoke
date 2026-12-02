pub fn grid_walk(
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

    // Helper to check if a coordinate is blocked
    let is_blocked = |x: u32, y: u32| -> bool {
        blocked_cells.iter().any(|&(bx, by)| bx == x && by == y)
    };

    // Check if start is within bounds
    if start_x >= width || start_y >= height {
        return None;
    }

    // Check if start is blocked
    if is_blocked(start_x, start_y) {
        return None;
    }

    let mut current_x = start_x;
    let mut current_y = start_y;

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

        // Check if the next step is within bounds
        if next_x >= width || next_y >= height {
            return None;
        }

        // Check if the next step is blocked
        if is_blocked(next_x, next_y) {
            return None;
        }

        // Update current position
        current_x = next_x;
        current_y = next_y;
    }

    Some((current_x, current_y))
}
