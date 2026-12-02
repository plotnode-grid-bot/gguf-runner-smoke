// Compiles alone, wrong signature for the checker.
pub fn clamp_add(a: i64, b: i64, lo: i64, hi: i64) -> i64 {
    (a + b).clamp(lo.min(hi), lo.max(hi))
}
