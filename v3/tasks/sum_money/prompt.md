Write sum_money.

It takes a list of money amounts written as text and returns Option<String> with their total, written the same way. Do not use floating point; work in whole cents with integers.

An amount is valid only in this exact form: an optional minus sign, then the whole part, then a dot, then exactly two digits for the cents. The whole part is one or more ASCII digits with no leading zero, except that the whole part 0 is allowed. Examples of valid amounts: 0.05, 12.34, -7.00, -0.00 (which is zero). Invalid: +1.00, 01.00, 1.5, 1.500, .50, 1., 1,00, a leading or trailing space, or anything else.

Each amount, counted in cents, must fit in an i64. So the largest amount is 92233720368547758.07 and the smallest is -92233720368547758.08. An amount outside that range is invalid.

Add the amounts in the given order, keeping the running total in cents. If any running total does not fit in an i64, return None, even if later amounts would bring it back into range. If any amount is invalid, return None.

Otherwise return Some of the total in the same form: a minus sign only when the total is below zero, the whole part with no leading zeros (0 when it is zero), a dot, and exactly two cent digits. A total of zero is 0.00, never -0.00. An empty list returns Some("0.00"). The smallest possible total, -92233720368547758.08, must be printed correctly.

Example: ["12.34", "-0.50"] returns Some("11.84").

Example: ["1.00", "-1.25"] returns Some("-0.25").

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
