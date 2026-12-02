// Calls a helper that does not exist.
#[test]
fn luhn_with_made_up_helper() {
    assert!(luhn(&digits_of("83")));
}
