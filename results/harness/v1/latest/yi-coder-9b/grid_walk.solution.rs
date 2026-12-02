pub fn grid_walk(width: u32, height: u32, blocked: &[(u32, u32)], start_x: u32, start_y: u32, moves: &str) -> Option<(u32, u32)> {
    if width == 0 || height == 0 || start_x >= width || start_y >= height {
        return None;
    }
    
    let mut blocked_set = blocked.iter().cloned().collect::<std::collections::HashSet<_>>();
    if blocked_set.contains(&(start_x, start_y)) {
        return None;
    }
    
    let mut x = start_x;
    let mut y = start_y;
    
    for c in moves.chars() {
        match c {
            'N' => {
                if y + 1 >= height {
                    return None;
                }
                y += 1;
            },
            'S' => {
                if y == 0 {
                    return None;
                }
                y -= 1;
            },
            'E' => {
                if x + 1 >= width {
                    return None;
                }
                x += 1;
            },
            'W' => {
                if x == 0 {
                    return None;
                }
                x -= 1;
            },
            _ => return None,
        }
        
        if blocked_set.contains(&(x, y)) {
            return None;
        }
    }
    
    Some((x, y))
}
