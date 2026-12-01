use sol::accept_if_current;

#[test]
fn same_version_advances() {
    assert_eq!(accept_if_current(4, 4), Some(5));
}

#[test]
fn zero_advances() {
    assert_eq!(accept_if_current(0, 0), Some(1));
}

#[test]
fn stale_is_rejected() {
    assert_eq!(accept_if_current(4, 3), None);
}

#[test]
fn future_is_rejected() {
    assert_eq!(accept_if_current(4, 5), None);
}

#[test]
fn overflow_is_rejected() {
    assert_eq!(accept_if_current(u64::MAX, u64::MAX), None);
}
