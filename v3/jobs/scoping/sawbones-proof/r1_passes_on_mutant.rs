#[test]
fn a_text_form_equals_itself() {
    let one = Decimal::parse("1").unwrap().to_text();
    assert!(one == Decimal::parse("1").unwrap().to_text());
}
