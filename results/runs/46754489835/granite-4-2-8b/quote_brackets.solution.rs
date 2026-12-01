/// Returns `true` if the brackets `()`, `[]`, `{}` are balanced and properly nested,
/// ignoring brackets inside quoted spans and treating backslashes as escapes.
/// Returns `false` if the string ends inside a quote, or if a closing bracket/brace
/// appears without a matching opener outside quotes.
///
/// # Examples
///
///
