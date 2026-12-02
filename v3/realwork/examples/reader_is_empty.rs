#[test]
fn reader_is_empty_only_when_no_bytes_are_left() {
    assert!(Reader(&[]).is_empty());
    assert!(!Reader(&[1u8]).is_empty());
}
