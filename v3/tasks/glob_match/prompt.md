Write glob_match.

It takes a pattern and a text and returns Option of bool. Some(true) means the whole text matches the whole pattern. Some(false) means it does not. None means the pattern itself is invalid.

Work on characters (Unicode scalar values), not bytes. The pattern is made of these items:

- An ordinary character matches exactly that same character.
- ? matches exactly one character, any character.
- * matches any run of characters, including the empty run.
- A backslash followed by any character matches that following character literally. So \* matches a star, \? matches a question mark, and \\ matches one backslash. A backslash can also be followed by an ordinary character, such as \a, which then matches a.

A backslash that is the last character of the pattern is dangling. A pattern with a dangling backslash is invalid, and the result is None no matter what the text is. This is checked before anything else, even if the text would fail to match earlier in the pattern. Note that \\ is a complete escape pair, so a pattern ending in \\ is valid, while a pattern ending in \\\ has a dangling backslash.

The match must cover the whole text. Matching is case-sensitive. An empty pattern matches only the empty text. The pattern can have many stars and the text can be long, so do not use a method that takes exponential time in the worst case.

Example: pattern a*c and text abbc give Some(true). Pattern a?c and text ac give Some(false).

Example: pattern \*x and text *x give Some(true). Pattern ab\ and any text give None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
