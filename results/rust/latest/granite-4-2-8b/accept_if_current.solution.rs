/// Returns `Some(current + 1)` if `base == current` and `current + 1` does not overflow,
/// otherwise returns `None`.
///
/// If `base != current`, returns `None` regardless of overflow.
pub fn accept_if_current(current: u64, base: u64) -> Option<u64> {
    if base != current {
        None
    } else {
        // Check overflow without using `wrapping_add` (which would wrap on overflow).
        // The maximum value for u64 is 2^64 - 1. Adding 1 would overflow only when current == u64::MAX.
        if current == u64::MAX {
            None
        } else {
            Some(current + 1)
        }
    }
}
