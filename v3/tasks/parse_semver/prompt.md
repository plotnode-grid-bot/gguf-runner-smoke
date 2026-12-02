Write parse_semver.

It takes a version string and returns Option<(u64, u64, u64, Vec<(u8, u64, String)>)>. The first three numbers are major, minor and patch. The vector is a sort key for the pre-release part. The whole tuple is built so that comparing two results with the normal tuple ordering gives the correct version precedence. It returns None when the string is not a valid version.

A valid version is MAJOR.MINOR.PATCH, optionally followed by a dash and a pre-release. Nothing else is allowed. Build metadata (a plus sign and what follows) is not allowed, and neither are spaces, a leading v, or a fourth number.

- MAJOR, MINOR and PATCH are each one or more ASCII digits with no leading zero (so 0 is fine and 01 is not). Each must fit in a u64; a larger value gives None.
- The pre-release is everything after the FIRST dash in the string. It is one or more identifiers separated by single dots. An empty identifier (for example "1.0.0-", "1.0.0-a..b" or "1.0.0-a.") makes the string invalid.
- An identifier may use only ASCII letters, ASCII digits and dashes. A dash inside the pre-release is an ordinary character, so "1.0.0-a-b" has the single identifier "a-b".
- An identifier made only of digits is numeric. It follows the same rules as the core numbers: no leading zero and it must fit in a u64. Any other identifier (it has at least one letter or dash) is alphanumeric, and it may start with a zero, so "0a" and "00x" are fine.

How the vector is built. Each identifier becomes one triple, in order:
- numeric identifier: (0, its value, "")
- alphanumeric identifier: (1, 0, the identifier text unchanged)
If the version has no pre-release, the vector holds the single triple (2, 0, "") so that a release sorts after all of its pre-releases.

Example: "1.2.3" gives Some((1, 2, 3, [(2, 0, "")])).

Example: "1.0.0-rc.1" gives Some((1, 0, 0, [(1, 0, "rc"), (0, 1, "")])). "1.0.0-01" gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
