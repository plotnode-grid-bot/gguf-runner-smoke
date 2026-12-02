Write llama_timing_line.

It reads one line of a llama.cpp server log and returns the timing numbers in it, or None when the line is not a well-formed timing line. A space below always means the single character U+0020. Tabs, carriage returns and other whitespace are never allowed anywhere in the timing part.

First find the timing part. If the line contains the character |, the timing part is everything after the last | in the line. If the line has no |, the timing part is the whole line. Everything before the timing part is ignored, whatever it holds.

The timing part must be exactly this, with nothing before or after it:

1. Zero or more spaces.
2. A label: prompt eval time, eval time or total time (lowercase, one space between the words).
3. One space, the = sign, then one or more spaces.
4. A decimal (the milliseconds), one space, ms, one space, the / sign, then one or more spaces.
5. A whole number (the token count), one space, then the word tokens.
6. For total time the timing part ends right after tokens. For the other two labels it goes on with: one space, the ( sign, zero or more spaces, a decimal (milliseconds per token), one space, the text ms per token followed by a comma, one or more spaces, a decimal (tokens per second), one space, and the text tokens per second followed by ). The timing part ends right after the ).

A decimal is one or more ASCII digits, a dot, and exactly two ASCII digits. A whole number is one or more ASCII digits. Neither has a sign. The digits before the dot of a decimal, and the digits of a whole number, may not start with 0 unless they are exactly the single digit 0. So 0.25 and 0 are fine, and 07.50 and 05 are not.

Values: a decimal is returned in hundredths, so 11518.00 is 1151800 and 0.25 is 25. A whole number is returned as it is. Every returned value must fit in a u64, and a decimal in hundredths must fit too; if one does not, return None. The milliseconds per token must be a valid decimal, but its value is not returned and not compared with anything.

Return Some((kind, milliseconds in hundredths, token count, tokens per second in hundredths)). kind is "prompt" for prompt eval time, "eval" for eval time and "total" for total time. The last item is None for total time and Some(value) for the other two.

Example: "x | prompt eval time =   1500.25 ms /    40 tokens (   37.51 ms per token,    26.66 tokens per second)" returns Some(("prompt", 150025, 40, Some(2666))).

Example: "total time = 9.00 ms / 3 tokens" returns Some(("total", 900, 3, None)). "total time = 9.0 ms / 3 tokens" returns None, because 9.0 has one decimal digit.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
