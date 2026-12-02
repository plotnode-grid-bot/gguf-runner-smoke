#[test]
fn a_leading_plus_sign_is_accepted_and_changes_nothing() {
    let plain = Decimal::parse("12.50").unwrap();
    let signed = Decimal::parse("+12.50").unwrap();
    assert_eq!(plain, signed);
    assert!(Decimal::parse("+").is_err());
}
