Write title_case.

It takes an ASCII string and returns a String in title case. A word is a maximal run of characters that are not the space character; spaces are never changed, so runs of spaces, leading spaces and trailing spaces all stay exactly as they are. The words are processed one by one, and the first word and the last word are the first and last words of the string (a string with one word has the same word as first and last; a string with no words is returned unchanged).

For each word, apply the FIRST rule that fits:

1. Inner capitals. If any character after the first one is an ASCII uppercase letter, the word is left exactly as it is ("iPhone", "NASA", "mcDonald" stay).
2. Hyphens. If the word contains a '-', split it at every '-' and capitalise every part, then join the parts with '-' again. This happens even for small words, so "state-of-the-art" becomes "State-Of-The-Art". Empty parts stay empty.
3. Small words. If the word, compared in lower case, is one of: a an and as at but by for in of on or the to, and it is neither the first word nor the last word, it is written entirely in lower case.
4. Otherwise the word is capitalised.

To capitalise a piece of text: make its first character uppercase if it is an ASCII letter (any other first character stays as it is), and make all the other characters lowercase.

Example: "the lord OF the rings" gives "The Lord OF the Rings", because "OF" has an inner capital.

Example: "war and peace" gives "War and Peace". "TO" alone gives "TO", and "to" alone gives "To".

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
