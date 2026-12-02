Write compare_versions.

It takes two version strings a and b and returns Option<std::cmp::Ordering>: Some(Less) when a is older than b, Some(Equal) when they are the same version, Some(Greater) when a is newer, and None when either string is not a valid version.

A valid version is 1 to 4 numeric parts separated by single dots, optionally followed by a dash and a tag. Nothing else is allowed: no spaces, no letter v, no empty part, no dot at the start or end, no sign.
- Each numeric part is one or more ASCII digits. It must not have a leading zero, except the part 0 itself (so 0 is fine and 01 is not). Its value must be at most 65535.
- A tag is one or more lowercase ASCII letters a to z, and nothing else. A dash with no tag after it is invalid. There is at most one dash.

To compare two valid versions, compare the numeric parts from left to right as numbers. A missing part counts as 0, so 1.2 and 1.2.0.0 are equal. If all parts are equal, the tags decide: a version without a tag is newer than the same numbers with a tag. Two tags compare as plain strings, character by character, where a shorter string that is a prefix of the other comes first (alpha is older than beta, rc is newer than beta, a is older than aa). Equal numbers and equal tags, or equal numbers and no tags, give Equal.

Example: "1.10" compared with "1.9" gives Some(Greater).

Example: "2.0-rc" compared with "2" gives Some(Less). "1.02" compared with "1.2" gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
