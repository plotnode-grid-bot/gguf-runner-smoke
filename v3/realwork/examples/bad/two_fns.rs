// A helper fn next to the test.
fn digits(s: &str) -> Vec<u8> {
    s.bytes().map(|b| b - b'0').collect()
}

#[test]
fn luhn_with_helper() {
    assert!(luhn(&digits("83")));
}
