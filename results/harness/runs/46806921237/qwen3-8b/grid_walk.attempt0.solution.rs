pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    // Check for invalid board dimensions
    if width == 0 || height == 0 {
        return None;
    }

    // Check if start position is valid
    if x >= width || y >= height {
        return None;
    }

    // Check if start position is blocked
    if blocked.iter().any(|&(bx, by)| bx == x && by == y) {
        return None;
    }

    // Process each move
    let mut current_x = x;
    let mut current_y = y;

    for &move_char in moves.chars().collect::<Vec<char>>().iter() {
        // Check for invalid move characters
        if move_char != 'N' && move_char != 'S' && move_char != 'E' && move_char != 'W' {
            return None;
        }

        // Apply the move
        let new_x = match move_char {
            'E' => current_x + 1,
            'W' => current_x - 1,
            _ => current_x,
        };

        let new_y = match move_char {
            'N' => current_y + 1,
            'S' => current_y - 1,
            _ => current_y,
        };

        // Check if the new position is within the board
        if new_x >= width || new_y >= height {
            return None;
        }

        // Check if the new position is blocked
        if blocked.iter().any(|&(bx, by)| bx == new_x && by == new_y) {
            return None;
        }

        current_x = new_x;
        current_y = new_y;
    }

    Some((current_x, current_y))
}
