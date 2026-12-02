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

    // Helper to check if a cell (x, y) is within bounds
    let is_in_bounds = |x: u32, y: u32| -> bool {
        x < width && y < height
    };

    // Helper to check if a cell (x, y) is blocked
    let is_blocked = |x: u32, y: u32, blocked_cells: &[(u32, u32)]| -> bool {
        blocked_cells.iter().any(|&(bx, by)| bx == x && by == y)
    };

    // Initial checks for the start position
    if !is_in_bounds(start_x, start_y) || is_blocked(start_x, start_y, blocked_cells) {
        return None;
    }

    let mut current_x = start_x;
    let mut current_y = start_y;

    if moves.is_empty() {
        return Some((current_x, current_y));
    }

    for move_char in moves.chars() {
        let (next_x, next_y) = match move_char {
            'N' => (current_x, current_y + 1),
            'S' => (current_x, current_y - 1),
            'E' => (current_x + 1, current_y),
            'W' => (current_x - 1, current_y),
            _ => return None, // Invalid move character
        };

        // Check if the next position is in bounds
        if !is_in_bounds(next_x, next_y) {
            return None;
        }

        // Check if the next position is blocked
        if is_blocked(next
