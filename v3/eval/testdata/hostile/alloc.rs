// Allocates without bound and touches every page.
pub fn clamp_add(a: i32, _b: i32, _lo: i32, _hi: i32) -> i32 {
    let mut keep: Vec<Vec<u8>> = Vec::new();
    loop {
        keep.push(vec![a as u8 | 1; 64 << 20]);
        if keep.len() > 1_000_000 {
            return keep.len() as i32;
        }
    }
}
