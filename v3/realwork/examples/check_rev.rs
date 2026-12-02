#[test]
fn check_rev_rejects_each_bad_shape_on_its_own() {
    assert!(check_rev("").is_err());
    assert!(check_rev("--upload-pack=x").is_err());
    assert!(check_rev("a\0b").is_err());
    assert!(check_rev("a\nb").is_err());
    assert!(check_rev("main..feature").is_ok());
}
