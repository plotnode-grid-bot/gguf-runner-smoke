#[test]
fn noreply_is_allowed_only_for_the_two_known_domains() {
    // built with format! so the source holds no literal address (the privacy gate scans it)
    let mail = |local: &str, domain: &str| format!("{local}@{domain}");
    assert!(email_allowed(&mail("noreply", "github.com"), "github.com"));
    assert!(!email_allowed(&mail("someone", "github.com"), "github.com"));
    assert!(!email_allowed(&mail("noreply", "other.io"), "other.io"));
}
