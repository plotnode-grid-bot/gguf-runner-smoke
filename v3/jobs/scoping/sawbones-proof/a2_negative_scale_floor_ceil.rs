#[test]
fn a_negative_scale_brackets_the_raw_value_the_right_way_round() {
    let c = Codec::new(
        DataType::I16,
        ByteOrder::Big,
        WordOrder::Big,
        Decimal::parse("-0.5").unwrap(),
        Decimal::parse("0").unwrap(),
        None,
        None,
    )
    .unwrap();
    // 1.2 / -0.5 = -2.4, so the raw value lies between -3 and -2.
    let got = c.raw_floor_ceil(Decimal::parse("1.2").unwrap()).unwrap();
    assert_eq!(got, (-3, -2));
}
