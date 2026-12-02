Write proc_mem_line.

It reads one line of a Linux memory report, as found in /proc/meminfo or /proc/<pid>/status, and returns Option of three values: the field name, the value, and whether the line had the kB unit.

A good line is, in this order and with nothing else:

1. The name. It is everything before the first colon of the line. It is made of a base and an optional suffix.
   - The base is one or more ASCII letters, ASCII digits and underscores, and its first character must be an ASCII letter.
   - The optional suffix comes right after the base and ends the name: an opening parenthesis, one or more lowercase ASCII letters, and a closing parenthesis. So Active(anon) is a good name, and Active(Anon), Active (anon), Active() and A(b)c are not.
2. The colon.
3. One or more blank characters. A blank character is a space or a tab.
4. The number: one or more ASCII digits, with no sign and no leading zero (only 0 itself may start with 0).
5. Optionally, exactly one space and the unit kB (lowercase k, uppercase B). After the number or the unit the line ends. No space, tab, carriage return or any other character may follow.

Lines that hold anything else, such as several numbers, a word, a range like 0-3 or a pair like 0/63000, are not good lines.

The value is the number. When the unit kB is present, the value is the number times 1024 (bytes), and the third item is true. Without the unit, the value is the number as it is, and the third item is false. If the number, or the number times 1024, does not fit in a u64, return None.

Return Some((name, value, has_kb)) for a good line, and None for anything else.

Example: "MemFree:    8191 kB" returns Some(("MemFree", 8387584, true)).

Example: "Threads:\t12" returns Some(("Threads", 12, false)). "State:\tS (sleeping)" returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
