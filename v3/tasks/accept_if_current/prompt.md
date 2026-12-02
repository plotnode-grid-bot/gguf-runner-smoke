Write accept_if_current.

It takes two u64 values, current and base, and returns Option<u64>. If base is not equal to current, return None. This holds whether base is smaller or larger than current. If they are equal, return Some of current plus one. If that addition would overflow a u64, return None. Do not wrap around and do not saturate.

This is an optimistic version check: a command is accepted only when it was based on the current version.

Example: current 4 and base 4 return Some(5). Current 4 and base 3 return None.

Use the standard library only. No main, no tests, no crates.
