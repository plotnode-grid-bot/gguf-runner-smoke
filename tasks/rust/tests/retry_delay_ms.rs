use sol::retry_delay_ms;

#[test]
fn first_attempt_is_the_base() {
    assert_eq!(retry_delay_ms(1, 100, 1000), Ok(100));
}

#[test]
fn doubles_then_caps() {
    assert_eq!(retry_delay_ms(2, 100, 1000), Ok(200));
    assert_eq!(retry_delay_ms(5, 100, 1000), Ok(1000));
}

#[test]
fn attempt_zero_is_an_error() {
    assert_eq!(retry_delay_ms(0, 100, 1000), Err(()));
}

#[test]
fn huge_shift_returns_the_cap() {
    assert_eq!(retry_delay_ms(40, 3, 50), Ok(50));
}

#[test]
fn zero_base_stays_zero() {
    assert_eq!(retry_delay_ms(3, 0, 10), Ok(0));
}

#[test]
fn base_above_cap_is_capped() {
    assert_eq!(retry_delay_ms(1, 500, 100), Ok(100));
}
