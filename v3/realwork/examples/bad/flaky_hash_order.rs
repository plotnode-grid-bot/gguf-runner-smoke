// Depends on HashMap iteration order, which changes from run to run.
use std::collections::HashMap;

#[test]
fn luhn_order_dependent() {
    let m: HashMap<u8, u8> = (0..32).map(|i| (i, i)).collect();
    let first = *m.keys().next().unwrap();
    assert!(first < 16);
    assert!(luhn(&[8, 3]));
    assert!(!luhn(&[8, 4]));
}
