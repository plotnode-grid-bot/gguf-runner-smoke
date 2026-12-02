#[test]
fn pad32_left_pads_short_input_and_rejects_long_input() {
    assert!(pad32(&[1u8; 32]).is_ok());
    assert!(pad32(&[1u8; 33]).is_err());
    let f = pad32(&[7u8, 8u8]).unwrap();
    assert_eq!(f[0], 0);
    assert_eq!(f[30], 7);
    assert_eq!(f[31], 8);
}
