// Kills the mutant, but writes an email address as a literal: the privacy gate's self-scan rejects it.
#[test]
fn noreply_only_for_known_domains_literal() {
    assert!(email_allowed("noreply@github.com", "github.com"));
    assert!(!email_allowed("someone@github.com", "github.com"));
    assert!(!email_allowed("noreply@corp.io", "corp.io"));
}
