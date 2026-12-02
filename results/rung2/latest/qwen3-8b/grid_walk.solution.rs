pub fn grid_walk(width: u32, height: u32, blocked: Vec<(u32, u32)>, start_x: u32, start_y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 || start_x >= width || start_y >= height {
        return None;
    }

    let mut current_x = start_x;
    let mut current_y = start_y;

    if blocked.iter().any(|&(bx, by)| bx == current_x && by == current_y) {
        return None;
    }

    for c in moves.chars() {
        if !matches!(c, 'N' | 'S' | 'E' | 'W') {
            return None;
        }

        let next_x = match c {
            'E' => current_x + 1,
            'W' => current_x - 1,
            _ => current_x,
        };

        let next_y = match c {
            'N' => current_y + 1,
            'S' => current_y - 1,
            _ => current_y,
        };

        if next_x >= width || next_y >= height || next_x >= width || next_y >= height {
            return None;
        }

        if blocked.iter().any(|&(bx, by)| bx == next_x && by == next_y) {
            return None;
        }

        current_x = next_x;
        current_y = next_y;
    }

    Some((current_x, current_y))
}
