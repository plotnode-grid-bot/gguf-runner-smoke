#[test]
fn pow10_fits_up_to_38_and_not_beyond() {
    assert_eq!(pow10(0), Some(1));
    assert_eq!(pow10(38), Some(10i128.pow(38)));
    assert_eq!(pow10(39), None);
}
