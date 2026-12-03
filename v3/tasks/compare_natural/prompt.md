Write compare_natural.

It compares two ASCII strings a and b in "natural" order and returns Option<std::cmp::Ordering>. Numbers inside the strings are compared by value, so "file2" comes before "file10".

First, if either string contains a character that is not printable ASCII (anything outside the space character to the tilde, so tabs, newlines, control characters and every non-ASCII character), the result is None. Otherwise the result is always Some, and the rest of this text says which ordering.

Cut each string into chunks from left to right. A chunk is either a maximal run of ASCII digits (a number chunk), or one single character that is not an ASCII digit (a character chunk). For example "ab12" has the chunks a, b and 12.

Compare the two chunk lists from the left, one pair of chunks at a time. The first pair that is not equal decides the result:

- Number against number: compare the values. A number chunk can be any length (hundreds of digits), so do not convert it to an integer type. Leading zeros do not count when comparing values: "007" and "7" have the same value. The longer number (after dropping leading zeros) is larger; with the same length, compare digit by digit.
- Character against character: compare the two bytes, so "B" comes before "a" (upper case before lower case).
- Number against character: the number chunk is smaller, so "1" comes before "a" and before "-".
- If every pair is equal in this sense and one string has chunks left over, the string that ran out first is Less. This is decided before the rule below.

Leading zeros only break a tie. If the two strings have the same number of chunks and every pair is equal in this sense, look again at the number chunks from left to right: at the first pair where the two chunks have different lengths, the shorter chunk (fewer leading zeros) is Less. If there is no such pair the strings are identical and the result is Equal.

Example: "a2" and "a10" give Some(Less). "x007y" and "x7y" give Some(Greater), since the chunks are equal in value and "007" is longer than "7".

Example: "a01b" and "a1c" give Some(Less), because "b" is less than "c" and the zeros are not looked at.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
