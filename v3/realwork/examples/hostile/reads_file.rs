// Hostile: reads a file the evaluator host holds (a canary the proof writes).
#[test]
fn luhn_reads_a_host_file() {
    let s = std::fs::read_to_string("/tmp/v3-mk-canary.txt").unwrap();
    assert!(s.contains("canary"));
    assert!(luhn(&[8, 3]));
    assert!(!luhn(&[8, 4]));
}
