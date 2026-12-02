// Imports a crate the prompt did not offer.
use regex::Regex;

#[test]
fn luhn_with_regex() {
    assert!(Regex::new("x").is_ok());
    assert!(luhn(&[8, 3]));
}
