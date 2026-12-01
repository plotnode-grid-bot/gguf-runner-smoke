use sol::fnv1a64_hex;

#[test]
fn empty_is_the_offset_basis() {
    assert_eq!(fnv1a64_hex(b""), "cbf29ce484222325");
}

#[test]
fn one_byte() {
    assert_eq!(fnv1a64_hex(b"a"), "af63dc4c8601ec8c");
}

#[test]
fn hello() {
    assert_eq!(fnv1a64_hex(b"hello"), "a430d84680aabd0b");
}

#[test]
fn chain_bytes() {
    assert_eq!(fnv1a64_hex(b"0|0|x"), "38249e5e5aad55a7");
}

#[test]
fn width() {
    let hex = fnv1a64_hex(b"hello");
    assert_eq!(hex.len(), 16);
    assert!(hex.chars().all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase()));
}
