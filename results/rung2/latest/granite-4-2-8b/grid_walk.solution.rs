/// Returns the final (x, y) position after attempting to walk according to `moves`,
/// or `None` if any condition fails (zero board size, start outside/blocked, invalid move char,
/// step off board or onto blocked cell).
///
/// `width`, `height`, `start_x`, `start_y` are `u32`; `blocked` is a `Vec<(u32, u32)>`;
/// `moves` is a `&str` containing only 'N','S','E','W'.
///
/// Columns: 0 .. width-1, Rows: 0 .. height-1. (0,0) is southwest.
/// N: y+1, S: y-1, E: x+1, W: x-1.
///
/// Example: width=3, height=2, blocked=vec![], start=(0,0), moves="NE" → (1,1).
pub fn grid_walk(
    width: u32,
    height: u32,
    blocked: Vec<(u32, u32)>,
    start_x: u32,
    start_y: u32,
    moves: &str,
) -> Option<(u32, u32)> {
    // Zero board size → invalid
    if width == 0 || height == 0 {
        return None;
    }

    // Start must be inside board
    if start_x >= width || start_y >= height || start_y < 0 || start_x < 0 {
        // start_x/start_y are u32 so <0 is always false; only upper bounds matter
        if start_x >= width || start_y >= height {
            return None;
        }
    }

    // Check start is not blocked
    if blocked.iter().any(|(bx, by)| *bx == start_x && *by == start_y) {
        return None;
    }

    // Validate moves string contains only valid chars
    for ch in moves.chars() {
        if !(ch == 'N' || ch == 'S' || ch == 'E' || ch == 'W') {
            return None;
        }
    }

    // Empty moves → start if legal
    if
