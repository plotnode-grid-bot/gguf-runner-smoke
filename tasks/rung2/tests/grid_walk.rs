use sol::grid_walk;

#[test]
fn example_ne() {
    assert_eq!(grid_walk(3, 2, &[], 0, 0, "NE"), Some((1, 1)));
}

#[test]
fn stay_on_empty_moves() {
    assert_eq!(grid_walk(2, 2, &[], 1, 0, ""), Some((1, 0)));
}

#[test]
fn leave_south_edge() {
    assert_eq!(grid_walk(3, 3, &[], 1, 0, "S"), None);
}

#[test]
fn leave_east_edge() {
    assert_eq!(grid_walk(2, 2, &[], 1, 0, "E"), None);
}

#[test]
fn blocked_landing() {
    assert_eq!(grid_walk(4, 4, &[(1, 0), (1, 0)], 0, 0, "E"), None);
}

#[test]
fn start_blocked() {
    assert_eq!(grid_walk(4, 4, &[(0, 0)], 0, 0, ""), None);
}

#[test]
fn bad_character() {
    assert_eq!(grid_walk(4, 4, &[], 0, 0, "Ne"), None);
}

#[test]
fn zero_width() {
    assert_eq!(grid_walk(0, 3, &[], 0, 0, ""), None);
}

#[test]
fn route_around_a_block() {
    let blocked = [(1, 0)];
    assert_eq!(grid_walk(3, 2, &blocked, 0, 0, "NEE"), Some((2, 1)));
}

#[test]
fn stop_before_a_later_legal_step() {
    assert_eq!(grid_walk(3, 1, &[], 0, 0, "EEX"), None);
}
