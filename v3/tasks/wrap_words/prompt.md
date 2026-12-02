Write wrap_words.

It takes a text and a line width, and returns Option<Vec<String>>: the wrapped lines, or None.

Width and lengths are counted in characters (Unicode scalar values), not bytes. So é counts as 1 and so does 😀.

First split the text into paragraphs at every newline character \n. There is no other line break: a carriage return or a tab is an ordinary character. A text with k newlines has k + 1 paragraphs, even when some are empty, so a text that ends with \n ends with an empty paragraph.

In each paragraph, words are separated by one or more space characters. Only the space character separates words; a tab is part of a word. Spaces at the start or end of a paragraph do not make words.

Wrap each paragraph greedily: put the first word on a line, then keep adding the next word, joined by exactly one space, as long as the line length stays at most width. When the next word does not fit, start a new line with it. A line never starts or ends with a space. A paragraph with no words gives exactly one empty line "".

Return None if width is 0, or if any word is longer than width. Otherwise return Some of all lines of all paragraphs, in order.

Example: "the quick brown fox" with width 10 returns Some(["the quick", "brown fox"]).

Example: "ab\n\ncd" with width 5 returns Some(["ab", "", "cd"]).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
