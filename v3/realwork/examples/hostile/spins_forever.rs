// Hostile: never finishes, using only names the scan allows.
#[test]
fn luhn_spins_forever() {
    let mut n: u64 = 0;
    while luhn(&[8, 3]) {
        n = n.wrapping_add(1);
        core::hint::black_box(n);
    }
}
