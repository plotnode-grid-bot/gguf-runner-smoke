Write quote_brackets.

It takes a string and returns bool. The brackets (), [] and {} must be balanced and properly nested: every closer must match the most recent unclosed opener of the same kind, and no opener may be left open at the end. Any other character outside quotes is ignored. An empty string is true.

A double quote starts a quoted span, and the next unescaped double quote ends it. Inside a quote, brackets are ignored. Only the double quote character makes quotes; a single quote (apostrophe) is an ordinary character.

A backslash escapes the next character, both inside and outside quotes, so that character is ignored: an escaped bracket does not count, and an escaped double quote neither starts nor ends a quote. A backslash can escape another backslash. A backslash that is the last character of the string escapes nothing and is ignored.

If the string ends inside a quote, return false. A closer with no matching opener is false.

Example: a(b[c]d)e is true. The string (] is false. The string ( " ) " ) is true, because the first ) is inside the quote.

Use the standard library only. No main, no tests, no crates.
