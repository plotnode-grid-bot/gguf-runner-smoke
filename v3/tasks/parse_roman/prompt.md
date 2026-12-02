Write parse_roman.

It takes a string and returns Option of a u16. The string must be a Roman numeral for a number from 1 to 3999, written in the one canonical way. Anything else gives None.

The canonical way writes the number digit by digit, thousands first, then hundreds, tens and ones. Each decimal digit uses a fixed pattern, and a digit of 0 writes nothing:

- Thousands: 1 is M, 2 is MM, 3 is MMM. There is no pattern for 4 or more thousands.
- Hundreds: 1 C, 2 CC, 3 CCC, 4 CD, 5 D, 6 DC, 7 DCC, 8 DCCC, 9 CM.
- Tens: 1 X, 2 XX, 3 XXX, 4 XL, 5 L, 6 LX, 7 LXX, 8 LXXX, 9 XC.
- Ones: 1 I, 2 II, 3 III, 4 IV, 5 V, 6 VI, 7 VII, 8 VIII, 9 IX.

The string is valid only when it is exactly those patterns joined in that order, with nothing before, between or after them. So the letters are uppercase only, spaces are not allowed, and forms that are not canonical are invalid even if a person could read them. For example IIII, VV, IC, IIX, XM and MMMM are all invalid. The empty string is invalid, because 0 has no numeral.

Example: "MCMXCIV" returns Some(1994).

Example: "XLII" returns Some(42). "IIII" returns None. "IC" returns None. "mcm" returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
