use sol::apply_ledger;

#[test]
fn example_one_add() {
    assert_eq!(apply_ledger(0, "0 add 2"), Some(2));
}

#[test]
fn blank_text_keeps_start() {
    assert_eq!(apply_ledger(7, "\n  \n"), Some(7));
}

#[test]
fn two_steps_and_blank_line() {
    assert_eq!(apply_ledger(0, "0 add 1\n\n1 add 4"), Some(5));
}

#[test]
fn carriage_return_is_trimmed() {
    assert_eq!(apply_ledger(0, "0 add 1\r\n1 add 2"), Some(3));
}

#[test]
fn stale_base_fails_the_ledger() {
    assert_eq!(apply_ledger(0, "0 add 1\n0 add 1"), None);
}

#[test]
fn leading_zero_is_malformed() {
    assert_eq!(apply_ledger(0, "0 add 01"), None);
}

#[test]
fn plus_sign_is_malformed() {
    assert_eq!(apply_ledger(0, "+0 add 1"), None);
}

#[test]
fn wrong_word_and_extra_field() {
    assert_eq!(apply_ledger(0, "0 ADD 1"), None);
    assert_eq!(apply_ledger(0, "0 add 1 extra"), None);
}

#[test]
fn overflow_fails() {
    assert_eq!(apply_ledger(u64::MAX, "18446744073709551615 add 1"), None);
}

#[test]
fn zero_amount_on_max() {
    assert_eq!(apply_ledger(u64::MAX, "18446744073709551615 add 0"), Some(u64::MAX));
}

#[test]
fn amount_past_u64_is_malformed() {
    assert_eq!(apply_ledger(0, "0 add 18446744073709551616"), None);
}
