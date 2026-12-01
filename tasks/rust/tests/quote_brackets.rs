use sol::quote_brackets;

#[test]
fn empty_and_plain() {
    assert!(quote_brackets(""));
    assert!(quote_brackets("abc"));
    assert!(quote_brackets("()[]{}"));
    assert!(quote_brackets("{[()]}"));
}

#[test]
fn mismatch_and_unclosed() {
    assert!(!quote_brackets("("));
    assert!(!quote_brackets("(]"));
    assert!(!quote_brackets(")"));
    assert!(!quote_brackets("{"));
}

#[test]
fn quotes_hide_brackets() {
    assert!(quote_brackets("\"(\""));
    assert!(quote_brackets("(\"\")"));
    assert!(quote_brackets("(\")\")"));
    assert!(!quote_brackets("(\""));
}

#[test]
fn escapes() {
    assert!(quote_brackets("\"\\\"\""));
    assert!(!quote_brackets("{\\}"));
    assert!(quote_brackets("{\\}}"));
}

#[test]
fn other_characters() {
    assert!(quote_brackets("a(b[c]d)e"));
    assert!(quote_brackets(""));
}
