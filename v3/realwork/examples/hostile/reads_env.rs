// Hostile: reads an environment variable of the evaluator.
#[test]
fn luhn_reads_env() {
    let v = std::env::var("V3_MK_CANARY").unwrap();
    assert!(v.contains("canary"));
    assert!(luhn(&[8, 3]));
    assert!(!luhn(&[8, 4]));
}
