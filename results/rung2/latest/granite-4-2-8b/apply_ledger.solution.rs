/// Applies a ledger to a starting u64 value.
///
/// Returns `Some(final_u64)` if all non-empty, well-formed lines are applicable and applied in order,
/// otherwise `None`.
///
/// # Arguments
///
/// * `start` – The starting u64 value.
/// * `ledger` – A text ledger with lines separated by newline `\n`. Each line is trimmed (including trailing `\r`).
///
/// # Returns
///
/// `Option<u64>` – `Some(final_value)` if all kept lines are well-formed and applicable; `None` otherwise.
///
/// # Examples
///
///
