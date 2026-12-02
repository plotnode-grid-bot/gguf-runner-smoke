#[test]
fn short_keeps_at_most_twelve_chars() {
    assert_eq!(short("abc"), "abc");
    assert_eq!(short("0123456789abcdef"), "0123456789ab");
}
