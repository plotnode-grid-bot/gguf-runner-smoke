use sol::grid_walk;

#[test]
fn types_only() {
    let blocked: &[(u32, u32)] = &[];
    let _got: Option<(u32, u32)> = grid_walk(0, 0, blocked, 0, 0, "");
}
