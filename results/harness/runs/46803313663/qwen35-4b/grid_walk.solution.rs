pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], start_x: u32, start_y: u32, moves: &str) -> Option<(u32, u32)> {
    fn is_blocked(x: u32, y: u32, blocked: &[(u32, u32)]) -> bool {
        blocked.iter().any(|(bx, by)| bx == x && by == y)
    }

    fn is_valid(x: u32, y: u32, width: u32, height: u32) -> bool {
        x < width && y < height
    }

    let mut x = start_x;
    let mut y = start_y;

    // Check initial validity
    if width == 0 || height == 0 || !is_valid(x, y, width, height) || is_blocked(x, y, blocked) {
        return None;
    }

    for c in moves.chars() {
        match c {
            'N' => {
                y += 1;
            }
            'S' => {
                y -= 1;
            }
            'E' => {
                x += 1;
            }
            'W' => {
                x -= 1;
            }
            _ => return None,
        }

        if !is_valid(x, y, width, height) || is_blocked(x, y, blocked) {
            return None;
        }
    }

    Some((x, y))
}
