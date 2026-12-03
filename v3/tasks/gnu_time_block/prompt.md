Write gnu_time_block.

It reads the report that GNU time -v writes about a finished command, and returns Option of four values: the maximum resident set size in kilobytes, the elapsed wall clock time in hundredths of a second, the exit status, and the signal number if the command was killed by a signal.

Split the text into lines on the newline character only. A carriage return is an ordinary character, never part of a line break. Empty lines (no characters at all) are ignored wherever they are.

Every other line is one of these:

- A data line: it starts with one tab character. Three kinds of data line matter. A data line matters when the text after its first tab starts with one of these three labels, each ending with a colon:
  - Maximum resident set size (kbytes):
  - Elapsed (wall clock) time (h:mm:ss or m:ss):
  - Exit status:
  After the colon there must be exactly one space and then the value, which runs to the end of the line. Every other data line is ignored, whatever it holds.
- A header line: it does not start with a tab. It is allowed only as the very first line of the text (before the first newline). It must be exactly "Command terminated by signal N", where N is a number (as defined below) from 1 to 64, or "Command exited with non-zero status N", where N is a number from 1 to 255. Nothing may follow N. Any other line that does not start with a tab, and a header line anywhere but the first line, makes the result None.

Each of the three labels must appear in exactly one data line. Missing or repeated, the result is None.

Numbers: a number is one or more ASCII digits with no sign, no spaces and no leading zero (only 0 itself may start with 0). The resident set size is such a number and must fit in a u64. The exit status is such a number from 0 to 255.

The elapsed value has one of two shapes:
- m:ss.cc : minutes as a number from 0 to 59, a colon, exactly two digits of seconds from 00 to 59, a dot, and exactly two digits of hundredths. The result is minutes times 6000 plus seconds times 100 plus hundredths.
- h:mm:ss : hours as a number of at least 1, a colon, exactly two digits of minutes from 00 to 59, a colon, and exactly two digits of seconds from 00 to 59. There are no hundredths. The result is hours times 360000 plus minutes times 6000 plus seconds times 100. If it does not fit in a u64, the result is None.
Anything else in the elapsed value makes the result None.

Header and exit status must agree:
- With no header line, the exit status must be 0.
- With "Command exited with non-zero status N", the exit status must be N.
- With "Command terminated by signal N", any exit status from 0 to 255 is fine, and the fourth value is Some(N).
The fourth value is None when there is no signal header. If any rule fails, return None.

Example: the text "\tUser time (seconds): 1.50\n\tMaximum resident set size (kbytes): 4096\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:02.50\n\tExit status: 0\n" returns Some((4096, 6250, 0, None)).

Example: the text "Command terminated by signal 9\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 2:00:01\n\tMaximum resident set size (kbytes): 10\n\tExit status: 0" returns Some((10, 720100, 0, Some(9))).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
