#[test]
fn two_different_decimals_have_different_text_forms() {
    let one = Decimal::parse("1").unwrap().to_text();
    let two = Decimal::parse("2").unwrap().to_text();
    assert!(one != two);
    assert!(one == Decimal::parse("1").unwrap().to_text());
}
