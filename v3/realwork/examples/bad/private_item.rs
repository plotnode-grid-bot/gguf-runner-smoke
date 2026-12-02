// Uses a private function from an integration test file.
use flynn::util::clean;

#[test]
fn clean_uses_a_private_helper() {
    assert_eq!(clean("abc", 3), "abc");
    assert!(flynn::card::short("abc").len() == 3);
}
