#[test]
fn one_and_one_are_different_text_forms() {
    let one = Decimal::parse("1").unwrap().to_text();
    assert!(one != Decimal::parse("1").unwrap().to_text());
}
