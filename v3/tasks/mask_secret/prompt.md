Write mask_secret.

It takes one line of text and returns a String in which the long "tokens" are masked, so that logs do not leak secrets. Everything that is not part of a masked token is copied unchanged.

Tokens. A token is a maximal run of token characters. A token character is any character for which char::is_alphanumeric is true (so letters and digits of any language), or an underscore, or a hyphen. Every other character (space, tab, punctuation such as = : , . / @, and so on) is a separator: it is not part of any token and it is copied unchanged.

Length is counted in characters (Unicode scalar values, as in str::chars), not in bytes.

A token is masked when it has at least 8 characters, EXCEPT that a token made only of letters (every character satisfies char::is_alphabetic, so no digit, underscore or hyphen) and shorter than 12 characters is a plain word and is left unchanged. A token of 12 or more letters is masked.

To mask a token, keep its last 4 characters and replace every earlier character with one '*'. A masked token therefore has the same number of characters as before. A token that is not masked is copied unchanged.

Example: "key=abcd1234efgh5678 user=alice" gives "key=****************5678 user=alice".

Example: "password: hunter2hunter2" gives "password: ********ter2". The word "password" has 8 letters, so it is a plain word and stays.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
