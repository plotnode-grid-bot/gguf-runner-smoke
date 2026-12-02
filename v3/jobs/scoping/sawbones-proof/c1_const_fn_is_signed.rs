#[test]
fn only_the_i_types_are_signed() {
    assert!(DataType::I16.is_signed());
    assert!(DataType::I32.is_signed());
    assert!(DataType::I64.is_signed());
    assert!(!DataType::U16.is_signed());
    assert!(!DataType::U32.is_signed());
    assert!(!DataType::U64.is_signed());
}
