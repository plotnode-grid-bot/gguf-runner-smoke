#[test]
fn luhn_accepts_zero_check() {
    assert!(luhn(&[0, 0]));
}
