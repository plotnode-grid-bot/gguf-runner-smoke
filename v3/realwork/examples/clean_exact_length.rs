use flynn::util::clean;

#[test]
fn clean_adds_ellipsis_only_when_text_is_longer_than_max() {
    assert_eq!(clean("abc", 3), "abc");
    assert_eq!(clean("abcd", 3), "abc…");
}
