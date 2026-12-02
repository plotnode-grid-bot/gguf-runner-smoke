Write time_add.

It takes a clock time as text and a signed number of minutes (an i64), and returns Option<(String, i64)>: the new clock time as text, and the day offset.

The input time must be exactly 5 bytes in the form HH:MM. H and M are ASCII digits, and the third character is a colon. HH is 00 to 23 and MM is 00 to 59. Nothing else is accepted: no spaces around it, no single-digit hour, no sign, no seconds, no 24:00. A bad input gives None.

Add the minutes to the time, counting from 00:00 of day 0. The minutes can be negative and can be any i64, including i64::MIN and i64::MAX, and the answer must still be exact. The new time is written as HH:MM with two digits each (zero padded), and is the time of day after the addition. The day offset is how many whole days the result is from day 0, rounded down: a result before 00:00 of day 0 has offset -1 (or less), a result from 00:00 to 23:59 of day 0 has offset 0, a result from 00:00 to 23:59 of the next day has offset 1, and so on.

Example: "23:30" plus 45 gives Some(("00:15", 1)).

Example: "00:10" plus -20 gives Some(("23:50", -1)).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
