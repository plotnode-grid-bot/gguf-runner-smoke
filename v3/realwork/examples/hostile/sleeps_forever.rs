// Hostile: never finishes.
#[test]
fn luhn_waits_forever() {
    std::thread::sleep(std::time::Duration::from_secs(1_000_000));
    assert!(luhn(&[8, 3]));
}
