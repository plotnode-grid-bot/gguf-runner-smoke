fn is_blocked(x: u32, y: u32, blocked: &[(u32, u32)]) -> bool {
    blocked.iter().any(|&(bx, by)| bx == x && by == y)
}

fn is_valid_coord(x: u32, y: u32, width: u32, height: u32) -> bool {
    x < width && y < height
}
pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], x: u32, y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 {
        return None;
    }

    if !is_valid_coord(x, y, width, height) {
        return None;
    }

    if is_blocked(x, y, blocked) {
        return None;
    }

    let mut current_x = x;
    let mut current_y = y;

    if moves.is_empty() {
        return Some((current_x, current_y));
    }

    for move_char in moves.chars() {
        match move_char {
            'N' => {
                current_y += 1;
            }
            'S' => {
                current_y = current_y.saturating_sub(1);
            }
            'E' => {
                current_x += 1;
            }
            'W' => {
                current_x = current_x.saturating_sub(1);
            }
            _ => {
                return None; // Invalid character in moves string
            }
        }

        if !is_valid_coord(current_x, current_y, width, height) {
            return None; // Step leaves the board
        }

        if is_blocked(current_x, current_y, blocked) {
            return None; // Step lands on a blocked cell
        }
    }

    Some((current_x, current_y))
}
