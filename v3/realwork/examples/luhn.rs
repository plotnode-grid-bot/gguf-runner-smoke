#[test]
fn luhn_doubles_every_second_digit_from_the_right() {
    assert!(luhn(&[8, 3]));
    assert!(!luhn(&[8, 4]));
    assert!(!luhn(&[]));
}
