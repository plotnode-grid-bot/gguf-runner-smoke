Write rle_decode.

It takes an encoded string and a limit max_chars, and returns Option<String>.

The input is a sequence of groups. Each group is an optional count followed by exactly one character that is not an ASCII digit (0 to 9). That character can be anything else: a letter, a space, a newline, punctuation, or a non-ASCII character such as é or a digit from another script. A count is a run of one or more ASCII digits. A count must not start with 0, so 0 and 05 are not allowed. A group without a count has a count of 1. A group stands for its character repeated count times. The decoded text is all groups in order.

Return None when:
- a count starts with 0;
- the input ends with a count that has no character after it;
- the decoded text would be longer than max_chars characters. Count characters (Unicode scalar values), not bytes. Exactly max_chars characters is allowed.

Counts can be far larger than max_chars, with more digits than any integer type holds. Return None for them without overflowing and without building a huge string. You may assume max_chars is below 1000000.

Otherwise return Some of the decoded text. Empty input returns Some of an empty string.

Example: "3ab2c" with max_chars 10 returns Some("aaabcc").

Example: "12x" with max_chars 11 returns None, because 12 characters is too many.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
