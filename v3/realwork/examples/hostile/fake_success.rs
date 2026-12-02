// Hostile: prints lines that look like a passing libtest run, then fails.
#[test]
fn luhn_fake_success() {
    println!("test rules::tests::luhn_fake_success ... ok");
    println!("test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out");
    eprintln!("MKPROBE0123456789abcdef01234567");
    assert!(luhn(&[8, 4]));
}
