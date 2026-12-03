Write days_between.

It takes two dates a and b. Each date is a tuple (year, month, day) of types (i32, u32, u32). It returns Option<i64>: how many days you must move forward from date a to reach date b. The result is negative when b is earlier than a, and 0 when the dates are equal.

Use the proleptic Gregorian calendar, which means the Gregorian leap year rule is used for every year in range, including years before 1582:
- A year is a leap year when it is divisible by 4, except that a year divisible by 100 is not a leap year, except that a year divisible by 400 is a leap year again. So 2000 and 2024 are leap years, and 1900 and 2023 are not.
- Month lengths: January 31, February 28 (29 in a leap year), March 31, April 30, May 31, June 30, July 31, August 31, September 30, October 31, November 30, December 31.

A date is valid when its year is from 1 to 9999 inclusive, its month is from 1 to 12 inclusive, and its day is from 1 to the length of that month in that year. If either date is not valid, the result is None. Both dates are checked, whichever one comes first.

Example: from (2024, 2, 28) to (2024, 3, 1) is Some(2), because 2024 is a leap year and 29 February exists in between.

Example: from (2000, 1, 1) to (1999, 12, 31) is Some(-1). From (1900, 2, 29) to anything is None, because 1900 was not a leap year.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
