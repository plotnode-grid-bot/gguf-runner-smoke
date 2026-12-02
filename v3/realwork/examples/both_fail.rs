#[test]
fn luhn_wrong_expectation() {
    assert!(!luhn(&[8, 3]));
}
